"""Comprime blender/car_bodies.glb y lo incrusta en <script id="bodiesGlb"> de la página."""
import base64
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / 'Parametric Car 3D Studio (2).html'
subprocess.run(['node', 'blender/pack_parts.js', 'car_bodies'], cwd=ROOT, check=True)
data = base64.b64encode((ROOT / 'blender' / 'car_bodies.q.glb').read_bytes()).decode('ascii')
tag = f'<script id="bodiesGlb" type="application/octet-stream">{data}</script>'
src = HTML.read_text(encoding='utf-8')
out, n = re.subn(r'<script id="bodiesGlb" type="application/octet-stream">[^<]*</script>', lambda _: tag, src)
if n == 0:
    anchor = '<script id="carPartsGlb" type="application/octet-stream">'
    assert src.count(anchor) == 1
    out, n = src.replace(anchor, tag + '\n' + anchor), 1
assert n == 1
HTML.write_text(out, encoding='utf-8')
print('incrustados', len(data), 'caracteres')
