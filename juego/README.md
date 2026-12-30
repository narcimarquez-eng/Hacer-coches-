# Ceniza Roja

Acción en tercera persona para Godot 4.8 (Compatibility, pensado para móvil). Las minas de Riotinto, once años después del Último Día: una secta de conductores suicidas, Los Últimos, estrella coches cargados de dinamita contra lo que queda en pie. En la primera misión, «Las llaves del infierno», hay que robarles su mejor coche y llegar vivo al refugio.

- **Abrir:** importa esta carpeta en Godot 4.8 y pulsa F5.
- **Versión web ya exportada:** `web/index.html` (necesita un servidor; no funciona con doble clic).
- **Android:** el perfil está en `export_presets.cfg`; faltan el SDK y tu firma.

| | Teclado y ratón | Táctil |
|---|---|---|
| Moverse / conducir | WASD | palanca izquierda; GAS y FRENO en coche |
| Mirar, apuntar, disparar | ratón, clic derecho, clic izquierdo | arrastrar por la derecha, MIRA, FUEGO |
| Correr / rodar | Mayús / Espacio | palanca a fondo / RODAR |
| Recargar, cambiar, molotov, usar | R, Q, G, E | sus botones |

También admite mando.

## Dónde está cada cosa

- `scripts/mision.gd`: la misión, sus fases, diálogos y oleadas (tabla `OLEADAS`).
- `scripts/enemigo.gd` y `scripts/armas.gd`: fichas de enemigos y armas; la dificultad se ajusta ahí.
- `scripts/mundo.gd`: monta el mapa con el relieve y la ruta de `escenario/`.
- `blender/`: `personajes.py` (aligera los personajes, les pone equipo y esqueleto común, traslada las animaciones) y `utileria.py` (modela armas, edificios y objetos), `polyhaven.py` (aligera los modelos escaneados de Poly Haven), `cielo.py` (prepara el atardecer) y `calavera.py` (esculpe el cráneo de Los Últimos, que luego usa `utileria.py`).
- `mundos/`: receta del relieve para Mundos 2.0. `sonidos/generar.py`: todos los sonidos y la música, sintetizados.

## Misiones

- **Presentación, el tren del Tinto** (`mision_tren.gd`, punto 9): 50 segundos de tren minero junto al río antes del apocalipsis. Un toque la salta.
- **Prólogo, el Último Día** (`mision_corta.gd`, puntos 10 a 12): Corta Atalaya antes del apocalipsis. Narciso habla con Grinyolo, su amigo de la rodilla mala, y baja cajas a una excavación romana. Cuando arde el cielo, un satélite cae en el lago sobre Grinyolo; le dan por muerto y cierran la puerta de la galería.
- **1. Las llaves del infierno** (`mision.gd`): el robo del Ceniza Z.
- **2. Lo que quedó abajo** (`mision_corta.gd`, puntos 20 y 21): once años después, la misma corta en manos de Los Últimos.

`corta.gd` levanta la corta en sus dos versiones; el relieve lo genera `blender/corta_relieve.py` y las piezas `blender/corta.py` (materiales comunes en `blender/taller.py`).
- **3. El último tren** (`mision_ultimo_tren.gd`, puntos 30 a 32): once años después, Los Últimos cargan de dinamita la locomotora 14. Asalto a Talleres Mina, rescate de Marta, defensa de la caldera y viaje en tren hasta volar el puente del Tinto. `tren.gd` es la locomotora como vehículo (gas y freno; la vía manda) y `barricada.gd`, lo que hay que volar de lejos.
- **4. El hombre del lago** (`mision_lago.gd`, puntos 40 a 42): Grinyolo no murió. Es el líder de Los Últimos y espera de noche en Corta Atalaya, en un trono hecho con el satélite. Primero su guardia y luego él (`lider.gd`): las placas paran las balas, hay que darle en la rodillera. Los barriles que caen avisan con un círculo rojo.

`rio.gd` monta el valle del Tinto, antes o `despues` (quemado, con colisiones y la vía al revés): relieve y plantas de `blender/rio_relieve.py`, tren, puente y estación de `blender/tren.py`, tarjetas de plantas escaneadas de `blender/plantas.py`. `blender/coches.py` modela el todoterreno minero, su versión tomada por Los Últimos y la rueda de tacos de los rivales.

## Riotinto de verdad

Lo que cuentan los personajes está documentado:

