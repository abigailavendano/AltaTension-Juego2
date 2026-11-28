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


def a_metros(lat, lon):
    """Proyección local (suficientemente exacta para unos pocos km)."""
    lat0 = math.radians(cfg.ORIGEN["lat"])
    x = math.radians(lon - cfg.ORIGEN["lon"]) * RADIO_TIERRA * math.cos(lat0)
    y = math.radians(lat - cfg.ORIGEN["lat"]) * RADIO_TIERRA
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

    return {"edificios": edificios, "vias": vias, "areas": areas, "puntos": puntos}


def cargar(ruta=None):
    ruta = ruta or os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "sanjose_osm.json")
    with open(ruta, encoding="utf-8") as f:
        return convertir(json.load(f))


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
