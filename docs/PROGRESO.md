# Progreso

## Sesión 1 (28/11/2026): el mapa
Hecho:
- Herramientas instaladas: Python 3.15, Blender 5.3, Unreal Engine 5.8.4 (con plantillas) y driver NVIDIA 582.78.
- San José centro descargado de OpenStreetMap: 4365 edificios y 1235 calles.
- Ciudad construida en Blender e importada en Unreal (proyecto `C:\Juegos\SanJoseMapa`, nivel `SanJose`) con colisión exacta. El personaje camina por la ciudad.
- Plugin de Python activado en Unreal. `importar_en_unreal.py` funcionó: 720 piezas importadas y colocadas.
- Primer material propio: `M_Calles` (Quixel "Asphalt Fresh", calidad Medium), aplicado con `aplicar_materiales.py`.
- Generador mejorado: aceras con cordón amarillo, fachadas de 6 colores con ventanas por piso, techos de zinc y recorte al área.

Ajustes por la tarjeta GT 1030 (2 GB): proyecto en calidad Scalable, sin Lumen, sin Virtual Shadow Maps, sin Distance Fields, sin Nanite y con las nubes ocultas.
En cada sesión hay que escribir en Cmd: `scalability 0` y `r.Streaming.PoolSize 400`.

## Pendiente para la próxima sesión
1. Bajar el ZIP nuevo, copiar la carpeta `herramientas` y volver a correr el comando de Blender (cambiaron las UV de las paredes y entró el cordón amarillo).
2. En Unreal: arrastrar las 7 imágenes de `herramientas/texturas/salida` a `Materiales`. En cada una: clic derecho > Crear material, y renombrar a `M_Fachada_1` … `M_Fachada_6` y `M_Techo`.
3. Correr `importar_en_unreal.py`.
4. **Primer edificio real**: elegir cuál (Edificio Metálico, Catedral...), tomarle fotos de frente y modelarlo en Blender con fotos como textura. Hay que agregar al generador una lista de edificios excluidos para quitar su caja.
5. Más adelante: aceras y adoquines (Quixel concrete / paving), detalles ticos (postes verdes de semáforo, bolardos amarillos, faroles, aleros, rótulos inventados) y relieve.

## Notas sobre licencias
- OpenStreetMap: dar crédito "© OpenStreetMap contributors".
- Fab/Quixel: licencia Personal gratis.
- Google 3D Tiles: solo como referencia visual, nunca dentro del juego. Los modelos del juego se hacen a mano, con OpenStreetMap y fotos propias.
- Rótulos: usar marcas inventadas, no logos reales.

## Sesión 2: primer edificio real (Catedral Metropolitana)
- `edificio_propio.py` (preparar/exportar) y `EDIFICIOS_PROPIOS` para quitar cajas de la ciudad.
- `catedral.py` construye la Catedral con la planta de OSM y proporciones del frente: pórtico de 8 columnas, entablamento con frontón, urnas, 2 torres con cúpula verde, cuerpo central con reloj y frontón curvo, puertas con arco, techo de la nave y reja.
- Las proporciones están en `PROPORCIONES` (arriba del script) para afinarlas comparando con fotos.
- La Catedral ya está en Unreal con colores (`colores_catedral.py`).

## Sesión 3: San José 2060
- `ciudad_2060.py`: torres sobre podios junto a avenidas, ampliaciones de pisos modernos y rótulos de neón (reglas en `CRECIMIENTO`, en config_mapa.py).
- `herramientas/texturas/generar_texturas_2060.py`: fachadas modernas, torres de vidrio y 8 rótulos (imagen de día + imagen de luz).
- `materiales_2060.py`: crea M_Base2060 (con parámetros Noche, IntensidadLuz, LuzDeDia) y sus instancias.
- `modo_noche.py` / `modo_dia.py` (usan `hora.py`): cambian materiales, sol, cielo, niebla y posprocesado.

## Cambio de mapa: Barrio Chino (hoy)
- El mapa del juego pasa a ser el Barrio Chino de San José, como es hoy, en un cuadro de ~500 x 500 m (MAPA_CENTRO / MAPA_TAMANO en config_mapa.py; el centro del mapa es el (0,0,0)).
- San José 2060 queda apagado (CRECIMIENTO "activar": False); el código se conserva.
- La Catedral queda guardada en datos/edificios (no se importa mientras no esté en EDIFICIOS_PROPIOS).
- `python osm_a_geometria.py --lugares <texto>` busca calles, edificios y lugares por nombre.
- `MAPA_CENTRO = "chino|estudiantes"`: el mapa se centra solo en las calles del Barrio Chino.
- `portico_chino.py` construye el pórtico (4 columnas rojas, techos con puntas curvas, franja con letrero 中华街, placas "BARRIO CHINO", faroles) y lo ubica en la punta norte del bulevar. Posición a mano con PORTICO en config si hace falta.
- `formas.py`: formas compartidas (cajas, cilindros, esferas, techo chino, cuadros con imagen).
- `colores_edificios.py` (antes colores_catedral.py): colores e imágenes de la Catedral y del pórtico en Unreal.

## Barrio Chino con Blosm
- Se importó el Barrio Chino con el add-on Blosm (terreno + OpenStreetMap desde un map.osm exportado de openstreetmap.org, porque Overpass daba error 502). Guardado en C:\Juegos\blosm\barrio_chino_blosm.blend.
- `blosm_a_unreal.py` convierte esa escena al formato del proyecto (trozos, materiales M_*, UV por piso) y exporta datos/sanjose_ciudad.fbx; también guarda origen_blosm.json y alturas_blosm.json para que el pórtico calce con el terreno.
