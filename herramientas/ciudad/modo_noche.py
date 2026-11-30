"""Pone el nivel abierto en modo NOCHE. Se corre en Unreal: Herramientas > Ejecutar script de Python..."""
import os

try:
    AQUI = os.path.dirname(os.path.abspath(__file__))
except NameError:
    AQUI = r"C:\Juegos\AltaTension\herramientas\ciudad"
_ruta = os.path.join(AQUI, "hora.py")
_g = {"__name__": "hora", "__file__": _ruta}
with open(_ruta, encoding="utf-8") as _f:
    exec(compile(_f.read(), _ruta, "exec"), _g)
_g["cambiar"](True)
