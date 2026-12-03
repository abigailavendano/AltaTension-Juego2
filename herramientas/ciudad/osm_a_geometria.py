"""Convierte el JSON de OpenStreetMap en geometría simple en metros.

No depende de Blender, así se puede probar con Python normal:
    python osm_a_geometria.py           -> imprime un resumen
    python osm_a_geometria.py --geojson -> también escribe datos/sanjose_local.json

Sistema de coordenadas: X = este, Y = norte, en metros, con (0,0) en ORIGEN.
"""
import json
import math
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config_mapa as cfg  # noqa: E402

RADIO_TIERRA = 6378137.0


_ORIGEN = None


def origen():
    """Punto (0,0) del mapa. Si MAPA_CENTRO es un texto, lo busca en los nombres de las calles."""
    global _ORIGEN
    if _ORIGEN is not None:
        return _ORIGEN
    blosm = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "origen_blosm.json")
    centro = getattr(cfg, "MAPA_CENTRO", None)
    if os.path.exists(blosm):
        # La ciudad vino de Blosm: se usa su mismo punto (0,0) para que todo calce.
        with open(blosm) as f:
            _ORIGEN = json.load(f)
    elif isinstance(centro, str) and centro.strip():
        _ORIGEN = buscar_centro(centro)
    else:
        _ORIGEN = dict(cfg.ORIGEN)
    return _ORIGEN


def buscar_centro(texto, ruta=None):
    ruta = ruta or os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "sanjose_osm.json")
    palabras = [sin_tildes(p) for p in texto.split("|") if p.strip()]
    with open(ruta, encoding="utf-8") as f:
        crudo = json.load(f)
    lats, lons, nombres = [], [], set()
    for e in crudo.get("elements", []):
        tags = e.get("tags", {})
        nombre = tags.get("name", "")
        if e["type"] != "way" or "highway" not in tags or not nombre:
            continue
        if any(p in sin_tildes(nombre) for p in palabras):
            for p in e.get("geometry", []):
                lats.append(p["lat"])
                lons.append(p["lon"])
            nombres.add(nombre)
    if not lats:
        raise SystemExit(f'\n*** No hay calles con "{texto}" en el nombre. Busca el nombre real con:\n'
                         f'    python osm_a_geometria.py --lugares chino\n'
                         f'    y pon MAPA_CENTRO = {{"lat": ..., "lon": ...}} en config_mapa.py\n')
    c = {"lat": (min(lats) + max(lats)) / 2, "lon": (min(lons) + max(lons)) / 2}
    print(f'Mapa centrado en {", ".join(sorted(nombres))}: lat {c["lat"]:.5f}, lon {c["lon"]:.5f}')
    return c


_ALTURAS = False


