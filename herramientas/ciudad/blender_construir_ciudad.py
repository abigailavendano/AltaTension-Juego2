"""Paso 2: construye San José centro en Blender (versión "caja gris" / greybox)
y lo exporta a FBX para Unreal.

Forma recomendada (desde la terminal, en esta carpeta):
    blender --background --python blender_construir_ciudad.py

O dentro de Blender: pestaña Scripting > Open > este archivo > Run Script
(si lo corres así, revisa que CARPETA apunte a esta carpeta).

Genera:
    datos/sanjose_ciudad.blend   para revisar y retocar a mano
    datos/sanjose_ciudad.fbx     para importar en Unreal
    datos/sanjose_lugares.csv    lugares con nombre (para colocar misiones, etc.)

Cada objeto se llama <Capa>_<fila>_<columna> (p. ej. Edificios_3_-2) y
contiene un trozo de 200 m x 200 m. Capas: Edificios, Calles, Aceras/peatonal,
Zacate, Agua, Arboles, Canchas, Suelo.
"""
import csv
import math
import os
import sys

import bmesh
import bpy

try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = ""
if not os.path.exists(os.path.join(CARPETA, "config_mapa.py")):
    # Corriendo desde el editor de texto de Blender: pon aquí la ruta a mano.
    CARPETA = r"C:\ruta\a\AltaTension-Juego2\herramientas\ciudad"
sys.path.insert(0, CARPETA)

import config_mapa as cfg  # noqa: E402
import osm_a_geometria as osm  # noqa: E402

DATOS = os.path.join(CARPETA, "datos")
ESCALA_UV = 1.0 / 3.0  # una repetición de textura cada 3 m (más o menos un piso)

# Alturas para que las capas planas no parpadeen entre sí (z-fighting).
Z_SUELO, Z_ZACATE, Z_CALLE, Z_PEATONAL = 0.0, 0.03, 0.06, 0.09

VIAS_PEATONALES = {"pedestrian", "footway", "steps", "cycleway", "living_street"}

# Colores de vista previa (en Unreal se reemplazan por materiales de verdad).
COLORES = {
    "Edificios": (0.75, 0.72, 0.68, 1),
    "Calles": (0.12, 0.12, 0.13, 1),
    "Peatonal": (0.55, 0.50, 0.45, 1),
    "Zacate": (0.20, 0.45, 0.15, 1),
    "Arboles": (0.10, 0.30, 0.10, 1),
    "Canchas": (0.25, 0.55, 0.30, 1),
    "Agua": (0.10, 0.30, 0.50, 1),
    "Rio": (0.15, 0.35, 0.40, 1),
    "Tren": (0.35, 0.25, 0.20, 1),
    "Suelo": (0.40, 0.38, 0.35, 1),
}


# ---------------------------------------------------------------- utilidades

def trozo_de(x, y):
    return (math.floor(y / cfg.TAMANO_TROZO), math.floor(x / cfg.TAMANO_TROZO))


class Capas:
    """Un bmesh por (capa, trozo); al final cada uno se vuelve un objeto."""

    def __init__(self):
        self.mallas = {}

    def get(self, capa, x, y):
        clave = (capa,) + trozo_de(x, y)
        if clave not in self.mallas:
            bm = bmesh.new()
            bm.loops.layers.uv.new("UVMap")
            self.mallas[clave] = bm
        return self.mallas[clave]


def poner_uvs(bm, caras):
    """UV tipo caja: techos/suelos usan X-Y, paredes usan (largo de la pared, altura)."""
    uv = bm.loops.layers.uv.active
    for cara in caras:
        n = cara.normal
        if abs(n.z) > 0.7:
            for loop in cara.loops:
                co = loop.vert.co
                loop[uv].uv = (co.x * ESCALA_UV, co.y * ESCALA_UV)
        else:
            largo = math.hypot(n.x, n.y) or 1.0
            tx, ty = -n.y / largo, n.x / largo
            for loop in cara.loops:
                co = loop.vert.co
                loop[uv].uv = ((co.x * tx + co.y * ty) * ESCALA_UV, co.z * ESCALA_UV)


