# Hacer-coches-
Coches 3d

## Piezas hechas con Python en salon-3d

En `salon3d/` hay scripts de salon-3d (Python tipo Blender) con 54 piezas, 6 por categoría.
Todas salen en los menús de la página con "(salon-3d)" al final del nombre.

| Categoría (menú de la página) | Script | Piezas |
|---|---|---|
| Alerón | `piezas_coche.py`, `alerones.py` | ala GT doble plano, cola de pato, labio negro con aletas, ala time attack, alerón puente, pala sobre pistones |
| Retrovisor | `piezas_coche.py`, `retrovisores.py` | aerodinámico con intermitente, carbono anguloso, bala cromada, de camión, cápsula en ala, cuadrado clásico |
| Tapacubos | `piezas_coche.py`, `tapacubos.py` | cinco radios dobles, malla cruzada, turbina, plato hondo, radios en Y, disco aerodinámico |
| Escape | `piezas_coche.py`, `escapes.py` | ovaladas, hexagonales, trapecio, biseladas, triples, dobles en vertical |
| Pilotos traseros | `zaga_moderna.py`, `zaga_extra.py` | flecha LED, píxeles, firma en L con barra, cintas con barra, panal hexagonal, fila de puntos |
| Paragolpes trasero (faldones) | `zaga_moderna.py`, `zaga_extra.py` | difusor con antiniebla, cuatro salidas, línea de luz, doble túnel, lujo cromado, todoterreno |
| Paragolpes delantero (faldones) | `faldones_delanteros.py` | splitter, canards, luz diurna, protector todoterreno, cuchilla cromada, panal |
| Manillas | `manillas.py` | enrasada con luz, cuchilla, retro, hueco con paleta, aro, táctil |
| Luces del paragolpes delantero | `antinieblas.py` | hexagonal, tres puntos, cuchilla, proyector con aro, cuadrado con cruz, columna de puntos |
| Motos: basculante | `motos_basculantes.py` | de caja con celosía (Superbike/Naked), de caja en I (Rally/Trail), de tubos (Cruiser) |
| Motos: motor | `motos_motores.py` | bloque con aletas, culata y tapa de levas con tornillos, bobinas e inyección (4, 2 y 1 cilindro) y tapas laterales |
| Motos: silencioso | `motos_silenciosos.py` | titanio hexagonal, rally remachado, trail octogonal, megáfono corto |
| Motos: detalles | `motos_detalles.py` | pinza radial de cuatro pistones, retrovisor en gota, estribera de carretera y de campo, branquia del carenado |
| Motos: luces y mandos | `motos_luces.py` | faro LED con anillo de luz (Trail), faro clásico con halo (Cruiser), piloto trasero LED, intermitentes, piñas de mandos |
| Motos: carrocería | `motos_carroceria.py` | almohadillas de rodilla de goma estriada para los depósitos (Superbike y Naked) |

Para ver las piezas: pega el script en salon-3d (Blender Python → Estudio Completo → Ejecutar y Ver en 3D).

Para ponerlas en los coches después de cambiar el script:

```bash
python3 blender/salon3d_a_piezas.py          # mete las piezas de todos los salon3d/*.py en blender/car_parts.glb
node -e "const g=require('./vendor/gltfpack/library.js'),fs=require('fs');g.pack(['-i','i.glb','-o','o.glb','-kn','-km','-kv','-vtf'],{read:()=>fs.readFileSync('blender/car_parts.glb'),write:(f,d)=>fs.writeFileSync('blender/car_parts.q.glb',d),log:console.log})"
python3 blender/embed_parts.py               # las incrusta en la página
```

Reglas del script: cada objeto se llama `<pieza>__<trozo>`, el nombre del material es su papel en el
coche (`paint`, `chrome`, `gloss`, `rim`, `dark`, `mirror`, `amber`, `alu`...) y cada pieza se modela
alrededor de su punto de montaje (ver la cabecera del script). Para añadir una pieza nueva, añádela
a la lista `PIEZAS` y, si es de un tipo nuevo, su opción en `OPTIONS` de la página.
