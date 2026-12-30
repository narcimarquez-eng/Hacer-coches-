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

## Pruebas

```
godot --headless --path . --fixed-fps 60 res://pruebas/bot.tscn -- /tmp 0      # un bot juega la misión entera
godot --headless --path . --fixed-fps 60 res://pruebas/punteria.tscn -- /tmp       # apuntar con el dedo: seguimiento, tirón y retroceso
godot --headless --path . --fixed-fps 90 res://pruebas/camara.tscn              # andar y apuntar a la vez sin tirones
godot --headless --path . --fixed-fps 60 res://pruebas/flujo.tscn             # toques, pausa, muerte, reintento, modo libre
```

## Procedencia

Coches: Vektor Fábrica (este repositorio). Relieve, rocas y muelle: Mundos 2.0; formaciones de GeoloJS (MIT, `LICENCIA-geolojs.txt`). Personajes: Armaduras GLB. Texturas, cielo, rocas escaneadas y objetos (barriles, neumáticos, pistola, generador…): Poly Haven (CC0), algunas a través de Mundos 2.0. Animaciones: Universal Animation Library de Quaternius (CC0). Letras: Black Ops One y Barlow Condensed (OFL, en `fuentes/`).
