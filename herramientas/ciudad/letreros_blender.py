"""Pone letreros en la escena de Blosm para saber qué es cada cosa.

Uso:
    blender C:\\Juegos\\blosm\\barrio_chino_blosm.blend --background --python letreros_blender.py

Crea una COPIA con letreros (no toca tu archivo): barrio_chino_blosm_letreros.blend
  - Un número sobre cada edificio (y su nombre si OpenStreetMap lo tiene).
    En DORADO los que dan al bulevar (los que conviene fotografiar); en blanco los demás.
  - El nombre de cada calle, escrito sobre ella (amarillo).
  - Todo queda en la colección "Letreros" (el ojito la oculta).
Y guarda datos/edificios_numerados.csv (se abre con Excel) con el número, el id de
OpenStreetMap, el nombre y si da al bulevar.
Los números siempre salen iguales mientras no cambien los datos del mapa.
"""
import csv
import math
import os
import sys

import bpy
from mathutils import Vector

try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = r"C:\Juegos\AltaTension\herramientas\ciudad"
sys.path.insert(0, CARPETA)
import osm_a_geometria as osm  # noqa: E402

BULEVAR = ["chino", "estudiantes"]   # nombres de la calle del bulevar
DISTANCIA_BULEVAR = 12.0              # metros: edificio a esta distancia del eje del bulevar = "da al bulevar"
COLORES = {"bulevar": (1.0, 0.75, 0.1), "edificio": (0.95, 0.95, 0.95), "calle": (1.0, 0.95, 0.2)}


def material(nombre, color):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.diffuse_color = color + (1.0,)
    m.use_nodes = True
    nodos = m.node_tree.nodes
    bsdf = nodos.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color + (1.0,)
        bsdf.inputs["Emission Color"].default_value = color + (1.0,)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return m


def texto(col, contenido, x, y, z, tam, angulo, mat):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = contenido
    cu.size = tam
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = tam * 0.04
    cu.materials.append(mat)
    obj = bpy.data.objects.new(f"Letrero_{contenido[:20]}", cu)
    obj.location = (x, y, z)
    obj.rotation_euler = (0.0, 0.0, angulo)  # plano, para leerlo desde arriba
    obj.hide_select = True
    col.objects.link(obj)
    return obj


def altura_en(escena, dg, x, y, techo):
    """Altura de lo más alto que hay en (x, y): techo del edificio o suelo."""
    ok, loc, *_ = escena.ray_cast(dg, Vector((x, y, techo)), Vector((0, 0, -1)))
    return loc.z if ok else None


def distancia_a_lineas(x, y, lineas):
    mejor = float("inf")
    for linea in lineas:
        for (x1, y1), (x2, y2) in zip(linea, linea[1:]):
            dx, dy = x2 - x1, y2 - y1
            l2 = dx * dx + dy * dy or 1e-9
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / l2))
            mejor = min(mejor, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return mejor


def main():
    escena = bpy.context.scene
    if escena.get("lat") is not None:  # se usa el mismo punto (0,0) que Blosm
        osm._ORIGEN = {"lat": float(escena["lat"]), "lon": float(escena["lon"])}
    else:
        print("*** Esta escena no parece de Blosm (no tiene lat/lon). Se usa el origen del proyecto.")

    # Área que cubre la escena
    puntos = [o.matrix_world @ Vector(c) for o in escena.objects if o.type == "MESH" for c in o.bound_box]
    if not puntos:
        print("\n*** La escena está vacía.\n")
        return
    xmin, xmax = min(p.x for p in puntos), max(p.x for p in puntos)
    ymin, ymax = min(p.y for p in puntos), max(p.y for p in puntos)
    techo = max(p.z for p in puntos) + 50
    dentro = lambda x, y: xmin <= x <= xmax and ymin <= y <= ymax

    geo = osm.cargar(separar_propios=False)
    dg = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.collections.get("Letreros") or bpy.data.collections.new("Letreros")
    if col.name not in escena.collection.children:
        escena.collection.children.link(col)
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    bulevar = [v["linea"] for v in geo["vias"] if any(p in osm.sin_tildes(v["nombre"]) for p in BULEVAR)]
    if not bulevar:
        print("*** No encontré el bulevar por nombre; ningún edificio sale en dorado.")

    # Edificios, numerados de norte a sur y de oeste a este (filas de 20 m)
    edificios = []
    for b in geo["edificios"]:
        x, y = osm.centro(b["anillo"])
        if dentro(x, y):
            edificios.append((b, x, y))
    edificios.sort(key=lambda e: (-math.floor(e[2] / 20.0), e[1]))

    mats = {k: material(f"M_Letrero_{k}", c) for k, c in COLORES.items()}
    filas = []
    for numero, (b, x, y) in enumerate(edificios, 1):
        da = bool(bulevar) and min(distancia_a_lineas(px, py, bulevar) for px, py in b["anillo"]) < DISTANCIA_BULEVAR
        z = altura_en(escena, dg, x, y, techo)
        z = (z if z is not None else 0.0) + 1.5
        etiqueta = str(numero) + (f"\n{b['nombre']}" if b["nombre"] else "")
        tam = 4.0 if da else 2.5
        texto(col, etiqueta, x, y, z, tam, 0.0, mats["bulevar" if da else "edificio"])
        filas.append([numero, b["id"], b["nombre"], "sí" if da else "", round(x, 1), round(y, 1)])

    # Calles: el nombre una vez por calle, a lo largo de su tramo más largo
    nombres_puestos = 0
    por_nombre = {}
    for v in geo["vias"]:
        if v["nombre"] and v["tipo"] not in ("rio", "tren"):
            por_nombre.setdefault(v["nombre"], []).append(v["linea"])
    for nombre, lineas in por_nombre.items():
        mejor = None
        for linea in lineas:
            for a, b2 in zip(linea, linea[1:]):
                m = ((a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2)
                if not dentro(*m):
                    continue
                largo = math.hypot(b2[0] - a[0], b2[1] - a[1])
                if mejor is None or largo > mejor[0]:
                    mejor = (largo, m, math.atan2(b2[1] - a[1], b2[0] - a[0]))
        if mejor is None:
            continue
        _, (mx, my), ang = mejor
        if ang > math.pi / 2 or ang < -math.pi / 2:  # que no quede de cabeza
            ang += math.pi
        z = altura_en(escena, dg, mx, my, techo)
        texto(col, nombre, mx, my, (z if z is not None else 0.0) + 0.8, 3.0, ang, mats["calle"])
        nombres_puestos += 1

    datos = os.path.join(CARPETA, "datos")
    os.makedirs(datos, exist_ok=True)
    lista = os.path.join(datos, "edificios_numerados.csv")
    with open(lista, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel lee bien las tildes
        w = csv.writer(f, delimiter=";")
        w.writerow(["numero", "id_osm", "nombre", "da_al_bulevar", "x_m", "y_m"])
        w.writerows(filas)

    base, ext = os.path.splitext(bpy.data.filepath or os.path.join(datos, "escena.blend"))
    salida = base + "_letreros" + ext
    bpy.ops.wm.save_as_mainfile(filepath=salida, copy=True)
    dan = sum(1 for f in filas if f[3])
    print(f"\nLetreros: {len(filas)} edificios ({dan} dan al bulevar, en dorado) y {nombres_puestos} calles.")
    print(f"Archivo con letreros: {salida}")
    print(f"Lista para Excel: {lista}\n")


main()
