"""Cuatro carrocerías con carácter propio y cinco shape keys: compacto, berlina, todoterreno y clásico.

    blender -b --factory-startup --python blender/car_bodies.py   (o python con el módulo bpy)
    python3 blender/embed_bodies.py

Coordenadas de diseño = app (three.js): +X derecha, +Y arriba, +Z morro.

La chapa es una caja redondeada que se deforma con curvas (altura del capó, planta, perfil del costado…):
una sola superficie continua, sin tapas pegadas. Los pasos de rueda, las ventanillas y las ópticas se
recortan de verdad (booleanas) y el resto de piezas se proyecta sobre esa misma superficie.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'car_bodies.glb')
SHELL = 0.012
MATS = {}
MORPHS = ('length', 'width', 'roofLow', 'noseDrop', 'ducktail')


# ── Cálculo ──────────────────────────────────────────────────────────────────
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(x, a, b):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)
def bump(x, c, w): return math.exp(-((x - c) / w) ** 2)


def curve(*pts):
    """Curva monótona a trozos (PCHIP): pasa por los puntos sin ondular."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    s = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [s[0]] + [0.0 if s[i - 1] * s[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / s[i - 1] + (h[i] + 2 * h[i - 1]) / s[i])
                  for i in range(1, n - 1)] + [s[-1]]

    def f(x):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        i = next(k for k in range(n - 1) if x <= xs[k + 1])
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return (2*t3 - 3*t2 + 1) * ys[i] + (t3 - 2*t2 + t) * h[i] * m[i] + (3*t2 - 2*t3) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1]
    return f


def spread(a, b, n, ends=0.0):
    """n+1 valores de a a b; ends > 0 aprieta los extremos."""
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(lerp(a, b, lerp(t, 0.5 - 0.5 * math.cos(math.pi * t), ends)))
    return out


def rounded(poly, r, seg=5):
    """Polígono 2D con las esquinas redondeadas (r: número o uno por vértice)."""
    n, out = len(poly), []
    for i in range(n):
        p, a, b = (Vector(poly[k % n]) for k in (i, i - 1, i + 1))
        ri = r[i] if isinstance(r, (list, tuple)) else r
        da, db = a - p, b - p
        k = min(ri, da.length * 0.48, db.length * 0.48)
        if k < 1e-4:
            out.append(tuple(p)); continue
        p0, p1 = p + da.normalized() * k, p + db.normalized() * k
        for j in range(seg + 1):
            t = j / seg
            out.append(tuple(p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p1 * t * t))
    return out


def circle(cx, cy, r, n=28, ry=None): return [(cx + r * math.cos(2 * math.pi * i / n), cy + (ry or r) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def resample(pts, step, closed=False):
    pts = [Vector(p) for p in pts]
    if closed: pts = pts + [pts[0]]
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil((b - a).length / step))
        out += [a.lerp(b, i / n) for i in range(1, n + 1)]
    return out[:-1] if closed else out


def inside(p, poly):
    c, n = False, len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[i - 1]
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0: c = not c
    return c


# ── Mallas ───────────────────────────────────────────────────────────────────
class Mesh:
    def __init__(self): self.v, self.f = [], []

    def grid(self, rows, closed=False, flip=False):
        base, nc = len(self.v), len(rows[0])
        for r in rows: self.v += [tuple(p) for p in r]
        for i in range(len(rows) - 1):
            for j in range(nc if closed else nc - 1):
                a, b = base + i * nc + j, base + i * nc + (j + 1) % nc
                q = (a, b, b + nc, a + nc)
                self.f.append(q[::-1] if flip else q)
        return self

    def tube(self, pts, r, seg=8, closed=False, ry=None):
        pts = [Vector(p) for p in pts]
        n, rows = len(pts), []
        for i, p in enumerate(pts):
            a = pts[i - 1] if i or closed else p
            b = pts[(i + 1) % n] if i < n - 1 or closed else p
            t = (b - a).normalized()
            up = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((0, 0, 1))
            s = t.cross(up).normalized()
            u = s.cross(t)
            rows.append([p + s * (r * math.cos(2 * math.pi * k / seg)) + u * ((ry or r) * math.sin(2 * math.pi * k / seg)) for k in range(seg)])
        if closed: rows.append(rows[0])
        base = len(self.v)
        self.grid(rows, closed=True, flip=True)
        if not closed:
            self.f += [tuple(range(base, base + seg)), tuple(range(base + n * seg - 1, base + (n - 1) * seg - 1, -1))]
        return self

    def lathe(self, prof, c, axis='z', seg=28, sign=1):
        """prof: [(radio, avance)] alrededor de un eje que sale hacia +axis (o hacia −axis con sign=-1)."""
        rows = []
        for r, d in prof:
            row = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                p, q = r * math.cos(a), r * math.sin(a)
                row.append({'z': (c[0] + p, c[1] + q, c[2] + sign * d), 'x': (c[0] + sign * d, c[1] + q, c[2] + p), 'y': (c[0] + p, c[1] + sign * d, c[2] + q)}[axis])
            rows.append(row)
        return self.grid(rows, closed=True, flip=(axis != 'z') != (sign < 0))   # perfil de fuera y atrás hacia el centro

    def box(self, c, s, r=0.0, rot=None):
        """Caja con cantos vivos o matados (r)."""
        hx, hy, hz = (k / 2 for k in s)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * 2 * hx, v.co.y * 2 * hy, v.co.z * 2 * hz))
        if r: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, hx * .9, hy * .9, hz * .9), segments=2, profile=0.6, affect='EDGES')
        bm.verts.index_update()
        base = len(self.v)
        for v in bm.verts:
            p = v.co.copy()
            if rot:
                from mathutils import Euler
                p.rotate(Euler(rot))
            self.v.append((p.x + c[0], p.y + c[1], p.z + c[2]))
        self.f += [tuple(base + v.index for v in f.verts) for f in bm.faces]
        bm.free()
        return self

    def mirror(self):
        n = len(self.v)
        self.v += [(-x, y, z) for x, y, z in self.v]
        self.f += [tuple(i + n for i in reversed(f)) for f in self.f]
        return self


def to_blender(p): return (p[0], -p[2], p[1])