def altura_suelo(x, y):
    """Altura del terreno de Blosm en (x, y) metros (0 si no hay datos)."""
    global _ALTURAS
    if _ALTURAS is False:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "alturas_blosm.json")
        _ALTURAS = None
        if os.path.exists(ruta):
            with open(ruta) as f:
                _ALTURAS = json.load(f)
    a = _ALTURAS
    if not a:
        return 0.0
    fx, fy = (x - a["x0"]) / a["paso"], (y - a["y0"]) / a["paso"]
    i = min(max(int(fx), 0), a["nx"] - 2)
    j = min(max(int(fy), 0), a["ny"] - 2)
    tx, ty = min(max(fx - i, 0.0), 1.0), min(max(fy - j, 0.0), 1.0)
    vals = []
    for (di, dj, w) in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)), (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
        z = a["z"][(j + dj) * a["nx"] + i + di]
        if z is not None:
            vals.append((z, w))
    peso = sum(w for _, w in vals)
    return sum(z * w for z, w in vals) / peso if peso else 0.0


def a_metros(lat, lon):
    """Proyección local (suficientemente exacta para unos pocos km)."""
    o = origen()
    lat0 = math.radians(o["lat"])
    x = math.radians(lon - o["lon"]) * RADIO_TIERRA * math.cos(lat0)
    y = math.radians(lat - o["lat"]) * RADIO_TIERRA
    return (x, y)


def _limpiar_anillo(puntos):
    """Quita puntos repetidos y el cierre duplicado; deja el anillo en sentido antihorario."""
    limpio = []
    for p in puntos:
        if not limpio or (abs(p[0] - limpio[-1][0]) > 0.01 or abs(p[1] - limpio[-1][1]) > 0.01):
            limpio.append(p)
    if len(limpio) > 1 and abs(limpio[0][0] - limpio[-1][0]) < 0.01 and abs(limpio[0][1] - limpio[-1][1]) < 0.01:
        limpio.pop()
    if len(limpio) < 3:
        return None
    if area_con_signo(limpio) < 0:
        limpio.reverse()
    return limpio


def area_con_signo(anillo):
    a = 0.0
    for i in range(len(anillo)):
        x1, y1 = anillo[i]
        x2, y2 = anillo[(i + 1) % len(anillo)]
        a += x1 * y2 - x2 * y1
    return a / 2.0


def _numero(texto):
    """Lee alturas como '12', '12 m', '12.5', '3;4'. Devuelve None si no se puede."""
    if texto is None:
        return None
    texto = str(texto).split(";")[0].replace(",", ".").replace("m", "").strip()
    try:
        valor = float(texto)
        return valor if valor > 0 else None
    except ValueError:
        return None


def altura_edificio(elem_id, tags):
    h = _numero(tags.get("height"))
    if h:
        return h
    pisos = _numero(tags.get("building:levels"))
    if pisos:
        return pisos * cfg.METROS_POR_PISO + 0.5
    rango = cfg.PISOS_POR_TIPO.get(tags.get("building", ""), cfg.PISOS_POR_DEFECTO)
    # "Aleatorio" pero estable: el mismo edificio siempre tiene la misma altura.
    semilla = zlib.crc32(str(elem_id).encode())
    pisos = rango[0] + semilla % (rango[1] - rango[0] + 1)
    return pisos * cfg.METROS_POR_PISO + 0.5


def altura_base(tags):
    """Para building:part con min_height (p. ej. torres de iglesias sobre el techo)."""
    h = _numero(tags.get("min_height"))
    if h:
        return h
    pisos = _numero(tags.get("building:min_level"))
    return pisos * cfg.METROS_POR_PISO if pisos else 0.0


def _anillos_de(elem):
    """Devuelve los anillos exteriores (en metros) de un way o relación."""
    if elem["type"] == "way" and "geometry" in elem:
        anillo = _limpiar_anillo([a_metros(p["lat"], p["lon"]) for p in elem["geometry"]])
        return [anillo] if anillo else []
    if elem["type"] == "relation":
        anillos = []
        for m in elem.get("members", []):
            if m.get("role") == "outer" and "geometry" in m:
                anillo = _limpiar_anillo([a_metros(p["lat"], p["lon"]) for p in m["geometry"]])
                if anillo:
                    anillos.append(anillo)
        return anillos
    return []


def _clasificar_area(tags):
    if tags.get("natural") == "water":
        return "agua"
    if tags.get("natural") in ("wood", "scrub"):
        return "arboles"
    if tags.get("leisure") in ("pitch", "playground"):
        return "cancha"
    if "leisure" in tags or tags.get("landuse") in ("grass", "recreation_ground", "cemetery"):
        return "zacate"
    return None


def convertir(osm):
    edificios, vias, areas, puntos = [], [], [], []

    for e in osm.get("elements", []):
        tags = e.get("tags", {})

        if e["type"] == "node":
            nombre = tags.get("name")
            if nombre:
                tipo = tags.get("amenity") or tags.get("tourism") or tags.get("historic")
                puntos.append({"nombre": nombre, "tipo": tipo, "pos": a_metros(e["lat"], e["lon"])})
            continue

        if "building" in tags or "building:part" in tags:
            # Si un edificio tiene partes, OSM a veces lo marca building:part y
            # el contorno general a la vez; ambos se generan, en Blender se pueden borrar.
            for anillo in _anillos_de(e):
                edificios.append({
                    "id": e["id"],
                    "nombre": tags.get("name", ""),
                    "tipo": tags.get("building") or tags.get("building:part") or "yes",
                    "anillo": anillo,
                    "base": altura_base(tags),
                    "altura": altura_edificio(e["id"], tags),
                })
            continue

        if e["type"] == "way" and ("highway" in tags or "railway" in tags or "waterway" in tags):
            tipo = tags.get("highway") or ("tren" if "railway" in tags else "rio")
            if tipo in ("tren",):
                ancho = 3.0
            elif tipo == "rio":
                ancho = 8.0 if tags.get("waterway") == "river" else 3.0
            else:
                ancho = _numero(tags.get("width")) or cfg.ANCHO_VIA.get(tipo)
            if not ancho or "geometry" not in e:
                continue  # tipos raros (construction, proposed...) se ignoran
            linea = [a_metros(p["lat"], p["lon"]) for p in e["geometry"]]
            if len(linea) >= 2:
                vias.append({"id": e["id"], "tipo": tipo, "nombre": tags.get("name", ""),
                             "ancho": ancho, "linea": linea})
            continue

        clase = _clasificar_area(tags)
        if clase:
            for anillo in _anillos_de(e):
                areas.append({"id": e["id"], "clase": clase, "nombre": tags.get("name", ""), "anillo": anillo})

    return recortar({"edificios": edificios, "vias": vias, "areas": areas, "puntos": puntos})


# ------------------------------------------------------------ recorte al área

def rectangulo_zona():
    """(xmin, ymin, xmax, ymax) en metros del mapa: el cuadro de MAPA_TAMANO alrededor de
    MAPA_CENTRO si existe, o el área de ZONA."""
    if getattr(cfg, "MAPA_CENTRO", None):
        m = cfg.MAPA_TAMANO / 2.0
        return (-m, -m, m, m)
    x0, y0 = a_metros(cfg.ZONA["sur"], cfg.ZONA["oeste"])
    x1, y1 = a_metros(cfg.ZONA["norte"], cfg.ZONA["este"])
    return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def _dentro(p, r):
    return r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]


