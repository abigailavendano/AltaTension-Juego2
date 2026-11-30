"""San José 2060: crea en Unreal los materiales que brillan de noche y se los pone a la ciudad.

Se corre DENTRO de Unreal:  Herramientas > Ejecutar script de Python...

1. Importa las imágenes de herramientas/texturas/salida2060 a /Game/Materiales/Texturas2060.
2. Crea el material base M_Base2060 con parámetros:
     Color (imagen de día), Luz (imagen de lo que brilla), Escala (repetición),
     IntensidadLuz (qué tanto brilla), Noche (0 = día, 1 = noche), Rugosidad, Metalico.
3. Crea las instancias M_Moderno_1..3, M_Torre_1..3 y M_Neon_1..8 (si ya existen,
   respeta lo que hayas cambiado a mano) y corre aplicar_materiales.py.

Para pasar de día a noche: modo_noche.py y modo_dia.py.
"""
import os

import unreal

CARPETA = "/Game/Materiales"
CARPETA_TEX = "/Game/Materiales/Texturas2060"
try:
    AQUI = os.path.dirname(os.path.abspath(__file__))
except NameError:
    AQUI = r"C:\Juegos\AltaTension\herramientas\ciudad"
CARPETA_PNG = os.path.join(AQUI, "..", "texturas", "salida2060")

# nombre: (imagen, escala, intensidad de luz de noche, luz de día, rugosidad, metálico)
INSTANCIAS = {}
for i in range(1, 4):
    INSTANCIAS[f"M_Moderno_{i}"] = (f"T_Moderno_{i}", 0.25, 6.0, 0.0, 0.45, 0.6)
    INSTANCIAS[f"M_Torre_{i}"] = (f"T_Torre_{i}", 0.25, 5.0, 0.0, 0.08, 0.3)
for i in range(1, 9):
    INSTANCIAS[f"M_Neon_{i}"] = (f"T_Neon_{i}", 1.0, 25.0, 3.0, 0.4, 0.0)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
herramientas = unreal.AssetToolsHelpers.get_asset_tools()


def log(texto):
    unreal.log_warning("[2060] " + texto)


def importar_texturas():
    if not os.path.isdir(CARPETA_PNG):
        raise RuntimeError(f"No encuentro las imágenes en {CARPETA_PNG}. Baja la carpeta herramientas/texturas.")
    tareas = []
    for archivo in sorted(os.listdir(CARPETA_PNG)):
        if not archivo.lower().endswith(".png"):
            continue
        if eal.does_asset_exist(f"{CARPETA_TEX}/{archivo[:-4]}"):
            continue
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", os.path.join(CARPETA_PNG, archivo))
        t.set_editor_property("destination_path", CARPETA_TEX)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", True)
        tareas.append(t)
    if tareas:
        herramientas.import_asset_tasks(tareas)
    log(f"Imágenes importadas: {len(tareas)}")


def textura(nombre):
    ruta = f"{CARPETA_TEX}/{nombre}"
    return eal.load_asset(ruta) if eal.does_asset_exist(ruta) else None


def parametro_escalar(base, nombre, valor, x, y):
    p = mel.create_material_expression(base, unreal.MaterialExpressionScalarParameter, x, y)
    p.set_editor_property("parameter_name", nombre)
    p.set_editor_property("default_value", valor)
    return p


def multiplicar(base, a, b, x, y, salida_a="", salida_b=""):
    m = mel.create_material_expression(base, unreal.MaterialExpressionMultiply, x, y)
    mel.connect_material_expressions(a, salida_a, m, "A")
    mel.connect_material_expressions(b, salida_b, m, "B")
    return m


def material_base():
    ruta = f"{CARPETA}/M_Base2060"
    if eal.does_asset_exist(ruta):
        return eal.load_asset(ruta)
    base = herramientas.create_asset("M_Base2060", CARPETA, unreal.Material, unreal.MaterialFactoryNew())

    uv = mel.create_material_expression(base, unreal.MaterialExpressionTextureCoordinate, -1200, 0)
    escala = parametro_escalar(base, "Escala", 1.0, -1200, 150)
    uv_escalado = multiplicar(base, uv, escala, -1000, 50)

    color = mel.create_material_expression(base, unreal.MaterialExpressionTextureSampleParameter2D, -700, -200)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("texture", textura("T_Moderno_1_Color"))
    mel.connect_material_expressions(uv_escalado, "", color, "UVs")

    luz = mel.create_material_expression(base, unreal.MaterialExpressionTextureSampleParameter2D, -700, 150)
    luz.set_editor_property("parameter_name", "Luz")
    luz.set_editor_property("texture", textura("T_Moderno_1_Luz"))
    mel.connect_material_expressions(uv_escalado, "", luz, "UVs")

    intensidad = parametro_escalar(base, "IntensidadLuz", 5.0, -700, 450)
    noche = parametro_escalar(base, "Noche", 0.0, -700, 550)
    fuerza = multiplicar(base, intensidad, noche, -450, 480)
    # LuzDeDia: brillo que queda de día (los rótulos se ven algo encendidos; las ventanas no).
    minimo = parametro_escalar(base, "LuzDeDia", 0.0, -450, 600)
    suma = mel.create_material_expression(base, unreal.MaterialExpressionAdd, -300, 500)
    mel.connect_material_expressions(fuerza, "", suma, "A")
    mel.connect_material_expressions(minimo, "", suma, "B")
    emisivo = multiplicar(base, luz, suma, -150, 200, salida_a="RGB")

    rugosidad = parametro_escalar(base, "Rugosidad", 0.5, -450, -350)
    metalico = parametro_escalar(base, "Metalico", 0.0, -450, -250)

    mel.connect_material_property(color, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(emisivo, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(rugosidad, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(metalico, "", unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(base)
    eal.save_loaded_asset(base)
    log("Creado M_Base2060")
    return base


def main():
    if not eal.does_directory_exist(CARPETA):
        eal.make_directory(CARPETA)
    importar_texturas()
    base = material_base()
    creadas = 0
    for nombre, (imagen, escala, intensidad, luz_dia, rug, met) in INSTANCIAS.items():
        ruta = f"{CARPETA}/{nombre}"
        if eal.does_asset_exist(ruta):
            continue
        tex_color, tex_luz = textura(imagen + "_Color"), textura(imagen + "_Luz")
        if not tex_color or not tex_luz:
            log(f"Faltan las imágenes de {imagen}")
            continue
        mi = herramientas.create_asset(nombre, CARPETA, unreal.MaterialInstanceConstant,
                                       unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, base)
        mel.set_material_instance_texture_parameter_value(mi, "Color", tex_color)
        mel.set_material_instance_texture_parameter_value(mi, "Luz", tex_luz)
        mel.set_material_instance_scalar_parameter_value(mi, "Escala", escala)
        mel.set_material_instance_scalar_parameter_value(mi, "IntensidadLuz", intensidad)
        mel.set_material_instance_scalar_parameter_value(mi, "LuzDeDia", luz_dia)
        mel.set_material_instance_scalar_parameter_value(mi, "Rugosidad", rug)
        mel.set_material_instance_scalar_parameter_value(mi, "Metalico", met)
        eal.save_loaded_asset(mi)
        creadas += 1
    log(f"Materiales 2060 creados: {creadas}")

    aplicar = os.path.join(AQUI, "aplicar_materiales.py")
    if os.path.exists(aplicar):
        with open(aplicar, encoding="utf-8") as f:
            exec(compile(f.read(), aplicar, "exec"), {"__name__": "__main__", "__file__": aplicar})


main()
