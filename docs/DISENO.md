# Alta Tensión: documento de diseño (borrador)

## Ambientación: San José 2060
San José centro en el año 2060, estilo cyberpunk "a la tica": **high tech, low life**, pero con vida y humor.
- **Lo histórico se conserva** como patrimonio (Catedral, Teatro Nacional, Correos, Edificio Metálico), con toques futuristas: LED en cornisas, hologramas.
- **La ciudad creció de forma mixta**: torres de vidrio de 16 a 55 pisos sobre podios en las avenidas principales, pisos nuevos de metal encima de casas viejas, y las calles pequeñas siguen bajas.
- **Neón con marcas inventadas** (Soda Pura Vida 24/7, Chunche Tech, Tuanis Corp, Mae Net...). Nunca marcas reales.
- **Ciclo de día y noche**: de día se ve la ciudad; de noche se encienden ventanas y neón.
- Pendiente: lluvia y calles mojadas, tren elevado, drones, hologramas.

## Cómo mantenerlo original
El juego se inspira en el **género** (mundo abierto, superpoderes, ciudad real, tercera persona), no en un juego concreto. Para no copiar:
- **Personajes, historia, nombres, logos y estética propios.** Nada de nombres, diseños ni frases de otros juegos.
- **Origen de los poderes propio**, ligado a Costa Rica (ideas abajo).
- **Mecánicas con un giro propio**: la lluvia de la tarde, la reputación por barrio, la ciudad que se apaga por zonas.

## Ciudad: San José centro
Zonas jugables (de oeste a este):
- **Paseo Colón / La Merced**: avenidas anchas, comercio, el Hospital San Juan de Dios.
- **Mercado Central / Coca-Cola**: callejuelas, techos bajos, mucha gente. Ideal para persecuciones por los techos.
- **Avenida Central / Plaza de la Cultura**: el bulevar peatonal. Teatro Nacional, Museo del Oro.
- **Catedral / Parque Central / Templo de la Música**: punto (0,0) del mapa.
- **Barrio Chino / Avenida 2**.
- **Barrio Amón / Otoya**: casonas viejas, el Edificio Metálico, Parque Morazán.
- **Museo Nacional / Plaza de la Democracia / Asamblea**.
- **Barrio Escalante**: restaurantes, luces de noche.

## Ideas de mecánicas propias
- **Aguacero de las 2 p. m.**: el clima cambia por horas. Con lluvia los poderes cuestan menos y las calles mojadas conducen ataques, pero el protagonista también es más vulnerable. Ya está la base en `UVoltajeComponent::SetLloviendo`.
- **Absorber energía de la ciudad**: postes, transformadores, rótulos, buses. Si drenas demasiado una zona, se apaga y se pone peligrosa de noche (`AFuenteEnergia`).
- **Reputación por barrio** en lugar de un "bueno o malo" global: cada barrio recuerda lo que hiciste ahí.
- **Movimiento**: cables del tendido eléctrico para deslizarse (como tirolesa), techos de zinc, toldos.

## Pendiente (fase 3)
- Protagonista, antagonista y facciones.
- Por qué tiene poderes (ideas: un accidente en una subestación, actividad volcánica del Irazú/Poás, un experimento).
- Misión inicial y cómo se presenta la ciudad.
