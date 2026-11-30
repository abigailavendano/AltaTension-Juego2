"""San José 2060: decide cómo creció cada edificio y dónde van los rótulos de neón.

No depende de Blender (se puede probar con Python normal). Las reglas están en
CRECIMIENTO de config_mapa.py:
  - Torres: edificios grandes junto a avenidas principales pueden volverse torres
    (podio con la fachada vieja + torre de vidrio encima, retirada del borde).
  - Ampliaciones: otros edificios ganan pisos nuevos de metal y paneles encima.
  - Protegidos: iglesias, teatros, museos, edificios de gobierno... no cambian.
Todo es "al azar" pero estable: el mismo edificio siempre crece igual.
"""
import math
import zlib

import config_mapa as cfg
import osm_a_geometria as osm

TIPOS_PROTEGIDOS = {"church", "cathedral", "chapel", "museum", "theatre", "government",
                    "civic", "public", "temple", "monastery", "train_station"}
N_NEON = 8
N_MODERNO = 3
N_TORRE = 3

DEFECTO = {
    "activar": True,
    "distancia_avenida": 35.0,     # metros desde el centro del edificio a una avenida principal
    "vias_principales": ["primary", "secondary", "trunk"],
    "area_minima_torre": 350.0,    # m² de planta para poder ser torre
    "prob_torre": 0.25,
    "pisos_torre": (16, 55),
    "alto_piso_torre": 3.6,
    "prob_ampliacion_avenida": 0.45,
    "prob_ampliacion": 0.22,
    "pisos_ampliacion": (2, 6),
    "prob_rotulo": 0.45,
}


def reglas():
    r = dict(DEFECTO)
    r.update(getattr(cfg, "CRECIMIENTO", {}))
    return r


def azar(ident, sal):
    """Número entre 0 y 1 que siempre es el mismo para el mismo edificio."""
    return (zlib.crc32(f"{ident}:{sal}".encode()) % 100000) / 100000.0


def entre(ident, sal, rango):
    lo, hi = rango
    return lo + int(azar(ident, sal) * (hi - lo + 1 - 1e-9))


# ---------------------------------------------------------------- vías

class IndiceVias:
    """Puntos cada 3 m sobre las calles, en una grilla, para preguntar '¿hay calle cerca?'."""

    def __init__(self, vias, principales):
        self.celda = 25.0
        self.grilla = {}
        for v in vias:
            if v["tipo"] in ("rio", "tren"):
                continue
            mitad = v["ancho"] / 2.0
            es_principal = v["tipo"] in principales
            for (x1, y1), (x2, y2) in zip(v["linea"], v["linea"][1:]):
                n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 3.0))
                for k in range(n + 1):
                    t = k / n
                    x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                    clave = (math.floor(x / self.celda), math.floor(y / self.celda))
                    self.grilla.setdefault(clave, []).append((x, y, mitad, es_principal))

    def _cerca(self, x, y, radio):
        cx, cy = math.floor(x / self.celda), math.floor(y / self.celda)
        alcance = int(radio / self.celda) + 1
        for i in range(cx - alcance, cx + alcance + 1):
            for j in range(cy - alcance, cy + alcance + 1):
                yield from self.grilla.get((i, j), ())

    def distancia_principal(self, x, y, radio=60.0):
        mejor = float("inf")
        for px, py, mitad, principal in self._cerca(x, y, radio):
            if principal:
                mejor = min(mejor, math.hypot(px - x, py - y) - mitad)
        return mejor

    def distancia_borde(self, x, y, radio=20.0):
        """Distancia al borde de la calle más cercana (negativa = encima de la calle)."""
        mejor = float("inf")
        for px, py, mitad, _ in self._cerca(x, y, radio):
            mejor = min(mejor, math.hypot(px - x, py - y) - mitad)
        return mejor


# ------------------------------------------------------------ geometría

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


def rectangulo_interior(anillo, factores=(0.7, 0.6, 0.5)):
    """Rectángulo alineado con el edificio, encogido hacia el centro, que cabe dentro de la planta.
    Es la base de la torre (queda retirada del borde, como un podio con torre encima)."""
    h = casco(anillo)
    if len(h) < 3:
        return None
    mejor = None
    for i in range(len(h)):
        (x1, y1), (x2, y2) = h[i], h[(i + 1) % len(h)]
        a = math.atan2(y2 - y1, x2 - x1)
        c, s = math.cos(a), math.sin(a)
        us = [x * c + y * s for x, y in h]
        vs = [-x * s + y * c for x, y in h]
        area = (max(us) - min(us)) * (max(vs) - min(vs))
        if mejor is None or area < mejor[0]:
            mejor = (area, c, s, min(us), max(us), min(vs), max(vs))
    _, c, s, u0, u1, v0, v1 = mejor
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    for f in factores:
        hu, hv = (u1 - u0) / 2 * f, (v1 - v0) / 2 * f
        if min(hu, hv) < 4.0:  # torre de menos de 8 m de lado: no vale la pena
            return None
        esquinas = [(uc - hu, vc - hv), (uc + hu, vc - hv), (uc + hu, vc + hv), (uc - hu, vc + hv)]
        rect = [(u * c - v * s, u * s + v * c) for u, v in esquinas]
        if all(osm.punto_en_poligono(x, y, anillo) for x, y in rect):
            return rect
    return None