class Car:
    """Reúne las piezas de un coche: superficie de la chapa, de la cabina y objetos ya hechos."""

    def __init__(self, key, prefix, S):
        self.key, self.prefix, self.S = key, prefix, S
        self.root = bpy.data.objects.new(key, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.objs, self.rigid = [], set()
        self.lower = self.shell(self.body_fn, S['stations'](), 'lower')
        self.upper = self.shell(self.cab_fn, spread(-1, 1, 36, 0.55), 'upper')
        self.bvh = {k: self.make_bvh(getattr(self, k)) for k in ('lower', 'upper')}

    # Superficies: X, Y en 0..1 y Z en metros (chapa) o −1..1 (cabina)
    @staticmethod
    def round_box(X, Y, Z, z0, z1, rx, ry, rz, rb):
        ix = 1 - rx
        cx, cy, cz = min(X, ix), clamp(Y, rb, 1 - ry), clamp(Z, z0 + rz, z1 - rz)
        d = Vector(((X - cx) / rx, (Y - cy) / (ry if Y > cy else rb), (Z - cz) / rz))
        if d.length > 1e-9: d = d.normalized() * 1.0
        return cx + d.x * rx, cy + d.y * (ry if Y > cy else rb), cz + d.z * rz

    def body_fn(self, X, Y, Z):
        S = self.S
        zf, zr = S['zf'], S['zr']
        end = max(smooth(Z, zf - 0.75, zf - 0.05), smooth(-Z, -zr - 0.75, -zr - 0.05))
        rz = S['rzf'] if Z > 0 else S['rzr']
        rx = lerp(S['rx'], S['rxf'] if Z > 0 else S['rxr'], end)
        X, Y, Z = self.round_box(X, Y, Z, zr, zf, rx, S['ry'], rz, 0.07)
        hw = S['plan'](Z)
        sho, cen, sil = S['shoulder'](Z), S['center'](Z), S['sill'](Z)
        top = sho + (cen - sho) * (1 - abs(X) ** S.get('crown', 2.2)) + S.get('top_add', lambda x, z: 0)(X, Z)
        y = sil + Y * (top - sil)
        k = X ** 3                                     # el costado manda en el costado, no en el capó
        x = X * hw + k * S['side'](Y, Z) * (1 - 0.55 * end)
        for az in (S['af'], S['ar']):
            rho = math.hypot(Z - az, y - S['r'])
            x += k * S['flare'] * (1.0 if rho < S['arch'] else math.exp(-((rho - S['arch']) / S.get('flare_w', 0.13)) ** 2)) * smooth(1 - Y, 0.0, 0.3)
        z = Z
        if Z > 0:
            e = smooth(Z, zf - S.get('nose_len', 0.6), zf)
            z += e * (S['nose'](Y) - S['sweepf'] * X ** 2.2)
        else:
            e = smooth(-Z, -zr - S.get('tail_len', 0.6), -zr)
            z -= e * (S['tail'](Y) - S['sweepr'] * X ** 2.2)
        return Vector((x, y, z))

    def cab_fn(self, X, Y, Z):
        C = self.S['cab']
        ry = C['ry']
        X, Y, Z = self.round_box(X, Y, Z, -1, 1, C['rx'], ry, C['rz'], 0.02)
        t = (Z + 1) / 2
        h = Y * 1.14 - 0.14                            # empieza por debajo de la cintura
        hb = max(0.0, h)
        zb, zt = lerp(C['zb'][0], C['zb'][1], t), lerp(C['zt'][0], C['zt'][1], t)
        bow = C.get('bow_f', 0.10) if Z > 0 else C.get('bow_r', 0.10)
        z = lerp(zb, zt, h + bow * hb * (1 - hb) * 2)
        z += (-C['sweepf'] if Z > 0 else C['sweepr']) * X ** 2.2 * abs(Z) ** 3
        w = lerp(C['wb'](z), C['wt'], hb + C.get('barrel', -0.10) * hb * (1 - hb)) if h > 0 else C['wb'](z)
        belt = self.S['belt']
        roof = C['roof'](z)
        y = belt + h * (roof - belt) - C['crown'] * X ** 2.4 * smooth(hb, 0.5, 1)
        return Vector((X * w, y, z))

    def shell(self, fn, zs, name):
        """Media caja (x ≥ 0) con grosor: superficie exterior + interior cosidas por x = 0."""
        S = self.S
        z0, z1 = zs[0], zs[-1]
        xs = sorted(set([*spread(0, 0.72, 8), *spread(0.72, 1, 8)]))
        ys = S['ys'] if name == 'lower' else spread(0, 1, 16, 0.25)
        m = Mesh()
        side = [[fn(1, y, z) for z in zs] for y in ys]
        top = [[fn(x, 1, z) for z in zs] for x in xs]
        bot = [[fn(x, 0, z) for z in zs] for x in xs]
        front = [[fn(x, y, z1) for x in xs] for y in ys]
        rear = [[fn(x, y, z0) for x in xs] for y in ys]
        m.grid(side, flip=True).grid(top, flip=False).grid(bot, flip=True).grid(front).grid(rear, flip=True)
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in m.v]
        for f in m.f: bm.faces.new([vs[i] for i in f])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        c = Vector((0.4, S['belt'] * 0.6 if name == 'lower' else S['belt'] + 0.2, 0))
        f = max(bm.faces, key=lambda f: f.calc_center_median().x)
        if f.normal.x < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.normal_update()
        return bm

    def make_bvh(self, bm):
        """Superficie entera (dos mitades) con normales suaves para proyectar y sombrear."""
        full = bm.copy()
        geo = bmesh.ops.duplicate(full, geom=full.verts[:] + full.faces[:])
        nv = [g for g in geo['geom'] if isinstance(g, bmesh.types.BMVert)]
        nf = [g for g in geo['geom'] if isinstance(g, bmesh.types.BMFace)]
        for v in nv: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(full, faces=nf)
        bmesh.ops.remove_doubles(full, verts=full.verts, dist=2e-5)
        full.normal_update()
        full.verts.index_update()
        full.faces.ensure_lookup_table()
        tree = BVHTree.FromBMesh(full)
        faces = [[(v.co.copy(), v.normal.copy()) for v in f.verts] for f in full.faces]
        full.free()
        return tree, faces

    def normal_at(self, part, p):
        tree, faces = self.bvh[part]
        co, no, i, d = tree.find_nearest(p)
        if co is None: return None, 9
        from mathutils.interpolate import poly_3d_calc
        w = poly_3d_calc([q[0] for q in faces[i]], co)
        n = Vector((0, 0, 0))
        for k, q in zip(w, faces[i]): n += q[1] * k
        return (n.normalized() if n.length > 1e-6 else no), d

    def hit(self, axis, a, b, off=0.0, part='lower'):
        """Proyecta (a, b) sobre la chapa. axis: +z/−z (a=x, b=y), +x (a=z, b=y), +y (a=x, b=z)."""
        o, d = {'+z': ((a, b, 9), (0, 0, -1)), '-z': ((a, b, -9), (0, 0, 1)), '+x': ((9, b, a), (-1, 0, 0)), '+y': ((a, 9, b), (0, -1, 0))}[axis]
        r = self.bvh[part][0].ray_cast(Vector(o), Vector(d))
        if r[0] is None: return None
        n, _ = self.normal_at(part, r[0])
        return r[0] + n * off

    # ── Piezas sobre la superficie ───────────────────────────────────────────
    def project(self, axis, pts, off, part):
        out, last = [], None
        for p in pts:
            h = self.hit(axis, p[0], p[1], off, part)
            out.append(h)
        good = [i for i, h in enumerate(out) if h is not None]
        if not good: raise SystemExit(f'{self.key}: pieza fuera de la chapa {axis} {pts[0]}')
        for i, h in enumerate(out):
            if h is None: out[i] = out[min(good, key=lambda g: abs(g - i))].copy()
        return out

    def patch(self, axis, poly, off=0.002, part='lower', step=0.035, depth=0.0, bucket=0.0, m=None):
        """Lámina con el contorno poly pegada a la chapa. depth: canto hacia dentro. bucket: hundida esa distancia, con paredes."""
        m = m or Mesh()
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) < 0: poly = poly[::-1]
        ring = [tuple(p) for p in resample(poly, step, True)]
        n = len(ring)
        x0, x1 = min(p[0] for p in ring), max(p[0] for p in ring)
        y0, y1 = min(p[1] for p in ring), max(p[1] for p in ring)
        extra = []
        for i in range(1, max(2, int((x1 - x0) / step))):
            for j in range(1, max(2, int((y1 - y0) / step))):
                p = (x0 + (x1 - x0) * i / max(2, int((x1 - x0) / step)), y0 + (y1 - y0) * j / max(2, int((y1 - y0) / step)))
                if inside(p, ring) and min(math.dist(p, q) for q in ring) > step * 0.45: extra.append(p)
        vs, _, fs, *_ = delaunay_2d_cdt([Vector(p) for p in ring + extra], [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6)
        base = len(m.v)
        tops = self.project(axis, vs, off, part)
        dirv = {'+z': Vector((0, 0, -1)), '-z': Vector((0, 0, 1)), '+x': Vector((-1, 0, 0)), '+y': Vector((0, -1, 0))}[axis]
        m.v += [tuple(p + dirv * bucket) for p in tops]
        flip = axis in ('-z', '+x', '+y')
        m.f += [tuple(base + i for i in (reversed(f) if flip else f)) for f in fs]
        if depth or bucket:
            r = self.project(axis, ring, off, part)
            a = [p + dirv * bucket for p in r]
            b = [p + dirv * depth for p in r] if depth else r
            m.grid([a, b], closed=True, flip=not flip)
        return m

    def ribbon(self, axis, line, w, h, part='lower', closed=False, step=0.03, sink=0.004, m=None, off=0.0):
        """Junquillo de ancho w y altura h que sigue la chapa a lo largo de una línea 2D."""
        m = m or Mesh()
        pts = resample(line, step, closed)
        n, rows = len(pts), []
        for i, p in enumerate(pts):
            a = pts[i - 1] if i or closed else p
            b = pts[(i + 1) % n] if i < n - 1 or closed else p
            t = (b - a).normalized()
            s = Vector((-t.y, t.x))
            q = [p + s * (w * k) for k in (-0.5, -0.36, 0.36, 0.5)]
            hs = [-sink, h, h, -sink]
            rows.append([self.hit(axis, *q[k], hs[k] + off, part) for k in range(4)])
        rows = [r for r in rows if all(p is not None for p in r)]
        if closed: rows.append(rows[0])
        return m.grid(rows, flip=axis == '+z')

    # ── Booleanas ────────────────────────────────────────────────────────────
    def prism(self, axis, poly, a, b):
        """Prisma cerrado con sección poly entre las cotas a y b del eje."""
        m = Mesh()
        put = {'x': lambda p, k: (k, p[1], p[0]), 'z': lambda p, k: (p[0], p[1], k), 'y': lambda p, k: (p[0], k, p[1])}[axis]
        n = len(poly)
        m.v = [put(p, a) for p in poly] + [put(p, b) for p in poly]
        m.f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        return m

    @staticmethod
    def temp(m, name='tmp'):
        """Objeto de trabajo en coordenadas de la app, con las normales hacia fuera."""
        me = bpy.data.meshes.new(name)
        if isinstance(m, Mesh):
            me.from_pydata(m.v, [], m.f)
        else:
            m.to_mesh(me)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def solid(self, part):
        bm = getattr(self, part).copy()
        bm.verts.index_update()
        outer = bm.verts[:]
        faces = bm.faces[:]
        inner = {}
        for v in outer:
            n = v.normal.copy()
            if v.co.x < 1e-4: n.x = 0; n.normalize(); v.co.x = 0
            inner[v] = bm.verts.new(v.co - n * SHELL)
            if v.co.x < 1e-4: inner[v].co.x = 0
        edges = [e for e in bm.edges if len(e.link_faces) == 1]
        for f in faces: bm.faces.new([inner[v] for v in reversed(f.verts)])
        for e in edges:
            a, b = e.verts
            bm.faces.new((a, b, inner[b], inner[a]))
        ob = self.temp(bm, part)
        bm.free()
        return ob

    @staticmethod
    def boolean(ob, cutters, op='DIFFERENCE'):
        for c in cutters:
            mod = ob.modifiers.new('b', 'BOOLEAN')
            mod.operation, mod.object, mod.solver = op, c, 'EXACT'
            deps = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
            if not me.polygons:                         # chapa que se toca a sí misma: modo tolerante
                mod.use_self = True
                deps = bpy.context.evaluated_depsgraph_get()
                me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
            ob.modifiers.clear()
            ob.data = me
        return ob

    def panel(self, ob, role, name, part, keep=None, ratio=0.5):
        """Pasa media pieza recortada a objeto final: espejo, solo caras útiles y normales de la chapa original."""
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.x < 1e-4 for v in f.verts)], context='FACES')
        if keep: bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f)], context='FACES')
        geo = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])['geom']
        for g in geo:
            if isinstance(g, bmesh.types.BMVert): g.co.x = -g.co.x
        bmesh.ops.reverse_faces(bm, faces=[g for g in geo if isinstance(g, bmesh.types.BMFace)])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        if ratio < 1:                                   # menos triángulos: el sombreado no lo nota, usa las normales originales
            me = bpy.data.meshes.new('dec')
            bm.to_mesh(me)
            ob = bpy.data.objects.new('dec', me)
            bpy.context.scene.collection.objects.link(ob)
            mod = ob.modifiers.new('d', 'DECIMATE')
            mod.ratio, mod.use_symmetry, mod.symmetry_axis = ratio, True, 'X'
            low = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bm.clear()
            bm.from_mesh(low)
        m = Mesh()
        bm.verts.index_update()
        m.v = [tuple(v.co) for v in bm.verts]
        m.f = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        return self.add(name, m, role, shade=part, weld=0)

    def add(self, name, m, role, shade=None, angle=38, weld=2e-5, mirror=False, rigid=False):
        """Objeto final. shade: superficie de la que copia las normales; si no, suaves hasta el ángulo dado."""
        if mirror: m.mirror()
        me = bpy.data.meshes.new(name)
        me.from_pydata([to_blender(p) for p in m.v], [], m.f)
        me.validate()
        if weld:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
            bm.to_mesh(me)
            bm.free()
        for p in me.polygons: p.use_smooth = True
        if shade:
            cache, normals = {}, []
            for p in me.polygons:
                fn = Vector((p.normal.x, p.normal.z, -p.normal.y))
                for li in p.loop_indices:
                    vi = me.loops[li].vertex_index
                    if vi not in cache:
                        c = me.vertices[vi].co
                        cache[vi] = self.normal_at(shade, Vector((c.x, c.z, -c.y)))
                    n, d = cache[vi]
                    n = n if d < 0.003 and n.dot(fn) > 0.55 else fn
                    normals.append(to_blender(n))
            me.normals_split_custom_set(normals)
        else:
            me.set_sharp_from_angle(angle=math.radians(angle))
        ob = bpy.data.objects.new(f'{self.prefix}_{name}', me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        me.materials.append(MATS[role])
        self.objs.append(ob)
        if rigid: self.rigid.add(ob)
        return ob

    # ── Deformaciones en vivo ────────────────────────────────────────────────
    def deform(self, key, x, y, z):
        S = self.S
        ax, sg = abs(x), -1 if x < 0 else 1
        zf, zr, belt = S['zf'], S['zr'], S['belt']
        if key == 'length':
            return x, y, z + 0.14 * clamp(z / (S['af'] - S['arch'] - 0.04), -1, 1)
        if key == 'width':
            low = 1 - smooth(y, belt - 0.05, belt + 0.25)
            wheel = max(bump(z, S['af'], 0.8), bump(z, S['ar'], 0.8))
            return x + sg * 0.072 * low * smooth(ax, 0.22, 0.84) * (0.5 + 0.5 * wheel), y, z
        if key == 'roofLow':
            return x, y - S['low'] * smooth(y, belt + 0.02, S['peak']), z
        if key == 'noseDrop':
            k = smooth(z, S['af'] - 0.05, zf) * smooth(y, S['sill'](zf) + 0.02, belt - 0.05)
            return x, y - 0.055 * k, z + 0.045 * k
        k = smooth(-z, -zr - 0.5, -zr) * smooth(y, belt - 0.22, belt) * (1 - smooth(y, belt + 0.12, belt + 0.45))
        return x, y + 0.06 * k, z - 0.045 * k

    def shape_keys(self):
        for ob in self.objs:
            if not ob.data.vertices: raise SystemExit(f'{ob.name} está vacío')
            base = [(v.co.x, v.co.z, -v.co.y) for v in ob.data.vertices]
            ob.shape_key_add(name='Basis', from_mix=False)
            pivot = tuple(sum(p[i] for p in base) / len(base) for i in range(3))
            for key in MORPHS:
                sk = ob.shape_key_add(name=key, from_mix=False)
                if ob in self.rigid:
                    q = self.deform(key, *pivot)
                    d = [q[i] - pivot[i] for i in range(3)]
                    new = [(p[0] + d[0], p[1] + d[1], p[2] + d[2]) for p in base]
                else:
                    new = [self.deform(key, *p) for p in base]
                for i, p in enumerate(new): sk.data[i].co = to_blender(p)

    # ── Conjuntos comunes ────────────────────────────────────────────────────
    def arch_outline(self, az, grow=0.0):
        S = self.S
        R, r = S['arch'] + grow, S['r']
        if S.get('square'):                             # paso de rueda trapezoidal de 4x4
            pts = [(az - R * 1.10, r - 0.62), (az - R * 1.08, r + R * 0.18), (az - R * 0.62, r + R * 0.97), (az + R * 0.62, r + R * 0.97), (az + R * 1.08, r + R * 0.18), (az + R * 1.10, r - 0.62)]
            return rounded(pts, [0, 0.12, 0.16, 0.16, 0.12, 0], 6)
        return [(az - R, r - 0.6)] + [(az - R * math.cos(math.pi * i / 36), r + R * math.sin(math.pi * i / 36)) for i in range(37)] + [(az + R, r - 0.6)]

    def cab_uv(self, side, a, b):
        """Punto de la cabina en el plano de proyección: side 'x' (Z, h), 'z'/'-z' (X, h); h: 0 cintura, 1 techo."""
        Y = (b + 0.14) / 1.14
        p = self.cab_fn(1, Y, a) if side == 'x' else self.cab_fn(a, Y, 1 if side == 'z' else -1)
        return (p.z, p.y) if side == 'x' else (p.x, p.y)

    def build_shell(self, side_windows, ws, rw, holes=(), sunroof=None, roof_role='roof', frame='gloss'):
        S, C = self.S, self.S['cab']
        W = {'lower': [], 'upper': []}
        # Pasos de rueda
        wells = Mesh()
        for az in (S['af'], S['ar']):
            out = self.arch_outline(az)
            W['lower'].append(self.temp(self.prism('x', out, 0.42, 1.6)))
            line = [p for p in resample(out, 0.05) if p[1] > S['sill'](p[0]) + 0.012]
            lip = [self.hit('+x', p[0], max(p[1], S['sill'](p[0]) + 0.02), -0.012) or Vector((S['plan'](p[0]), p[1], p[0])) for p in line]
            lip = [Vector((q.x, p[1], p[0])) for q, p in zip(lip, line)]
            wells.grid([lip, [Vector((0.45, p.y, p.z)) for p in lip]], flip=False)
            base = len(wells.v)
            wells.v += [(0.45, p.y, p.z) for p in lip]
            wells.f.append(tuple(range(base, base + len(lip))))
        self.add('wheel_wells', wells, 'plastic', mirror=True, angle=50)
        # Hueco del habitáculo: la planta de la cabina, algo encogida
        n = 14
        ring = []
        for i in range(n + 1): ring.append((1, lerp(-0.97, 0.97, i / n)))
        plan = [self.cab_fn(1, 0.13, z) for _, z in ring]
        front = [self.cab_fn(x, 0.13, 1) for x in spread(1, 0, 8)]
        rear = [self.cab_fn(x, 0.13, -1) for x in spread(0, 1, 8)]
        loop = rear + plan + front
        cz = (C['zb'][0] + C['zb'][1]) / 2
        hole = [(max(0, p.x - 0.045), cz + (p.z - cz) * 0.955) for p in loop]
        hole[0], hole[-1] = (0 - 0.05, hole[0][1]), (0 - 0.05, hole[-1][1])
        W['lower'].append(self.temp(self.prism('y', hole, S['belt'] - 0.22, S['belt'] + 0.6)))
        tub = Mesh()
        inner = [(max(0.0, x), z) for x, z in hole]
        floor = S['floor']
        tub.grid([[(x, S['belt'] - 0.03, z) for x, z in inner], [(x * 0.985, floor, z) for x, z in inner]], flip=True)
        b = len(tub.v)
        tub.v += [(x * 0.985, floor, z) for x, z in inner]
        tub.f.append(tuple(range(b + len(inner) - 1, b - 1, -1)))
        self.add('cabin_tub', tub, 'dash', mirror=True)
        # Recortes de ópticas y tomas
        for axis, poly in holes:
            a, b_ = (0.3, 1.6) if axis == '+x' else (S['zf'] - 0.75, 4) if axis == '+z' else (-4, S['zr'] + 0.75)
            if axis != '+x': poly = [(x if x > 1e-3 else -0.05, y) for x, y in poly]
            W['lower'].append(self.temp(self.prism('x' if axis == '+x' else 'z', poly, a, b_)))
        body = self.boolean(self.solid('lower'), W['lower'])
        # Fuera la cara interior: solo se ven el exterior y los cantos de los recortes
        tree = self.bvh['lower'][0]
        self.panel(body, 'paint', 'body_paint', 'lower',
                   keep=lambda f: (lambda d: min(d) < 0.004 and max(d) < 0.03)([tree.find_nearest(v.co)[3] for v in f.verts] + [tree.find_nearest(f.calc_center_median())[3]]))
        # Cabina: ventanillas, parabrisas, luneta y techo
        seals, sides = Mesh(), Mesh()
        glass = []
        for i, (pts, rad) in enumerate(side_windows):
            poly = rounded([self.cab_uv('x', *p) for p in pts], rad)
            glass.append(('side_windows', self.prism('x', poly, 0.2, 1.4)))
            self.ribbon('+x', poly, 0.020, 0.005, 'upper', True, m=sides)
        for side, pts, rad, name, a, b_ in (('z', *ws, 'windshield', C['zt'][1] - 0.10, 4), ('-z', *rw, 'rear_glass', -4, C['zt'][0] + 0.10)):
            half = [self.cab_uv(side, *p) for p in pts]
            full = half + [(-x, y) for x, y in reversed(half)]
            full = [p for i, p in enumerate(full) if i == 0 or math.dist(p, full[i - 1]) > 1e-4]
            poly = rounded(full, rad)
            cut = [(x, y) for x, y in poly]
            glass.append((name, self.prism('z', cut, a, b_)))
            self.ribbon('+z' if side == 'z' else '-z', poly, 0.030, 0.004, 'upper', True, m=seals)
        if sunroof:
            poly = rounded([(x, z) for x, z in sunroof] + [(-x, z) for x, z in reversed(sunroof)], 0.06)
            glass.append(('panoramic_roof', self.prism('y', poly, S['peak'] - 0.12, 4)))
            self.ribbon('+y', poly, 0.022, 0.003, 'upper', True, m=seals)
        cut = [self.temp(m) for _, m in glass]
        tree2 = self.bvh['upper'][0]
        belt_y = S['belt'] - 0.10
        self.panel(self.boolean(self.solid('upper'), cut), roof_role, 'roof_frame', 'upper',
                   keep=lambda f: f.calc_center_median().y > belt_y and max(tree2.find_nearest(v.co)[3] for v in f.verts) < 0.03)
        groups = {}
        for (name, _), c in zip(glass, cut):
            g = self.boolean(self.solid('upper'), [c], 'INTERSECT')
            bm = groups.setdefault(name, bmesh.new())
            bm.from_mesh(g.data)
        for name, bm in groups.items():
            ob = self.temp(bm)
            self.panel(ob, 'glass', name, 'upper', keep=lambda f: all(tree2.find_nearest(v.co)[3] < 0.004 for v in f.verts))
        self.add('window_seals', seals, 'gloss')
        self.add('window_frames', sides, frame, mirror=True)

    def gaps(self, lines, name='panel_gaps'):
        m = Mesh()
        for axis, pts, *c in lines: self.ribbon(axis, pts, 0.007, 0.0012, 'lower', bool(c), sink=0.002, m=m)
        self.add(name, m, 'panel_gap')

    def lamp_projector(self, m_ring, m_lens, m_light, axis, x, y, r, off=-0.03, part='lower'):
        """Proyector: aro, lente abombada y luz detrás."""
        p = self.hit(axis, x, y, 0, part)
        s = 1 if axis == '+z' else -1
        c = (x, y, p.z + s * off)
        m_ring.lathe([(r * 1.0, -0.03), (r * 1.22, 0.0), (r * 1.16, 0.010), (r * 1.0, 0.004)], c, 'z', 24, s)
        m_light.lathe([(r * 0.98, 0.0), (r * 0.9, 0.006), (r * 0.6, 0.014), (0.0005, 0.018)], c, 'z', 24, s)

    def plate(self, y, tilt=0.0, z=None, x=0.0):
        z = z or self.hit('-z', 0, y).z - 0.010
        me = bpy.data.meshes.new('plate')
        w, h = 0.26, 0.055
        vs = [(x + w, y - h, z + tilt), (x - w, y - h, z + tilt), (x - w, y + h, z - tilt), (x + w, y + h, z - tilt)]
        me.from_pydata([to_blender(p) for p in vs], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for li, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = c
        ob = bpy.data.objects.new(f'{self.prefix}_plate', me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        me.materials.append(MATS['plate'])
        self.objs.append(ob); self.rigid.add(ob)
        m = Mesh().box((x, y, z + 0.007), (0.55, 0.135, 0.010), 0.004)
        self.add('plate_frame', m, 'dark', rigid=True)

    def mirrors(self, z, y, role='paint', size=1.0, stalk=0.10):
        """Retrovisor: carcasa redondeada, espejo y brazo desde la puerta."""
        p = self.hit('+x', z, y) or self.hit('+x', z, y - 0.05)
        shell, arm, glass, lamp = Mesh(), Mesh(), Mesh(), Mesh()
        cx, cy = p.x + stalk + 0.055 * size, y + 0.045
        rows = []
        for i, (f, d) in enumerate([(0.0, 0.062), (0.55, 0.056), (0.84, 0.036), (0.98, 0.006), (1.0, -0.03), (0.95, -0.040)]):
            rows.append([(cx + a * f * 0.105 * size, cy + b * f * 0.066 * size, z + d * size - 0.035 * a * f) for a, b in
                         [(math.copysign(abs(math.cos(t)) ** 0.62, math.cos(t)), math.copysign(abs(math.sin(t)) ** 0.62, math.sin(t))) for t in [2 * math.pi * k / 24 for k in range(24)]]])
        shell.grid(rows, closed=True, flip=True)
        inner = rows[-1]
        b = len(glass.v)
        glass.v += [(x, y_, z_ + 0.004) for x, y_, z_ in inner]
        glass.f.append(tuple(range(b + 23, b - 1, -1)))
        arm.tube([(p.x - 0.02, y - 0.015, z + 0.02), (p.x + stalk * 0.5, y - 0.005, z + 0.012), (cx - 0.02, cy - 0.045, z)], 0.017, 8, ry=0.011)
        lamp.tube([(cx + a * 0.105 * size, cy - 0.004, z + 0.02 - 0.03 * a + (0.030 * (1 - a))) for a in (0.35, 0.6, 0.8, 0.94)], 0.0045, 6)
        for nm, m, r in (('mirror_shell', shell, role), ('mirror_glass', glass, 'mirror'), ('mirror_arm', arm, 'gloss'), ('mirror_lamp', lamp, 'amber')):
            ob = self.add(nm, m, r, mirror=True, angle=60)

    def handles(self, zs, y, role='paint', w=0.20):
        m, cup = Mesh(), Mesh()
        for z in zs:
            p = [self.hit('+x', z + w * (t - 0.5), y, o) for t, o in ((0, 0.0), (0.12, 0.022), (0.5, 0.028), (0.88, 0.022), (1, 0.0))]
            m.tube(p, 0.008, 8, ry=0.013)
            self.patch('+x', rounded([(z - w * .33, y - .022), (z + w * .33, y - .022), (z + w * .33, y + .022), (z - w * .33, y + .022)], 0.018), 0.0012, m=cup)
        self.add('handle_cups', cup, 'dark', mirror=True)
        self.add('door_handles', m, role, mirror=True, angle=60)

    def exhaust(self, spots, role='chrome'):
        tip, bore = Mesh(), Mesh()
        for x, y, r, z in spots:
            tip.lathe([(r, -0.16), (r, 0.008), (r * 0.93, 0.014), (r * 0.86, 0.008), (r * 0.86, -0.10)], (x, y, z), 'z', 22, -1)
            bore.lathe([(r * 0.87, -0.06), (0.0005, -0.06)], (x, y, z), 'z', 22, -1)
        self.add('exhaust_tips', tip, role, mirror=True, angle=50)
        self.add('exhaust_bores', bore, 'dark', mirror=True)

    def badge(self, axis, y, r=0.034, x=0.0):
        p = self.hit(axis, x, y, 0.002)
        s = 1 if axis == '+z' else -1
        self.add('badge_' + ('f' if s > 0 else 'r'), Mesh().lathe([(r, -0.004), (r, 0.006), (r * .8, 0.007), (r * .74, 0.002), (r * .3, 0.003), (r * .22, 0.007), (0.0005, 0.007)], (x, y, p.z), 'z', 24, s), 'chrome', rigid=True)


ROLES = ('paint roof glass gloss dark plastic textured carbon chrome darkchrome alu light light_red amber lens mirror rubber leather dash plate panel_gap red reflector steel').split()


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ROLES: MATS[name] = bpy.data.materials.new(name)


def stations(S):
    """Cortes a lo largo: más juntos en los pasos de rueda y en los extremos."""
    zr, zf, ar, af, R = S['zr'], S['zf'], S['ar'], S['af'], S['arch'] + 0.05
    er, ef = min(0.30, (ar - R - zr) * 0.7), min(0.30, (zf - af - R) * 0.7)       # con voladizos cortos, sin pisarse
    a = spread(zr, zr + er, 9)[:-1] + spread(zr + er, ar - R, 4)[:-1] + spread(ar - R, ar + R, 20)[:-1] + spread(ar + R, af - R, 20)[:-1]
    return a + spread(af - R, af + R, 20)[:-1] + spread(af + R, zf - ef, 4)[:-1] + spread(zf - ef, zf, 9)


# ── Piezas de óptica compartidas ─────────────────────────────────────────────
class Lamp:
    """Óptica encastrada: hueco en la chapa, fondo oscuro y tulipa enrasada."""
    def __init__(self): self.items = []
    def add(self, axis, poly, depth=0.07, lens=True, role='dark'):
        self.items.append((axis, poly, depth, lens, role)); return self
    def holes(self): return [(a, p) for a, p, *_ in self.items]
    def build(self, car, tag, lens_role='lens', rim=None):
        buckets, lens, ring = {}, Mesh(), Mesh()
        for axis, poly, depth, has, role in self.items:
            center = min(p[0] for p in poly) < 1e-3 and axis != '+x'
            m = buckets.setdefault((role, center), Mesh())
            car.patch(axis, poly, -0.002, bucket=depth, m=m)
            if has: car.patch(axis, poly, -0.0015, m=lens)
            if rim: car.ribbon(axis, poly, 0.012, 0.003, closed=True, m=ring)
        for i, ((role, _), m) in enumerate(buckets.items()): car.add(f'{tag}_bucket{i or ""}', m, role, mirror=True, angle=45)
        if lens.v: car.add('rear_lens' if tag == 'tail' else tag + '_lens', lens, lens_role, mirror=True)
        if rim: car.add(tag + '_rim', ring, rim, mirror=True)


def strip(car, m, axis, pts, r, off=-0.02, ry=None, step=0.03, seg=6, part='lower'):
    """Tubo que sigue la chapa: guías LED, molduras, paragolpes cromados."""
    p = [car.hit(axis, *q, off, part) for q in resample(pts, step)]
    m.tube([q for q in p if q is not None], r, seg, ry=ry)
    return m


def bars(car, axis, x0, x1, ys, m, r=0.006, off=-0.015, ry=None):
    for y in ys: strip(car, m, axis, [(x0, y), (x1, y)], r, off, ry)


def side_strip(car, name, role, pts, w, h, **k):
    car.add(name, car.ribbon('+x', pts, w, h, **k), role, mirror=True)


def wheel_trim(car, w=0.045, h=0.012, role='textured'):
    """Aletín de plástico alrededor del paso de rueda."""
    m = Mesh()
    for az in (car.S['af'], car.S['ar']):
        pts = [p for p in resample(car.arch_outline(az, w * 0.42), 0.03) if p[1] > car.S['sill'](p[0]) + 0.02]
        car.ribbon('+x', pts, w, h, m=m)
    car.add('arch_trim', m, role, mirror=True)


# ── 1. Compacto deportivo: ojos redondos, caderas anchas y zaga corta ────────
def compact():
    belt = 0.93
    S = dict(zf=2.02, zr=-2.00, af=1.29, ar=-1.29, r=0.335, arch=0.378, belt=belt, peak=1.43, floor=0.30, low=0.07,
             rx=0.16, rxf=0.46, rxr=0.34, ry=0.17, rzf=0.30, rzr=0.17, flare=0.034, flare_w=0.16,
             plan=curve((-2.0, .80), (-1.45, .885), (-1.1, .885), (-0.3, .845), (0.4, .845), (1.25, .872), (1.6, .85), (2.02, .80)),
             shoulder=curve((-2.0, .97), (-1.3, .985), (-0.6, .945), (0.6, .905), (1.25, .875), (1.7, .80), (2.02, .72)),
             center=curve((-2.0, .98), (0.6, .98), (1.0, .955), (1.4, .905), (1.75, .84), (2.02, .76)),
             sill=curve((-2.0, .27), (-1.6, .21), (-0.8, .185), (1.0, .185), (1.7, .19), (2.02, .22)),
             nose=curve((0, -.05), (.18, .0), (.42, .02), (.62, .0), (.85, -.05), (1, -.12)),
             tail=curve((0, -.03), (.2, .005), (.45, .02), (.62, -.005), (.8, -.03), (1, -.05)),
             sweepf=.26, sweepr=.17,
             cab=dict(zb=(-1.90, 0.98), zt=(-1.62, 0.02), wb=curve((-1.9, .735), (-1.2, .785), (0.3, .785), (1.0, .74)), wt=.585,
                      roof=curve((-1.8, 1.375), (-0.9, 1.425), (-0.2, 1.435), (0.4, 1.40)), rx=.24, ry=.20, rz=.17, crown=.05, sweepf=.20, sweepr=.10, bow_f=.09, bow_r=.05))
    body = curve((0, -.055), (.12, -.022), (.30, -.018), (.42, -.004), (.58, .012), (.70, .014), (.80, .004), (1, -.03))
    S['side'] = lambda Y, z: body(Y) + 0.012 * math.exp(-abs(Y - (.70 + .03 * z)) / .035) * smooth(-z, -1.1, 0.2) - 0.020 * bump(Y, .24, .10) * bump(z, 0, .75)
    S['ys'] = spread(0, .55, 13) + spread(.58, .86, 12) + spread(.89, 1, 4)
    S['stations'] = lambda: stations(S)
    car = Car('compact_rs', 'cmp', S)

    eye = circle(.600, .655, .108, 32, ry=.092)
    head = Lamp().add('+z', eye, .075)
    grille = Lamp().add('+z', rounded([(0, .685), (0, .615), (.455, .615), (.478, .668), (.455, .685)], [0, 0, .03, .03, .02]), .045, False)
    mouth = Lamp().add('+z', rounded([(0, .495), (0, .275), (.40, .275), (.50, .495)], [0, 0, .05, .06]), .07, False)
    vents = Lamp().add('+z', rounded([(.585, .275), (.70, .295), (.735, .455), (.575, .50)], .035), .06, False)
    tail = Lamp().add('-z', rounded([(.52, .775), (.73, .795), (.745, .60), (.665, .585), (.655, .70), (.52, .70)], .022), .05)
    lamps = (head, grille, mouth, vents, tail)
    side = [([(-.60, .04), (.93, .04), (.42, .90), (-.50, .90)], [.06, .03, .10, .10])]
    car.build_shell(side, ([(0, .06), (.86, .06), (.90, .92), (0, .92)], .05), ([(0, .14), (.80, .16), (.80, .84), (0, .84)], .07),
                    [h for l in lamps for h in l.holes()])
    head.build(car, 'headlamp', rim='gloss'); tail.build(car, 'tail', lens_role='lens'); grille.build(car, 'grille'); mouth.build(car, 'mouth'); vents.build(car, 'vents')
    car.objs[-1].name
    led, ring, mesh, red, accent = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
    # Ojo: anillo de luz diurna y proyector
    p = [car.hit('+z', x, y, -.016) for x, y in circle(.600, .655, .088, 32, ry=.073)]
    led.tube(p, .0075, 6, closed=True)
    car.lamp_projector(ring, None, led, '+z', .600, .655, .038, -.035)
    for y in (.633, .650, .667): strip(car, mesh, '+z', [(0, y), (.45, y)], .003, -.016)
    for y in (.315, .355, .395, .435, .47): strip(car, mesh, '+z', [(0, y), (.41 + (y - .315) * .4, y)], .0045, -.02, ry=.007)
    for x0 in (.60,): strip(car, accent, '+z', [(x0, .285), (.70, .305), (.72, .44)], .006, -.012)
    strip(car, accent, '+z', [(0, .262), (.44, .262), (.545, .30)], .007, .004)
    strip(car, red, '-z', [(.54, .737), (.695, .745), (.703, .625)], .013, -.016)
    strip(car, red, '-z', [(0, .737), (.50, .737)], .005, .002)
    car.add('head_led', led, 'light', mirror=True, angle=60)
    car.add('head_rings', ring, 'darkchrome', mirror=True, angle=60)
    car.add('grille_bars', mesh, 'gloss', mirror=True, angle=60)
    car.add('accents', accent, 'red', mirror=True, angle=60)
    car.add('tail_led', red, 'light_red', mirror=True, angle=60)
    # Bajos: labio, taloneras, difusor y aletines
    lip, dif = Mesh(), Mesh()
    strip(car, lip, '+z', [(0, .225), (.60, .225), (.72, .26)], .016, .012, ry=.034)
    car.add('front_lip', lip, 'gloss', mirror=True, angle=60)
    side_strip(car, 'sills', 'gloss', [(-.90, .225), (.90, .225)], .055, .022)
    wheel_trim(car, .030, .008, 'gloss')
    car.patch('-z', rounded([(0, .455), (0, .325), (.60, .325), (.68, .385), (.56, .455)], [0, 0, .03, .03, .04]), .004, m=dif)
    for x in (.055, .335, .47):
        q = car.hit('-z', x, .37)
        dif.box((x, .375, q.z - .008), (.012, .105, .050), .003)
    car.add('diffuser', dif, 'gloss', mirror=True)
    z = car.hit('-z', .2, .385).z
    car.exhaust([(.155, .385, .042, z - .020), (.250, .385, .042, z - .018)], 'darkchrome')
    # Alerón de techo
    sp = Mesh()
    rows = []
    for x in spread(0, .53, 10):
        q = car.cab_fn(x / .585, 1, -.80)
        y = q.y - .003
        rows.append([(x, y + .004, -1.42), (x, y + .012, -1.60), (x, y - .002, -1.80 + .10 * (x / .53) ** 2.5), (x, y - .016, -1.80 + .10 * (x / .53) ** 2.5), (x, y - .030, -1.66), (x, y - .045, -1.50)])
    sp.grid(rows, flip=True)
    b = len(sp.v); sp.v += list(rows[-1]); sp.f.append(tuple(range(b, b + 6)))
    car.add('roof_spoiler', sp, 'gloss', mirror=True, angle=50)
    car.gaps([('+x', [(-.62, .93), (-.62, .30), (-.56, .235), (.62, .235), (.80, .34), (.83, .60), (.80, .90)]),
              ('+z', [(-.70, .765), (-.40, .735), (0, .725), (.40, .735), (.70, .765)]),
              ('-z', [(-.72, .56), (-.60, .50), (.60, .50), (.72, .56)])])
    fuel = Mesh(); car.ribbon('+x', circle(-1.30, .855, .062, 20), .006, .0012, closed=True, sink=.002, m=fuel)
    car.add('fuel_flap', fuel, 'panel_gap')
    car.mirrors(.60, .955, 'gloss')
    car.handles((-.44,), .80)
    car.badge('+z', .725, .030); car.badge('-z', .80, .034)
    car.plate(.60)
    return car


# ── 2. Berlina: morro vertical, tres volúmenes y línea de carácter afilada ───
def sedan():
    belt = 0.94
    S = dict(zf=2.44, zr=-2.42, af=1.47, ar=-1.47, r=0.355, arch=0.398, belt=belt, peak=1.452, floor=0.30, low=0.065,
             rx=0.13, rxf=0.30, rxr=0.26, ry=0.13, rzf=0.17, rzr=0.15, flare=0.022, flare_w=0.14,
             plan=curve((-2.42, .85), (-1.5, .915), (-0.4, .895), (0.6, .895), (1.47, .91), (2.1, .885), (2.44, .85)),
             shoulder=curve((-2.42, 1.00), (-1.5, .985), (0, .955), (1.0, .93), (1.8, .885), (2.44, .82)),
             center=curve((-2.42, 1.045), (-1.7, 1.045), (0, 1.0), (1.0, 1.0), (1.6, .965), (2.1, .92), (2.44, .865)),
             sill=curve((-2.42, .30), (-1.9, .23), (-1.0, .20), (1.0, .20), (1.9, .205), (2.44, .23)),
             nose=curve((0, -.05), (.15, .0), (.4, .012), (.65, .015), (.86, .0), (1, -.05)),
             tail=curve((0, -.03), (.2, .0), (.45, .005), (.70, .0), (.82, .02), (.93, .035), (1, .02)),
             sweepf=.20, sweepr=.13,
             top_add=lambda x, z: .012 * smooth(z, .9, 1.3) * (math.exp(-abs(x - .52) / .05) - .3 * bump(x, .25, .2)),
             cab=dict(zb=(-1.93, 1.08), zt=(-1.12, .14), wb=curve((-1.93, .72), (-1.0, .80), (0.3, .81), (1.06, .77)), wt=.625,
                      roof=curve((-1.5, 1.385), (-0.9, 1.435), (-0.35, 1.452), (0.3, 1.42)), rx=.17, ry=.19, rz=.13, crown=.045, sweepf=.17, sweepr=.12, bow_f=.09, bow_r=.13))
    body = curve((0, -.055), (.10, -.02), (.28, -.022), (.36, -.008), (.55, .004), (.74, .012), (.80, .010), (.88, -.012), (1, -.045))
    S['side'] = lambda Y, z: body(Y) + 0.016 * math.exp(-abs(Y - (.79 - .014 * z)) / .030) - 0.013 * bump(Y, .66, .07) * bump(z, 0, 1.3) + 0.010 * math.exp(-abs(Y - .20 - .03 * z) / .03) * bump(z, 0, .8)
    S['ys'] = spread(0, .32, 9) + spread(.35, .66, 7) + spread(.69, .90, 13) + spread(.92, 1, 3)
    S['stations'] = lambda: stations(S)
    car = Car('sedan_gt', 'sed', S)

    head = Lamp().add('+z', rounded([(.475, .775), (.475, .695), (.60, .665), (.845, .705), (.850, .785), (.70, .79)], [.02, .02, .03, .03, .02, .03]), .07)
    grille = Lamp().add('+z', rounded([(0, .765), (0, .44), (.30, .44), (.385, .60), (.355, .765)], [0, 0, .05, .06, .03]), .055, False)
    mouth = Lamp().add('+z', rounded([(0, .385), (0, .285), (.52, .285), (.58, .385)], [0, 0, .03, .03]), .06, False)
    vents = Lamp().add('+z', rounded([(.665, .30), (.77, .32), (.79, .54), (.735, .54)], .02), .05, False)
    tail = Lamp().add('-z', rounded([(.30, .835), (.30, .785), (.60, .735), (.845, .74), (.85, .85), (.60, .845)], .018), .05)
    lamps = (head, grille, mouth, vents, tail)
    side = [([(-.80, .05), (.93, .04), (.42, .89), (-.36, .89), (-.66, .52)], [.05, .02, .12, .16, .30])]
    car.build_shell(side, ([(0, .05), (.87, .05), (.90, .92), (0, .92)], .05), ([(0, .10), (.82, .10), (.84, .90), (0, .90)], .06),
                    [h for l in lamps for h in l.holes()], sunroof=[(.44, -.10), (.44, -.80)], roof_role='paint', frame='chrome')
    head.build(car, 'headlamp'); tail.build(car, 'tail'); grille.build(car, 'grille'); mouth.build(car, 'mouth'); vents.build(car, 'vents')
    led, ring, slats, red, chrome, mesh = (Mesh() for _ in range(6))
    strip(car, led, '+z', [(.495, .758), (.68, .770), (.832, .766), (.832, .725)], .0075, -.014)
    for x in (.575, .665, .752): car.lamp_projector(ring, None, led, '+z', x, .716 + (x - .575) * .07, .024, -.03)
    for i in range(9):
        x = .0195 + i * .039
        lo = .455 + max(0, x - .29) * 1.9
        strip(car, slats, '+z', [(x, lo), (x, .752)], .0045, -.012, ry=.012)
    car.ribbon('+z', rounded([(0, .776), (0, .43), (.306, .43), (.398, .60), (.365, .776)], [0, 0, .05, .06, .03])[2:], .022, .012, m=chrome)
    strip(car, chrome, '+z', [(0, .776), (.352, .776)], .010, .003)
    for y in (.31, .335, .36): strip(car, mesh, '+z', [(0, y), (.54, y)], .0035, -.02, ry=.006)
    strip(car, chrome, '+z', [(.60, .272), (.76, .29), (.80, .32)], .007, .004)
    strip(car, red, '-z', [(.325, .812), (.60, .815), (.83, .822), (.83, .765), (.62, .762)], .010, -.014)
    strip(car, red, '-z', [(0, .812), (.30, .812)], .007, .001)
    car.add('head_led', led, 'light', mirror=True, angle=60)
    car.add('head_rings', ring, 'darkchrome', mirror=True, angle=60)
    car.add('grille_slats', slats, 'chrome', mirror=True, angle=60)
    car.add('chrome_front', chrome, 'chrome', mirror=True, angle=40)
    car.add('mouth_mesh', mesh, 'gloss', mirror=True, angle=60)
    car.add('tail_led', red, 'light_red', mirror=True, angle=60)
    side_strip(car, 'sill_trim', 'chrome', [(-1.00, .275), (1.00, .275)], .014, .006)
    lip, dif = Mesh(), Mesh()
    strip(car, lip, '+z', [(0, .243), (.66, .243), (.80, .275)], .012, .006, ry=.022)
    car.add('front_lip', lip, 'gloss', mirror=True, angle=60)
    car.patch('-z', rounded([(0, .475), (0, .365), (.70, .365), (.76, .42), (.67, .475)], [0, 0, .02, .03, .03]), .003, m=dif)
    car.add('diffuser', dif, 'gloss', mirror=True)
    z = car.hit('-z', .60, .375).z
    tips, bores, zz = Mesh(), Mesh(), car.hit('-z', .57, .375).z
    out = rounded([(.44, .385), (.635, .385), (.622, .452), (.453, .452)], .018)
    car.patch('-z', out, .006, m=bores); car.ribbon('-z', out, .016, .014, closed=True, m=tips)
    car.add('exhaust_bores', bores, 'dark', mirror=True); car.add('exhaust_tips', tips, 'chrome', mirror=True)
    car.gaps([('+x', [(1.02, .93), (.98, .60), (.90, .34), (.82, .265), (-.85, .265), (-.98, .40), (-1.02, .55), (-1.13, .72), (-1.13, .95)]), ('+x', [(-.10, .95), (-.13, .265)]),
              ('+z', [(-.84, .815), (-.50, .800), (0, .795), (.50, .800), (.84, .815)]),
              ('-z', [(-.80, .715), (-.62, .615), (-.50, .59), (.50, .59), (.62, .615), (.80, .715)])])
    pil = Mesh(); a, b = car.cab_uv('x', -.13, .02), car.cab_uv('x', -.13, .92)
    car.ribbon('+x', [(-.115, a[1]), (-.165, b[1])], .075, .003, 'upper', m=pil)
    car.add('b_pillar', pil, 'gloss', mirror=True)
    car.mirrors(.70, .965, 'paint')
    car.handles((.06, -.93), .80, 'chrome', .19)
    car.badge('+z', .838, .030); car.badge('-z', .925, .032)
    car.plate(.675)
    return car


# ── 3. Todoterreno: caja honesta, faros redondos, aletines y rueda colgada ───
def offroader():
    belt = 1.23
    S = dict(zf=1.98, zr=-1.93, af=1.33, ar=-1.33, r=0.42, arch=0.485, square=True, belt=belt, peak=1.90, floor=0.60, low=0.10,
             rx=0.075, rxf=0.11, rxr=0.09, ry=0.075, rzf=0.09, rzr=0.07, flare=0.0,
             plan=curve((-1.93, .845), (-1.0, .855), (0.6, .855), (1.2, .845), (1.98, .80)),
             shoulder=curve((-1.93, 1.24), (0.7, 1.24), (1.0, 1.225), (1.98, 1.175)),
             center=curve((-1.93, 1.25), (0.8, 1.25), (1.2, 1.255), (1.98, 1.205)),
             sill=curve((-1.93, .60), (-1.2, .52), (0, .50), (1.2, .52), (1.98, .62)),
             nose=curve((0, -.01), (.2, .0), (.8, .0), (1, -.02)), tail=curve((0, 0), (1, 0)),
             sweepf=.035, sweepr=.02,
             top_add=lambda x, z: .024 * smooth(z, .80, .95) * (1 - smooth(x, .50, .60)) * (1 - smooth(z, 1.80, 1.95)),
             cab=dict(zb=(-1.90, .84), zt=(-1.86, .50), wb=curve((-1.9, .80), (0.8, .80)), wt=.735,
                      roof=curve((-1.9, 1.865), (-0.6, 1.905), (0.5, 1.88)), rx=.10, ry=.10, rz=.06, crown=.03, sweepf=.06, sweepr=.03, bow_f=.03, bow_r=.0, barrel=0))
    body = curve((0, -.03), (.10, 0), (.72, .004), (.78, .012), (.84, .004), (1, -.006))
    S['side'] = lambda Y, z: body(Y) + 0.010 * math.exp(-abs(Y - .80) / .025)
    S['ys'] = spread(0, .66, 11) + spread(.70, .88, 10) + spread(.91, 1, 4)
    S['stations'] = lambda: stations(S)
    car = Car('trail_4x4', 'ofr', S)

    grille = Lamp().add('+z', rounded([(0, 1.085), (0, .855), (.70, .855), (.735, .93), (.735, 1.04), (.70, 1.085)], [0, 0, .05, .05, .05, .05]), .045, False)
    lamps = (grille,)
    side = [([(.40, .10), (.93, .10), (.80, .88), (.40, .88)], [.03, .04, .06, .04]), ([(-.30, .10), (.33, .10), (.33, .88), (-.30, .88)], .04), ([(-.92, .10), (-.37, .10), (-.37, .88), (-.92, .88)], [.06, .04, .04, .06])]
    side = [([(-.02, .10), (.90, .10), (.80, .88), (-.02, .88)], [.04, .04, .07, .04]), ([(-.88, .10), (-.10, .10), (-.10, .88), (-.88, .88)], [.07, .04, .04, .07])]
    car.build_shell(side, ([(0, .08), (.90, .08), (.90, .90), (0, .90)], .05), ([(0, .14), (.80, .14), (.80, .84), (0, .84)], .06),
                    [h for l in lamps for h in l.holes()], frame='textured')
    grille.build(car, 'grille', rim='gloss')
    led, ring, lens, slats, red, amber, pl = (Mesh() for _ in range(7))
    zf = car.hit('+z', .2, .97).z
    zl = car.hit('+z', .575, .97).z
    # Faros redondos con anillo de luz
    ring.lathe([(.100, -.05), (.108, .004), (.104, .014), (.092, .012), (.088, -.012)], (.590, .968, zl), 'z', 32)
    ring.lathe([(.088, -.012), (.05, -.022), (.0005, -.024)], (.590, .968, zl), 'z', 32)
    led.tube([(.590 + .079 * math.cos(a), .968 + .079 * math.sin(a), zl + .002) for a in [2 * math.pi * k / 32 for k in range(32)]], .0065, 6, closed=True)
    led.box((.590, .985, zl - .004), (.085, .030, .02), .006); led.box((.590, .944, zl - .004), (.085, .024, .02), .006)
    lens.lathe([(.091, .010), (.070, .021), (.040, .027), (.0005, .029)], (.590, .968, zl), 'z', 32)
    for i in range(4):
        x = i * .118
        slats.box((x, .968, zf - .012), (.040, .205, .034), .012)
    car.add('head_rings', ring, 'darkchrome', mirror=True, angle=50)
    car.add('head_led', led, 'light', mirror=True, angle=50)
    car.add('head_lens', lens, 'lens', mirror=True)
    car.add('grille_slats', slats, 'paint', mirror=True, angle=50)
    # Paragolpes de acero con ganchos y placa
    bump_f, hooks, skid = Mesh(), Mesh(), Mesh()
    bump_f.box((0, .715, zf + .055), (1.10, .175, .20), .035)
    for sx in (-1, 1): bump_f.box((sx * .70, .735, zf + .000), (.42, .135, .20), .035, rot=(0, sx * .30, 0))
    skid.box((0, .605, zf + .02), (.72, .012, .30), .004, rot=(-.55, 0, 0))
    for x in (.30, -.30): hooks.tube([(x, .715 + .036 * math.sin(a), zf + .165 + .042 * math.cos(a)) for a in [2 * math.pi * k / 16 for k in range(16)]], .012, 8, closed=True)
    fog = Mesh().lathe([(.040, -.02), (.044, .006), (.036, .006), (.0005, .004)], (.46, .735, zf + .158), 'z', 20)
    car.add('front_bumper', bump_f, 'textured', angle=40); car.add('skid_plate', skid, 'alu'); car.add('tow_hooks', hooks, 'red', angle=60)
    car.add('fog_lamps', fog, 'light', mirror=True)
    zr = car.hit('-z', .2, .9).z
    rb = Mesh().box((0, .69, zr - .07), (1.62, .15, .17), .035)
    car.add('rear_bumper', rb, 'textured', angle=40)
    # Aletines: marco plano que sale de la chapa hasta cubrir el neumático
    fl = Mesh()
    for az in (S['af'], S['ar']):
        a = resample(car.arch_outline(az, .0), .04); b = resample(car.arch_outline(az, .075), .04)
        n = 60
        def at(line, t):
            k = t * (len(line) - 1); i = min(int(k), len(line) - 2); return line[i].lerp(line[i + 1], k - i)
        rows = []
        for i in range(n + 1):
            p, q = at(a, i / n), at(b, i / n)
            if p.y < .60: continue
            rows.append([(.80, p.y, p.x), (.965, p.y, p.x), (.975, lerp(p.y, q.y, .12), lerp(p.x, q.x, .12)), (.972, lerp(p.y, q.y, .55), lerp(p.x, q.x, .55)), (.955, lerp(p.y, q.y, .82), lerp(p.x, q.x, .82)), (.84, q.y, q.x)])
        fl.grid(rows)
        for r, rev in ((rows[0], True), (rows[-1], False)):
            k = len(fl.v); fl.v += r; fl.f.append(tuple(range(k, k + 6))[::-1 if rev else 1])
    car.add('fender_flares', fl, 'textured', mirror=True, angle=40)
    # Estribos tubulares, bisagras, bacas y canalones
    st, hin, rails, gut = Mesh(), Mesh(), Mesh(), Mesh()
    st.tube([(.80, .53, .74), (.90, .475, .70), (.92, .47, .55), (.92, .47, -.55), (.90, .475, -.70), (.80, .53, -.74)], .032, 10)
    for z in (.76, -.12):
        for y in (.78, 1.10): hin.box((.868, y, z), (.022, .038, .085), .006)
    rails.tube([(.60, 1.875, .20), (.60, 1.935, .13), (.60, 1.945, 0), (.60, 1.945, -1.50), (.60, 1.930, -1.66), (.60, 1.865, -1.73)], .013, 8, ry=.017)
    car.add('side_steps', st, 'textured', mirror=True, angle=60); car.add('hinges', hin, 'textured', mirror=True, angle=40)
    car.add('roof_rails', rails, 'textured', mirror=True, angle=60)
    # Rueda de repuesto en el portón
    tyre, hub, cov = Mesh(), Mesh(), Mesh()
    c = (0, 1.06, zr - .02)
    tyre.lathe([(.22, .0), (.34, .01), (.365, .05), (.37, .11), (.365, .17), (.335, .21), (.25, .215), (.22, .19)], c, 'z', 40, -1)
    hub.lathe([(.225, .19), (.215, .15), (.15, .135), (.10, .165), (.05, .175), (.0005, .175)], c, 'z', 40, -1)
    for k in range(5):
        a = 2 * math.pi * k / 5 + math.pi / 2
        hub.box((.155 * math.cos(a), 1.06 + .155 * math.sin(a), zr - .185), (.055, .055, .02), .008)
    for k in range(20):
        a = 2 * math.pi * k / 20
        tyre.box((.366 * math.cos(a), 1.06 + .366 * math.sin(a), zr - .13), (.026, .060, .135), .005, rot=(0, 0, a))
    car.add('spare_tyre', tyre, 'rubber', angle=50, rigid=True); car.add('spare_rim', hub, 'darkchrome', angle=50, rigid=True)
    # Pilotos verticales
    tl, tb = Mesh(), Mesh()
    for y, m in ((1.10, red), (.955, red), (1.028, amber)): m.box((.765, y, zr - .024), (.085, .060, .03), .008)
    tb.box((.765, 1.028, zr - .008), (.125, .245, .035), .012)
    tl.box((.765, 1.028, zr - .036), (.105, .225, .016), .008)
    car.add('tail_base', tb, 'gloss', mirror=True, angle=40); car.add('tail_led', red, 'light_red', mirror=True, angle=40); car.add('tail_turn', amber, 'amber', mirror=True, angle=40)
    car.add('rear_lens', tl, 'lens', mirror=True, angle=40)
    turn = Mesh(); 
    q = car.hit('+x', 1.86, 1.08); turn.box((q.x + .002, 1.08, 1.86), (.02, .045, .10), .007); car.add('side_turn', turn, 'amber', mirror=True, angle=40)
    car.gaps([('+x', [(.80, 1.23), (.80, .62), (.74, .565), (-.10, .565), (-.10, 1.23)]), ('+x', [(-.16, 1.23), (-.16, .565), (-.62, .565), (-.78, .80), (-.80, 1.23)]),
              ('+x', [(.90, 1.17), (1.95, 1.135)]), ('+z', [(-.78, 1.135), (.78, 1.135)]), ('-z', [(-.66, 1.22), (-.66, .80), (.66, .80), (.66, 1.22)])])
    wip = Mesh(); car.patch('+y', rounded([(0, 1.62), (0, 1.10), (.42, 1.10), (.36, 1.62)], [0, 0, .06, .06]), .0015, m=wip); car.add('hood_decal', wip, 'textured', mirror=True)
    car.mirrors(.66, 1.275, 'textured', 1.15, .10)
    car.handles((.06, -.66), 1.115, 'textured', .17)
    car.plate(.69, z=zr - .170, x=.44)
    return car


# ── 4. Clásico: capó larguísimo, aletas de tiburón, cromados y techo en gota ─
def classic():
    belt = 0.82
    S = dict(zf=2.14, zr=-2.12, af=1.24, ar=-1.24, r=0.325, arch=0.368, belt=belt, peak=1.225, floor=0.27, low=0.055,
             rx=0.24, rxf=0.50, rxr=0.46, ry=0.27, rzf=0.42, rzr=0.42, flare=0.026, flare_w=0.12, crown=2.6,
             plan=curve((-2.12, .74), (-1.6, .82), (-1.2, .83), (-0.4, .775), (0.4, .775), (1.2, .815), (1.7, .79), (2.14, .72)),
             shoulder=curve((-2.12, .74), (-1.6, .845), (-1.15, .875), (-0.5, .815), (0.3, .80), (1.2, .825), (1.75, .80), (2.14, .74)),
             center=curve((-2.12, .74), (-1.6, .86), (0.3, .875), (0.9, .845), (1.5, .765), (2.14, .62)),
             sill=curve((-2.12, .36), (-1.6, .25), (-0.9, .205), (0.9, .205), (1.6, .23), (2.14, .34)),
             nose=curve((0, -.14), (.25, -.02), (.5, .02), (.75, .0), (1, -.04)), tail=curve((0, -.14), (.3, -.02), (.55, .02), (.8, .0), (1, -.04)),
             sweepf=.12, sweepr=.20, nose_len=.8,
             top_add=lambda x, z: .070 * bump(x, .80, .22) * smooth(z, .3, 1.2) + .030 * bump(x, .82, .22) * smooth(-z, .5, 1.1) + .020 * bump(x, 0, .20) * smooth(z, .55, .8) * (1 - smooth(z, 1.5, 1.9)),
             cab=dict(zb=(-1.86, .52), zt=(-.84, -.16), wb=curve((-1.86, .50), (-1.1, .66), (-.3, .70), (0.5, .665)), wt=.50,
                      roof=curve((-1.5, 1.10), (-0.9, 1.19), (-0.45, 1.225), (0.0, 1.20)), rx=.30, ry=.24, rz=.16, crown=.045, sweepf=.16, sweepr=.18, bow_f=.09, bow_r=.10))
    body = curve((0, -.10), (.2, -.035), (.45, .0), (.62, .008), (.8, -.004), (1, -.03))
    S['side'] = lambda Y, z: body(Y) + 0.008 * math.exp(-abs(Y - .60) / .03) * smooth(1.6 - abs(z), 0, .5)
    S['ys'] = spread(0, .50, 11) + spread(.53, .70, 8) + spread(.73, 1, 8)
    S['stations'] = lambda: stations(S)
    car = Car('classic_gt', 'cla', S)

    grille = Lamp().add('+z', rounded([(0, .565), (0, .405), (.32, .405), (.43, .485), (.32, .565)], [0, 0, .10, .06, .10]), .08, False)
    side = [([(-.42, .09), (.90, .08), (.46, .86), (.02, .88), (-.28, .60)], [.05, .02, .10, .16, .20])]
    car.build_shell(side, ([(0, .08), (.84, .08), (.84, .90), (0, .90)], .06), ([(0, .16), (.74, .18), (.80, .86), (0, .86)], .08),
                    grille.holes(), roof_role='paint', frame='chrome')
    grille.build(car, 'grille')
    chrome, ring, lens, led, red, amber, bar = (Mesh() for _ in range(7))
    out = rounded([(0, .572), (0, .398), (.325, .398), (.440, .485), (.325, .572)], [0, 0, .10, .06, .10])
    car.ribbon('+z', [p for p in out if p[0] > 1e-4 or True][1:], .018, .010, m=chrome)
    strip(car, chrome, '+z', [(0, .572), (.24, .572)], .009, .002)
    for y in (.43, .457, .511, .538): strip(car, bar, '+z', [(0, y), (.34 if y in (.43, .538) else .38, y)], .003, -.025)
    strip(car, chrome, '+z', [(0, .485), (.41, .485)], .007, -.012)
    # Faros redondos en la punta de las aletas
    hx, hy = .585, .655
    q = car.hit('+z', hx, hy)
    z = q.z + .004
    ring.lathe([(.108, -.16), (.106, -.02), (.100, .004), (.090, .008), (.084, -.004)], (hx, hy, z), 'z', 36)
    led.lathe([(.084, -.006), (.05, -.020), (.0005, -.028)], (hx, hy, z), 'z', 36)
    lens.lathe([(.086, .002), (.07, .017), (.045, .027), (.02, .031), (.0005, .032)], (hx, hy, z), 'z', 36)
    f = car.hit('+z', hx, .505, 0)
    amber.lathe([(.030, -.03), (.030, .006), (.022, .014), (.0005, .017)], (hx, .515, f.z), 'z', 24)
    ring.lathe([(.037, -.03), (.037, .004), (.030, .006)], (hx, .515, f.z), 'z', 24)
    # Zaga: doble piloto redondo
    cap = Mesh()
    for x, r, m in ((.545, .046, red), (.425, .040, red)):
        t = car.hit('-z', x, .60, 0)
        m.lathe([(r * .8, -.012), (r * .5, -.006), (.0005, -.004)], (x, .60, t.z), 'z', 28, -1)
        cap.lathe([(r, -.04), (r, .006), (r * .75, .018), (.0005, .023)], (x, .60, t.z), 'z', 28, -1)
        ring.lathe([(r * 1.2, -.05), (r * 1.2, .006), (r * 1.02, .010)], (x, .60, t.z), 'z', 28, -1)
    car.add('head_rings', ring, 'chrome', mirror=True, angle=50); car.add('head_led', led, 'light', mirror=True); car.add('head_lens', lens, 'lens', mirror=True)
    car.add('rear_lens', cap, 'lens', mirror=True)
    car.add('turn_lamps', amber, 'amber', mirror=True); car.add('tail_led', red, 'light_red', mirror=True)
    # Paragolpes finos cromados con uñeros
    def bumper(axis, y, xm, zs):
        m = Mesh()
        p = [car.hit(axis, x, y, .045) for x in spread(0, xm, 16)]
        p += [car.hit('+x', z_, y, .035) for z_ in zs]
        m.tube(p, .013, 10, ry=.036)
        g = car.hit(axis, .27, y, .062)
        m.box((.27, y, g.z), (.036, .125, .05), .015)
        return m
    car.add('front_bumper', bumper('+z', .375, .60, (1.86, 1.76, 1.68)), 'chrome', mirror=True, angle=60)
    car.add('rear_bumper', bumper('-z', .425, .56, (-1.86, -1.76, -1.68)), 'chrome', mirror=True, angle=60)
    car.add('grille_chrome', chrome, 'chrome', mirror=True, angle=50); car.add('grille_bars', bar, 'chrome', mirror=True, angle=60)
    side_strip(car, 'sill_trim', 'chrome', [(-.83, .262), (.83, .262)], .016, .008)
    # Junquillo del capó y rejillas de la aleta
    hood = Mesh(); strip(car, hood, '+y', [(0, .62), (0, 1.80)], .0045, .001); car.add('hood_trim', hood, 'chrome', angle=60)
    lou, dk = Mesh(), Mesh()
    for i in range(4):
        z0 = .735 - i * .042
        car.patch('+x', rounded([(z0, .52), (z0 + .022, .52), (z0 + .030, .665), (z0 + .008, .665)], .006), .0012, m=dk)
        car.ribbon('+x', [(z0 + .026, .52), (z0 + .034, .665)], .008, .010, m=lou)
    car.add('side_louvres', dk, 'dark', mirror=True); car.add('louvre_trim', lou, 'chrome', mirror=True)
    z = car.hit('-z', .40, .40).z
    car.exhaust([(.40, .325, .030, z + .03), (.475, .325, .030, z + .04)])
    car.gaps([('+x', [(.56, .83), (.54, .50), (.46, .275), (-.56, .275), (-.66, .50), (-.62, .84)]),
              ('+y', [(-.50, .60), (-.50, 1.20), (-.36, 1.78), (0, 1.88), (.36, 1.78), (.50, 1.20), (.50, .60)]),
              ('-z', [(-.44, .80), (-.30, .515), (0, .50), (.30, .515), (.44, .80)])])
    car.mirrors(.42, .835, 'chrome', .72, .055)
    car.handles((-.50,), .70, 'chrome', .15)
    car.badge('+z', .625, .026)
    car.plate(.525)
    return car


def main():
    reset()
    only = [a for a in sys.argv[1:] if a in ('compact', 'sedan', 'offroader', 'classic')]
    for fn in (compact, sedan, offroader, classic):
        if only and fn.__name__ not in only: continue
        car = fn()
        car.shape_keys()
        for ob in car.objs: print(f'   {ob.name:26s}{len(ob.data.vertices):6d}')
        print(f"{car.key:12s} {len(car.objs):2d} piezas {sum(len(o.data.vertices) for o in car.objs):6d} vértices {sum(len(p.vertices) - 2 for o in car.objs for p in o.data.polygons):6d} triángulos")
    for ob in list(bpy.data.objects):                   # moldes de las booleanas
        if ob.type == 'MESH' and ob.parent is None: bpy.data.objects.remove(ob)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_morph=True, export_morph_normal=False,
                              export_animations=False, export_cameras=False, export_lights=False, export_extras=False)
    print(OUT, os.path.getsize(OUT))


if __name__ == '__main__': main()
