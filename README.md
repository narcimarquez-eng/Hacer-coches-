# Hacer-coches-
Coches 3d

## Piezas hechas con Python en salon-3d

`salon3d/piezas_coche.py` es un script de salon-3d (Python tipo Blender) con piezas nuevas:

| Pieza | Dónde se elige en la página |
|---|---|
| `spoiler_s3d_gt` – ala GT de doble plano con soportes cuello de cisne | Alerón → *Ala GT doble plano (salon-3d)* |
| `mirror_s3d_aero` – retrovisor aerodinámico con intermitente | Retrovisor → *Aerodinámico con intermitente (salon-3d)* |
| `hubcap_s3d_star` – tapacubos de cinco radios dobles | Tapacubos → *Cinco radios dobles (salon-3d)* |
| `exhaust_s3d_oval` – escapes ovalados con dos tubos | Escape → *Ovaladas de doble cámara (salon-3d)* |

Para ver las piezas: pega el script en salon-3d (Blender Python → Estudio Completo → Ejecutar y Ver en 3D).

Para ponerlas en los coches después de cambiar el script:

```bash
python3 blender/salon3d_a_piezas.py          # mete las piezas en blender/car_parts.glb
node -e "const g=require('./vendor/gltfpack/library.js'),fs=require('fs');g.pack(['-i','i.glb','-o','o.glb','-kn','-km','-kv','-vtf'],{read:()=>fs.readFileSync('blender/car_parts.glb'),write:(f,d)=>fs.writeFileSync('blender/car_parts.q.glb',d),log:console.log})"
python3 blender/embed_parts.py               # las incrusta en la página
```

Reglas del script: cada objeto se llama `<pieza>__<trozo>`, el nombre del material es su papel en el
coche (`paint`, `chrome`, `gloss`, `rim`, `dark`, `mirror`, `amber`, `alu`...) y cada pieza se modela
alrededor de su punto de montaje (ver la cabecera del script). Para añadir una pieza nueva, añádela
a la lista `PIEZAS` y, si es de un tipo nuevo, su opción en `OPTIONS` de la página.
