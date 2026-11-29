"""Construye la Catedral Metropolitana de San José dentro de su archivo de Blender.

Antes:  blender --background --python edificio_propio.py -- preparar "Catedral Metropolitana"
Luego:  blender datos/edificios/catedral_metropolitana.blend --background --python catedral.py

Usa la planta real de OpenStreetMap (ancho y largo) y proporciones sacadas de
fotos del frente: pórtico de 8 columnas, entablamento con frontón, urnas,
dos torres campanario con cúpula verde y cuerpo central con reloj.
Detecta solo hacia dónde mira la fachada (hacia el Parque Central).

Todo es geometría hecha aquí (nada copiado de Google ni de fotos con derechos).
Las medidas están en PROPORCIONES: cámbialas si al compararlo con la realidad
algo queda muy alto o muy bajo, y vuelve a correr el script.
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

import bmesh  # noqa: E402
import blender_construir_ciudad as bc  # noqa: E402
import osm_a_geometria as osm  # noqa: E402

# Proporciones respecto al ancho de la fachada (W). Sacadas de fotos del frente.
PROPORCIONES = {
    "gradas": 0.9,            # metros de alto de las gradas del pórtico
    "fondo_portico": 0.16,    # profundidad del pórtico
    "alto_columna": 0.31,     # columna completa (base + fuste + capitel)
    "alto_entablamento": 0.065,
    "alto_parapeto": 0.045,
    "ancho_fronton": 0.42,
    "alto_fronton": 0.09,
    "alto_banda_superior": 0.10,
    "ancho_banda_superior": 0.74,
    "ancho_torre": 0.21,
    "centro_torre": 0.28,     # distancia del centro de la fachada al centro de cada torre
    "alto_campanario": 0.21,
    "radio_cupula": 0.065,
    "ancho_cuerpo_central": 0.26,
    "alto_cuerpo_central": 0.19,
    "subida_techo": 0.12,     # altura del techo a dos aguas de la nave
}

COLORES = {
    "Piedra": (0.78, 0.72, 0.58),
    "Cornisa": (0.88, 0.85, 0.78),
    "Cupula": (0.33, 0.55, 0.45),
    "Madera": (0.28, 0.16, 0.09),
    "Vano": (0.06, 0.06, 0.07),
    "Reloj": (0.95, 0.95, 0.93),
    "Metal": (0.04, 0.04, 0.04),
    "Techo": (0.50, 0.50, 0.50),
}


# ------------------------------------------------------------------ geometría

class Pieza:
    """Un objeto de Blender por material, construido con bmesh en coordenadas locales:
    x = hacia adentro de la iglesia (0 = frente de las gradas), y = a lo ancho, z = arriba."""

    def __init__(self, material):
        self.material = material
        self.bm = bmesh.new()
        self.bm.loops.layers.uv.new("UVMap")

    def caja(self, x0, x1, y0, y1, z0, z1):
        v = [self.bm.verts.new(p) for p in (
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for cara in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.bm.faces.new([v[i] for i in cara])

    def cilindro(self, x, y, z0, z1, r, lados=16, r_arriba=None):
        r_arriba = r if r_arriba is None else r_arriba
        abajo, arriba = [], []
        for i in range(lados):
            a = 2 * math.pi * i / lados
            abajo.append(self.bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), z0)))
            arriba.append(self.bm.verts.new((x + r_arriba * math.cos(a), y + r_arriba * math.sin(a), z1)))
        for i in range(lados):
            j = (i + 1) % lados
            self.bm.faces.new((abajo[i], abajo[j], arriba[j], arriba[i]))
        self.bm.faces.new(list(reversed(abajo)))
        self.bm.faces.new(arriba)

    def cupula(self, x, y, z0, r, anillos=6, lados=16):
        """Media esfera (un poco alargada hacia arriba, como las de las torres)."""
        filas = []
        for k in range(anillos):
            fi = (math.pi / 2) * k / anillos
            rr, zz = r * math.cos(fi), z0 + r * 1.15 * math.sin(fi)
            filas.append([self.bm.verts.new((x + rr * math.cos(2 * math.pi * i / lados),
                                             y + rr * math.sin(2 * math.pi * i / lados), zz)) for i in range(lados)])
        punta = self.bm.verts.new((x, y, z0 + r * 1.15))
        for k in range(anillos - 1):
            for i in range(lados):
                j = (i + 1) % lados
                self.bm.faces.new((filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]))
        for i in range(lados):
            self.bm.faces.new((filas[-1][i], filas[-1][(i + 1) % lados], punta))
        self.bm.faces.new(list(reversed(filas[0])))

    def perfil(self, puntos_yz, x0, x1):
        """Extruye un contorno dibujado de frente (y, z) entre x0 y x1. Sirve para frontones y arcos."""
        frente = [self.bm.verts.new((x0, y, z)) for y, z in puntos_yz]
        fondo = [self.bm.verts.new((x1, y, z)) for y, z in puntos_yz]
        n = len(puntos_yz)
        for i in range(n):
            j = (i + 1) % n
            self.bm.faces.new((frente[i], frente[j], fondo[j], fondo[i]))
        for cara in (frente, list(reversed(fondo))):
            f = self.bm.faces.new(cara)
            bmesh.ops.triangulate(self.bm, faces=[f], quad_method="BEAUTY", ngon_method="BEAUTY")

    def objeto(self, nombre, coleccion, ubicacion, angulo):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        bc.poner_uvs(self.bm, list(self.bm.faces))
        malla = bpy.data.meshes.new(nombre)
        self.bm.to_mesh(malla)
        self.bm.free()
        malla.materials.append(material(self.material))
        for poligono in malla.polygons:
            poligono.material_index = 0
        obj = bpy.data.objects.new(nombre, malla)
        obj.location = (ubicacion[0], ubicacion[1], 0.0)
        obj.rotation_euler = (0.0, 0.0, angulo)
        coleccion.objects.link(obj)
        return obj


def material(nombre):
    m = bpy.data.materials.get("M_Catedral_" + nombre)
    if m is None:
        m = bpy.data.materials.new("M_Catedral_" + nombre)
        c = COLORES[nombre] + (1.0,)
        m.diffuse_color = c
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = c
            bsdf.inputs["Roughness"].default_value = 0.4 if nombre in ("Cupula", "Metal") else 0.85
    return m


def arco(ancho, alto, segmentos=10):
    """Contorno de una abertura: rectángulo con medio punto arriba (y, z desde el suelo)."""
    r = ancho / 2
    puntos = [(-r, 0.0), (r, 0.0), (r, alto - r)]
    for k in range(1, segmentos):
        a = math.pi * k / segmentos
        puntos.append((r * math.cos(a), alto - r + r * math.sin(a)))
    puntos.append((-r, alto - r))
    return puntos


def desplazar_yz(puntos, dy, dz):
    return [(y + dy, z + dz) for y, z in puntos]


# ------------------------------------------------------------ orientación

def casco(puntos):
    pts = sorted(set(puntos))
    if len(pts) < 3:
        return pts
    cruz = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    abajo, arriba = [], []
    for p in pts:
        while len(abajo) >= 2 and cruz(abajo[-2], abajo[-1], p) <= 0:
            abajo.pop()
        abajo.append(p)
    for p in reversed(pts):
        while len(arriba) >= 2 and cruz(arriba[-2], arriba[-1], p) <= 0:
            arriba.pop()
        arriba.append(p)
    return abajo[:-1] + arriba[:-1]


def rectangulo_minimo(puntos):
    """Rectángulo más pequeño que encierra la planta: (centro, eje_largo, largo, ancho)."""
    h = casco(puntos)
    mejor = None
    for i in range(len(h)):
        (x1, y1), (x2, y2) = h[i], h[(i + 1) % len(h)]
        a = math.atan2(y2 - y1, x2 - x1)
        c, s = math.cos(a), math.sin(a)
        us = [x * c + y * s for x, y in h]
        vs = [-x * s + y * c for x, y in h]
        area = (max(us) - min(us)) * (max(vs) - min(vs))
        if mejor is None or area < mejor[0]:
            mejor = (area, a, min(us), max(us), min(vs), max(vs))
    _, a, u0, u1, v0, v1 = mejor
    c, s = math.cos(a), math.sin(a)
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    centro = (uc * c - vc * s, uc * s + vc * c)
    eje = (c, s)
    largo, ancho = u1 - u0, v1 - v0
    if ancho > largo:  # el eje largo tiene que ser el de la nave
        eje, largo, ancho = (-s, c), ancho, largo
    return centro, eje, largo, ancho


# ------------------------------------------------------------------ catedral

def construir(W, L, planta=None):
    P = PROPORCIONES
    piezas = {k: Pieza(k) for k in COLORES}
    pie, corn, cup, mad, vano, rel, met, tec = (piezas[k] for k in
                                               ("Piedra", "Cornisa", "Cupula", "Madera", "Vano", "Reloj", "Metal", "Techo"))
    mitad = W / 2
    g = P["gradas"]
    fondo_p = P["fondo_portico"] * W
    hc = P["alto_columna"] * W
    he = P["alto_entablamento"] * W
    z_col = g
    z_ent = g + hc
    z_sup = z_ent + he                     # arriba del entablamento
    x_col = 1.0 + 0.04 * W                 # línea de columnas (después de las gradas)
    x_muro = fondo_p                       # pared del frente

    # Gradas (3 escalones) y piso del pórtico
    for k in range(3):
        pie.caja(k * 0.35, x_muro, -mitad, mitad, 0, g * (k + 1) / 3)

    # Columnas: 8, repartidas a lo ancho; la del centro deja libre la puerta principal
    r = hc / 20
    n = 8
    ys = [-mitad + r * 2.2 + i * (W - r * 4.4) / (n - 1) for i in range(n)]
    for y in ys:
        pie.caja(x_col - r * 1.4, x_col + r * 1.4, y - r * 1.4, y + r * 1.4, z_col, z_col + r * 0.8)   # plinto
        pie.cilindro(x_col, y, z_col + r * 0.8, z_col + r * 1.4, r * 1.25, r_arriba=r * 1.05)            # base
        pie.cilindro(x_col, y, z_col + r * 1.4, z_ent - r * 1.6, r, r_arriba=r * 0.88)                  # fuste
        corn.cilindro(x_col, y, z_ent - r * 1.6, z_ent - r * 0.9, r * 0.9, r_arriba=r * 1.25)           # equino
        corn.caja(x_col - r * 1.45, x_col + r * 1.45, y - r * 1.45, y + r * 1.45, z_ent - r * 0.9, z_ent)  # ábaco/volutas

    # Entablamento (arquitrabe, friso y cornisa) sobre las columnas y a lo ancho
    corn.caja(x_col - r * 1.5, x_muro + 0.5, -mitad - 0.3, mitad + 0.3, z_ent, z_ent + he * 0.35)
    pie.caja(x_col - r * 1.3, x_muro + 0.5, -mitad - 0.2, mitad + 0.2, z_ent + he * 0.35, z_ent + he * 0.75)
    corn.caja(x_col - r * 2.2, x_muro + 0.5, -mitad - 0.6, mitad + 0.6, z_ent + he * 0.75, z_sup)

    # Frontón triangular pequeño al centro
    af, hf = P["ancho_fronton"] * W / 2, P["alto_fronton"] * W
    corn.perfil([(-af, z_sup - 0.3), (af, z_sup - 0.3), (0.0, z_sup + hf)], x_col - r * 2.6, x_col + 0.4)
    pie.perfil([(-af * 0.85, z_sup), (af * 0.85, z_sup), (0.0, z_sup + hf * 0.8)], x_col - r * 2.7, x_col - r * 2.5)

    # Parapeto con urnas sobre cada columna
    hp = P["alto_parapeto"] * W
    pie.caja(x_col - r * 1.6, x_muro + 0.5, -mitad - 0.4, mitad + 0.4, z_sup, z_sup + hp)
    corn.caja(x_col - r * 1.9, x_muro + 0.5, -mitad - 0.5, mitad + 0.5, z_sup + hp, z_sup + hp + 0.25)
    for y in ys:
        z = z_sup + hp + 0.25
        corn.cilindro(x_col, y, z, z + 0.25, 0.22, lados=10, r_arriba=0.12)
        corn.cilindro(x_col, y, z + 0.25, z + 0.85, 0.35, lados=10, r_arriba=0.25)
        corn.cilindro(x_col, y, z + 0.85, z + 1.0, 0.12, lados=8)

    # Cuerpo de la iglesia: la planta real de OSM (detrás del pórtico) hasta arriba
    # del entablamento, y el techo a dos aguas sobre la nave central.
    cuerpo = osm.recortar_poligono(planta, (x_muro, -1e5, 1e5, 1e5)) if planta else None
    if cuerpo:
        bc.extruir_edificio(pie.bm, cuerpo, 0.0, z_sup, 0)
    else:
        pie.caja(x_muro, L, -mitad, mitad, 0, z_sup)
    subida = P["subida_techo"] * W
    tec.perfil([(-mitad - 0.4, z_sup), (mitad + 0.4, z_sup), (0.0, z_sup + subida)], x_muro + 2.0, L + 0.4)

    # Puertas del frente: la principal con arco y medio punto, y dos laterales
    an_p, al_p = 0.13 * W, 0.26 * W
    mad.perfil(arco(an_p * 0.8, al_p * 0.72), x_muro - 0.05, x_muro + 0.1)
    vano.perfil(desplazar_yz(arco(an_p, al_p), 0, g), x_muro - 0.03, x_muro + 0.1)
    mad.perfil(desplazar_yz(arco(an_p * 0.8, al_p * 0.72), 0, g), x_muro - 0.06, x_muro - 0.02)
    for lado in (-1, 1):
        y = lado * 0.31 * W
        vano.perfil(desplazar_yz(arco(an_p * 0.6, al_p * 0.65), y, g), x_muro - 0.03, x_muro + 0.1)
        mad.perfil(desplazar_yz(arco(an_p * 0.5, al_p * 0.5), y, g), x_muro - 0.06, x_muro - 0.02)

    # Banda superior (cuerpo alto de la fachada, retirado detrás del pórtico)
    x_alto = x_muro + 0.3
    hb = P["alto_banda_superior"] * W
    ab = P["ancho_banda_superior"] * W / 2
    z_banda = z_sup + hp
    pie.caja(x_alto, x_alto + 6.0, -ab, ab, z_sup, z_banda + hb)
    corn.caja(x_alto - 0.4, x_alto + 6.0, -ab - 0.3, ab + 0.3, z_banda + hb, z_banda + hb + 0.4)
    z_torre = z_banda + hb + 0.4

    # Cuerpo central con reloj y frontón curvo partido
    ac = P["ancho_cuerpo_central"] * W / 2
    hcc = P["alto_cuerpo_central"] * W
    pie.caja(x_alto + 0.2, x_alto + 5.0, -ac, ac, z_torre, z_torre + hcc)
    corn.caja(x_alto - 0.1, x_alto + 5.0, -ac - 0.25, ac + 0.25, z_torre + hcc, z_torre + hcc + 0.3)
    zr = z_torre + hcc * 0.5
    rr = 0.03 * W
    vano.perfil([(rr * 1.25 * math.cos(2 * math.pi * i / 20), zr + rr * 1.25 * math.sin(2 * math.pi * i / 20))
                 for i in range(20)], x_alto + 0.05, x_alto + 0.2)
    rel.perfil([(rr * math.cos(2 * math.pi * i / 20), zr + rr * math.sin(2 * math.pi * i / 20))
                for i in range(20)], x_alto - 0.02, x_alto + 0.05)
    met.caja(x_alto - 0.05, x_alto - 0.02, -0.04, 0.04, zr, zr + rr * 0.75)          # aguja larga
    met.caja(x_alto - 0.05, x_alto - 0.02, 0.0, rr * 0.55, zr - 0.04, zr + 0.04)      # aguja corta
    # frontón curvo (segmento de círculo) con un corte en el medio
    zt = z_torre + hcc + 0.3
    hcurva = 0.05 * W
    for lado in (-1, 1):
        puntos = [(lado * 0.12 * ac, zt), (lado * (ac + 0.2), zt)]
        for k in range(8, -1, -1):
            t = k / 8
            yy = lado * (0.12 * ac + t * (ac + 0.2 - 0.12 * ac))
            puntos.append((yy, zt + hcurva * math.sin(math.pi / 2 * (1 - t)) * 0.9 + 0.15))
        if lado < 0:
            puntos.reverse()
        corn.perfil(puntos, x_alto - 0.2, x_alto + 1.2)
    cruz(met, x_alto + 0.5, 0.0, zt + hcurva * 0.6, 2.2)

    # Torres campanario
    at = P["ancho_torre"] * W / 2
    hcamp = P["alto_campanario"] * W
    for lado in (-1, 1):
        yc = lado * P["centro_torre"] * W
        x0, x1 = x_alto, x_alto + 2 * at
        xc = (x0 + x1) / 2
        pie.caja(x0, x1, yc - at, yc + at, z_torre, z_torre + hcamp)
        # pilastras en las esquinas
        for dy in (-1, 1):
            corn.caja(x0 - 0.25, x0 + 0.6, yc + dy * at - (0.6 if dy > 0 else 0), yc + dy * at + (0 if dy > 0 else 0.6),
                      z_torre, z_torre + hcamp)
        # abertura del campanario con arco en cada cara visible (frente y costados)
        abre, alto_abre = at * 0.9, hcamp * 0.62
        z_abre = z_torre + hcamp * 0.18
        vano.perfil(desplazar_yz(arco(abre, alto_abre), yc, z_abre), x0 - 0.05, x0 + 0.1)
        corn.perfil(desplazar_yz(arco(abre * 1.25, alto_abre * 1.1), yc, z_abre - 0.2), x0 - 0.02, x0 + 0.02)
        vano.caja(xc - abre / 2, xc + abre / 2, yc + lado * at - 0.1 if lado > 0 else yc - at - 0.05,
                  yc + lado * at + 0.05 if lado > 0 else yc - at + 0.1, z_abre, z_abre + alto_abre - abre / 2)
        # cornisas de la torre
        corn.caja(x0 - 0.45, x1 + 0.45, yc - at - 0.45, yc + at + 0.45, z_torre + hcamp, z_torre + hcamp + 0.45)
        z_at = z_torre + hcamp + 0.45
        pie.caja(x0 + 0.4, x1 - 0.4, yc - at + 0.4, yc + at - 0.4, z_at, z_at + 0.04 * W)
        corn.caja(x0 + 0.2, x1 - 0.2, yc - at + 0.2, yc + at - 0.2, z_at + 0.04 * W, z_at + 0.04 * W + 0.3)
        # cúpula verde con balaustrada y cruz
        zc = z_at + 0.04 * W + 0.3
        rc = P["radio_cupula"] * W
        pie.cilindro(xc, yc, zc, zc + 0.8, rc * 1.15, lados=16)
        cup.cupula(xc, yc, zc + 0.8, rc)
        corn.cilindro(xc, yc, zc + 0.8 + rc * 1.15, zc + 1.3 + rc * 1.15, 0.25, lados=8)
        cruz(met, xc, yc, zc + 1.3 + rc * 1.15, 1.6)

    # Reja negra frente a las gradas
    x_reja = -0.6
    alto_reja = 2.6
    met.caja(x_reja - 0.04, x_reja + 0.04, -mitad, mitad, 0.0, 0.12)
    met.caja(x_reja - 0.04, x_reja + 0.04, -mitad, mitad, alto_reja - 0.1, alto_reja)
    y = -mitad
    while y <= mitad:
        met.caja(x_reja - 0.02, x_reja + 0.02, y - 0.02, y + 0.02, 0.0, alto_reja + 0.15)
        y += 0.18
    for y in [-mitad + i * W / 6 for i in range(7)]:
        met.caja(x_reja - 0.08, x_reja + 0.08, y - 0.08, y + 0.08, 0.0, alto_reja + 0.3)

    return piezas


def cruz(pieza, x, y, z, alto):
    g = max(0.06, alto * 0.06)
    pieza.caja(x - g, x + g, y - g, y + g, z, z + alto)
    pieza.caja(x - g, x + g, y - alto * 0.3, y + alto * 0.3, z + alto * 0.62, z + alto * 0.62 + 2 * g)


# ----------------------------------------------------------------- principal

def main():
    escena = bpy.context.scene
    if "edificio_centro_x" not in escena:
        print("\n*** Abre primero el .blend de la Catedral creado con edificio_propio.py preparar.\n")
        return
    cx, cy = escena["edificio_centro_x"], escena["edificio_centro_y"]
    nombre = escena["edificio_nombre"]

    geo = osm.cargar(separar_propios=False)
    _, propios = osm.separar_edificios(geo["edificios"], [nombre])
    puntos = [(x - cx, y - cy) for b in propios for x, y in b["anillo"]]
    centro, eje, largo, ancho = rectangulo_minimo(puntos)
    print(f"Planta de OSM: {largo:.1f} m de largo x {ancho:.1f} m de ancho")

    # La fachada es el extremo corto que queda más cerca del Parque Central.
    parques = [a for a in geo["areas"] if "parque central" in osm.sin_tildes(a["nombre"])]
    if parques:
        px, py = osm.centro(parques[0]["anillo"])
        objetivo = (px - cx, py - cy)
        print("Fachada orientada hacia el Parque Central")
    else:
        objetivo = (centro[0] - 1000.0, centro[1])  # sin parque: hacia el oeste
        print("No encontré el Parque Central en OSM: fachada hacia el oeste")
    frente_a = (centro[0] + eje[0] * largo / 2, centro[1] + eje[1] * largo / 2)
    frente_b = (centro[0] - eje[0] * largo / 2, centro[1] - eje[1] * largo / 2)
    da = math.hypot(frente_a[0] - objetivo[0], frente_a[1] - objetivo[1])
    db = math.hypot(frente_b[0] - objetivo[0], frente_b[1] - objetivo[1])
    frente, hacia_adentro = (frente_a, (-eje[0], -eje[1])) if da < db else (frente_b, eje)
    angulo = math.atan2(hacia_adentro[1], hacia_adentro[0])

    # Planta en coordenadas de la iglesia: x hacia adentro desde el frente, y a lo ancho.
    dx, dy = hacia_adentro
    nx, ny = -dy, dx
    planta = []
    for b in propios:
        anillo = [((x - cx - frente[0]) * dx + (y - cy - frente[1]) * dy,
                   (x - cx - frente[0]) * nx + (y - cy - frente[1]) * ny) for x, y in b["anillo"]]
        planta.append(anillo)
    principal_local = max(planta, key=lambda a: abs(osm.area_con_signo(a)))

    # Ancho de la FACHADA: se mide cortando la planta cerca del frente (no en la parte más ancha,
    # que puede ser el crucero o las capillas de los lados).
    anchos = []
    for xs in (2.0, 4.0, 6.0):
        cortes = []
        for i in range(len(principal_local)):
            (x1, y1), (x2, y2) = principal_local[i], principal_local[(i + 1) % len(principal_local)]
            if (x1 - xs) * (x2 - xs) < 0:
                cortes.append(y1 + (xs - x1) / (x2 - x1) * (y2 - y1))
        if len(cortes) >= 2:
            anchos.append((max(cortes) - min(cortes), (max(cortes) + min(cortes)) / 2))
    if anchos:
        ancho_fachada, centro_y = min(anchos)
    else:
        ancho_fachada, centro_y = ancho, 0.0
    if ancho_fachada < 12:  # algo raro en la planta: se usa el rectángulo completo
        ancho_fachada, centro_y = ancho, 0.0
    print(f"Ancho de la fachada (medido en el frente): {ancho_fachada:.1f} m")
    # Se corre el origen al centro de la fachada.
    frente = (frente[0] + nx * centro_y, frente[1] + ny * centro_y)
    principal_local = [(x, y - centro_y) for x, y in principal_local]

    # Quita lo construido antes (para poder correrlo varias veces) y oculta los bloques de OSM.
    col = bpy.data.collections.get("Edificio")
    for obj in list(col.objects):
        if obj.name.startswith("Catedral_"):
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.name.startswith("Bloque_OSM"):
            col.objects.unlink(obj)  # se guardan aparte para no exportarlos
            ref = bpy.data.collections.get("Referencia_OSM") or bpy.data.collections.new("Referencia_OSM")
            if ref.name not in escena.collection.children:
                escena.collection.children.link(ref)
            ref.objects.link(obj)
            obj.display_type = "WIRE"
            obj.hide_select = True

    piezas = construir(ancho_fachada, largo, principal_local)
    for nombre_pieza, pieza in piezas.items():
        if len(pieza.bm.faces):
            pieza.objeto(f"Catedral_{nombre_pieza}", col, frente, angulo)
        else:
            pieza.bm.free()

    bpy.ops.wm.save_mainfile()
    print(f"\nCatedral construida y guardada ({ancho_fachada:.1f} m de fachada, {largo:.1f} m de largo).")
    print("Ábrela en Blender para verla. Los bloques de OSM quedaron como alambre en 'Referencia_OSM'.\n")


main()
