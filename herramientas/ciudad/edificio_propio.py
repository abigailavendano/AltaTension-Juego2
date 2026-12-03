"""Edificios hechos a mano (con fotos), paso a paso.

1) PREPARAR: crea un archivo de Blender para modelar un edificio, con su forma
   real de OpenStreetMap como punto de partida y los vecinos en gris.

       blender --background --python edificio_propio.py -- preparar "Edificio Metálico"

   Crea datos/edificios/<nombre>.blend. El edificio queda centrado en (0, 0, 0)
   para trabajar cómodo. Todo lo que modeles va en la colección "Edificio";
   la colección "Contexto" es solo referencia (no se exporta ni se puede seleccionar).

2) EXPORTAR: cuando el modelo esté listo (y guardado), lo pasa a FBX en su
   posición real de la ciudad, para que importar_en_unreal.py lo ponga en su lugar.

       blender datos/edificios/<nombre>.blend --background --python edificio_propio.py -- exportar

3) Agrega el nombre a EDIFICIOS_PROPIOS en config_mapa.py, vuelve a correr
   blender_construir_ciudad.py (para quitar la caja vieja) y luego
   importar_en_unreal.py en Unreal.
"""
import math
import os
import re
import sys

import bpy

try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = r"C:\Juegos\AltaTension\herramientas\ciudad"
sys.path.insert(0, CARPETA)

import blender_construir_ciudad as bc  # noqa: E402  (reutiliza las funciones de geometría)
import osm_a_geometria as osm  # noqa: E402

CARPETA_EDIFICIOS = os.path.join(CARPETA, "datos", "edificios")
RADIO_CONTEXTO = 90.0  # metros alrededor del edificio que se muestran como referencia


def slug(texto):
    return re.sub(r"[^a-z0-9]+", "_", osm.sin_tildes(texto)).strip("_") or "edificio"


def argumentos():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def coleccion(nombre, escena):
    col = bpy.data.collections.new(nombre)
    escena.collection.children.link(col)
    return col


def objeto_desde_bm(bm, nombre, col, materiales):
    malla = bpy.data.meshes.new(nombre)
    bm.normal_update()
    bm.to_mesh(malla)
    bm.free()
    for m in materiales:
        malla.materials.append(m)
    obj = bpy.data.objects.new(nombre, malla)
    col.objects.link(obj)
    return obj


def nuevo_bm():
    import bmesh
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def mover(anillo, cx, cy):
    return [(x - cx, y - cy) for x, y in anillo]


