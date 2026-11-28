"""Paso 1: descarga calles, edificios, parques y agua de San José centro
desde OpenStreetMap (API Overpass). No necesita instalar nada: solo Python 3.

Uso:
    python descargar_osm.py

Crea datos/sanjose_osm.json. Los datos de OpenStreetMap son libres pero hay
que dar crédito: "© OpenStreetMap contributors" en los créditos del juego.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_mapa import ZONA  # noqa: E402

SERVIDORES = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def construir_consulta():
    bbox = f'{ZONA["sur"]},{ZONA["oeste"]},{ZONA["norte"]},{ZONA["este"]}'
    return f"""
[out:json][timeout:180];
(
  way["building"]({bbox});
  relation["building"]({bbox});
  way["building:part"]({bbox});
  way["highway"]({bbox});
  way["leisure"~"park|garden|pitch|playground"]({bbox});
  relation["leisure"="park"]({bbox});
  way["landuse"~"grass|recreation_ground|cemetery"]({bbox});
  way["natural"~"water|wood|scrub"]({bbox});
  way["waterway"~"river|stream"]({bbox});
  way["railway"="rail"]({bbox});
  node["amenity"]({bbox});
  node["tourism"]({bbox});
  node["historic"]({bbox});
);
out geom;
"""


def descargar():
    datos = urllib.parse.urlencode({"data": construir_consulta()}).encode()
    ultimo_error = None
    for url in SERVIDORES:
        for intento in range(3):
            try:
                print(f"Descargando de {url} (intento {intento + 1})...")
                req = urllib.request.Request(url, data=datos, headers={"User-Agent": "AltaTension-mapa/0.1"})
                with urllib.request.urlopen(req, timeout=240) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except Exception as e:  # red caída, servidor ocupado (429/504)...
                ultimo_error = e
                print(f"  falló: {e}")
                time.sleep(5 * (intento + 1))
    raise SystemExit(f"No se pudo descargar: {ultimo_error}")


def main():
    resultado = descargar()
    carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
    os.makedirs(carpeta, exist_ok=True)
    destino = os.path.join(carpeta, "sanjose_osm.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False)

    elementos = resultado.get("elements", [])
    edificios = sum(1 for e in elementos if "building" in e.get("tags", {}))
    calles = sum(1 for e in elementos if e["type"] == "way" and "highway" in e.get("tags", {}))
    print(f"Listo: {destino}")
    print(f"  {len(elementos)} elementos, {edificios} edificios, {calles} calles")


if __name__ == "__main__":
    main()
