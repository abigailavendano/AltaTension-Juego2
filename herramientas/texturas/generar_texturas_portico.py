"""Letreros del pórtico del Barrio Chino: rojo con letras doradas.

Uso:  python generar_texturas_portico.py   (necesita pillow y una fuente con letras chinas)
Crea salida/T_Portico_Letrero.png (中华街 = "calle china") y salida/T_Portico_Placa.png.
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida")
FUENTES_CHINAS = [
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
]
FUENTES_LATINAS = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "C:/Windows/Fonts/timesbd.ttf"]
ROJO, ROJO_OSCURO, ORO = (150, 22, 18), (95, 10, 8), (232, 182, 62)


def fuente(lista, tam):
    for ruta in lista:
        if os.path.exists(ruta):
            return ImageFont.truetype(ruta, tam)
    return ImageFont.load_default(size=tam)


def tablero(w, h, texto, letra, tam):
    img = Image.new("RGB", (w, h), ROJO)
    d = ImageDraw.Draw(img)
    # degradado suave y marco doble dorado
    for y in range(h):
        t = abs(y / h - 0.5) * 2
        d.line([(0, y), (w, y)], fill=tuple(int(a * (1 - t * 0.35) + b * t * 0.35) for a, b in zip(ROJO, ROJO_OSCURO)))
    d.rectangle((8, 8, w - 9, h - 9), outline=ORO, width=10)
    d.rectangle((30, 30, w - 31, h - 31), outline=ORO, width=3)
    f = fuente(letra, tam)
    caja = d.textbbox((0, 0), texto, font=f)
    pos = ((w - (caja[2] - caja[0])) // 2 - caja[0], (h - (caja[3] - caja[1])) // 2 - caja[1])
    sombra = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sombra).text((pos[0] + 6, pos[1] + 6), texto, font=f, fill=200)
    img.paste(ROJO_OSCURO, (0, 0), sombra.filter(ImageFilter.GaussianBlur(4)))
    d.text(pos, texto, font=f, fill=ORO)
    return img


def main():
    os.makedirs(SALIDA, exist_ok=True)
    tablero(1024, 330, "中华街", FUENTES_CHINAS, 230).save(os.path.join(SALIDA, "T_Portico_Letrero.png"))
    tablero(1024, 300, "BARRIO CHINO", FUENTES_LATINAS, 92).save(os.path.join(SALIDA, "T_Portico_Placa.png"))
    print("Letreros del pórtico creados en", SALIDA)


if __name__ == "__main__":
    main()
