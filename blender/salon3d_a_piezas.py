"""Convierte un script de salon-3d (Python tipo Blender) en piezas del coche dentro de car_parts.glb.

Uso:
    python3 blender/salon3d_a_piezas.py [script.py ...]   (sin argumentos: todos los salon3d/*.py)
    node vendor/gltfpack/... (opcional, ver embed_parts.py)
    python3 blender/embed_parts.py

El script de salon-3d es el mismo que se pega en el Estudio Python de la app para ver las piezas.
Aquí se ejecuta con un 'bpy' de imitación que entiende lo que usa (cubo, cilindro, cono, esfera,
toro, from_pydata y materiales), sin necesitar Blender ni la app:

  - Cada objeto llamado '<pieza>__<trozo>' va a 'part_<pieza>'; los trozos del mismo material se
    juntan en una sola malla.
  - El nombre del material es el papel de la malla (paint, chrome, carbon...): la página de coches
    lo cambia por su material.
  - La lista PIEZAS del script da el desplazamiento en X de cada pieza en la vista previa, que se
    quita aquí para dejar la pieza en su origen de montaje.
  - Ejes: el script usa Z arriba y -Y hacia delante (como Blender y salon-3d); la página usa Y arriba
    y +Z delante. Se convierte (x, y, z) -> (x, z, -y), igual que hace salon-3d.

Las piezas con el mismo nombre que ya estén en car_parts.glb se sustituyen.
"""
import math
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'blender'))
from build_realistic_parts import Geo, merge_parts_into_glb, GLB_PATH  # noqa: E402

SCRIPTS_DIR = ROOT / 'salon3d'


# --------------------------------------------------------------------------- bpy de imitación
def _kw(kwargs, name, default):
    v = kwargs.get(name, default)
    return default if v is None else v


def _euler(rot):
    """Matriz de giro Euler XYZ de Blender (primero X, luego Y, luego Z en ejes globales)."""
    rx, ry, rz = (float(a) for a in rot)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    # R = Rz * Ry * Rx
    return [
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ]


class _Materials(list):
    pass


class _MeshData:
    def __init__(self, name='Mesh', verts=None, faces=None):
        self.name = name
        self.verts = list(verts or [])
        self.faces = list(faces or [])
        self.materials = _Materials()

    def from_pydata(self, vertices, edges, faces):
        self.verts = [tuple(float(c) for c in v) for v in vertices]
        self.faces = [list(f) for f in faces]


class _Object:
    def __init__(self, name, data, location=(0, 0, 0), rotation=(0, 0, 0)):
        self.name = name
        self.data = data
        self.location = tuple(location)
        self.rotation_euler = tuple(rotation)
        self.scale = (1.0, 1.0, 1.0)

    def world_verts(self):
        R = _euler(self.rotation_euler)
        sx, sy, sz = (float(s) for s in self.scale)
        lx, ly, lz = (float(c) for c in self.location)
        out = []
        for x, y, z in self.data.verts:
            x, y, z = x * sx, y * sy, z * sz
            out.append((R[0][0] * x + R[0][1] * y + R[0][2] * z + lx,
                        R[1][0] * x + R[1][1] * y + R[1][2] * z + ly,
                        R[2][0] * x + R[2][1] * y + R[2][2] * z + lz))
        return out


def _ring(r, z, n):
    return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)]


def _cylinder_geo(n, r1, r2, depth):
    v = _ring(r1, -depth / 2, n) + _ring(r2, depth / 2, n)
    f = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    f.append(list(range(n - 1, -1, -1)))
    f.append([n + k for k in range(n)])
    return v, f


def _sphere_geo(seg, rings, r):
    v = [(0.0, 0.0, -r)]
    for i in range(1, rings):
        t = -math.pi / 2 + math.pi * i / rings
        v += _ring(r * math.cos(t), r * math.sin(t), seg)
    v.append((0.0, 0.0, r))
    top = len(v) - 1
    f = [[0, 1 + (k + 1) % seg, 1 + k] for k in range(seg)]
    for i in range(rings - 2):
        for k in range(seg):
            k2 = (k + 1) % seg
            f.append([1 + i * seg + k, 1 + i * seg + k2, 1 + (i + 1) * seg + k2, 1 + (i + 1) * seg + k])
    last = 1 + (rings - 2) * seg
    f += [[last + k, last + (k + 1) % seg, top] for k in range(seg)]
    return v, f


def _torus_geo(R, r, nM, nm):
    v = []
    for i in range(nM):
        a = 2 * math.pi * i / nM
        for j in range(nm):
            b = 2 * math.pi * j / nm
            rr = R + r * math.cos(b)
            v.append((rr * math.cos(a), rr * math.sin(a), r * math.sin(b)))
    f = []
    for i in range(nM):
        for j in range(nm):
            i2, j2 = (i + 1) % nM, (j + 1) % nm
            f.append([i * nm + j, i2 * nm + j, i2 * nm + j2, i * nm + j2])
    return v, f


