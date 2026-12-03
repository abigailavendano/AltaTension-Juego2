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

# --- MAPA DEL JUEGO: Barrio Chino ---
# Si MAPA_CENTRO tiene un punto, el mapa es un cuadro de MAPA_TAMANO metros
# alrededor de él, y ese punto pasa a ser el (0, 0, 0). ZONA de arriba solo se
# usa entonces para DESCARGAR (sirve de margen); el recorte lo hace el cuadro.
# Para volver a todo San José centro: MAPA_CENTRO = None.
# Puede ser un punto {"lat": ..., "lon": ...} o un texto: entonces se buscan en
# OpenStreetMap las calles cuyo nombre lo contenga ("chino|estudiantes" = cualquiera
# de las dos palabras) y el mapa se centra en ellas.
MAPA_CENTRO = "chino|estudiantes"
MAPA_TAMANO = 500.0  # metros de lado

# Punto que será el (0, 0, 0) del mundo en Blender/Unreal (cuando MAPA_CENTRO es None).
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

# Aceras: franja elevada a cada lado de las calles de carros.
ANCHO_ACERA = 2.0       # metros (las de San José centro son angostas)
ALTO_CORDON = 0.15      # metros de alto del cordón (el personaje lo sube sin saltar)
# En las esquinas la acera se corta para dejar libre el cruce.
# Distancia (metros) desde el centro de la intersección donde no se pone acera.
HUECO_ESQUINA = 9.0

# Colores de las fachadas (R, G, B de 0 a 1). Cada edificio recibe uno al azar
# (siempre el mismo). En Unreal cada color es un material aparte: M_Fachada_1, 2...
COLORES_FACHADA = [
    (0.90, 0.85, 0.70),  # crema
    (0.95, 0.80, 0.42),  # amarillo
    (0.88, 0.56, 0.46),  # salmón / terracota claro
    (0.52, 0.73, 0.86),  # celeste
    (0.55, 0.82, 0.64),  # verde menta
    (0.25, 0.62, 0.62),  # verde agua / turquesa
]
COLOR_TECHO = (0.35, 0.33, 0.32)  # zinc / concreto oscuro

# Edificios hechos a mano (con fotos). Se quitan de la ciudad generada para que
# su caja no choque con el modelo propio. Se ponen por nombre (como aparece en
# OpenStreetMap; basta una parte, sin importar mayúsculas ni tildes) o por id de OSM.
# Ejemplo: EDIFICIOS_PROPIOS = ["Edificio Metálico", "Catedral Metropolitana"]
EDIFICIOS_PROPIOS = ["Portico Chino"]
# Guardados para cuando el mapa crezca (sus archivos siguen en datos/edificios):
#   "Catedral Metropolitana"

# San José 2060: cómo creció la ciudad (ver ciudad_2060.py para todas las opciones).
# Pon "activar": False para volver a la ciudad de hoy.
CRECIMIENTO = {
    "activar": False,              # el Barrio Chino es de HOY: sin torres ni neón 2060
    "prob_torre": 0.25,            # de los edificios grandes junto a avenidas, cuántos son torre
    "pisos_torre": (16, 55),
    "prob_ampliacion": 0.22,       # pisos nuevos encima, en calles normales
    "prob_ampliacion_avenida": 0.45,
    "pisos_ampliacion": (2, 6),
    "prob_rotulo": 0.45,           # edificios con rótulo de neón
}


# Se calcula solo: si hay MAPA_CENTRO, el origen se pone ahí.
if isinstance(MAPA_CENTRO, dict):
    ORIGEN = dict(MAPA_CENTRO)
