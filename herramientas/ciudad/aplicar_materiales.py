"""Pone tus materiales a la ciudad SIN volver a importarla (tarda segundos).

Se corre DENTRO de Unreal:  Herramientas > Ejecutar script de Python...

Busca en /Game/Materiales materiales con estos nombres exactos y se los pone a
las piezas de /Game/CiudadGenerada y /Game/EdificiosPropios que usan ese espacio de material:
  M_Calles, M_Acera, M_Cordon, M_Peatonal, M_Suelo, M_Zacate, M_Arboles, M_Canchas,
  M_Agua, M_Rio, M_Tren, M_Techo, M_Fachada_1 ... M_Fachada_6,
  y los de los edificios propios (por ejemplo M_Catedral_Piedra)
Sirven materiales normales o "instancias de material" (MI) de Fab/Megascans,
siempre que les cambies el nombre al de la lista.
"""
import unreal

CARPETAS_MODELOS = ["/Game/CiudadGenerada", "/Game/EdificiosPropios"]
CARPETA_MATERIALES = "/Game/Materiales"

eal = unreal.EditorAssetLibrary


def log(texto):
    unreal.log_warning("[Materiales] " + texto)


def main():
    if not eal.does_directory_exist(CARPETA_MATERIALES):
        log(f"No existe la carpeta {CARPETA_MATERIALES}. Créala en el Explorador de contenido (Contenido > Materiales).")
        return

    disponibles = {}
    for ruta in eal.list_assets(CARPETA_MATERIALES, recursive=False, include_folder=False):
        asset = eal.load_asset(ruta)
        if isinstance(asset, unreal.MaterialInterface):
            disponibles[asset.get_name()] = asset
    log("Materiales encontrados: " + (", ".join(sorted(disponibles)) or "ninguno"))

    mallas = []
    for carpeta in CARPETAS_MODELOS:
        if eal.does_directory_exist(carpeta):
            mallas += [eal.load_asset(r) for r in eal.list_assets(carpeta, recursive=True, include_folder=False)]
    mallas = [m for m in mallas if isinstance(m, unreal.StaticMesh)]
    usados = set()
    cambiadas = 0
    with unreal.ScopedSlowTask(len(mallas), "Poniendo materiales...") as progreso:
        progreso.make_dialog(True)
        for malla in mallas:
            if progreso.should_cancel():
                break
            progreso.enter_progress_frame(1, malla.get_name())
            cambio = False
            for i, slot in enumerate(malla.get_editor_property("static_materials")):
                nombre = str(slot.get_editor_property("material_slot_name"))
                mat = disponibles.get(nombre)
                if mat:
                    usados.add(nombre)
                    if malla.get_material(i) != mat:
                        malla.set_material(i, mat)
                        cambio = True
            if cambio:
                eal.save_loaded_asset(malla)
                cambiadas += 1

    sin_usar = sorted(set(disponibles) - usados - {"M_ColorBase", "M_TexturaBase", "M_Base2060"})
    log(f"Piezas actualizadas: {cambiadas}")
    if sin_usar:
        log("Estos materiales no coinciden con ningún nombre de la lista (¿están bien escritos?): " + ", ".join(sin_usar))
    log("¡Listo!")


main()
