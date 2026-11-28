"""Configuración del área de San José centro que se descarga y se construye.

Cambia ZONA para agrandar o achicar el mapa. Empieza pequeño: un área de
~1,5 km x 1,5 km ya son miles de edificios.
"""

# Rectángulo (sur, oeste, norte, este) en grados.
# Va de Paseo Colón / Hospital San Juan de Dios (oeste) hasta Barrio
# Escalante (este), y de Barrio Amón / Otoya (norte) a la Corte / Barrio
# Soledad (sur). Ajústalo mirando openstreetmap.org.
ZONA = {
    "sur": 9.9250,
    "oeste": -84.0880,
    "norte": 9.9420,
    "este": -84.0650,
}

# Punto que será el (0, 0, 0) del mundo en Blender/Unreal.
# Aproximadamente la Catedral Metropolitana / Parque Central.
ORIGEN = {"lat": 9.9332, "lon": -84.0795}

# Altura por piso (metros) cuando OSM solo trae building:levels.
METROS_POR_PISO = 3.2

# Si un edificio no tiene altura ni pisos en OSM, se elige una al azar
# (pero siempre la misma para el mismo edificio) entre estos pisos.
# San José centro es bajo: casi todo es de 1 a 4 pisos.
PISOS_POR_DEFECTO = (1, 4)

# Alturas típicas por tipo de edificio (en pisos) cuando OSM no trae datos.
PISOS_POR_TIPO = {
    "church": (4, 6),
    "cathedral": (6, 8),
    "commercial": (2, 5),
    "retail": (1, 3),
    "office": (4, 10),
    "apartments": (4, 10),
    "hospital": (3, 6),
    "university": (2, 5),
    "school": (1, 2),
    "house": (1, 2),
    "residential": (1, 2),
    "garage": (1, 1),
    "roof": (1, 1),
    "hotel": (4, 12),
    "government": (3, 6),
}

# Ancho de calle (metros) según el tipo de vía de OSM.
ANCHO_VIA = {
    "motorway": 14.0,
    "trunk": 12.0,
    "primary": 10.0,
    "secondary": 9.0,
    "tertiary": 8.0,
    "unclassified": 7.0,
    "residential": 7.0,
    "service": 4.0,
    "living_street": 6.0,
    "pedestrian": 8.0,   # bulevares: Avenida Central, Avenida 4
    "footway": 2.5,
    "steps": 2.5,
    "cycleway": 2.0,
}

# Tamaño (metros) de cada "trozo" de ciudad. Cada trozo se vuelve un objeto
# en Blender y una malla en Unreal, así Unreal solo dibuja lo que está cerca.
TAMANO_TROZO = 200.0