def preparar(nombre):
    geo = osm.cargar(separar_propios=False)
    resto, propios = osm.separar_edificios(geo["edificios"], [nombre])
    if not propios:
        print(f'\n*** No encontré "{nombre}" en OpenStreetMap. Busca el nombre exacto con:')
        print(f'    python osm_a_geometria.py --buscar {nombre.split()[0]}\n')
        return

    principal = max(propios, key=lambda b: abs(osm.area_con_signo(b["anillo"])))
    cx, cy = osm.centro(principal["anillo"])
    archivo = os.path.join(CARPETA_EDIFICIOS, slug(nombre) + ".blend")
    if os.path.exists(archivo):
        print(f"\n*** Ya existe {archivo}. No lo sobrescribo para no perder tu trabajo.")
        print("    Si de verdad quieres empezar de cero, bórralo o renómbralo primero.\n")
        return
    os.makedirs(CARPETA_EDIFICIOS, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    escena.unit_settings.system = "METRIC"
    escena["edificio_nombre"] = nombre
    escena["edificio_centro_x"] = cx
    escena["edificio_centro_y"] = cy

    # --- El edificio: bloques de OSM como punto de partida
    col_ed = coleccion("Edificio", escena)
    mat_bloque = bpy.data.materials.new("M_Bloque_OSM")
    mat_bloque.diffuse_color = (0.85, 0.82, 0.75, 1)
    for i, b in enumerate(propios):
        bm = nuevo_bm()
        bc.extruir_edificio(bm, mover(b["anillo"], cx, cy), b["base"], b["altura"], 0)
        for f in bm.faces:
            f.material_index = 0
        objeto_desde_bm(bm, f"Bloque_OSM_{i + 1}", col_ed, [mat_bloque])
    print(f"Partes del edificio: {len(propios)}  (alto según OSM: {principal['altura']:.1f} m)")

    # --- Contexto: vecinos y calles, en gris y sin poder seleccionarlos
    col_ctx = coleccion("Contexto", escena)
    gris = bpy.data.materials.new("M_Contexto")
    gris.diffuse_color = (0.45, 0.45, 0.45, 1)
    calle = bpy.data.materials.new("M_Contexto_Calle")
    calle.diffuse_color = (0.15, 0.15, 0.16, 1)

    bm = nuevo_bm()
    for b in resto:
        x, y = osm.centro(b["anillo"])
        if math.hypot(x - cx, y - cy) < RADIO_CONTEXTO:
            bc.extruir_edificio(bm, mover(b["anillo"], cx, cy), b["base"], b["altura"], 0)
    for f in bm.faces:
        f.material_index = 0
    objeto_desde_bm(bm, "Vecinos", col_ctx, [gris])

    bm = nuevo_bm()
    for v in geo["vias"]:
        if v["tipo"] in ("rio", "tren"):
            continue
        linea = [(x - cx, y - cy) for x, y in v["linea"]]
        if any(math.hypot(x, y) < RADIO_CONTEXTO for x, y in linea):
            bc.cinta(bm, linea, v["ancho"], 0.0)
    objeto_desde_bm(bm, "Calles", col_ctx, [calle])

    for obj in col_ctx.objects:
        obj.hide_select = True

    # Vista cómoda: que alcance todo y con colores de material.
    for pantalla in bpy.data.screens:
        for area in pantalla.areas:
            if area.type == "VIEW_3D":
                for esp in area.spaces:
                    if esp.type == "VIEW_3D":
                        esp.clip_start = 0.05
                        esp.clip_end = 2000.0
                        esp.shading.color_type = "MATERIAL"

    bpy.ops.wm.save_as_mainfile(filepath=archivo)
    print(f"\nListo: {archivo}")
    print(f'Centro del edificio en la ciudad: ({cx:.1f}, {cy:.1f}) m. No muevas el edificio de (0,0,0).\n')


def exportar():
    escena = bpy.context.scene
    if "edificio_centro_x" not in escena:
        print("\n*** Este archivo no fue creado con 'preparar'. Ábrelo con el .blend de datos/edificios.\n")
        return
    nombre = escena["edificio_nombre"]
    # El centro se vuelve a calcular con el ORIGEN de ahora (por si el mapa cambió de lugar).
    # El modelo está centrado en el edificio, así que no importa dónde quedaba antes.
    geo = osm.cargar(separar_propios=False)
    _, propios = osm.separar_edificios(geo["edificios"], [nombre])
    if propios:
        principal = max(propios, key=lambda b: abs(osm.area_con_signo(b["anillo"])))
        cx, cy = osm.centro(principal["anillo"])
    else:
        cx, cy = escena["edificio_centro_x"], escena["edificio_centro_y"]
    col = bpy.data.collections.get("Edificio")
    objetos = [o for o in (col.all_objects if col else []) if o.type == "MESH"]
    if not objetos:
        print("\n*** La colección 'Edificio' está vacía.\n")
        return

    # Se mueven a su lugar real solo para exportar (el .blend no se guarda).
    bpy.ops.object.select_all(action="DESELECT")
    for o in objetos:
        if o.parent is None:
            o.location.x += cx
            o.location.y += cy
        o.select_set(True)
        o.name = f"Propio_{slug(nombre)}_{o.name}"

    os.makedirs(CARPETA_EDIFICIOS, exist_ok=True)
    fbx = os.path.join(CARPETA_EDIFICIOS, slug(nombre) + ".fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx,
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        path_mode="COPY",
        embed_textures=True,   # las fotos viajan dentro del FBX
        add_leaf_bones=False,
        bake_anim=False,
    )
    print(f"\nExportado: {fbx}  ({len(objetos)} piezas)")
    print(f'Ahora agrega "{nombre}" a EDIFICIOS_PROPIOS en config_mapa.py si no está.\n')


if __name__ == "__main__":
    args = argumentos()
    if args[:1] == ["preparar"] and len(args) >= 2:
        preparar(" ".join(args[1:]))
    elif args[:1] == ["exportar"]:
        exportar()
    else:
        print(__doc__)
