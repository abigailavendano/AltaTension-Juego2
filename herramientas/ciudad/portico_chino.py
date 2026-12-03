"""Construye el pórtico del Barrio Chino y lo exporta listo para Unreal.

    blender --background --python portico_chino.py

Crea datos/edificios/portico_chino.blend (para verlo o retocarlo) y
datos/edificios/portico_chino.fbx (lo importa importar_en_unreal.py si
"Portico Chino" está en EDIFICIOS_PROPIOS de config_mapa.py).

Se ubica solo: busca en OpenStreetMap el bulevar del Barrio Chino (calles con
"chino" o "estudiantes" en el nombre) y pone el pórtico en su punta norte, de
lado a lado de la calle. Si queda mal ubicado, pon la posición a mano en
PORTICO dentro de config_mapa.py: {"lat": ..., "lon": ..., "rumbo": grados}.

Forma sacada de fotos: 4 columnas rojas sobre bases de piedra, techo central alto
y dos laterales más bajos con las puntas curvas, franja decorada, letrero rojo
con letras doradas y faroles rojos.
"""
import math
import os
import sys

import bpy

try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = r"C:\Juegos\AltaTension\herramientas\ciudad"
sys.path.insert(0, CARPETA)

import config_mapa as cfg  # noqa: E402
import formas  # noqa: E402
import osm_a_geometria as osm  # noqa: E402
from formas import Pieza, techo_chino  # noqa: E402

NOMBRE = "portico_chino"
CALLES_BUSCADAS = ["chino", "estudiantes"]

COLORES = {
    "Rojo": ((0.32, 0.03, 0.03), 0.5),
    "Teja": ((0.10, 0.11, 0.12), 0.6),
    "Dorado": ((0.80, 0.58, 0.14), 0.35),
    "Verde": ((0.06, 0.30, 0.26), 0.6),
    "Piedra": ((0.48, 0.47, 0.45), 0.85),
    "Farol": ((0.75, 0.05, 0.04), 0.5),
    "Letrero": ((0.6, 0.1, 0.08), 0.5),  # en Unreal lleva la imagen T_Portico_Letrero
    "Placa": ((0.6, 0.1, 0.08), 0.5),    # en Unreal lleva la imagen T_Portico_Placa
}


def ubicar():
    """Devuelve (x, y, rumbo_en_radianes, ancho_de_la_calle) del pórtico en el mapa."""
    manual = getattr(cfg, "PORTICO", None)
    if manual:
        x, y = osm.a_metros(manual["lat"], manual["lon"])
        return x, y, math.radians(manual.get("rumbo", 0.0)), manual.get("ancho", 8.0)

    geo = osm.cargar(separar_propios=False)
    candidatas = [v for v in geo["vias"]
                  if any(t in osm.sin_tildes(v["nombre"]) for t in CALLES_BUSCADAS)]
    if not candidatas:
        print("\n*** No encontré el bulevar del Barrio Chino en OSM. Pon PORTICO en config_mapa.py.\n")
        return None
    peatonales = [v for v in candidatas if v["tipo"] in ("pedestrian", "footway", "living_street")]
    candidatas = peatonales or candidatas
    # La punta más al norte de esas calles (el pórtico está en la entrada norte)
    mejor = None
    for v in candidatas:
        for extremo, siguiente in ((v["linea"][0], v["linea"][1]), (v["linea"][-1], v["linea"][-2])):
            if mejor is None or extremo[1] > mejor[0][1]:
                mejor = (extremo, siguiente, v)
    (x, y), (sx, sy), via = mejor
    rumbo = math.atan2(sy - y, sx - x)  # hacia adentro de la calle
    x, y = x + math.cos(rumbo) * 2.0, y + math.sin(rumbo) * 2.0
    print(f'Pórtico en "{via["nombre"]}" ({via["tipo"]}, {via["ancho"]:.0f} m de ancho) en ({x:.0f}, {y:.0f}) m')
    return x, y, rumbo, via["ancho"]