# -------------------------------------------------------------- plan

def planificar(geo):
    """Devuelve (piezas, rotulos, resumen).

    pieza  = {"anillo", "base", "altura", "material": ("fachada"|"moderno"|"torre", índice)}
    rotulo = {"a", "b", "normal", "z0", "alto", "tipo": "plano"|"bandera", "neon": índice}
    """
    r = reglas()
    indice = IndiceVias(geo["vias"], set(r["vias_principales"]))
    piezas, rotulos = [], []
    resumen = {"torres": 0, "ampliaciones": 0, "protegidos": 0, "rotulos": 0}
    n_fachadas = len(cfg.COLORES_FACHADA)

    for b in geo["edificios"]:
        ident, anillo = b["id"], b["anillo"]
        fachada = ("fachada", zlib.crc32(str(ident).encode()) % n_fachadas)
        protegido = b["tipo"] in TIPOS_PROTEGIDOS
        altura = b["altura"]

        if protegido or not r["activar"]:
            resumen["protegidos"] += protegido
            piezas.append({"anillo": anillo, "base": b["base"], "altura": altura, "material": fachada})
            continue

        cx, cy = osm.centro(anillo)
        junto_avenida = indice.distancia_principal(cx, cy) < r["distancia_avenida"]
        area = abs(osm.area_con_signo(anillo))
        hecho = False

        if junto_avenida and area >= r["area_minima_torre"] and azar(ident, "torre") < r["prob_torre"]:
            rect = rectangulo_interior(anillo)
            if rect:
                podio = max(min(altura, 4 * cfg.METROS_POR_PISO + 0.5), 2 * cfg.METROS_POR_PISO + 0.5)
                pisos = entre(ident, "pisos_torre", r["pisos_torre"])
                tope = podio + pisos * r["alto_piso_torre"]
                piezas.append({"anillo": anillo, "base": b["base"], "altura": podio, "material": fachada})
                piezas.append({"anillo": osm._limpiar_anillo(rect), "base": podio, "altura": tope,
                               "material": ("torre", entre(ident, "vidrio", (0, N_TORRE - 1)))})
                resumen["torres"] += 1
                altura = podio
                hecho = True

        if not hecho:
            prob = r["prob_ampliacion_avenida"] if junto_avenida else r["prob_ampliacion"]
            piezas.append({"anillo": anillo, "base": b["base"], "altura": altura, "material": fachada})
            if azar(ident, "ampliacion") < prob:
                extra = entre(ident, "pisos_extra", r["pisos_ampliacion"]) * cfg.METROS_POR_PISO
                piezas.append({"anillo": anillo, "base": altura, "altura": altura + extra,
                               "material": ("moderno", entre(ident, "moderno", (0, N_MODERNO - 1)))})
                resumen["ampliaciones"] += 1

        # Rótulos de neón en las paredes que dan a la calle
        if altura >= 3.5 and azar(ident, "rotulo") < r["prob_rotulo"]:
            maximo = 2 if area > 600 else 1
            candidatas = []
            for i in range(len(anillo)):
                (x1, y1), (x2, y2) = anillo[i], anillo[(i + 1) % len(anillo)]
                largo = math.hypot(x2 - x1, y2 - y1)
                if largo < 4.5:
                    continue
                nx, ny = (y2 - y1) / largo, -(x2 - x1) / largo  # hacia afuera (anillo antihorario)
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                if indice.distancia_borde(mx + nx * 3.0, my + ny * 3.0) < 4.0:
                    candidatas.append((azar(ident, f"pared{i}"), (x1, y1), (x2, y2), (nx, ny), largo))
            for _, a, bb, normal, largo in sorted(candidatas)[:maximo]:
                neon = entre(ident, f"neon{a}", (0, N_NEON - 1))
                if altura > 8 and azar(ident, f"bandera{a}") < 0.35:
                    rotulos.append({"a": a, "b": bb, "normal": normal, "z0": 4.2, "alto": 0.6,
                                    "tipo": "bandera", "neon": neon})
                else:
                    ancho = min(largo * 0.7, 6.0)
                    t = (bb[0] - a[0]) / largo, (bb[1] - a[1]) / largo
                    m = ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2)
                    p0 = (m[0] - t[0] * ancho / 2, m[1] - t[1] * ancho / 2)
                    p1 = (m[0] + t[0] * ancho / 2, m[1] + t[1] * ancho / 2)
                    rotulos.append({"a": p0, "b": p1, "normal": normal, "z0": min(3.2, altura - 1.6),
                                    "alto": ancho / 4.0, "tipo": "plano", "neon": neon})
                resumen["rotulos"] += 1

    return piezas, rotulos, resumen
