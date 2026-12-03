"""Paso 3 (automático): mete la ciudad en el nivel de Unreal que tengas abierto.

Se corre DENTRO de Unreal:  Herramientas > Ejecutar script de Python...
(Necesita el plugin "Python Editor Script Plugin" activado, ver README.)

Qué hace, en orden:
  1. Quita del nivel las piezas de la ciudad anterior (las importadas a mano o
     por este script). No toca el personaje, el PlayerStart, las luces ni el cielo.
  2. Borra las mallas viejas de /Game/Ciudad y /Game/CiudadGenerada.
  3. Importa datos/sanjose_ciudad.fbx en /Game/CiudadGenerada.
  4. A cada pieza: le quita Nanite, le pone colisión exacta ("Use Complex
     Collision As Simple") y, si existe un material tuyo con el mismo nombre
     en /Game/Materiales (por ejemplo /Game/Materiales/M_Calles), se lo asigna.
  5. Pone todas las piezas en el nivel en (0, 0, 0) y guarda.

Tus materiales van en /Game/Materiales y NUNCA se borran: así puedes regenerar
la ciudad cuantas veces quieras sin perder las texturas que le pusiste.
"""
import os

import unreal

# Ruta del FBX. Si moviste la carpeta del proyecto, cambia esta línea.
try:
    FBX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "sanjose_ciudad.fbx")
except NameError:
    FBX = ""
if not os.path.exists(FBX):
    FBX = r"C:\Juegos\AltaTension\herramientas\ciudad\datos\sanjose_ciudad.fbx"

CARPETA_CIUDAD = "/Game/CiudadGenerada"
CARPETA_PROPIOS = "/Game/EdificiosPropios"   # edificios hechos a mano (datos/edificios/*.fbx)
CARPETAS_VIEJAS = ["/Game/Ciudad", CARPETA_CIUDAD, CARPETA_PROPIOS]
CARPETA_MATERIALES = "/Game/Materiales"
ETIQUETA = "CiudadSanJose"

eal = unreal.EditorAssetLibrary
actores = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(texto):
    unreal.log_warning("[Ciudad] " + texto)  # warning = sale en amarillo, fácil de ver


def es_pieza_de_ciudad(actor):
    if not isinstance(actor, unreal.StaticMeshActor):
        return False
    if actor.actor_has_tag(ETIQUETA):
        return True
    comp = actor.get_editor_property("static_mesh_component")
    malla = comp.get_editor_property("static_mesh") if comp else None
    if malla is None:
        return False
    ruta = malla.get_path_name()
    return any(ruta.startswith(c + "/") for c in CARPETAS_VIEJAS)


def quitar_ciudad_vieja():
    viejos = [a for a in actores.get_all_level_actors() if es_pieza_de_ciudad(a)]
    for a in viejos:
        actores.destroy_actor(a)
    log(f"Quitadas {len(viejos)} piezas viejas del nivel")
    unreal.SystemLibrary.collect_garbage()
    for carpeta in CARPETAS_VIEJAS:
        if eal.does_directory_exist(carpeta):
            if not eal.delete_directory(carpeta):
                log(f"No se pudo borrar {carpeta}: bórrala a mano y vuelve a correr el script")


def edificios_propios_activos():
    """Nombres de archivo (slug) de los edificios en EDIFICIOS_PROPIOS de config_mapa.py."""
    import re
    import sys
    import unicodedata
    carpeta = os.path.dirname(os.path.dirname(FBX))
    if carpeta not in sys.path:
        sys.path.insert(0, carpeta)
    import importlib
    import config_mapa
    importlib.reload(config_mapa)

    def slug(texto):
        t = "".join(c for c in unicodedata.normalize("NFD", str(texto)) if unicodedata.category(c) != "Mn").lower()
        return re.sub(r"[^a-z0-9]+", "_", t).strip("_")
    return {slug(n) for n in getattr(config_mapa, "EDIFICIOS_PROPIOS", [])}


def tarea_importar(archivo, destino):
    tarea = unreal.AssetImportTask()
    tarea.set_editor_property("filename", archivo)
    tarea.set_editor_property("destination_path", destino)
    tarea.set_editor_property("automated", True)
    tarea.set_editor_property("replace_existing", True)
    tarea.set_editor_property("save", False)
    return tarea


