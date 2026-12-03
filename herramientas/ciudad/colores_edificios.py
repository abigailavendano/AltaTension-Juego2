"""Crea en Unreal los materiales de los edificios propios (Catedral, pórtico chino...) y se los pone.

Se corre DENTRO de Unreal:  Herramientas > Ejecutar script de Python...

Crea en /Game/Materiales:
  - M_ColorBase (parámetros Color, Rugosidad, Metalico) y una instancia por cada
    parte de color (M_Catedral_Piedra, M_Portico_Rojo...).
  - M_TexturaBase (parámetro Textura) y una instancia por cada letrero con imagen
    (M_Portico_Letrero...), importando las imágenes de herramientas/texturas/salida.
Como se llaman igual que los espacios de material de los modelos,
aplicar_materiales.py los asigna solos.

Para cambiar un color después: doble clic en la instancia (por ejemplo
M_Catedral_Piedra) y cambia el parámetro Color. No hace falta volver a correr nada.
Si corres este script otra vez, NO pisa los colores que ya cambiaste a mano.
"""
import os

import unreal

CARPETA = "/Game/Materiales"
# nombre: (color R, G, B de 0 a 1, rugosidad, metálico)
COLORES = {
    "M_Catedral_Piedra": ((0.62, 0.55, 0.40), 0.85, 0.0),   # crema de las paredes
    "M_Catedral_Cornisa": ((0.75, 0.71, 0.62), 0.80, 0.0),  # columnas y cornisas, más claras
    "M_Catedral_Cupula": ((0.14, 0.33, 0.24), 0.45, 0.3),   # verde de las cúpulas
    "M_Catedral_Madera": ((0.12, 0.05, 0.02), 0.60, 0.0),   # puertas
    "M_Catedral_Vano": ((0.01, 0.01, 0.012), 0.90, 0.0),    # huecos oscuros
    "M_Catedral_Reloj": ((0.85, 0.85, 0.82), 0.40, 0.0),
    "M_Catedral_Metal": ((0.01, 0.01, 0.01), 0.35, 0.8),    # reja y cruces
    "M_Catedral_Techo": ((0.30, 0.30, 0.31), 0.50, 0.6),    # zinc
    # Pórtico del Barrio Chino
    "M_Portico_Rojo": ((0.30, 0.02, 0.02), 0.45, 0.0),
    "M_Portico_Teja": ((0.05, 0.055, 0.06), 0.55, 0.0),
    "M_Portico_Dorado": ((0.75, 0.50, 0.10), 0.30, 0.9),
    "M_Portico_Verde": ((0.02, 0.22, 0.17), 0.55, 0.0),
    "M_Portico_Piedra": ((0.38, 0.37, 0.35), 0.85, 0.0),
    "M_Portico_Farol": ((0.70, 0.03, 0.02), 0.40, 0.0),
}
# nombre del material: imagen en herramientas/texturas/salida
TEXTURAS = {
    "M_Portico_Letrero": "T_Portico_Letrero",
    "M_Portico_Placa": "T_Portico_Placa",
}
CARPETA_TEX = "/Game/Materiales/Texturas"

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
herramientas = unreal.AssetToolsHelpers.get_asset_tools()


def log(texto):
    unreal.log_warning("[Colores] " + texto)


def material_base():
    ruta = f"{CARPETA}/M_ColorBase"
    if eal.does_asset_exist(ruta):
        return eal.load_asset(ruta)
    base = herramientas.create_asset("M_ColorBase", CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    color = mel.create_material_expression(base, unreal.MaterialExpressionVectorParameter, -400, -100)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    rugosidad = mel.create_material_expression(base, unreal.MaterialExpressionScalarParameter, -400, 150)
    rugosidad.set_editor_property("parameter_name", "Rugosidad")
    rugosidad.set_editor_property("default_value", 0.85)
    metalico = mel.create_material_expression(base, unreal.MaterialExpressionScalarParameter, -400, 300)
    metalico.set_editor_property("parameter_name", "Metalico")
    metalico.set_editor_property("default_value", 0.0)
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rugosidad, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(metalico, "", unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(base)
    eal.save_loaded_asset(base)
    log("Creado M_ColorBase")
    return base


def importar_imagen(nombre):
    ruta = f"{CARPETA_TEX}/{nombre}"
    if eal.does_asset_exist(ruta):
        return eal.load_asset(ruta)
    try:
        aqui = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        aqui = r"C:\Juegos\AltaTension\herramientas\ciudad"
    archivo = os.path.join(aqui, "..", "texturas", "salida", nombre + ".png")
    if not os.path.exists(archivo):
        log(f"No encuentro {archivo}")
        return None
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", archivo)
    t.set_editor_property("destination_path", CARPETA_TEX)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", True)
    herramientas.import_asset_tasks([t])
    return eal.load_asset(ruta) if eal.does_asset_exist(ruta) else None


def material_textura(textura_ejemplo):
    ruta = f"{CARPETA}/M_TexturaBase"
    if eal.does_asset_exist(ruta):
        return eal.load_asset(ruta)
    base = herramientas.create_asset("M_TexturaBase", CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    tex = mel.create_material_expression(base, unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
    tex.set_editor_property("parameter_name", "Textura")
    tex.set_editor_property("texture", textura_ejemplo)
    rug = mel.create_material_expression(base, unreal.MaterialExpressionScalarParameter, -400, 250)
    rug.set_editor_property("parameter_name", "Rugosidad")
    rug.set_editor_property("default_value", 0.5)
    mel.connect_material_property(tex, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(base)
    eal.save_loaded_asset(base)
    log("Creado M_TexturaBase")
    return base


def materiales_con_imagen():
    creados = 0
    for nombre, imagen in TEXTURAS.items():
        ruta = f"{CARPETA}/{nombre}"
        if eal.does_asset_exist(ruta):
            continue
        tex = importar_imagen(imagen)
        if tex is None:
            continue
        base = material_textura(tex)
        mi = herramientas.create_asset(nombre, CARPETA, unreal.MaterialInstanceConstant,
                                       unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, base)
        mel.set_material_instance_texture_parameter_value(mi, "Textura", tex)
        eal.save_loaded_asset(mi)
        creados += 1
    log(f"Letreros con imagen creados: {creados}")


def main():
    if not eal.does_directory_exist(CARPETA):
        eal.make_directory(CARPETA)
    base = material_base()
    materiales_con_imagen()
    creados = 0
    for nombre, (rgb, rug, met) in COLORES.items():
        ruta = f"{CARPETA}/{nombre}"
        if eal.does_asset_exist(ruta):
            continue  # ya existe: se respetan los cambios hechos a mano
        mi = herramientas.create_asset(nombre, CARPETA, unreal.MaterialInstanceConstant,
                                       unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, base)
        mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        mel.set_material_instance_scalar_parameter_value(mi, "Rugosidad", rug)
        mel.set_material_instance_scalar_parameter_value(mi, "Metalico", met)
        eal.save_loaded_asset(mi)
        creados += 1
    log(f"Materiales de color creados: {creados}")

    # Ponerlos en el modelo (usa el mismo script que los demás materiales).
    try:
        aplicar = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aplicar_materiales.py")
    except NameError:
        aplicar = r"C:\Juegos\AltaTension\herramientas\ciudad\aplicar_materiales.py"
    if os.path.exists(aplicar):
        with open(aplicar, encoding="utf-8") as f:
            exec(compile(f.read(), aplicar, "exec"), {"__name__": "__main__", "__file__": aplicar})
    else:
        log("No encontré aplicar_materiales.py: córrelo a mano para ponerle los colores a la Catedral.")


main()
