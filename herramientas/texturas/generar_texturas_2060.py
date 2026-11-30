"""Texturas de San José 2060: fachadas modernas, torres de vidrio y rótulos de neón.

Uso:  python generar_texturas_2060.py     (necesita: pip install pillow numpy)
Crea en salida2060/:
  T_Moderno_1..3_Color / _Luz   pisos nuevos de metal y paneles (4 pisos x 12 m por imagen)
  T_Torre_1..3_Color / _Luz     muro cortina de vidrio de las torres (4 pisos x 12 m)
  T_Neon_1..8_Color / _Luz      rótulos con marcas inventadas

_Color es cómo se ve de día y _Luz es lo que brilla de noche (negro = no brilla).
En Unreal, materiales_2060.py arma los materiales con estas imágenes.

Las fachadas cubren 4 pisos y 4 tramos de 3 m, así las ventanas encendidas de
noche no se ven repetidas a cada rato (el material usa Escala = 0.25).
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida2060")
TAM = 1024          # 4 tramos x 4 pisos
TRAMOS = PISOS = 4
FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def fuente(tam):
    for ruta in FUENTES:
        if os.path.exists(ruta):
            return ImageFont.truetype(ruta, tam)
    return ImageFont.load_default(size=tam)


def guardar(img, nombre):
    arr = np.clip(img, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8)).save(os.path.join(SALIDA, nombre))


def grano(rng, fuerza=0.04):
    return (rng.random((TAM, TAM, 1)) - 0.5) * fuerza


def celdas():
    """Coordenadas (en píxeles) de cada tramo y piso. Fila 0 = piso de abajo."""
    w, h = TAM // TRAMOS, TAM // PISOS
    for piso in range(PISOS):
        for tramo in range(TRAMOS):
            x0 = tramo * w
            y1 = TAM - piso * h  # la imagen va de arriba hacia abajo
            yield piso, tramo, x0, y1 - h, w, h


def luz_ventana(rng):
    """Color de una ventana encendida: cálido (casas), frío (oficinas) o de neón."""
    tipo = rng.random()
    if tipo < 0.45:
        return np.array([1.0, 0.78, 0.45]) * rng.uniform(0.6, 1.0)
    if tipo < 0.80:
        return np.array([0.70, 0.85, 1.0]) * rng.uniform(0.5, 0.9)
    return np.array([[1.0, 0.2, 0.7], [0.2, 1.0, 0.9], [0.6, 0.3, 1.0]][rng.integers(3)]) * 0.9


def moderno(semilla, base, acento):
    """Pisos nuevos: paneles metálicos oscuros con ventanas horizontales y una franja de LED."""
    rng = np.random.default_rng(semilla)
    base, acento = np.array(base), np.array(acento)
    color = np.ones((TAM, TAM, 3)) * base + grano(rng)
    luz = np.zeros((TAM, TAM, 3))
    for piso, tramo, x0, y0, w, h in celdas():
        # juntas de los paneles
        color[y0:y0 + 3, x0:x0 + w] *= 0.6
        color[y0:y0 + h, x0:x0 + 2] *= 0.7
        # ventana corrida
        vy0, vy1 = y0 + int(h * 0.30), y0 + int(h * 0.78)
        vx0, vx1 = x0 + int(w * 0.08), x0 + int(w * 0.92)
        gradiente = np.linspace(0.30, 0.12, vy1 - vy0)[:, None, None]
        color[vy0:vy1, vx0:vx1] = np.array([0.35, 0.45, 0.55]) * gradiente / 0.3
        color[vy0:vy1, x0 + w // 2 - 2:x0 + w // 2 + 2] = base * 0.5  # parteluz
        if rng.random() < 0.55:
            c = luz_ventana(rng)
            luz[vy0:vy1, vx0:vx1] = c * rng.uniform(0.5, 1.0)
            # persianas a medio cerrar en algunas
            if rng.random() < 0.3:
                corte = vy0 + int((vy1 - vy0) * rng.uniform(0.2, 0.6))
                luz[vy0:corte, vx0:vx1] *= 0.15
        # franja de LED bajo la losa
        color[y0 + h - 8:y0 + h - 4, x0:x0 + w] = acento * 0.8
        luz[y0 + h - 8:y0 + h - 4, x0:x0 + w] = acento
    return color, luz


def torre(semilla, vidrio):
    """Muro cortina: vidrio con montantes; de noche, oficinas encendidas al azar."""
    rng = np.random.default_rng(semilla)
    vidrio = np.array(vidrio)
    yy = np.linspace(0, 1, TAM)[:, None, None]
    color = vidrio * (0.75 + 0.35 * yy) + grano(rng, 0.03)
    # reflejo diagonal del cielo
    xx = np.linspace(0, 1, TAM)[None, :, None]
    color += np.exp(-((xx + yy * 0.5 - 0.8) ** 2) / 0.02) * 0.12
    luz = np.zeros((TAM, TAM, 3))
    paneles = 3  # paneles por tramo
    for piso, tramo, x0, y0, w, h in celdas():
        pw = w // paneles
        for p in range(paneles):
            px = x0 + p * pw
            if rng.random() < 0.4:
                c = luz_ventana(rng) * rng.uniform(0.3, 0.8)
                luz[y0 + 6:y0 + h - 10, px + 3:px + pw - 3] = c
            color[y0:y0 + h, px:px + 3] = 0.15   # montante vertical
        color[y0 + h - 10:y0 + h, x0:x0 + w] = 0.12  # losa
    return color, luz


# Marcas inventadas (nada real), en español y a la tica.
RÓTULOS = [
    ("SODA PURA VIDA", "24/7", (1.0, 0.25, 0.55)),
    ("CHUNCHE TECH", "reparamos implantes", (0.15, 0.95, 1.0)),
    ("TUANIS CORP", "", (0.75, 0.35, 1.0)),
    ("GALLO PINTO", "EXPRESS", (1.0, 0.75, 0.15)),
    ("MAE NET", "fibra cuántica", (0.25, 1.0, 0.45)),
    ("FARMACIA", "+ 2060", (0.2, 1.0, 0.6)),
    ("BIRRA FRÍA", "BAR", (1.0, 0.45, 0.1)),
    ("HOTEL", "LA SABANA", (0.95, 0.2, 0.25)),
]


def neon(texto, subtitulo, color):
    """Rótulo 4:1. _Color = tablero oscuro con letras; _Luz = solo lo que brilla."""
    W, H = 1024, 256
    tabla = Image.new("RGB", (W, H), (14, 14, 20))
    brillo = Image.new("RGB", (W, H), (0, 0, 0))
    c255 = tuple(int(v * 255) for v in color)
    for lienzo in (tabla, brillo):
        d = ImageDraw.Draw(lienzo)
        d.rounded_rectangle((10, 10, W - 10, H - 10), radius=28, outline=c255, width=8)
        f1 = fuente(110 if len(texto) < 12 else 84)
        caja = d.textbbox((0, 0), texto, font=f1)
        y_txt = (H - (caja[3] - caja[1])) // 2 - (40 if subtitulo else 10)
        d.text(((W - (caja[2] - caja[0])) // 2, y_txt), texto, font=f1, fill=c255)
        if subtitulo:
            f2 = fuente(44)
            caja2 = d.textbbox((0, 0), subtitulo, font=f2)
            d.text(((W - (caja2[2] - caja2[0])) // 2, H - 80), subtitulo, font=f2, fill=(235, 235, 240))
    # resplandor: el brillo borroso se suma, como el neón de verdad
    halo = brillo.filter(ImageFilter.GaussianBlur(10))
    luz = np.clip(np.asarray(brillo, np.float32) / 255 + np.asarray(halo, np.float32) / 255 * 0.9, 0, 1)
    color_dia = np.asarray(tabla, np.float32) / 255
    return color_dia, luz


def main():
    os.makedirs(SALIDA, exist_ok=True)
    modernos = [
        ((0.22, 0.23, 0.25), (0.1, 0.9, 1.0)),   # gris grafito, LED celeste
        ((0.55, 0.56, 0.58), (1.0, 0.3, 0.7)),   # aluminio, LED rosado
        ((0.16, 0.18, 0.17), (0.4, 1.0, 0.4)),   # casi negro, LED verde
    ]
    for i, (base, acento) in enumerate(modernos, 1):
        c, l = moderno(10 + i, base, acento)
        guardar(c, f"T_Moderno_{i}_Color.png")
        guardar(l, f"T_Moderno_{i}_Luz.png")
    vidrios = [(0.10, 0.20, 0.30), (0.08, 0.25, 0.25), (0.18, 0.18, 0.24)]
    for i, v in enumerate(vidrios, 1):
        c, l = torre(20 + i, v)
        guardar(c, f"T_Torre_{i}_Color.png")
        guardar(l, f"T_Torre_{i}_Luz.png")
    for i, (texto, sub, color) in enumerate(RÓTULOS, 1):
        c, l = neon(texto, sub, color)
        Image.fromarray((c * 255).astype(np.uint8)).save(os.path.join(SALIDA, f"T_Neon_{i}_Color.png"))
        Image.fromarray((l * 255).astype(np.uint8)).save(os.path.join(SALIDA, f"T_Neon_{i}_Luz.png"))
    print("Texturas 2060 creadas en", SALIDA)


if __name__ == "__main__":
    main()
