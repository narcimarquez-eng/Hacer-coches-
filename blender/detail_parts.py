"""Piezas de detalle modeladas en Blender: compresor V8, retrovisores y ópticas de los faros.

Uso (sin interfaz):
    blender -b --factory-startup --python blender/detail_parts.py
    node blender/pack_parts.js && python3 blender/embed_parts.py

Se exportan a detail_parts.glb, que la página carga después de car_parts.glb: si una pieza existe
en los dos archivos manda la de aquí. Mismas coordenadas y papeles de material que car_parts.py.
"""
import math
import os
import sys

import bpy
import bmesh  # después de bpy, que es quien lo aporta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import car_parts as cp  # noqa: E402
from car_parts import Geo, box, cyl, lathe, mesh, part, prism, rounded_poly, rrect, sphere, sweep, tube  # noqa: E402

OUT = os.path.join(HERE, 'detail_parts.glb')
TAU = 2 * math.pi


# --------------------------------------------------------------------------- utilidades
def smooth(ob, levels=0, bevel=0.0, segments=2, angle=35):
    """Acabado de pieza buena: subdivisión, bisel fino y normales ponderadas por el área de las caras."""
    ob.modifiers.clear()
    if levels:
        m = ob.modifiers.new('Subsurf', 'SUBSURF')
        m.levels = m.render_levels = levels
    if bevel:
        m = ob.modifiers.new('Bevel', 'BEVEL')
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, 'ANGLE', math.radians(angle)
        m.harden_normals = True
    if not levels:
        m = ob.modifiers.new('Split', 'EDGE_SPLIT')
        m.split_angle = math.radians(angle + 12)
    if bevel:
        ob.modifiers.new('Weighted', 'WEIGHTED_NORMAL').keep_sharp = True
    return ob


def hard(r, name, geo, role, bevel=0.0012, segments=2, angle=35):
    return smooth(mesh(r, name, geo, role), 0, bevel, segments, angle)


def cut(ob, *cutters):
    """Resta sólidos (booleana exacta) y los borra; va antes que el resto de modificadores."""
    for c in cutters:
        m = ob.modifiers.new('Cut', 'BOOLEAN')
        m.operation, m.solver, m.object = 'DIFFERENCE', 'EXACT', c
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = me
    for c in cutters:
        bpy.data.objects.remove(c)
    return ob


def loft(rings, cap0=True, cap1=True):
    m = len(rings[0])
    v = [p for ring in rings for p in ring]
    f = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j]
         for i in range(len(rings) - 1) for j in range(m)]
    if cap0:
        f.append(list(range(m - 1, -1, -1)))
    if cap1:
        f.append([(len(rings) - 1) * m + j for j in range(m)])
    return Geo(v, f)


def torus(R, r, c=(0, 0, 0), n=40, k=8, a0=0.0, a1=TAU):
    full = a1 - a0 > TAU - 1e-6
    steps = n if full else n + 1
    v = [((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))
         for a in [a0 + (a1 - a0) * i / n for i in range(steps)] for b in [TAU * j / k for j in range(k)]]
    f = [[i * k + j, ((i + 1) % steps) * k + j, ((i + 1) % steps) * k + (j + 1) % k, i * k + (j + 1) % k]
         for i in range(n) for j in range(k)]
    if not full:
        f += [list(range(k)), [n * k + j for j in range(k - 1, -1, -1)]]
    return Geo(v, f).move(*c)


def bolt(c, r=0.006, h=0.005, axis='z'):
    """Tornillo hexagonal con arandela, apoyado en c y saliendo hacia +axis."""
    g = cyl(r * 1.35, h * 0.3, 'z', (0, 0, h * 0.15), 16).merge(cyl(r, h, 'z', (0, 0, h * 0.75), 6))
    if axis == 'y':
        g.rot('x', -math.pi / 2)
    elif axis == 'x':
        g.rot('y', math.pi / 2)
    return g.move(*c)


# --------------------------------------------------------------------------- compresor V8
def lobes(k=1.0, n=14, r=0.078, dx=0.062):
    """Contorno de la carcasa de dos rotores (ocho tumbado con la cintura rellena)."""
    pts = [(dx + r * math.cos(a), r * math.sin(a)) for a in [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]]
    pts += [(-dx + r * math.cos(a), r * math.sin(a)) for a in [math.pi / 2 + math.pi * i / n for i in range(n + 1)]]
    return [(x * k, y * k) for x, y in pts]


