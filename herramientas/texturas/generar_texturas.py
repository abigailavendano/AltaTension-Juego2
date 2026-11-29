"""Genera las texturas de fachada (repello de colores con ventanas) y de techo
(lámina de zinc) para la ciudad. Livianas a propósito (512 px), para tarjetas
de video modestas.

Uso:  python generar_texturas.py      (necesita: pip install pillow numpy)
Crea: salida/T_Fachada_1.png ... T_Fachada_6.png y salida/T_Techo.png

Cada imagen de fachada es UN tramo de pared: 3 m de ancho por un piso de alto
(METROS_POR_PISO en config_mapa.py). El script de Blender pone las UV para que
se repita una vez por piso, así las ventanas quedan alineadas con los pisos.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "ciudad"))
import config_mapa as cfg  # noqa: E402

TAM = 512
ANCHO_M = 3.0
ALTO_M = cfg.METROS_POR_PISO
SALIDA = os.path.join(AQUI, "salida")


def ruido(rng, escala, tam=TAM):
    """Ruido suave que se repite sin costuras (para que la textura empate).

    Se genera una grilla pequeña al azar, se repite 3x3, se agranda y se suaviza,
    y se recorta el centro: así los bordes coinciden perfectamente.
    """
    base = np.tile(rng.random((escala, escala)), (3, 3))
    img = Image.fromarray((base * 255).astype(np.uint8)).resize((tam * 3, tam * 3), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(tam / escala / 2.5))
    return np.asarray(img, dtype=np.float32)[tam:2 * tam, tam:2 * tam] / 255.0


def rect(mascara, x0, y0, x1, y1):
    """Rellena un rectángulo dado en metros (origen abajo a la izquierda)."""
    px = lambda m: int(round(m / ANCHO_M * TAM))
    py = lambda m: int(round(TAM - m / ALTO_M * TAM))
    mascara[py(y1):py(y0), px(x0):px(x1)] = 1.0


def fachada(color, semilla):
    rng = np.random.default_rng(semilla)
    color = np.array(color, dtype=np.float32)

    # Repello: color base con manchas grandes y grano fino.
    manchas = ruido(rng, 6) * 0.12 + ruido(rng, 24) * 0.06 + rng.random((TAM, TAM)) * 0.05
    img = np.clip(color[None, None, :] * (0.88 + manchas[..., None]), 0, 1)

    # Suciedad: más oscuro abajo (lluvia que salpica) y bajo las ventanas.
    alto = np.linspace(1, 0, TAM)[:, None]  # 1 arriba, 0 abajo
    img *= (0.86 + 0.14 * np.clip(alto * 4, 0, 1))[..., None]

    # Línea de la losa entre pisos (arriba del tramo).
    losa = np.zeros((TAM, TAM), np.float32)
    rect(losa, 0, ALTO_M - 0.18, ANCHO_M, ALTO_M)
    img = img * (1 - losa[..., None] * 0.18)

    # Ventana: marco, vidrio y una división en el medio.
    vx0, vx1, vy0, vy1 = 0.75, 2.25, 0.95, 2.45
    marco = np.zeros((TAM, TAM), np.float32)
    rect(marco, vx0 - 0.07, vy0 - 0.07, vx1 + 0.07, vy1 + 0.07)
    vidrio = np.zeros((TAM, TAM), np.float32)
    rect(vidrio, vx0, vy0, vx1, vy1)
    division = np.zeros((TAM, TAM), np.float32)
    rect(division, 1.47, vy0, 1.53, vy1)
    rect(division, vx0, 1.85, vx1, 1.90)
    repisa = np.zeros((TAM, TAM), np.float32)
    rect(repisa, vx0 - 0.15, vy0 - 0.14, vx1 + 0.15, vy0 - 0.06)
    mancha_repisa = np.zeros((TAM, TAM), np.float32)
    rect(mancha_repisa, vx0, vy0 - 0.75, vx1, vy0 - 0.14)
    caida = np.clip((np.arange(TAM)[:, None] - TAM * (1 - (vy0 - 0.14) / ALTO_M)) / (TAM * 0.75 / ALTO_M), 0, 1)
    img *= (1 - mancha_repisa * (1 - caida) * 0.10 * ruido(rng, 40))[..., None]

    color_marco = np.array([0.82, 0.82, 0.80])
    img = img * (1 - marco[..., None]) + color_marco * marco[..., None]

    # Vidrio: oscuro azulado, más claro arriba (refleja el cielo) con un brillo diagonal.
    yy, xx = np.mgrid[0:TAM, 0:TAM] / TAM
    cielo = np.clip(1 - (yy - (1 - vy1 / ALTO_M)) / ((vy1 - vy0) / ALTO_M), 0, 1)
    brillo = np.exp(-((xx + yy * 0.6 - 0.95) ** 2) / 0.004) * 0.25
    vid = np.stack([0.10 + 0.20 * cielo, 0.13 + 0.24 * cielo, 0.17 + 0.30 * cielo], -1) + brillo[..., None]
    img = img * (1 - vidrio[..., None]) + vid * vidrio[..., None]
    img = img * (1 - division[..., None]) + color_marco * 0.9 * division[..., None]
    img = img * (1 - repisa[..., None]) + (color * 1.08 + 0.05) * repisa[..., None]

    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def techo(semilla=99):
    """Lámina de zinc ondulada con algo de óxido."""
    rng = np.random.default_rng(semilla)
    xx = np.arange(TAM) / TAM * ANCHO_M
    onda = 0.5 + 0.5 * np.sin(xx / 0.076 * 2 * np.pi)  # ondas cada 7,6 cm
    luz = 0.75 + 0.25 * onda
    base = np.array([0.55, 0.56, 0.57])
    img = base[None, None, :] * luz[None, :, None] * np.ones((TAM, 1, 1))
    img *= (0.9 + ruido(rng, 16)[..., None] * 0.15)
    oxido = np.clip((ruido(rng, 8) - 0.62) * 4, 0, 1) * np.clip(ruido(rng, 32) * 1.5, 0, 1)
    color_oxido = np.array([0.45, 0.25, 0.13])
    img = img * (1 - oxido[..., None] * 0.8) + color_oxido * luz[None, :, None] * oxido[..., None] * 0.8
    # Uniones de las láminas cada 1 m (a lo largo)
    img[::TAM // 3][:, :] *= 0.7
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def main():
    os.makedirs(SALIDA, exist_ok=True)
    for i, color in enumerate(cfg.COLORES_FACHADA):
        ruta = os.path.join(SALIDA, f"T_Fachada_{i + 1}.png")
        fachada(color, semilla=i + 1).save(ruta)
        print("Creada", ruta)
    ruta = os.path.join(SALIDA, "T_Techo.png")
    techo().save(ruta)
    print("Creada", ruta)


if __name__ == "__main__":
    main()