- Corta Atalaya se abrió en 1907 y mide unos 1200 × 900 m, con 345 a 365 m de hondo: [Wikipedia](https://en.wikipedia.org/wiki/Corta_Atalaya), [Hispanopedia](https://es.hispanopedia.com/wiki/Corta_Atalaya). Las fuentes no coinciden en el año de cierre (de los ochenta a 1994).
- El lago ácido y rico en metales, de más de cien metros de fondo: [MDPI](https://mdpi.com/2673-4605/15/1/66).
- Labores mineras romanas halladas entre 2014 y 2016 en las masas Salomón, Lago y Dehesa: [Digitar](https://impactum-journals.uc.pt/digitar/article/view/12891).
- Urium y Corta del Lago: [cuenca minera](https://www.wikipedia.org/wiki/Riotinto-Nerva_mining_basin). Lucerna de volutas: [Anuario Arqueológico de Andalucía 1989](https://www.juntadeandalucia.es/cultura/tabula/bitstream/20.500.11947/9808/4/AAA_1989_5041_p%c3%a9rez_p%c3%a9rez%2cjuana._huelva.pdf). Teja con inscripción: [Arias Montano](https://ariasmontano.uhu.es/entities/publication/232512de-b117-44e8-8940-12da9d22c5f5).
- Norias por parejas, dieciséis en ocho niveles: [Wikipedia](https://en.wikipedia.org/wiki/Reverse_overshot_water_wheel).

Licencias del juego: el poblado romano y esos hallazgos son de Corta del Lago, no de Corta Atalaya; la galería, la excavación y el refugio son inventados. La corta está a escala reducida: 500 × 380 × 110 m.

El tren:
- La línea se inauguró en 1875 y cerró en 1984: [Wikipedia](https://en.wikipedia.org/wiki/Riotinto_Railway). El tren turístico circula desde 1994: [Wikipedia](https://en.wikipedia.org/wiki/Tourist_Mining_Train).
- La locomotora n.º 14 es una Beyer Peacock de 1875: [International Steam](https://internationalsteam.co.uk/trains/spain02.htm), [Turismo de Andalucía](https://www.andalucia.org/blog/post/riotinto-destino-de-la-ruta-europea-del-patrimonio-industrial/).
- El tren, el puente, la estación y el valle del juego son recreaciones inspiradas en los reales, no réplicas a escala.

## Pruebas
- `bot_tren.tscn -- <carpeta> 30|31|32 tactil <semilla>`: juega sola la tercera misión; mide la estación con las colisiones reales y busca camino.
- `presentacion.tscn`: pasa la presentación entera (o la salta con `salta`) y comprueba que enlaza con el prólogo. `fotos_tren.tscn` y `coche.tscn` sacan fotos.

```
godot --headless --path . --fixed-fps 60 res://pruebas/bot.tscn -- /tmp 0      # un bot juega la misión entera
godot --headless --path . --fixed-fps 60 res://pruebas/bot_corta.tscn -- /tmp 10 tactil   # lo mismo con el prólogo (10) , la segunda misión (20) o la cuarta (40 a 42)
godot --path . res://pruebas/rocas.tscn -- /tmp      # primeros planos de las rocas
godot --headless --path . --fixed-fps 60 res://pruebas/punteria.tscn -- /tmp       # apuntar con el dedo: seguimiento, tirón y retroceso
godot --headless --path . --fixed-fps 90 res://pruebas/camara.tscn              # andar y apuntar a la vez sin tirones
godot --headless --path . --fixed-fps 60 res://pruebas/flujo.tscn             # toques, pausa, muerte, reintento, modo libre
```

## Procedencia
- El valle, el tren y los coches nuevos usan fotos de [Poly Haven](https://polyhaven.com) (CC0): `cliff_side`, `dry_ground_rocks`, `forest_leaves_02`, `terrain_red_01`, `quarry_wall`, `terracotta_tiles_02`, `weathered_planks`, entre otras; el metal gastado del tren (`gastada` en `blender/taller.py`) sale de `rusty_metal_04`: forma, color y relieve del óxido; y las plantas `pine_sapling_small`, `island_tree_02`, `searsia_lucida` y arbustos.

Coches: Vektor Fábrica (este repositorio). Relieve, rocas y muelle: Mundos 2.0; formaciones de GeoloJS (MIT, `LICENCIA-geolojs.txt`). Personajes: Armaduras GLB. Texturas, cielo, rocas escaneadas y objetos (barriles, neumáticos, pistola, generador…): Poly Haven (CC0), algunas a través de Mundos 2.0. Animaciones: Universal Animation Library de Quaternius (CC0). Letras: Black Ops One y Barlow Condensed (OFL, en `fuentes/`). Cielo de día: kloofendal_48d_partly_cloudy_puresky, de Poly Haven (CC0). Hojas de pino: Mundos 2.0.

`herramientas/aligera_pck.py juego.pck` quita los archivos repetidos del paquete web después de exportar. `blender/satelite.py` modela el satélite, el trono y la bisagra.