def pulley(c, r, w, teeth):
    """Polea dentada con pestañas, cubo y aligeramientos."""
    prof = []
    for i in range(teeth):
        a = TAU * i / teeth
        for da, rr in ((-0.25, r - 0.0035), (-0.13, r), (0.13, r), (0.25, r - 0.0035)):
            b = a + da * TAU / teeth
            prof.append((rr * math.cos(b), rr * math.sin(b)))
    g = prism(prof, w * 0.8, 'xy', (0, 0, 0))
    for s in (-1, 1):
        g.merge(cyl(r + 0.005, w * 0.09, 'z', (0, 0, s * w * 0.44), 40))
    return g.move(*c)


def blower():
    r = part('blower_v8')
    cy = 0.158
    # Junta del recorte del capó y colector con las bocas de admisión
    hard(r, 'seal', prism(rrect(0.40, 0.52, 0.05, 6), 0.026, 'xz', (0, 0.012, 0)), 'rubber', 0.006, 3)
    man = loft([[(x, y, z) for x, z in rrect(w, d, 0.03, 5)] for y, w, d in
                ((0.018, 0.33, 0.45), (0.040, 0.31, 0.44), (0.058, 0.25, 0.41), (0.074, 0.25, 0.41), (0.076, 0.28, 0.43), (0.088, 0.28, 0.43))])
    hard(r, 'manifold', man, 'rally_dark', 0.0025, 2, 25)
    hard(r, 'manifold_bolts', Geo().merge(*[bolt((sx * 0.129, 0.088, z), 0.005, 0.005, 'y') for sx in (-1, 1) for z in (-0.19, -0.115, -0.04, 0.04, 0.115, 0.19)]), 'chrome', 0.0005, 1)
    # Carcasa fundida: aros de refuerzo en la misma pieza
    rings = []
    z = -0.185
    for i in range(9):
        for dz, k in ((0.0, 1.0), (0.010, 1.0), (0.013, 1.075), (0.021, 1.075), (0.024, 1.0)):
            rings.append([(x, cy + y, z + dz) for x, y in lobes(k)])
        z += 0.0405
    rings.append([(x, cy + y, 0.188) for x, y in lobes(1.0)])
    hard(r, 'case', loft(rings), 'alu', 0.0012, 2, 30)
    hard(r, 'case_rails', Geo().merge(*[box(0.018, 0.012, 0.372, (sx * 0.075, cy + sy * 0.078, 0.0)) for sx in (-1, 1) for sy in (-1, 1)]), 'alu', 0.003, 2)
    # Tapas con su corona de tornillos
    hard(r, 'plates', Geo().merge(*[prism(lobes(1.10), 0.014, 'xy', (0, cy, s * 0.194)) for s in (-1, 1)]), 'darkchrome', 0.003, 3)
    bolts = Geo()
    ring = lobes(1.02)
    for i in range(0, len(ring), 3):
        bolts.merge(bolt((ring[i][0], cy + ring[i][1], 0.201), 0.0048, 0.005))
        bolts.merge(bolt((0, 0, 0), 0.0048, 0.005).rot('y', math.pi).move(ring[i][0], cy + ring[i][1], -0.201))
    hard(r, 'plate_bolts', bolts, 'chrome', 0.0005, 1)
    # Tapa de engranajes, cubo del eje y rodamientos
    cover = loft([[(x * k, cy + y * k, z) for x, y in lobes(0.86)] for z, k in ((0.200, 1.0), (0.214, 1.0), (0.222, 0.93), (0.225, 0.80))])
    hard(r, 'gear_cover', cover, 'alu', 0.002, 2, 25)
    hard(r, 'snout', lathe([(0, 0.222), (0.036, 0.222), (0.034, 0.234), (0.024, 0.240), (0.024, 0.262), (0, 0.262)], 36, False).move(0, cy, 0), 'alu', 0.0015, 2)
    hard(r, 'bearings', Geo().merge(*[cyl(0.026, 0.012, 'z', (sx * 0.062, cy, -0.206), 28) for sx in (-1, 1)]), 'alu', 0.002, 2)
    # Transmisión: dos poleas, tensor y correa dentada
    zp, w, r1, r2, y1, y2 = 0.272, 0.046, 0.052, 0.036, cy, 0.030
    p1 = mesh(r, 'pulley', pulley((0, y1, zp), r1, w, 34), 'alu')
    holes = [mesh(r, f'h{i}', cyl(0.0095, 0.03, 'z', (0.032 * math.cos(TAU * i / 6), y1 + 0.032 * math.sin(TAU * i / 6), zp + w / 2), 18), 'alu') for i in range(6)]
    smooth(cut(p1, *holes), 0, 0.0006, 1, 30)
    hard(r, 'pulley_low', pulley((0, y2, zp), r2, w, 24), 'alu', 0.0006, 1)
    hard(r, 'pulley_nuts', bolt((0, y1, zp + w / 2), 0.012, 0.010).merge(bolt((0, y2, zp + w / 2), 0.010, 0.009)), 'chrome', 0.0008, 2)
    th = math.asin((r1 - r2) / (y1 - y2))
    path = [(r * math.cos(a), y + r * math.sin(a)) for r, y, a0, a1, n in
            ((r1 + 0.001, y1, -th, math.pi + th, 26), (r2 + 0.001, y2, math.pi + th, TAU - th, 20))
            for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
    m = len(path)
    nrm = [(math.cos(a), math.sin(a)) for a0, a1, n in ((-th, math.pi + th, 26), (math.pi + th, TAU - th, 20)) for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
    sec = [(0.0, -w * 0.38), (0.0045, -w * 0.38), (0.0045, w * 0.38), (0.0, w * 0.38)]
    v = [(p[0] + q[0] * d, p[1] + q[1] * d, zp + dz) for p, q in zip(path, nrm) for d, dz in sec]
    f = [[i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % m) * 4 + (j + 1) % 4, ((i + 1) % m) * 4 + j] for i in range(m) for j in range(4)]
    hard(r, 'belt', Geo(v, f), 'rubber', 0.0008, 1)
    # Base de la toma y toma de tres bocas: cuerpo macizo vaciado con booleanas
    hard(r, 'hat_base', prism(rrect(0.25, 0.32, 0.02, 5), 0.014, 'xz', (0, 0.247, 0)), 'darkchrome', 0.003, 2)
    prof = ((-0.165, 0.262, 0.028, 0.236), (-0.150, 0.258, 0.060, 0.262), (-0.08, 0.255, 0.098, 0.290), (0.02, 0.255, 0.116, 0.306), (0.12, 0.257, 0.114, 0.318), (0.186, 0.262, 0.104, 0.326), (0.200, 0.262, 0.104, 0.326))
    hat = mesh(r, 'hat', loft([[(x, y0 + h / 2 + y, z) for x, y in rrect(wd, h, min(0.030, h * 0.36), 6)] for z, y0, h, wd in prof]), 'alu')
    xs, yb = (-0.100, 0.0, 0.100), 0.314
    cut(hat, *[mesh(r, f'c{i}', cyl(0.041, 0.10, 'z', (x, yb, 0.175), 40), 'dark') for i, x in enumerate(xs)])
    smooth(hat, 0, 0.0035, 3, 30)
    hard(r, 'hat_back', Geo().merge(*[cyl(0.0405, 0.004, 'z', (x, yb, 0.130), 32) for x in xs]), 'dark', 0)
    hard(r, 'hat_rims', Geo().merge(*[torus(0.0425, 0.0042, (x, yb, 0.200), 44, 12) for x in xs]), 'chrome', 0, 1, 60)
    fly, screws = Geo(), Geo()
    for x in xs:
        fly.merge(cyl(0.0392, 0.0028, 'z', (0, 0, 0), 36).rot('x', -0.42).move(x, yb, 0.186))
        screws.merge(*[cyl(0.0028, 0.003, 'z', (dx, 0, 0.0035), 10).rot('x', -0.42).move(x, yb, 0.186) for dx in (-0.013, 0.013)])
    hard(r, 'butterflies', fly, 'red', 0.0006, 1)
    hard(r, 'shaft', cyl(0.0036, 0.352, 'x', (0, yb, 0.186), 14).merge(screws), 'chrome', 0.0004, 1)
    # Palanca del acelerador, tirante y muelle
    hard(r, 'lever', prism([(0.178, 0.306), (0.194, 0.306), (0.198, 0.322), (0.158, 0.352), (0.150, 0.344)], 0.004, 'zy', (0.176, 0, 0)), 'chrome', 0.0008, 1)
    spring = [(0.180 + 0.005 * math.cos(k * 0.7), 0.346 - 0.0006 * k + 0.005 * math.sin(k * 0.7), 0.152 - 0.0011 * k) for k in range(90)]
    smooth(mesh(r, 'spring', tube(spring, 0.0011, 5), 'steel'), 0, 0, 1, 60)
    # Rampas de inyección con toberas y latiguillos
    fuel, fit, line = Geo(), Geo(), Geo()
    for sx in (-1, 1):
        fuel.merge(cyl(0.0085, 0.22, 'z', (sx * 0.152, 0.276, 0.010), 18))
        for z in (-0.07, -0.015, 0.04, 0.095):
            fit.merge(cyl(0.0065, 0.018, 'x', (sx * 0.142, 0.276, z), 6), cyl(0.0045, 0.022, 'y', (sx * 0.152, 0.262, z), 10))
        for z in (-0.104, 0.124):
            fit.merge(cyl(0.0115, 0.014, 'z', (sx * 0.152, 0.276, z), 6))
        line.merge(tube(rounded_poly([(sx * 0.152, 0.276, -0.108), (sx * 0.152, 0.276, -0.165), (sx * 0.185, 0.17, -0.205), (sx * 0.165, 0.020, -0.215)], 0.05, 7), 0.0065, 12))
    hard(r, 'fuel_rails', fuel, 'red', 0.0015, 2)
    hard(r, 'fuel_fittings', fit, 'rally_brass', 0.0006, 1)
    smooth(mesh(r, 'fuel_lines', line, 'steel'), 0, 0, 1, 60)
    # Tornillería de la toma
    hard(r, 'hat_bolts', Geo().merge(*[bolt((sx * 0.117, 0.254, z), 0.0045, 0.0045, 'y') for sx in (-1, 1) for z in (-0.145, 0.145)]), 'chrome', 0.0005, 1)


# --------------------------------------------------------------------------- retrovisores (lado derecho; el cristal mira hacia -z)
class Shell:
    """Carcasa de retrovisor: contorno asimétrico que se cierra hacia delante en forma de gota."""
    N = 36

    def __init__(self, cx, cy, w, h, depth, z0=-0.050, taper=0.22, sweep_back=0.030, power=3.3):
        self.__dict__.update(cx=cx, cy=cy, w=w, h=h, depth=depth, z0=z0, taper=taper, back=sweep_back, power=power)

    def at(self, a, t, off=0.0):
        """a: ángulo del contorno; t: 0 en el borde trasero, 1 en la punta delantera."""
        c, s = math.cos(a), math.sin(a)
        e = 2 / self.power
        ux, uy = math.copysign(abs(c) ** e, c), math.copysign(abs(s) ** e, s)
        k = math.sqrt(max(0.0, 1 - t ** 2.3))
        hy = self.h / 2 * (1 - self.taper * (ux * 0.5 + 0.5))      # más bajo hacia fuera
        kx = 0.12 + 0.88 * k
        x = self.cx + (ux * self.w / 2 + off * c) * kx - 0.010 * t
        y = self.cy + (uy * hy + off * s) * max(k, 0.12) + 0.004 * t
        z = self.z0 + self.depth * t + off * t - self.back * (ux * kx * 0.5 + 0.5) ** 2 * t
        return (x, y, z)

    def ring(self, t, off=0.0, dz=0.0):
        return [(p[0], p[1], p[2] + dz) for p in (self.at(TAU * j / self.N, t, off) for j in range(self.N))]


def mirror_shell(r, sh, top_role, low_role, split):
    """Carcasa subdividida de una pieza: labio trasero, hueco del cristal y dos acabados.
    split: ángulo por debajo del horizonte donde cambia el color."""
    ts = (0.0, 0.05, 0.18, 0.36, 0.54, 0.70, 0.82)
    rings = [sh.ring(0, -0.0125, 0.020), sh.ring(0, -0.0115, 0.016), sh.ring(0, -0.0100, 0.0), sh.ring(0, -0.0085, -0.0024), sh.ring(0, -0.0020, -0.0024)] + [sh.ring(t) for t in ts]
    ob = mesh(r, 'housing', loft(rings, cap0=True, cap1=True), top_role)
    ob.data.materials.append(cp.MATS[low_role])
    ob.data.materials.append(cp.MATS['dark'])
    bm = bmesh.new()      # con el hueco del cristal, Blender puede orientar las caras hacia dentro
    bm.from_mesh(ob.data)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    # La punta se cierra con una rejilla abombada: con un polo central los reflejos hacen aguas
    bm.faces.ensure_lookup_table()
    tip = bm.faces[(len(rings) - 1) * sh.N + 1]
    rim = set(tip.verts)
    bm.verts.ensure_lookup_table()
    ring = [bm.verts[(len(rings) - 1) * sh.N + j] for j in range(sh.N)]
    side = sh.N // 12      # los lados cortos ocupan 6 aristas; arriba y abajo quedan 12
    edges = [bm.edges.get((ring[j], ring[j + 1])) for a in (side, side + sh.N // 2) for j in range(a, a + sh.N // 2 - 2 * side)]
    bmesh.ops.delete(bm, geom=[tip], context='FACES_ONLY')
    grid = bmesh.ops.grid_fill(bm, edges=edges, use_smooth=True)['faces']
    assert len(grid) == 72, 'la punta del retrovisor no se ha cerrado'
    inner = {v for q in grid for v in q.verts} - rim
    cx, cz = (sum(v.co[k] for v in rim) / len(rim) for k in (0, 2))
    rx, rz = (max(abs(v.co[k] - c) for v in rim) for k, c in ((0, cx), (2, cz)))
    for v in inner:
        q = min(1.0, max(abs((v.co.x - cx) / rx), abs((v.co.z - cz) / rz)) ** 2)
        v.co.y -= sh.depth * 0.13 * (1 - q)      # hacia delante
    bmesh.ops.recalc_face_normals(bm, faces=grid)
    if sum(q.normal.y for q in grid) > 0:
        bmesh.ops.reverse_faces(bm, faces=grid)
    bm.to_mesh(ob.data)
    bm.free()
    y_split = sh.at(math.asin(split), ts[-1])[1]
    m = sh.N
    for i, poly in enumerate(ob.data.polygons):
        ring_i, j = divmod(i, m)
        a = (j + 0.5) / m * TAU
        if i > (len(rings) - 1) * m:
            poly.material_index = int(poly.center.z < y_split)
        elif ring_i < 4 or i == (len(rings) - 1) * m:
            poly.material_index = 2
        elif i < (len(rings) - 1) * m and math.sin(a) < split:
            poly.material_index = 1
    smooth(ob, 1)
    return ob


def mirror_glass(r, sh, tilt_role='mirror'):
    """Cristal ligeramente abombado con su marco, hundido en la carcasa."""
    n = sh.N * 2
    out = [sh.at(TAU * j / n, 0, -0.0130) for j in range(n)]
    v, f = [], []
    levels = (1.0, 0.97, 0.75, 0.5, 0.25)
    for k in levels:
        for x, y, z in out:
            v.append((sh.cx + (x - sh.cx) * k, sh.cy + (y - sh.cy) * k, z + 0.0065 - 0.0010 * (1 - k * k)))
    for i in range(len(levels) - 1):
        f += [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n)]
    v.append((sh.cx, sh.cy, sh.z0 + 0.0055))
    f += [[4 * n + j, 4 * n + (j + 1) % n, 5 * n] for j in range(n)]
    ob = mesh(r, 'glass', Geo(v, [q[::-1] for q in f]), tilt_role, keep_winding=True)
    ob.modifiers.clear()
    # El cristal es una lámina abierta: la cara buena es la que mira a -z (en Blender, a +y)
    if sum(p.normal.y for p in ob.data.polygons) < 0:
        ob.data.flip_normals()
    return ob


def seam(r, sh, name, role, split, t0, t1, radius, off, a_side=0, n=22, flat=1.0):
    """Cordón que sigue la línea de cambio de color, por el lado exterior (a_side 0) y por delante."""
    a = math.asin(split)
    pts = [sh.at(a if a_side == 0 else math.pi - a, t0 + (t1 - t0) * i / n, off) for i in range(n + 1)]
    return smooth(mesh(r, name, sweep(pts, [(x * flat, y) for x, y in cp.circle(radius, 8)], up=(0, 1, 0)), role), 0, 0, 1, 60)


def foot(r, role, h=0.052, l=0.105):
    """Pie de la puerta: junta de goma y triángulo redondeado."""
    tri = lambda k: [(z * k, y * k) for z, y in ((-l * 0.52, -h * 0.5), (l * 0.52, -h * 0.5), (l * 0.40, -h * 0.05), (l * 0.02, h * 0.52), (-l * 0.38, h * 0.52))]
    hard(r, 'gasket', prism(tri(1.08), 0.006, 'zy', (0.001, -0.002, 0)), 'rubber', 0.002, 2)
    return hard(r, 'foot', prism(tri(1.0), 0.020, 'zy', (0.010, -0.002, 0)), role, 0.007, 4, 30)


def arm(r, name, pts, role, up=(0, 1, 0)):
    """Brazo de sección variable: pts = [(x, y, z, ancho, alto)], subdividido."""
    rings = []
    for x, y, z, w, h in pts:
        rings.append([(x, y + b, z + a) for a, b in rrect(w, h, min(w, h) * 0.42, 2)])
    return smooth(mesh(r, name, loft(rings), role), 1)


def mirrors():
    # Moderno: carcasa del color del coche con la base en negro y el intermitente en la junta
    r = part('mirror_standard')
    sh = Shell(0.186, 0.050, 0.196, 0.118, 0.098)
    foot(r, 'gloss')
    arm(r, 'arm', [(0.008, -0.004, 0.002, 0.074, 0.036), (0.030, -0.002, 0.002, 0.058, 0.026), (0.070, 0.002, 0.001, 0.050, 0.020), (0.105, 0.010, -0.006, 0.040, 0.020), (0.128, 0.022, -0.012, 0.030, 0.020)], 'gloss')
    mirror_shell(r, sh, 'paint', 'gloss', -0.42)
    mirror_glass(r, sh)
    seam(r, sh, 'indicator', 'amber', -0.37, 0.10, 0.80, 0.0017, 0.0)
    hard(r, 'puddle', cyl(0.009, 0.004, 'y', (0.165, -0.0045, -0.012), 20), 'chrome', 0.001, 1)
    hard(r, 'puddle_lens', cyl(0.006, 0.005, 'y', (0.165, -0.0048, -0.012), 16), 'glass', 0)

    # Deportivo: más bajo y afilado, dos brazos en lama y aleta superior
    r = part('mirror_sport')
    sh = Shell(0.188, 0.046, 0.190, 0.088, 0.112, taper=0.28, sweep_back=0.048, power=3.0)
    foot(r, 'carbon', 0.048, 0.110)
    arm(r, 'arm_low', [(0.008, -0.012, 0.004, 0.066, 0.012), (0.045, -0.010, 0.004, 0.050, 0.009), (0.095, 0.010, -0.008, 0.034, 0.009), (0.130, 0.028, -0.014, 0.026, 0.012)], 'carbon')
    arm(r, 'arm_top', [(0.008, 0.012, -0.002, 0.050, 0.012), (0.045, 0.028, -0.002, 0.040, 0.008), (0.090, 0.048, -0.010, 0.030, 0.008), (0.130, 0.054, -0.016, 0.024, 0.010)], 'carbon')
    mirror_shell(r, sh, 'paint', 'carbon', -0.30)
    mirror_glass(r, sh)
    seam(r, sh, 'indicator', 'amber', -0.26, 0.10, 0.80, 0.0015, 0.0)
    fin = [sh.at(math.pi / 2 + 0.75 - 1.5 * i / 12, 0.10, 0.001) for i in range(13)]
    hard(r, 'fin', sweep([(x, y - 0.0035, z) for x, y, z in fin], [(-0.012, 0.0), (0.012, 0.0), (0.009, 0.0025), (-0.012, 0.007)], up=(0, 1, 0)), 'carbon', 0.0008, 1)

    # Clásico cromado: cabeza de bala, rótula y pie ovalado
    r = part('mirror_classic')
    oval = [(0.036 * math.cos(TAU * i / 32), 0.021 * math.sin(TAU * i / 32)) for i in range(32)]
    hard(r, 'gasket', prism([(a * 1.1, b * 1.12) for a, b in oval], 0.004, 'zy', (0.0, -0.020, 0)), 'rubber', 0.001, 1)
    hard(r, 'base', loft([[(x, -0.020 + b * k, a * k) for a, b in oval] for x, k in ((0.001, 1.0), (0.006, 1.0), (0.011, 0.86), (0.015, 0.55), (0.017, 0.42))]), 'chrome', 0.001, 2, 25)
    hard(r, 'screws', Geo().merge(*[sphere(0.0045, (0.0105, -0.020, sz * 0.026), 12) for sz in (-1, 1)]), 'steel', 0)
    stalk = rounded_poly([(0.010, -0.020, 0.0), (0.062, -0.006, 0.0), (0.112, 0.060, 0.004)], 0.040, 9)
    smooth(mesh(r, 'stalk', tube(stalk, 0.0072, 16), 'chrome'), 0, 0, 1, 60)
    hard(r, 'joint', sphere(0.0125, (0.113, 0.062, 0.005), 22).merge(cyl(0.010, 0.006, 'y', (0.108, 0.050, 0.004), 20)), 'chrome', 0, 1, 60)
    head = lathe([(0.0, 0.052), (0.012, 0.0505), (0.026, 0.044), (0.041, 0.032), (0.053, 0.016), (0.0605, -0.002), (0.0635, -0.014), (0.0660, -0.0165),
                  (0.0668, -0.0195), (0.0655, -0.0225), (0.0625, -0.0225), (0.0605, -0.0190), (0.0605, -0.012), (0.0, -0.012)], 56, False).move(0.128, 0.100, 0.004)
    smooth(mesh(r, 'head', head, 'chrome'), 0, 0, 1, 50)
    glass = lathe([(0.0, -0.0195), (0.030, -0.0189), (0.0608, -0.0172), (0.0608, -0.013), (0.0, -0.013)], 56, False).move(0.128, 0.100, 0.004)
    smooth(mesh(r, 'glass', glass, 'mirror'), 0, 0, 1, 40)


# --------------------------------------------------------------------------- ópticas de los faros (cara hacia +z)
def projector(r, R, c=(0, 0, 0), detail=1.0, halo=True):
    """Módulo bi-LED de radio R: corona escalonada, lente asférica, pantalla de corte y guía de luz."""
    k = R / 0.04
    n = int(48 * detail)
    P = lambda prof: lathe([(a * k, b * k) for a, b in prof], n, False).move(*c)
    tag = f'{c[0]:.3f}'
    add = lambda name, g, role, ang=40: smooth(mesh(r, f'{name}_{tag}', g, role), 0, 0, 1, ang)
    # Bisel exterior satinado y embudo negro con escalones (evitan reflejos, como en un faro real)
    add('bezel', P([(0.0365, -0.002), (0.0375, 0.0015), (0.0395, 0.0022), (0.0410, 0.0008), (0.0410, -0.010), (0.0380, -0.012)]), 'darkchrome', 34)
    add('funnel', P([(0.0368, -0.002), (0.0350, -0.0055), (0.0338, -0.0055), (0.0325, -0.0095), (0.0313, -0.0095), (0.0300, -0.0135), (0.0288, -0.0135), (0.0275, -0.0175), (0.0262, -0.0180)]), 'dark', 12)
    # Aro que sujeta la lente, con tres grapas
    add('retainer', P([(0.0262, -0.020), (0.0265, -0.0125), (0.0252, -0.0108), (0.0232, -0.0112), (0.0228, -0.020)]), 'chrome', 34)
    clips = Geo().merge(*[box(0.0055 * k, 0.0030 * k, 0.0030 * k, (0.0255 * k, 0, -0.0108 * k)).rot('z', TAU * i / 3 + 0.5) for i in range(3)]).move(*c)
    if detail >= 0.8:
        hard(r, f'clips_{tag}', clips, 'chrome', 0.0005, 1)
    # Fondo: cuenco cromado, pantalla de corte y emisor
    add('bowl', P([(0.0228, -0.020), (0.0205, -0.027), (0.0150, -0.033), (0.0080, -0.036), (0.0, -0.037)]), 'chrome', 30)
    hard(r, f'cutoff_{tag}', prism([(-0.0200 * k, -0.0180 * k), (0.0200 * k, -0.0180 * k), (0.0215 * k, -0.0035 * k), (0.0035 * k, -0.0035 * k), (-0.0010 * k, 0.0005 * k), (-0.0215 * k, 0.0005 * k)], 0.0012 * k, 'xy').move(c[0], c[1], c[2] - 0.0245 * k), 'dark', 0)
    hard(r, f'emitter_{tag}', prism(rrect(0.030 * k, 0.0050 * k, 0.002 * k, 3), 0.002 * k, 'xy').move(c[0], c[1] + 0.0075 * k, c[2] - 0.0270 * k), 'light', 0)
    dome = [(0.0225 * math.sin(a), -0.0205 + 0.0170 * math.cos(a)) for a in [math.pi / 2 * i / 9 for i in range(10)]]
    add('lens', P(dome), 'glass', 80)
    if halo:
        # Guía de luz diurna: aro abierto por abajo
        add('halo', torus(0.0345 * k, 0.0017 * k, (c[0], c[1], c[2] - 0.0032 * k), n, 8, math.radians(-50), math.radians(230)), 'light', 80)


def lamps():
    projector(part('lamp_projector'), 0.04)

    # Reflector clásico facetado: 24 gajos por 5 anillos, cada faceta plana, con su lámpara halógena
    r = part('lamp_reflector')
    n, rad = 24, (0.014, 0.024, 0.034, 0.044, 0.0515, 0.0575)
    par = lambda q: -0.050 * (1 - (q / 0.0575) ** 2)
    v, f = [], []
    for i in range(len(rad) - 1):
        for j in range(n):
            tw = 0.5 * (i % 2)
            a0, a1 = TAU * (j + tw) / n, TAU * (j + 1 + tw) / n
            b = len(v)
            dz = -0.0011 * ((i + j) % 2)
            v += [(q * math.cos(a), q * math.sin(a), par(q) + dz) for q, a in ((rad[i], a0), (rad[i + 1], a0), (rad[i + 1], a1), (rad[i], a1))]
            f.append([b, b + 1, b + 2, b + 3])
    bowl = mesh(r, 'bowl', Geo(v, f), 'chrome', keep_winding=True)
    bowl.modifiers.clear()
    for p in bowl.data.polygons:
        p.use_smooth = False
    smooth(mesh(r, 'backing', lathe([(0.0, -0.053), (0.020, -0.050), (0.040, -0.030), (0.0585, -0.002)], 40, False), 'dark'), 0, 0, 1, 60)
    hard(r, 'rim', lathe([(0.0565, -0.003), (0.0575, 0.0030), (0.0600, 0.0042), (0.0622, 0.0025), (0.0625, -0.006), (0.0585, -0.008)], 56, False), 'chrome', 0.0005, 1, 40)
    hard(r, 'socket', lathe([(0.0, -0.040), (0.0085, -0.040), (0.0095, -0.043), (0.0135, -0.044), (0.0140, -0.052), (0.0, -0.052)], 28, False), 'steel', 0.0006, 1)
    smooth(mesh(r, 'bulb', lathe([(0.0070, -0.042), (0.0072, -0.024), (0.0066, -0.019), (0.0040, -0.0165), (0.0, -0.016)], 24, False), 'light'), 0, 0, 1, 70)
    smooth(mesh(r, 'cap', lathe([(0.0, -0.0100), (0.0060, -0.0106), (0.0092, -0.0130), (0.0098, -0.0200), (0.0090, -0.0200), (0.0084, -0.0140), (0.0, -0.0118)], 28, False), 'chrome'), 0, 0, 1, 45)
    hard(r, 'cap_legs', Geo().merge(*[box(0.0014, 0.0014, 0.026, (0.0093, 0, -0.0315)).rot('z', TAU * i / 3) for i in range(3)]), 'chrome', 0)
    # Cristal abombado con estrías verticales por dentro
    gl, gf, nx, na = [], [], 6, 56
    for i in range(nx + 1):
        q = 0.0572 * i / nx
        for j in range(na):
            a = TAU * j / na
            gl.append((q * math.cos(a), q * math.sin(a), 0.0025 + 0.0060 * (1 - (i / nx) ** 2)))
    for i in range(nx):
        gf += [[i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j] for j in range(na)]
    smooth(mesh(r, 'glass', Geo(gl, gf), 'lens'), 0, 0, 1, 80)
    flutes = Geo().merge(*[box(0.0007, 2 * math.sqrt(0.054 ** 2 - x * x), 0.0008, (x, 0, 0.0032 + 0.0050 * (1 - (x / 0.0572) ** 2) * 0.35)) for x in [0.009 * i for i in range(-5, 6)]])
    hard(r, 'flutes', flutes, 'glass', 0)

    # Módulo matricial de tres lentes sobre bandeja con aletas (0.165 x 0.044)
    r = part('lamp_matrix_pod')
    tray = mesh(r, 'tray', prism(rrect(0.168, 0.046, 0.009, 4), 0.022, 'xy', (0, 0, -0.014)), 'dark')
    xs = (-0.054, 0.0, 0.054)
    cut(tray, *[mesh(r, f'k{i}', cyl(0.0185, 0.05, 'z', (x, 0.001, 0), 36), 'dark') for i, x in enumerate(xs)])
    smooth(tray, 0, 0.0016, 2, 30)
    for x in xs:
        projector(r, 0.0185, (x, 0.001, -0.0015), 0.7, halo=False)
    hard(r, 'fins', Geo().merge(*[box(0.0012, 0.030, 0.010, (x0 + dx, 0.001, -0.0045)) for x0 in (-0.027, 0.027) for dx in (-0.0045, -0.0015, 0.0015, 0.0045)]), 'darkchrome', 0)
    hard(r, 'blade_bed', prism(rrect(0.156, 0.0052, 0.002, 3), 0.004, 'xy', (0, -0.0205, 0.0)), 'chrome', 0.0006, 1)
    hard(r, 'blade', prism(rrect(0.150, 0.0028, 0.0013, 3), 0.004, 'xy', (0, -0.0205, 0.0012)), 'light', 0)


def main():
    cp.MATS = cp.reset_scene()
    blower()
    mirrors()
    lamps()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    count = {}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            me = o.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            count[o.parent.name] = count.get(o.parent.name, 0) + len(me.loop_triangles)
    bpy.ops.export_scene.gltf(
        filepath=OUT, export_format='GLB', export_apply=True, export_yup=True,
        export_cameras=False, export_lights=False, export_extras=False, export_texcoords=True,
    )
    for k, n in count.items():
        print(f'{k}: {n} triángulos')


if __name__ == '__main__':
    main()
