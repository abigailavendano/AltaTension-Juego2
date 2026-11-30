# Alta Tensión

Juego de acción en mundo abierto, en tercera persona, con superpoderes, ambientado en **San José centro, Costa Rica**. Hecho en **Unreal Engine 5**.

> Estado: **Fase 1, el mapa.** Primero sacamos la ciudad real como "caja gris" (greybox). Después vienen la historia, los personajes y los gráficos finales.

---

## Fase 1: sacar el mapa de San José (lo que hay que hacer ahora)

El mapa sale de **OpenStreetMap**: calles, edificios con su forma real, parques y ríos. Los scripts de `herramientas/ciudad/` hacen todo el trabajo; no hace falta el add-on Blender GIS.

### Lo que necesitas instalar
- **Python 3** (python.org). Al instalarlo, marca "Add Python to PATH".
- **Blender 4.x** (blender.org).
- **Unreal Engine 5**, desde el Epic Games Launcher.

### Paso 1: descargar los datos

```bash
cd herramientas/ciudad
```

```bash
python descargar_osm.py
```

Crea `datos/sanjose_osm.json`. Para cambiar el área, edita `ZONA` en `config_mapa.py`. Viene configurado de Paseo Colón a Barrio Escalante y de Barrio Amón a la Corte, unos 2,5 km × 1,9 km.

Para revisar qué bajó sin abrir Blender:

```bash
python osm_a_geometria.py
```

### Paso 2: construir la ciudad en Blender

```bash
blender --background --python blender_construir_ciudad.py
```

En Windows, si `blender` no se reconoce, usa la ruta completa, por ejemplo `"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"`.

Genera en `herramientas/ciudad/datos/`:
| Archivo | Para qué |
|---|---|
| `sanjose_ciudad.blend` | Abrir en Blender, revisar y retocar a mano |
| `sanjose_ciudad.fbx` | Importar en Unreal |
| `sanjose_lugares.csv` | Lugares con nombre (Teatro Nacional, Mercado Central…) con coordenadas en metros y en unidades de Unreal |

La ciudad sale partida en trozos de 200 m × 200 m (`Edificios_0_1`, `Calles_0_1`…), así Unreal solo dibuja lo que está cerca. Las capas son Edificios (paredes de 6 colores y techos aparte), Calles, Aceras (con cordón de 15 cm, cortadas en las esquinas), Peatonal (bulevares como la Avenida Central), Zacate, Árboles, Canchas, Agua, Río, Tren y Suelo. Todo viene recortado al área del mapa y trae UV para poner texturas.

### Paso 3 (automático): meterlo en Unreal con el script
Una sola vez: en Unreal ve a **Editar > Plugins**, busca **Python Editor Script Plugin**, actívalo y reinicia el editor.

Cada vez que regeneres la ciudad:
1. Abre tu nivel (por ejemplo `SanJose`).
2. **Herramientas > Ejecutar script de Python...** y elige `herramientas/ciudad/importar_en_unreal.py`.
3. Espera. El script quita la ciudad vieja, importa la nueva, le pone colisión exacta, la coloca en (0,0,0) y guarda.

**Tus materiales:** crea la carpeta `Content/Materiales` y pon ahí materiales con estos nombres exactos. El script los asigna solo y nunca los borra:
`M_Calles`, `M_Acera`, `M_Cordon`, `M_Peatonal`, `M_Suelo`, `M_Zacate`, `M_Arboles`, `M_Canchas`, `M_Agua`, `M_Rio`, `M_Tren`, `M_Techo`, `M_Fachada_1` … `M_Fachada_6`.
Si un material no existe, la pieza queda con el color simple que viene de Blender.

### Texturas de fachada y techo
`herramientas/texturas/salida/` trae texturas livianas (512 px) hechas para este mapa: `T_Fachada_1` … `T_Fachada_6` (repello de colores con ventanas, una repetición por piso) y `T_Techo` (lámina de zinc). Se regeneran con `python herramientas/texturas/generar_texturas.py`.

Para usarlas: arrástralas a `Content/Materiales`, clic derecho en cada una > **Crear material**, y renombra el material a `M_Fachada_1` … `M_Fachada_6` y `M_Techo`.

### Paso 3 (a mano, si el script falla)
1. Abre el proyecto: doble clic en `AltaTension.uproject` (ver "Compilar el proyecto" abajo). Si te pregunta por la versión del motor, elige la tuya.
2. Crea un nivel nuevo: **File > New Level > Basic**.
3. En el Content Browser crea la carpeta `Ciudad`, arrastra `sanjose_ciudad.fbx` y en la ventana de importación:
   - **Combine Meshes**: desactivado (para mantener los trozos separados).
   - **Build Nanite**: activado.
   - **Generate Missing Collision**: activado.
   - **Import Uniform Scale**: 1.0 (Blender exporta en metros y Unreal convierte a centímetros).