def _recortar_segmento(a, b, r):
    """Liang-Barsky: devuelve el pedazo del segmento a-b dentro del rectángulo, o None."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - r[0]), (dx, r[2] - a[0]), (-dy, a[1] - r[1]), (dy, r[3] - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            if t > t1:
                return None
            t0 = max(t0, t)
        else:
            if t < t0:
                return None
            t1 = min(t1, t)
    if t1 - t0 < 1e-9:
        return None
    return ((a[0] + t0 * dx, a[1] + t0 * dy), (a[0] + t1 * dx, a[1] + t1 * dy))


def recortar_linea(linea, r):
    """Corta una línea al rectángulo; puede devolver varias líneas (si sale y vuelve a entrar)."""
    partes, actual = [], []
    for a, b in zip(linea, linea[1:]):
        seg = _recortar_segmento(a, b, r)
        if seg is None:
            if len(actual) >= 2:
                partes.append(actual)
            actual = []
            continue
        if actual and (abs(actual[-1][0] - seg[0][0]) > 1e-6 or abs(actual[-1][1] - seg[0][1]) > 1e-6):
            if len(actual) >= 2:
                partes.append(actual)
            actual = []
        if not actual:
            actual = [seg[0]]
        actual.append(seg[1])
    if len(actual) >= 2:
        partes.append(actual)
    return partes


def recortar_poligono(anillo, r):
    """Sutherland-Hodgman contra los 4 lados del rectángulo."""
    lados = (
        (lambda p: p[0] >= r[0], lambda a, b: _cruce_x(a, b, r[0])),
        (lambda p: p[0] <= r[2], lambda a, b: _cruce_x(a, b, r[2])),
        (lambda p: p[1] >= r[1], lambda a, b: _cruce_y(a, b, r[1])),
        (lambda p: p[1] <= r[3], lambda a, b: _cruce_y(a, b, r[3])),
    )
    puntos = list(anillo)
    for adentro, cruce in lados:
        if not puntos:
            break
        entrada, puntos = puntos, []
        for i, actual in enumerate(entrada):
            previo = entrada[i - 1]
            if adentro(actual):
                if not adentro(previo):
                    puntos.append(cruce(previo, actual))
                puntos.append(actual)
            elif adentro(previo):
                puntos.append(cruce(previo, actual))
    return _limpiar_anillo(puntos) if len(puntos) >= 3 else None


def _cruce_x(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def _cruce_y(a, b, y):
    t = (y - a[1]) / (b[1] - a[1])
    return (a[0] + t * (b[0] - a[0]), y)


def centro(anillo):
    return (sum(p[0] for p in anillo) / len(anillo), sum(p[1] for p in anillo) / len(anillo))


def recortar(geo):
    r = rectangulo_zona()
    vias = []
    for v in geo["vias"]:
        for parte in recortar_linea(v["linea"], r):
            vias.append(dict(v, linea=parte))
    areas = []
    for a in geo["areas"]:
        anillo = recortar_poligono(a["anillo"], r)
        if anillo:
            areas.append(dict(a, anillo=anillo))
    return {
        # Edificios: se quedan solo los que tienen el centro dentro (no se cortan a la mitad).
        "edificios": [b for b in geo["edificios"] if _dentro(centro(b["anillo"]), r)],
        "vias": vias,
        "areas": areas,
        "puntos": [p for p in geo["puntos"] if _dentro(p["pos"], r)],
    }


def cargar(ruta=None, separar_propios=True):
    """Lee el JSON de OSM. Con separar_propios, los edificios de EDIFICIOS_PROPIOS
    (y las partes que caen dentro de ellos) se pasan de "edificios" a "propios"."""
    ruta = ruta or os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "sanjose_osm.json")
    with open(ruta, encoding="utf-8") as f:
        geo = convertir(json.load(f))
    if separar_propios:
        geo["edificios"], geo["propios"] = separar_edificios(geo["edificios"], getattr(cfg, "EDIFICIOS_PROPIOS", []))
    return geo


# ------------------------------------------------------ edificios propios

def sin_tildes(texto):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(texto)) if unicodedata.category(c) != "Mn").lower()


def coincide(edificio, buscado):
    buscado = str(buscado).strip()
    if buscado.isdigit():
        return str(edificio["id"]) == buscado
    return bool(edificio["nombre"]) and sin_tildes(buscado) in sin_tildes(edificio["nombre"])


def punto_en_poligono(x, y, anillo):
    dentro = False
    n = len(anillo)
    for i in range(n):
        x1, y1 = anillo[i]
        x2, y2 = anillo[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            dentro = not dentro
    return dentro


def separar_edificios(edificios, buscados):
    """Devuelve (resto, propios). Además de los que coinciden por nombre o id, se
    quitan las partes sin nombre cuyo centro cae dentro de un edificio propio
    (por ejemplo, las torres de una iglesia marcadas como building:part)."""
    if not buscados:
        return edificios, []
    elegidos = [b for b in edificios if any(coincide(b, q) for q in buscados)]
    huellas = [b["anillo"] for b in elegidos]
    propios, resto = [], []
    for b in edificios:
        if b in elegidos or any(punto_en_poligono(*centro(b["anillo"]), h) for h in huellas):
            propios.append(b)
        else:
            resto.append(b)
    return resto, propios


def buscar_por_nombre(texto, ruta=None):
    """Para la terminal: lista los edificios cuyo nombre contiene `texto`."""
    geo = cargar(ruta, separar_propios=False)
    return [b for b in geo["edificios"] if coincide(b, texto)]


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--lugares":
    # Busca por nombre en TODO: calles, edificios, parques y puntos (sin recortar al mapa).
    texto = " ".join(sys.argv[2:])
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "sanjose_osm.json"), encoding="utf-8") as f:
        crudo = json.load(f)
    vistos = 0
    for e in crudo.get("elements", []):
        tags = e.get("tags", {})
        nombres = " | ".join(v for k, v in tags.items() if k.startswith(("name", "alt_name", "old_name")))
        if not nombres or sin_tildes(texto) not in sin_tildes(nombres):
            continue
        if e["type"] == "node":
            lat, lon = e["lat"], e["lon"]
        else:
            pts = e.get("geometry") or [p for m in e.get("members", []) for p in m.get("geometry", [])]
            if not pts:
                continue
            lat = sum(p["lat"] for p in pts) / len(pts)
            lon = sum(p["lon"] for p in pts) / len(pts)
        clase = next((f"{k}={tags[k]}" for k in ("highway", "building", "place", "tourism", "historic",
                                                   "amenity", "leisure", "shop") if k in tags), e["type"])
        print(f'{nombres[:60]:<60}  {clase:<24}  lat={lat:.5f}  lon={lon:.5f}')
        vistos += 1
    print(f"{vistos} resultados")
    sys.exit(0)

if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--buscar":
    encontrados = buscar_por_nombre(" ".join(sys.argv[2:]))
    if not encontrados:
        print("No hay edificios con ese nombre en OpenStreetMap. Prueba con otra palabra.")
    for b in encontrados:
        x, y = centro(b["anillo"])
        print(f'id {b["id"]:>12}  "{b["nombre"]}"  tipo={b["tipo"]}  alto={b["altura"]:.1f} m  centro=({x:.0f}, {y:.0f}) m')
    sys.exit(0)

if __name__ == "__main__":
    geo = cargar(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else None)
    print(f'Edificios: {len(geo["edificios"])}  Vías: {len(geo["vias"])}  '
          f'Áreas: {len(geo["areas"])}  Lugares con nombre: {len(geo["puntos"])}')
    con_nombre = sorted({b["nombre"] for b in geo["edificios"] if b["nombre"]})
    print("Algunos edificios con nombre:", ", ".join(con_nombre[:25]))
    if "--geojson" in sys.argv:
        destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "sanjose_local.json")
        with open(destino, "w", encoding="utf-8") as f:
            json.dump(geo, f, ensure_ascii=False)
        print("Escrito", destino)
