"""Incrusta las piezas de Blender (car_parts, detail_parts y wheel_parts) en la página como base64.

Uso (después de regenerar los GLB con Blender):
    node blender/pack_parts.js
    python3 blender/embed_parts.py

gltfpack cuantiza los vértices y los comprime con meshopt (-cc; el decodificador va en vendor/engine);
las UV quedan en coma flotante (-vtf) porque la app pone sus propios materiales. Si no existe el .q.glb (o es más antiguo que el .glb)
se incrusta el GLB original. La página sigue siendo un único archivo: funciona descargada en el
móvil y en GitHub Pages.
"""
import base64
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / 'Parametric Car 3D Studio (2).html'
PARTS = {'carPartsGlb': 'car_parts', 'detailPartsGlb': 'detail_parts', 'wheelPartsGlb': 'wheel_parts'}   # etiqueta de la página: archivo

src = HTML.read_text(encoding='utf-8')
for tag, name in PARTS.items():
    raw, packed = ROOT / 'blender' / f'{name}.glb', ROOT / 'blender' / f'{name}.q.glb'
    glb = packed if packed.exists() and packed.stat().st_mtime >= raw.stat().st_mtime else raw
    if glb is raw and packed.exists():
        print(f'Aviso: {packed.name} es más antiguo que {raw.name}; se incrusta el original sin cuantizar')
    data = base64.b64encode(glb.read_bytes()).decode('ascii')
    src, n = re.subn(rf'(<script id="{tag}" type="application/octet-stream">)[^<]*(</script>)',
                     lambda m: m.group(1) + data + m.group(2), src)
    if n != 1:
        raise SystemExit(f'No se encontró la etiqueta <script id="{tag}"> en la página')
    print(f'{glb.name}: {glb.stat().st_size} bytes -> {len(data)} caracteres base64 incrustados')
HTML.write_text(src, encoding='utf-8')