def poligono_plano(bm, anillo, z):
    try:
        verts = [bm.verts.new((x, y, z)) for x, y in anillo]
        cara = bm.faces.new(verts)
    except ValueError:
        return []
    cara.normal_update()
    if cara.normal.z < 0:
        cara.normal_flip()
    caras = bmesh.ops.triangulate(bm, faces=[cara], quad_method="BEAUTY", ngon_method="BEAUTY")["faces"]
    return caras


def extruir_edificio(bm, anillo, base, altura):
    if altura - base < 1.0:
        return
    try:
        verts = [bm.verts.new((x, y, base)) for x, y in anillo]
        piso = bm.faces.new(verts)
    except ValueError:
        return  # polígono roto en OSM
    piso.normal_update()
    if piso.normal.z < 0:
        piso.normal_flip()

    res = bmesh.ops.extrude_face_region(bm, geom=[piso])
    nuevos = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nuevos, vec=(0, 0, altura - base))
    if piso.is_valid:
        bm.faces.remove(piso)  # nadie ve el piso de abajo; ahorra triángulos

    caras = list({f for v in nuevos for f in v.link_faces})
    bmesh.ops.recalc_face_normals(bm, faces=caras)
    techo = [f for f in caras if len(f.verts) > 4 and all(v in nuevos for v in f.verts)]
    if techo:
        bmesh.ops.triangulate(bm, faces=techo, quad_method="BEAUTY", ngon_method="BEAUTY")
    # Volver a juntar las caras (el triangulado crea caras nuevas) y darles UV.
    poner_uvs(bm, list({f for v in nuevos for f in v.link_faces}))


def cinta(bm, linea, ancho, z):
    """Calle como una tira de cuadros a lo largo de la línea, con uniones en las esquinas."""
    mitad = ancho / 2.0
    n = len(linea)
    izq, der = [], []
    for i in range(n):
        # Dirección promedio de los dos segmentos que tocan el punto.
        x0, y0 = linea[max(i - 1, 0)]
        x1, y1 = linea[min(i + 1, n - 1)]
        dx, dy = x1 - x0, y1 - y0
        largo = math.hypot(dx, dy)
        if largo < 1e-6:
            continue
        px, py = -dy / largo, dx / largo
        x, y = linea[i]
        izq.append(bm.verts.new((x + px * mitad, y + py * mitad, z)))
        der.append(bm.verts.new((x - px * mitad, y - py * mitad, z)))
    caras = []
    for i in range(len(izq) - 1):
        try:
            caras.append(bm.faces.new((der[i], der[i + 1], izq[i + 1], izq[i])))
        except ValueError:
            pass
    return caras


def material(nombre, color):
    mat = bpy.data.materials.get("M_" + nombre) or bpy.data.materials.new("M_" + nombre)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = 0.8
    return mat


# ------------------------------------------------------------------- proceso

