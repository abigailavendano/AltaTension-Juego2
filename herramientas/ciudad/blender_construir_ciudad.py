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
contiene un trozo de 200 m x 200 m.

Materiales (en Unreal se reemplazan por texturas de verdad, ver
importar_en_unreal.py): M_Fachada_1..N y M_Techo en los edificios, M_Calles,
M_Acera, M_Cordon, M_Peatonal, M_Suelo, M_Zacate, M_Arboles, M_Canchas, M_Agua, M_Rio, M_Tren.
"""
import csv
import math
import os
import sys
import zlib

import bmesh
import bpy

try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = ""
if not os.path.exists(os.path.join(CARPETA, "config_mapa.py")):
    # Corriendo desde el editor de texto de Blender: pon aquí la ruta a mano.
    CARPETA = r"C:\Juegos\AltaTension\herramientas\ciudad"
sys.path.insert(0, CARPETA)

import config_mapa as cfg  # noqa: E402
import osm_a_geometria as osm  # noqa: E402
import ciudad_2060  # noqa: E402

DATOS = os.path.join(CARPETA, "datos")
ESCALA_UV = 1.0 / 3.0  # una repetición de textura cada 3 m (más o menos un piso)

# Alturas para que las capas planas no parpadeen entre sí (z-fighting).
Z_SUELO, Z_ZACATE, Z_CALLE, Z_PEATONAL = 0.0, 0.03, 0.06, 0.09
Z_ACERA = Z_CALLE + cfg.ALTO_CORDON

VIAS_PEATONALES = {"pedestrian", "footway", "steps", "cycleway", "living_street"}
# Vías que llevan acera a los lados.
VIAS_CON_ACERA = {"primary", "secondary", "tertiary", "unclassified", "residential", "trunk"}

N_FACHADAS = len(cfg.COLORES_FACHADA)

# Material de cada capa (nombre sin "M_") y su color de vista previa.
COLORES = {
    "Calles": (0.12, 0.12, 0.13),
    "Acera": (0.62, 0.60, 0.57),
    "Cordon": (0.92, 0.76, 0.10),  # cordón pintado de amarillo, como en el centro de San José
    "Peatonal": (0.55, 0.50, 0.45),
    "Zacate": (0.20, 0.45, 0.15),
    "Arboles": (0.10, 0.30, 0.10),
    "Canchas": (0.25, 0.55, 0.30),
    "Agua": (0.10, 0.30, 0.50),
    "Rio": (0.15, 0.35, 0.40),
    "Tren": (0.35, 0.25, 0.20),
    "Suelo": (0.45, 0.43, 0.40),
    "Techo": cfg.COLOR_TECHO,
}
for _i, _c in enumerate(cfg.COLORES_FACHADA):
    COLORES[f"Fachada_{_i + 1}"] = _c
# San José 2060 (colores de vista previa; en Unreal los pone materiales_2060.py)
for _i, _c in enumerate([(0.22, 0.23, 0.25), (0.55, 0.56, 0.58), (0.16, 0.18, 0.17)]):
    COLORES[f"Moderno_{_i + 1}"] = _c
for _i, _c in enumerate([(0.10, 0.20, 0.30), (0.08, 0.25, 0.25), (0.18, 0.18, 0.24)]):
    COLORES[f"Torre_{_i + 1}"] = _c
for _i, _c in enumerate([(1.0, 0.25, 0.55), (0.15, 0.95, 1.0), (0.75, 0.35, 1.0), (1.0, 0.75, 0.15),
                         (0.25, 1.0, 0.45), (0.2, 1.0, 0.6), (1.0, 0.45, 0.1), (0.95, 0.2, 0.25)]):
    COLORES[f"Neon_{_i + 1}"] = _c


def materiales_de_capa(capa):
    """Lista ordenada de materiales de una capa; el índice es el material_index de las caras."""
    if capa == "Edificios":
        return ([f"Fachada_{i + 1}" for i in range(N_FACHADAS)] + ["Techo"]
                + [f"Moderno_{i + 1}" for i in range(ciudad_2060.N_MODERNO)]
                + [f"Torre_{i + 1}" for i in range(ciudad_2060.N_TORRE)])
    if capa == "Rotulos":
        return [f"Neon_{i + 1}" for i in range(ciudad_2060.N_NEON)]
    if capa == "Aceras":
        return ["Acera", "Cordon"]
    return [capa]


INDICE_TECHO = N_FACHADAS


def indice_material(material):
    """("fachada"|"moderno"|"torre", n) -> material_index en la capa Edificios."""
    tipo, n = material
    if tipo == "moderno":
        return N_FACHADAS + 1 + n
    if tipo == "torre":
        return N_FACHADAS + 1 + ciudad_2060.N_MODERNO + n
    return n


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
        cara.normal_update()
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
                # Una repetición por cada 3 m de ancho y por cada piso de alto,
                # para que las ventanas de la textura queden alineadas con los pisos.
                loop[uv].uv = ((co.x * tx + co.y * ty) * ESCALA_UV, co.z / cfg.METROS_POR_PISO)


def poligono_plano(bm, anillo, z):
    try:
        verts = [bm.verts.new((x, y, z)) for x, y in anillo]
        cara = bm.faces.new(verts)
    except ValueError:
        return []
    cara.normal_update()
    if cara.normal.z < 0:
        cara.normal_flip()
    return bmesh.ops.triangulate(bm, faces=[cara], quad_method="BEAUTY", ngon_method="BEAUTY")["faces"]


def extruir_edificio(bm, anillo, base, altura, indice_fachada):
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

    # Volver a juntar las caras (el triangulado crea caras nuevas), material y UV.
    caras = list({f for v in nuevos for f in v.link_faces})
    for f in caras:
        f.normal_update()
        f.material_index = INDICE_TECHO if f.normal.z > 0.7 else indice_fachada
    poner_uvs(bm, caras)


def poner_rotulo(bm, r):
    """Rótulo de neón: un cuadro con la imagen completa (UV 0-1).
    'plano' va pegado a la pared; 'bandera' sale perpendicular y se ve por los dos lados."""
    uv = bm.loops.layers.uv.active
    nx, ny = r["normal"]
    z0, z1 = r["z0"], r["z0"] + r["alto"]

    def cuadro(p0, p1):
        # p0 -> p1 de izquierda a derecha visto de frente; la cara mira hacia ese observador
        vs = [bm.verts.new((p0[0], p0[1], z0)), bm.verts.new((p1[0], p1[1], z0)),
              bm.verts.new((p1[0], p1[1], z1)), bm.verts.new((p0[0], p0[1], z1))]
        f = bm.faces.new(vs)
        f.material_index = r["neon"]
        for loop, coord in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = coord

    if r["tipo"] == "plano":
        sep = 0.15
        a = (r["a"][0] + nx * sep, r["a"][1] + ny * sep)
        b = (r["b"][0] + nx * sep, r["b"][1] + ny * sep)
        cuadro(a, b)
    else:
        # en el primer tercio de la pared, saliendo 2.4 m hacia la calle
        ax, ay = r["a"]
        bx, by = r["b"]
        mx, my = ax + (bx - ax) * 0.3, ay + (by - ay) * 0.3
        largo = math.hypot(bx - ax, by - ay)
        tx, ty = (bx - ax) / largo, (by - ay) / largo
        cerca = (mx + nx * 0.3, my + ny * 0.3)
        lejos = (mx + nx * 2.7, my + ny * 2.7)
        g = 0.03
        cuadro((lejos[0] + tx * g, lejos[1] + ty * g), (cerca[0] + tx * g, cerca[1] + ty * g))
        cuadro((cerca[0] - tx * g, cerca[1] - ty * g), (lejos[0] - tx * g, lejos[1] - ty * g))


def normales_linea(linea):
    """Normal (a la izquierda) en cada punto, promediando los segmentos vecinos."""
    n = len(linea)
    res = []
    for i in range(n):
        x0, y0 = linea[max(i - 1, 0)]
        x1, y1 = linea[min(i + 1, n - 1)]
        dx, dy = x1 - x0, y1 - y0
        largo = math.hypot(dx, dy)
        res.append((-dy / largo, dx / largo) if largo > 1e-6 else None)
    return res


def desplazar(linea, normales, d):
    return [(x + nx * d, y + ny * d) for (x, y), (nx, ny) in zip(linea, normales)]


def limpiar_linea(linea):
    limpia = [linea[0]]
    for p in linea[1:]:
        if math.hypot(p[0] - limpia[-1][0], p[1] - limpia[-1][1]) > 0.05:
            limpia.append(p)
    return limpia


def cinta(bm, linea, ancho, z):
    """Calle como una tira de cuadros a lo largo de la línea."""
    linea = limpiar_linea(linea)
    if len(linea) < 2:
        return []
    normales = normales_linea(linea)
    izq = [bm.verts.new((x, y, z)) for x, y in desplazar(linea, normales, ancho / 2.0)]
    der = [bm.verts.new((x, y, z)) for x, y in desplazar(linea, normales, -ancho / 2.0)]
    caras = []
    for i in range(len(linea) - 1):
        try:
            caras.append(bm.faces.new((der[i], der[i + 1], izq[i + 1], izq[i])))
        except ValueError:
            pass
    return caras


def acera(bm, linea, d_interno, ancho, z_calle, z_acera):
    """Acera a un lado de la calle: cordón (pared hacia la calle), tope y pared exterior.

    d_interno > 0 = lado izquierdo de la línea, < 0 = lado derecho.
    """
    linea = limpiar_linea(linea)
    if len(linea) < 2:
        return []
    signo = 1.0 if d_interno > 0 else -1.0
    normales = normales_linea(linea)
    interna = desplazar(linea, normales, d_interno)
    externa = desplazar(linea, normales, d_interno + signo * ancho)

    ib = [bm.verts.new((x, y, z_calle)) for x, y in interna]   # borde cordón abajo
    it = [bm.verts.new((x, y, z_acera)) for x, y in interna]   # borde cordón arriba
    et = [bm.verts.new((x, y, z_acera)) for x, y in externa]   # borde externo arriba
    eb = [bm.verts.new((x, y, 0.0)) for x, y in externa]       # borde externo abajo

    caras = []
    for i in range(len(linea) - 1):
        # (lista de vértices, dirección hacia donde debe mirar la cara)
        nx, ny = normales[i]
        afuera = (nx * signo, ny * signo, 0.0)
        for quad, mira, mat in (
            ((ib[i], ib[i + 1], it[i + 1], it[i]), (-afuera[0], -afuera[1], 0.0), 1),  # cordón, mira a la calle
            ((it[i], it[i + 1], et[i + 1], et[i]), (0.0, 0.0, 1.0), 0),                # tope
            ((et[i], et[i + 1], eb[i + 1], eb[i]), afuera, 0),                          # pared exterior
        ):
            try:
                f = bm.faces.new(quad)
            except ValueError:
                continue
            f.normal_update()
            if f.normal.x * mira[0] + f.normal.y * mira[1] + f.normal.z * mira[2] < 0:
                f.normal_flip()
            f.material_index = mat
            caras.append(f)
    return caras


class Esquinas:
    """Puntos donde se cruzan calles, para dejar libre la acera en las esquinas."""

    def __init__(self, vias, radio):
        self.radio = radio
        self.celda = radio
        dueños = {}
        for v in vias:
            for x, y in v["linea"]:
                clave = (round(x * 2) / 2, round(y * 2) / 2)  # mismo nodo de OSM = misma posición
                dueños.setdefault(clave, set()).add(v["id"])
        self.grilla = {}
        for (x, y), ids in dueños.items():
            if len(ids) >= 2:
                self.grilla.setdefault((math.floor(x / self.celda), math.floor(y / self.celda)), []).append((x, y))

    def cerca(self, x, y):
        cx, cy = math.floor(x / self.celda), math.floor(y / self.celda)
        r2 = self.radio * self.radio
        for i in (cx - 1, cx, cx + 1):
            for j in (cy - 1, cy, cy + 1):
                for px, py in self.grilla.get((i, j), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < r2:
                        return True
        return False


def tramos_sin_esquinas(linea, esquinas, paso=2.0):
    """Divide la línea en tramos que no pasan cerca de una esquina.

    Se revisa cada `paso` metros, pero solo se guardan los vértices originales
    y los cortes, para no llenar la malla de triángulos innecesarios.
    """
    tramos, actual = [], []
    for a, b in zip(linea, linea[1:]):
        largo = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(largo / paso))
        for k in range(n + 1):
            if k == 0 and actual:
                continue  # el punto a ya se revisó como final del segmento anterior
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            original = k in (0, n)
            if esquinas.cerca(*p):
                if len(actual) >= 2:
                    tramos.append(actual)
                actual = []
            else:
                if len(actual) >= 2 and not original and not actual[-1][1]:
                    actual[-1] = (p, False)  # reemplaza el punto intermedio anterior
                else:
                    actual.append((p, original))
    if len(actual) >= 2:
        tramos.append(actual)
    return [[p for p, _ in t] for t in tramos]


def material(nombre):
    color = COLORES.get(nombre, (0.5, 0.5, 0.5)) + (1.0,)
    mat = bpy.data.materials.get("M_" + nombre) or bpy.data.materials.new("M_" + nombre)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = 0.85
    return mat


# ------------------------------------------------------------------- proceso

def construir():
    print("Leyendo datos de OSM...")
    geo = osm.cargar()
    capas = Capas()

    print(f'Edificios: {len(geo["edificios"])}')
    if geo.get("propios"):
        nombres = sorted({b["nombre"] for b in geo["propios"] if b["nombre"]})
        print(f'Quitados por ser edificios propios: {len(geo["propios"])} ({", ".join(nombres)})')
    piezas, rotulos, resumen = ciudad_2060.planificar(geo)
    print(f'San José 2060: {resumen["torres"]} torres, {resumen["ampliaciones"]} ampliaciones, '
          f'{resumen["protegidos"]} edificios protegidos, {resumen["rotulos"]} rótulos de neón')
    for p in piezas:
        x, y = osm.centro(p["anillo"])
        extruir_edificio(capas.get("Edificios", x, y), p["anillo"], p["base"], p["altura"], indice_material(p["material"]))
    for r in rotulos:
        x, y = r["a"]
        poner_rotulo(capas.get("Rotulos", x, y), r)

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
        for tramo in partir_por_trozos(v["linea"]):
            bm = capas.get(capa, *tramo[0])
            poner_uvs(bm, cinta(bm, tramo, v["ancho"], z))

    print("Aceras...")
    vias_carro = [v for v in geo["vias"] if v["tipo"] in VIAS_CON_ACERA]
    esquinas = Esquinas([v for v in geo["vias"] if v["tipo"] not in ("rio", "tren")], cfg.HUECO_ESQUINA)
    for v in vias_carro:
        for tramo in tramos_sin_esquinas(v["linea"], esquinas):
            for pedazo in partir_por_trozos(tramo):
                bm = capas.get("Aceras", *pedazo[0])
                for lado in (1.0, -1.0):
                    poner_uvs(bm, acera(bm, pedazo, lado * v["ancho"] / 2.0, cfg.ANCHO_ACERA, Z_CALLE, Z_ACERA))

    print(f'Áreas: {len(geo["areas"])}')
    nombres_capa = {"zacate": "Zacate", "arboles": "Arboles", "cancha": "Canchas", "agua": "Agua"}
    for a in geo["areas"]:
        x, y = a["anillo"][0]
        bm = capas.get(nombres_capa[a["clase"]], x, y)
        poner_uvs(bm, poligono_plano(bm, a["anillo"], Z_ZACATE))

    # Suelo: un cuadro por trozo, recortado al borde del área.
    xmin, ymin, xmax, ymax = osm.rectangulo_zona()
    t = cfg.TAMANO_TROZO
    fila = math.floor(ymin / t)
    while fila * t < ymax:
        col = math.floor(xmin / t)
        while col * t < xmax:
            x0, y0 = max(col * t, xmin), max(fila * t, ymin)
            x1, y1 = min((col + 1) * t, xmax), min((fila + 1) * t, ymax)
            bm = capas.get("Suelo", (x0 + x1) / 2, (y0 + y1) / 2)
            poner_uvs(bm, poligono_plano(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], Z_SUELO))
            col += 1
        fila += 1

    return geo, capas


def partir_por_trozos(linea):
    """Parte una línea donde cambia de trozo, para que cada pedazo caiga en su objeto."""
    pedazos = []
    inicio = 0
    for i in range(1, len(linea)):
        if trozo_de(*linea[i]) != trozo_de(*linea[inicio]) or i == len(linea) - 1:
            pedazos.append(linea[inicio:i + 1])
            inicio = i
    return pedazos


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
        for nombre_mat in materiales_de_capa(capa):
            malla.materials.append(material(nombre_mat))

        if capa not in colecciones:
            colecciones[capa] = bpy.data.collections.new(capa)
            escena.collection.children.link(colecciones[capa])
        obj = bpy.data.objects.new(nombre, malla)
        colecciones[capa].objects.link(obj)

    # Que la vista de Blender alcance a ver toda la ciudad al abrir el .blend
    for pantalla in bpy.data.screens:
        for area in pantalla.areas:
            if area.type == "VIEW_3D":
                for espacio in area.spaces:
                    if espacio.type == "VIEW_3D":
                        espacio.clip_start = 1.0
                        espacio.clip_end = 10000.0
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
                x, y = osm.centro(b["anillo"])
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