def construir(ancho_calle):
    p = {k: Pieza(k) for k in COLORES}
    rojo, teja, oro, verde, piedra, farol = (p[k] for k in ("Rojo", "Teja", "Dorado", "Verde", "Piedra", "Farol"))
    letrero, placa = p["Letrero"], p["Placa"]

    A = max(5.0, min(8.0, ancho_calle * 0.8))  # paso central (entre columnas del centro)
    L = 2.6                                      # paso de cada lado
    c = 0.28                                     # media columna
    hc, hl = 6.2, 4.6                            # alto de columnas centrales y laterales
    yi, ye = A / 2, A / 2 + L

    for lado in (-1, 1):
        for y, h in ((lado * yi, hc), (lado * ye, hl)):
            piedra.caja(-0.55, 0.55, y - 0.55, y + 0.55, 0.0, 0.7)               # base de piedra
            piedra.caja(-0.45, 0.45, y - 0.45, y + 0.45, 0.7, 0.9)
            rojo.caja(-c, c, y - c, y + c, 0.9, h)                               # columna
            oro.caja(-c - 0.04, c + 0.04, y - c - 0.04, y + c + 0.04, h - 0.25, h - 0.15)  # anillo dorado
        # guardianes de piedra frente a las columnas del centro (bloque + cuerpo redondeado)
        yg = lado * (yi - 0.9)
        for x in (-1.3, 1.3):
            piedra.caja(x - 0.4, x + 0.4, yg - 0.35, yg + 0.35, 0.0, 0.8)
            piedra.esfera(x, yg, 1.15, 0.33, alto=1.2)

        # tramo lateral: viga, franja, placa y techo bajo
        y0, y1 = sorted((lado * yi, lado * ye))
        rojo.caja(-0.22, 0.22, y0, y1, 3.55, 3.85)
        verde.caja(-0.15, 0.15, y0 + 0.2, y1 - 0.2, 3.85, 4.35)
        oro.caja(-0.17, 0.17, y0 + 0.2, y1 - 0.2, 4.35, 4.42)
        rojo.caja(-0.22, 0.22, y0, y1, 4.42, 4.6)
        yc = (y0 + y1) / 2
        placa.cuadro(-0.16, yc - 0.75, yc + 0.75, 3.88, 4.32, mirando=-1)
        placa.cuadro(0.16, yc - 0.75, yc + 0.75, 3.88, 4.32, mirando=1)
        techo_chino(teja, -0.35, 0.35, y0 - 0.1, y1 + 0.1, 4.6, 0.75, vuelo=0.55, curva=0.28)
        oro.caja(-0.1, 0.1, y0 - 0.3, y1 + 0.3, 5.35, 5.45)                     # cumbrera dorada

    # tramo central: dos vigas, franja decorada con letrero, techo alto
    rojo.caja(-0.25, 0.25, -yi, yi, 4.9, 5.25)
    verde.caja(-0.17, 0.17, -yi + 0.25, yi - 0.25, 5.25, 5.95)
    oro.caja(-0.19, 0.19, -yi + 0.25, yi - 0.25, 5.95, 6.02)
    rojo.caja(-0.25, 0.25, -yi - 0.3, yi + 0.3, 6.02, 6.25)
    oro.caja(-0.27, 0.27, -1.35, 1.35, 5.12, 6.08)                               # marco del letrero
    letrero.cuadro(-0.28, -1.25, 1.25, 5.2, 6.0, mirando=-1)
    letrero.cuadro(0.28, -1.25, 1.25, 5.2, 6.0, mirando=1)
    techo_chino(teja, -0.45, 0.45, -yi - 0.35, yi + 0.35, 6.25, 1.15, vuelo=0.75, curva=0.38)
    oro.caja(-0.12, 0.12, -yi - 0.7, yi + 0.7, 7.38, 7.5)                       # cumbrera
    oro.esfera(0, 0, 7.75, 0.22)                                                 # perla al centro
    for lado in (-1, 1):                                                         # remates de la cumbrera
        oro.caja(-0.12, 0.12, lado * (yi + 0.55) - 0.15, lado * (yi + 0.55) + 0.15, 7.4, 7.85)

    # faroles rojos colgando del paso central
    for y in (-A * 0.28, A * 0.28):
        oro.cilindro(0, y, 4.15, 4.9, 0.015, lados=6)                            # cordón
        oro.cilindro(0, y, 4.05, 4.15, 0.18, lados=12)
        farol.esfera(0, y, 3.75, 0.3, alto=1.0)
        oro.cilindro(0, y, 3.37, 3.47, 0.18, lados=12)
        oro.cilindro(0, y, 3.1, 3.37, 0.04, lados=6)                             # borla

    return p


def main():
    ubicacion = ubicar()
    if ubicacion is None:
        return
    x, y, rumbo, ancho = ubicacion
    z = osm.altura_suelo(x, y)  # altura del terreno si la ciudad vino de Blosm
    if z:
        print(f"Altura del suelo en el pórtico: {z:.1f} m")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    col = bpy.data.collections.new("Edificio")
    escena.collection.children.link(col)

    piezas = construir(ancho)
    for nombre, pieza in piezas.items():
        if not len(pieza.bm.faces):
            pieza.bm.free()
            continue
        color, rug = COLORES[nombre]
        mat = formas.material(f"M_Portico_{nombre}", color, rug)
        es_cuadro = nombre in ("Letrero", "Placa")
        pieza.objeto(f"Propio_{NOMBRE}_{nombre}", col, mat, (x, y, z), rumbo,
                     uvs_caja=not es_cuadro, normales=not es_cuadro)

    carpeta = os.path.join(CARPETA, "datos", "edificios")
    os.makedirs(carpeta, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(carpeta, NOMBRE + ".blend"))
    fbx = os.path.join(carpeta, NOMBRE + ".fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=False, object_types={"MESH"},
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False)
    print(f"\nPórtico listo: {fbx}")
    print('Para que aparezca en Unreal, "Portico Chino" tiene que estar en EDIFICIOS_PROPIOS.\n')


main()