def make_fake_bpy():
    scene = []
    ctx = types.SimpleNamespace(active_object=None)

    def add(name, verts, faces, kw):
        obj = _Object(name, _MeshData(name, verts, faces), _kw(kw, 'location', (0, 0, 0)), _kw(kw, 'rotation', (0, 0, 0)))
        scene.append(obj)
        ctx.active_object = obj
        return {'FINISHED'}

    def cube_add(**kw):
        h = float(_kw(kw, 'size', 2.0)) / 2
        v = [(x * h, y * h, z * h) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        return add('Cube', v, f, kw)

    def cylinder_add(**kw):
        r = float(_kw(kw, 'radius', 1.0))
        return add('Cylinder', *_cylinder_geo(int(_kw(kw, 'vertices', 32)), r, r, float(_kw(kw, 'depth', 2.0))), kw)

    def cone_add(**kw):
        return add('Cone', *_cylinder_geo(int(_kw(kw, 'vertices', 32)), float(_kw(kw, 'radius1', 1.0)),
                                          float(_kw(kw, 'radius2', 0.0)), float(_kw(kw, 'depth', 2.0))), kw)

    def uv_sphere_add(**kw):
        return add('Sphere', *_sphere_geo(int(_kw(kw, 'segments', 32)), int(_kw(kw, 'ring_count', 16)), float(_kw(kw, 'radius', 1.0))), kw)

    def torus_add(**kw):
        return add('Torus', *_torus_geo(float(_kw(kw, 'major_radius', 1.0)), float(_kw(kw, 'minor_radius', 0.25)),
                                        int(_kw(kw, 'major_segments', 48)), int(_kw(kw, 'minor_segments', 12))), kw)

    def delete(**kw):
        scene.clear()
        ctx.active_object = None

    def noop(*a, **kw):
        return {'FINISHED'}

    class _Socket:
        def __init__(self):
            self.default_value = None

    class _Inputs(dict):
        def __missing__(self, key):
            s = self[key] = _Socket()
            return s

    class _Nodes:
        def __init__(self):
            self.bsdf = types.SimpleNamespace(inputs=_Inputs())

        def get(self, name):
            return self.bsdf

    def material_new(name='Material', **kw):
        return types.SimpleNamespace(name=name, use_nodes=False, node_tree=types.SimpleNamespace(nodes=_Nodes()))

    def link(obj):
        scene.append(obj)

    ops = types.SimpleNamespace(
        object=types.SimpleNamespace(select_all=noop, delete=delete, shade_smooth=noop),
        mesh=types.SimpleNamespace(primitive_cube_add=cube_add, primitive_cylinder_add=cylinder_add,
                                   primitive_cone_add=cone_add, primitive_uv_sphere_add=uv_sphere_add,
                                   primitive_torus_add=torus_add),
        render=types.SimpleNamespace(set_engine=noop, set_lighting=noop, set_ssao=noop),
    )
    data = types.SimpleNamespace(
        materials=types.SimpleNamespace(new=material_new),
        meshes=types.SimpleNamespace(new=lambda name='Mesh': _MeshData(name)),
        objects=types.SimpleNamespace(new=lambda name, mesh: _Object(name, mesh)),
    )
    ctx.collection = types.SimpleNamespace(objects=types.SimpleNamespace(link=link))
    bpy = types.ModuleType('bpy')
    bpy.ops, bpy.data, bpy.context = ops, data, ctx
    return bpy, scene


# --------------------------------------------------------------------------- conversión
def run_script(path):
    bpy, scene = make_fake_bpy()
    sys.modules['bpy'] = bpy
    ns = {'__name__': '__salon3d__'}
    exec(compile(pathlib.Path(path).read_text(encoding='utf-8'), str(path), 'exec'), ns)
    offsets = {p[0]: float(p[1]) for p in ns.get('PIEZAS', [])}
    return scene, offsets


def script_to_parts(path, smooth_deg=40.0):
    scene, offsets = run_script(path)
    parts = {}
    for obj in scene:
        if '__' not in obj.name:
            continue                                   # suelo y ayudas de la vista previa
        key, piece = obj.name.split('__', 1)
        if not obj.data.materials:
            raise SystemExit(f'{obj.name}: sin material (su nombre es el papel en el coche)')
        role = obj.data.materials[0].name
        ox = offsets.get(key, 0.0)
        verts = [(x - ox, z, -y) for x, y, z in obj.world_verts()]   # Z arriba -> Y arriba, -Y -> +Z
        geo = Geo(verts, obj.data.faces)
        groups = parts.setdefault(key, {})
        if role in groups:
            groups[role].merge(geo)              # una malla por papel: menos piezas que dibujar
        else:
            groups[role] = geo
    return {key: [(role, geo, role, smooth_deg, True) for role, geo in groups.items()]
            for key, groups in parts.items()}


def main():
    scripts = [pathlib.Path(a) for a in sys.argv[1:]] or sorted(SCRIPTS_DIR.glob('*.py'))
    parts = {}
    for script in scripts:
        print(f'== {script.name}')
        new = script_to_parts(script)
        repeated = set(new) & set(parts)
        if repeated:
            raise SystemExit(f'Piezas repetidas en varios scripts: {", ".join(sorted(repeated))}')
        parts.update(new)
    for key, items in parts.items():
        roles = sorted({it[2] for it in items})
        print(f'part_{key}: {len(items)} mallas, papeles {", ".join(roles)}')
    merge_parts_into_glb(GLB_PATH, parts)


if __name__ == '__main__':
    main()
