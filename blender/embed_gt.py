"""Cuantiza e incrusta blender/modern_cars.glb (3 carrocerías 2026 en Blender 4.0) en <script id="gtFastbackGlb"> preservando shape keys.

Uso:
    blender -b --factory-startup --python blender/modern_cars.py
    python3 blender/embed_gt.py
"""
import base64
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / 'Parametric Car 3D Studio (2).html'
RAW = ROOT / 'blender' / 'modern_cars.glb'
PACKED = ROOT / 'blender' / 'modern_cars.q.glb'

if not RAW.exists():
    raise SystemExit(f'No existe {RAW}; ejecuta primero blender/modern_cars.py')

# Cuantizar con gltfpack del repositorio (mantiene nombres de nodo, materiales y los 5 morph targets)
node_script = (
    "const fs=require('fs'),gp=require('./vendor/gltfpack/library.js');"
    "(async()=>{"
    "const inp=new Uint8Array(fs.readFileSync('blender/modern_cars.glb'));"
    "let out=null;"
    "await gp.pack(['-i','in.glb','-o','out.glb','-kn','-km','-kv','-vtf','-cc'],{"
    "read:()=>inp,write:(_,d)=>{out=Buffer.from(d);}});"
    "if(!out||!out.length)process.exit(1);"
    "fs.writeFileSync('blender/modern_cars.q.glb',out);"
    "console.log('Packed',inp.length,'->',out.length,'bytes ('+(100-out.length/inp.length*100).toFixed(1)+'% ahorro)');"
    "})();"
)
res = subprocess.run(['node', '-e', node_script], cwd=ROOT, capture_output=True, text=True)
if res.returncode != 0 or not PACKED.exists():
    print('Aviso: falló gltfpack; se incrusta el original:', res.stderr)
    glb_path = RAW
else:
    print(res.stdout.strip())
    glb_path = PACKED

data = base64.b64encode(glb_path.read_bytes()).decode('ascii')
src = HTML.read_text(encoding='utf-8')
tag = f'<script id="gtFastbackGlb" type="application/octet-stream">{data}</script>'

if '<script id="gtFastbackGlb"' in src:
    out, n = re.subn(
        r'<script id="gtFastbackGlb" type="application/octet-stream">[^<]*</script>',
        lambda _: tag,
        src,
    )
    if n != 1:
        raise SystemExit('Se encontraron múltiples etiquetas gtFastbackGlb')
else:
    anchor = '<script id="carPartsGlb" type="application/octet-stream">'
    if anchor not in src:
        raise SystemExit('No se encontró <script id="carPartsGlb"> para insertar gtFastbackGlb')
    out = src.replace(anchor, tag + '\n' + anchor, 1)

HTML.write_text(out, encoding='utf-8')
print(f'{glb_path.name}: {glb_path.stat().st_size} bytes -> {len(data)} caracteres base64 incrustados')