def mallas_en(carpeta):
    mallas = []
    for ruta in eal.list_assets(carpeta, recursive=True, include_folder=False):
        asset = eal.load_asset(ruta)
        if isinstance(asset, unreal.StaticMesh):
            mallas.append(asset)
    return mallas


def importar():
    if not os.path.exists(FBX):
        raise RuntimeError(f"No encuentro el FBX en {FBX}. Corre primero el script de Blender.")
    tareas = [tarea_importar(FBX, CARPETA_CIUDAD)]

    carpeta_edificios = os.path.join(os.path.dirname(FBX), "edificios")
    propios = sorted(f for f in os.listdir(carpeta_edificios) if f.lower().endswith(".fbx")) \
        if os.path.isdir(carpeta_edificios) else []
    # Solo los que están anotados en EDIFICIOS_PROPIOS (los demás quedan guardados para después).
    permitidos = edificios_propios_activos()
    guardados = [f for f in propios if f[:-4] not in permitidos]
    propios = [f for f in propios if f[:-4] in permitidos]
    if guardados:
        log(f"Guardados sin usar (no están en EDIFICIOS_PROPIOS): {', '.join(f[:-4] for f in guardados)}")
    for f in propios:
        tareas.append(tarea_importar(os.path.join(carpeta_edificios, f), f"{CARPETA_PROPIOS}/{f[:-4]}"))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)

    mallas = mallas_en(CARPETA_CIUDAD)
    log(f"Importadas {len(mallas)} piezas de la ciudad")
    if propios:
        mallas_propias = mallas_en(CARPETA_PROPIOS) if eal.does_directory_exist(CARPETA_PROPIOS) else []
        log(f"Edificios propios: {', '.join(f[:-4] for f in propios)} ({len(mallas_propias)} piezas)")
        mallas_ciudad = mallas
        mallas = mallas_ciudad + mallas_propias
    else:
        mallas_ciudad = mallas
    if len(mallas_ciudad) <= 1:
        log("¡Ojo! Se importó una sola pieza: Unreal juntó todo. Importa a mano con "
            "'Do Not Combine Static Meshes' (ver README).")
    return mallas


def configurar(mallas):
    propios = 0
    with unreal.ScopedSlowTask(len(mallas), "Configurando colisión y materiales de la ciudad...") as progreso:
        progreso.make_dialog(True)
        for malla in mallas:
            if progreso.should_cancel():
                break
            progreso.enter_progress_frame(1, malla.get_name())

            nanite = malla.get_editor_property("nanite_settings")
            if nanite.get_editor_property("enabled"):
                nanite.set_editor_property("enabled", False)
                malla.set_editor_property("nanite_settings", nanite)

            cuerpo = malla.get_editor_property("body_setup")
            if cuerpo:
                cuerpo.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)

            for i, slot in enumerate(malla.get_editor_property("static_materials")):
                nombre = str(slot.get_editor_property("material_slot_name"))
                ruta = f"{CARPETA_MATERIALES}/{nombre}"
                if eal.does_asset_exist(ruta):
                    malla.set_material(i, eal.load_asset(ruta))
                    propios += 1

            eal.save_loaded_asset(malla)
    log(f"Materiales tuyos asignados: {propios}")


def colocar(mallas):
    for malla in mallas:
        actor = actores.spawn_actor_from_object(malla, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if actor is None:
            continue
        actor.set_actor_label(malla.get_name())
        actor.set_editor_property("tags", [unreal.Name(ETIQUETA)])
        try:
            actor.set_folder_path("Ciudad")
        except Exception:
            pass  # solo es para ordenar el Esquematizador
    log(f"Colocadas {len(mallas)} piezas en el nivel")

    try:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
        log("Nivel guardado")
    except Exception as e:
        log(f"Guarda el nivel con Ctrl+S ({e})")


def main():
    log("Empezando. Puede tardar varios minutos; no cierres Unreal.")
    quitar_ciudad_vieja()
    mallas = importar()
    configurar(mallas)
    colocar(mallas)
    log("¡Listo! Dale Play para caminar por San José.")


main()