def construir():
    print("Leyendo datos de OSM...")
    geo = osm.cargar()
    capas = Capas()

    print(f'Edificios: {len(geo["edificios"])}')
    for b in geo["edificios"]:
        x, y = b["anillo"][0]
        extruir_edificio(capas.get("Edificios", x, y), b["anillo"], b["base"], b["altura"])

    print(f'Vías: {len(geo["vias"])}')
    for v in geo["vias"]:
        if v["tipo"] == "tren":
            capa, z = "Tren", Z_CALLE + 0.01
        elif v["tipo"] == "rio":
            capa, z = "Rio", Z_ZACATE - 0.5
        elif v["tipo"] in VIAS_PEATONALES:
            capa, z = "Peatonal", Z_PEATONAL
        else:
            capa, z = "Calles", Z_CALLE
        # Se parte la línea por trozos para que cada pedazo caiga en su trozo.
        linea = v["linea"]
        inicio = 0
        for i in range(1, len(linea)):
            if trozo_de(*linea[i]) != trozo_de(*linea[inicio]) or i == len(linea) - 1:
                tramo = linea[inicio:i + 1]
                bm = capas.get(capa, *tramo[0])
                poner_uvs(bm, cinta(bm, tramo, v["ancho"], z))
                inicio = i

    print(f'Áreas: {len(geo["areas"])}')
    nombres_capa = {"zacate": "Zacate", "arboles": "Arboles", "cancha": "Canchas", "agua": "Agua"}
    for a in geo["areas"]:
        x, y = a["anillo"][0]
        bm = capas.get(nombres_capa[a["clase"]], x, y)
        poner_uvs(bm, poligono_plano(bm, a["anillo"], Z_ZACATE))

    # Suelo: un cuadro por trozo que cubre toda la zona.
    sx, sy = osm.a_metros(cfg.ZONA["sur"], cfg.ZONA["oeste"])
    nx, ny = osm.a_metros(cfg.ZONA["norte"], cfg.ZONA["este"])
    t = cfg.TAMANO_TROZO
    fila = math.floor(sy / t)
    while fila * t < ny:
        col = math.floor(sx / t)
        while col * t < nx:
            x0, y0 = col * t, fila * t
            bm = capas.get("Suelo", x0 + 1, y0 + 1)
            poner_uvs(bm, poligono_plano(bm, [(x0, y0), (x0 + t, y0), (x0 + t, y0 + t), (x0, y0 + t)], Z_SUELO))
            col += 1
        fila += 1

    return geo, capas


def crear_objetos(capas):
    # Escena limpia
    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    escena.unit_settings.system = "METRIC"
    escena.unit_settings.scale_length = 1.0

    colecciones = {}
    for (capa, fila, col), bm in sorted(capas.mallas.items(), key=lambda kv: kv[0]):
        if len(bm.faces) == 0:
            bm.free()
            continue
        bm.normal_update()
        nombre = f"{capa}_{fila}_{col}"
        malla = bpy.data.meshes.new(nombre)
        bm.to_mesh(malla)
        bm.free()
        malla.materials.append(material(capa, COLORES.get(capa, (0.5, 0.5, 0.5, 1))))

        if capa not in colecciones:
            colecciones[capa] = bpy.data.collections.new(capa)
            escena.collection.children.link(colecciones[capa])
        obj = bpy.data.objects.new(nombre, malla)
        colecciones[capa].objects.link(obj)
    print(f"Objetos creados: {len(bpy.data.objects)}")


def guardar_lugares(geo):
    ruta = os.path.join(DATOS, "sanjose_lugares.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nombre", "tipo", "x_m", "y_m", "x_unreal_cm", "y_unreal_cm"])
        for p in geo["puntos"]:
            x, y = p["pos"]
            # Unreal: X adelante (= norte aquí), Y derecha (= este), en centímetros
            w.writerow([p["nombre"], p["tipo"], round(x, 2), round(y, 2), round(y * 100), round(x * 100)])
        for b in geo["edificios"]:
            if b["nombre"]:
                xs = [q[0] for q in b["anillo"]]
                ys = [q[1] for q in b["anillo"]]
                x, y = sum(xs) / len(xs), sum(ys) / len(ys)
                w.writerow([b["nombre"], "edificio:" + b["tipo"], round(x, 2), round(y, 2), round(y * 100), round(x * 100)])
    print("Lugares guardados en", ruta)


def exportar():
    blend = os.path.join(DATOS, "sanjose_ciudad.blend")
    fbx = os.path.join(DATOS, "sanjose_ciudad.fbx")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.export_scene.fbx(
        filepath=fbx,
        use_selection=False,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        bake_anim=False,
    )
    print("Guardado:", blend)
    print("Exportado:", fbx)


if __name__ == "__main__":
    os.makedirs(DATOS, exist_ok=True)
    geo, capas = construir()
    crear_objetos(capas)
    guardar_lugares(geo)
    exportar()
    print("¡Listo! Importa el FBX en Unreal (ver README).")