4. Selecciona todas las mallas importadas, arrástralas al nivel y ponlas en posición (0, 0, 0).
5. Agrega el paquete de tercera persona (Content Browser > Add > Add Feature or Content Pack > Third Person). En **World Settings > GameMode Override** elige `BP_ThirdPersonGameMode`, pon un **Player Start** en la calle y dale Play para caminar por San José. El (0,0) del mundo está en la Catedral / Parque Central.

### Edificios hechos a mano (los que la gente reconoce)
1. Busca el nombre como está en OpenStreetMap: `python osm_a_geometria.py --buscar metalico`
2. Prepara su archivo de Blender (forma real de OSM como base y los vecinos en gris de referencia):
   `blender --background --python edificio_propio.py -- preparar "Edificio Metálico"`
   Se crea `datos/edificios/edificio_metalico.blend`. Modela dentro de la colección **Edificio**, sin mover el edificio de (0,0,0).
3. Cuando esté listo, expórtalo a su lugar real:
   `blender datos/edificios/edificio_metalico.blend --background --python edificio_propio.py -- exportar`
4. Agrega el nombre a `EDIFICIOS_PROPIOS` en `config_mapa.py`, vuelve a correr `blender_construir_ciudad.py` (quita la caja vieja) y `importar_en_unreal.py` (mete la ciudad y todos los edificios propios).

Regla de licencias: Google Maps o los 3D Tiles se pueden **mirar** como referencia, pero el modelo y las texturas tienen que ser tuyos (OpenStreetMap, tus fotos y tu modelado).

### San José 2060 (modo futurista)
El generador ya construye la versión 2060 (torres, pisos nuevos y rótulos de neón; se apaga con `"activar": False` en `CRECIMIENTO`). En Unreal, después de `importar_en_unreal.py`:
1. `materiales_2060.py`: importa las texturas de `herramientas/texturas/salida2060` y crea los materiales que brillan de noche.
2. `modo_noche.py` o `modo_dia.py`: cambia la hora del nivel.

### Paso 4: mejorar el mapa (poco a poco)
- **Alturas**: OpenStreetMap no tiene la altura de todos los edificios. Los que no la traen reciben una altura "creíble" según su tipo. Corrige a mano los importantes, o mejor aún: agrega `building:levels` en openstreetmap.org y así ayudas a todos.
- **Relieve**: San José tiene pendientes (baja hacia el río Torres y el río María Aguilar). Para la primera versión el suelo es plano; luego se puede usar un mapa de alturas (DEM) para hacer un Landscape.
- **Lugares icónicos**: Teatro Nacional, Catedral, Edificio Metálico, Correos, Mercado Central, Museo Nacional, Templo de la Música. Esos se modelan aparte con más cuidado y se reemplaza la caja.
- **Referencia visual**: Cesium for Unreal + Google Photorealistic 3D Tiles en un nivel aparte, solo para comparar formas y alturas. No es el mapa jugable.

Créditos obligatorios: los datos del mapa son © OpenStreetMap contributors (licencia ODbL). Hay que ponerlo en los créditos del juego.

---

## Compilar el proyecto de Unreal
El proyecto es C++ (ya trae la base del sistema de poderes para la fase 2).
1. Instala **Visual Studio 2022** con la carga de trabajo **"Desarrollo de juegos con C++"** y los componentes de Unreal Engine que sugiere el instalador.
2. Clic derecho en `AltaTension.uproject` > **Generate Visual Studio project files**.
3. Doble clic en `AltaTension.uproject`. La primera vez pregunta si quieres compilar: di que sí.

Usa **Git LFS** para los archivos pesados (`.uasset`, `.umap`, `.fbx`). Instálalo una vez con `git lfs install`.

## Estructura
```
AltaTension.uproject      Proyecto de Unreal
Config/                   Ajustes (Lumen, sombras virtuales, niebla volumétrica)
Source/AltaTension/       Código C++ (poderes y fuentes de energía, para la fase 2)
herramientas/ciudad/      Scripts para generar San José desde OpenStreetMap
docs/                     Documento de diseño
```

## Fases
1. **Mapa** (ahora): San José en caja gris, caminable en Unreal.
2. **Movimiento y poderes** con cajas grises: que se sienta bien moverse y pelear.
3. **Historia y personajes**.
4. **Gráficos**: materiales de Megascans, MetaHuman, iluminación, lluvia y ciclo de día y noche.
