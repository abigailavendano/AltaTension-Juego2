"""Ahora todo está en colores_edificios.py (Catedral, pórtico chino...). Este archivo lo corre."""
import os

try:
    _aqui = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _aqui = r"C:\Juegos\AltaTension\herramientas\ciudad"
_ruta = os.path.join(_aqui, "colores_edificios.py")
with open(_ruta, encoding="utf-8") as _f:
    exec(compile(_f.read(), _ruta, "exec"), {"__name__": "__main__", "__file__": _ruta})
