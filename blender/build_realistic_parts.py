"""Genera y fusiona piezas 3D de alta precisión (faros realistas y piezas Rally / WRC)
dentro de blender/car_parts.glb en formato glTF 2.0 binario con normales suavizadas por ángulo
(auto-smooth) y coordenadas UV limpias, listo para cuantizar con vendor/gltfpack e incrustar
con blender/embed_parts.py.

Usa exactamente el mismo sistema de coordenadas que blender/car_parts.py y Three.js:
  +X derecha, +Y arriba, +Z delante.
"""
import json
import math
import pathlib
import struct
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
GLB_PATH = ROOT / "blender" / "car_parts.glb"


# --------------------------------------------------------------------------- Geometría 3D
class Geo:
    """Malla poligonal (vértices, caras y UV opcionales por vértice)."""
    def __init__(self, v=None, f=None, uv=None):
        self.v = list(v or [])
        self.f = list(f or [])
        self.uv = list(uv) if uv is not None else None

    def merge(self, *others):
        for o in others:
            base = len(self.v)
            if self.uv is not None or o.uv is not None:
                if self.uv is None:
                    self.uv = [(0.5, 0.5)] * len(self.v)
                o_uv = o.uv if o.uv is not None else [(0.5, 0.5)] * len(o.v)
                self.uv += list(o_uv)
            self.v += o.v
            self.f += [[i + base for i in face] for face in o.f]
        return self

    def map(self, fn):
        self.v = [fn(*p) for p in self.v]
        return self

    def move(self, dx=0.0, dy=0.0, dz=0.0):
        return self.map(lambda x, y, z: (x + dx, y + dy, z + dz))

    def scale(self, sx=1.0, sy=1.0, sz=1.0):
        return self.map(lambda x, y, z: (x * sx, y * sy, z * sz))

    def rot(self, axis, ang, pivot=(0.0, 0.0, 0.0)):
        c, s = math.cos(ang), math.sin(ang)
        px, py, pz = pivot

        def r(x, y, z):
            x, y, z = x - px, y - py, z - pz
            if axis == "x":
                y, z = y * c - z * s, y * s + z * c
            elif axis == "y":
                x, z = x * c + z * s, -x * s + z * c
            else:
                x, y = x * c - y * s, x * s + y * c
            return (x + px, y + py, z + pz)

        return self.map(r)

    def planar_uv_xy(self, r_max):
        inv = 0.5 / max(1e-6, r_max)
        self.uv = [(0.5 + x * inv, 0.5 - y * inv) for (x, y, _) in self.v]
        return self

    def box_uv(self, scale=2.0):
        # Proyección triplanar simple para texturas de carbono / malla / metal
        self.uv = []
        for (x, y, z) in self.v:
            self.uv.append((x * scale + z * scale * 0.35, y * scale + z * scale * 0.65))
        return self


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if l < 1e-10:
        return (0.0, 0.0, 1.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def box(sx, sy, sz, c=(0.0, 0.0, 0.0)):
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    v = [
        (c[0] + i * hx, c[1] + j * hy, c[2] + k * hz)
        for i in (-1, 1)
        for j in (-1, 1)
        for k in (-1, 1)
    ]
    # Caras orientadas hacia fuera (+normal en sistema RHS)
    f = [
        [0, 1, 3, 2],  # -X
        [4, 6, 7, 5],  # +X
        [0, 4, 5, 1],  # -Y
        [2, 3, 7, 6],  # +Y
        [0, 2, 6, 4],  # -Z
        [1, 5, 7, 3],  # +Z
    ]
    return Geo(v, f)


def bevel_box(sx, sy, sz, r=0.004, c=(0.0, 0.0, 0.0)):
    """Caja con aristas biseladas en el plano XY extruida en Z con bisel frontal/trasero."""
    r = min(r, sx * 0.35, sy * 0.35, sz * 0.35)
    if r <= 1e-5:
        return box(sx, sy, sz, c)
    sec = rrect(sx, sy, r, steps=3)
    sec_in = rrect(sx - 2 * r, sy - 2 * r, max(1e-4, r * 0.45), steps=3)
    z0, z1 = -sz / 2.0, sz / 2.0
    rings = [
        ([(x, y, z0) for x, y in sec_in]),
        ([(x, y, z0 + r) for x, y in sec]),
        ([(x, y, z1 - r) for x, y in sec]),
        ([(x, y, z1) for x, y in sec_in]),
    ]
    return loft(rings, cap_start=True, cap_end=True).move(*c)


def lathe(profile, n=36, closed=True):
    """Revoluciona [(radio, z)] alrededor del eje Z."""
    v, f = [], []
    m = len(profile)
    for i in range(n):
        a = 2.0 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        for r, z in profile:
            v.append((r * ca, r * sa, z))
    seg = m if closed else m - 1
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(seg):
            j2 = (j + 1) % m
            f.append([i * m + j, i2 * m + j, i2 * m + j2, i * m + j2])
    return Geo(v, f)


def cyl(r, length, axis="z", c=(0.0, 0.0, 0.0), n=28, r2=None, bevel=0.0):
    r2 = r if r2 is None else r2
    hz = length / 2.0
    if bevel > 0.0 and bevel < min(r, r2, hz) * 0.45:
        prof = [
            (0.0, -hz),
            (max(1e-5, r - bevel), -hz),
            (r, -hz + bevel),
            (r2, hz - bevel),
            (max(1e-5, r2 - bevel), hz),
            (0.0, hz),
        ]
    else:
        prof = [(0.0, -hz), (r, -hz), (r2, hz), (0.0, hz)]
    g = lathe(prof, n, closed=False)
    if axis == "x":
        g.rot("y", math.pi / 2.0)
    elif axis == "y":
        g.rot("x", -math.pi / 2.0)
    return g.move(*c)


def sphere(r, c=(0.0, 0.0, 0.0), n=24, rings=14):
    prof = [
        (r * math.sin(math.pi * k / rings), -r * math.cos(math.pi * k / rings))
        for k in range(rings + 1)
    ]
    return lathe(prof, n, closed=False).move(*c)


def torus(R, r, n_maj=36, n_min=14, c=(0.0, 0.0, 0.0)):
    prof = [
        (R + r * math.cos(2.0 * math.pi * k / n_min), r * math.sin(2.0 * math.pi * k / n_min))
        for k in range(n_min)
    ]
    return lathe(prof, n_maj, closed=True).move(*c)


def circle(r, n=16):
    return [(r * math.cos(2.0 * math.pi * k / n), r * math.sin(2.0 * math.pi * k / n)) for k in range(n)]


def rrect(w, h, r, steps=3):
    r = min(r, w * 0.49, h * 0.49)
    pts = []
    corners = (
        (w / 2 - r, h / 2 - r, 0),
        (-w / 2 + r, h / 2 - r, 90),
        (-w / 2 + r, -h / 2 + r, 180),
        (w / 2 - r, -h / 2 + r, 270),
    )
    for cx, cy, a0 in corners:
        for s in range(steps + 1):
            a = math.radians(a0 + 90.0 * s / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def prism(outline, depth, plane="zy", c=(0.0, 0.0, 0.0)):
    n = len(outline)
    v = []
    for side in (-depth / 2.0, depth / 2.0):
        for a, b in outline:
            if plane == "zy":
                v.append((side, b, a))
            elif plane == "xy":
                v.append((a, b, side))
            else:
                v.append((a, side, b))
    f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
    return Geo(v, f).move(*c)


def loft(rings, cap_start=True, cap_end=True):
    """Une una secuencia de anillos cerrados de igual número de vértices."""
    n = len(rings)
    m = len(rings[0])
    v = []
    for ring in rings:
        v.extend(ring)
    f = []
    for i in range(n - 1):
        for j in range(m):
            j2 = (j + 1) % m
            f.append([i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j])
    if cap_start:
        cx = sum(p[0] for p in rings[0]) / m
        cy = sum(p[1] for p in rings[0]) / m
        cz = sum(p[2] for p in rings[0]) / m
        ci = len(v)
        v.append((cx, cy, cz))
        for j in range(m):
            j2 = (j + 1) % m
            f.append([ci, j2, j])
    if cap_end:
        cx = sum(p[0] for p in rings[-1]) / m
        cy = sum(p[1] for p in rings[-1]) / m
        cz = sum(p[2] for p in rings[-1]) / m
        ci = len(v)
        v.append((cx, cy, cz))
        base = (n - 1) * m
        for j in range(m):
            j2 = (j + 1) % m
            f.append([ci, base + j, base + j2])
    return Geo(v, f)


def sweep(path, section, up=(0.0, 1.0, 0.0), cap=True):
    n, m = len(path), len(section)
    v, f = [], []
    prev_n = None
    for i, p in enumerate(path):
        t = _norm(_sub(path[min(n - 1, i + 1)], path[max(0, i - 1)]))
        if up is not None:
            nu = _norm(_cross(t, up))
            nv = _norm(_cross(nu, t))
        else:
            if prev_n is None:
                ref = (0.0, 1.0, 0.0) if abs(t[1]) < 0.9 else (1.0, 0.0, 0.0)
                prev_n = _norm(_cross(t, ref))
            nu = _norm(_cross(_cross(t, prev_n), t))
            prev_n = nu
            nv = _norm(_cross(t, nu))
        for a, b in section:
            v.append((
                p[0] + nu[0] * a + nv[0] * b,
                p[1] + nu[1] * a + nv[1] * b,
                p[2] + nu[2] * a + nv[2] * b,
            ))
    for i in range(n - 1):
        for j in range(m):
            j2 = (j + 1) % m
            f.append([i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j])
    if cap:
        # Cap start & end using triangle fan
        c0 = tuple(sum(v[j][k] for j in range(m)) / m for k in range(3))
        i0 = len(v)
        v.append(c0)
        for j in range(m):
            j2 = (j + 1) % m
            f.append([i0, j2, j])
        base = (n - 1) * m
        c1 = tuple(sum(v[base + j][k] for j in range(m)) / m for k in range(3))
        i1 = len(v)
        v.append(c1)
        for j in range(m):
            j2 = (j + 1) % m
            f.append([i1, base + j, base + j2])
    return Geo(v, f)


def tube(path, r, n=14, cap=True):
    return sweep(path, circle(r, n), up=None, cap=cap)


def ring_of(geo_fn, n, radius, z=0.0, phase=0.0):
    out = Geo()
    for k in range(n):
        a = phase + 2.0 * math.pi * k / n
        out.merge(geo_fn().move(radius, 0.0, z).rot("z", a))
    return out


# --------------------------------------------------------------------------- Normalización & Triangulación con Auto-Smooth
def geo_to_buffers(geo, smooth_deg=42.0, ensure_outward=True):
    """Convierte Geo -> (positions[], normals[], uvs[], indices[]) con normales suavizadas
    cuando el ángulo entre caras adyacentes es <= smooth_deg, y aristas vivas si supera smooth_deg."""
    verts = geo.v
    uvs_in = geo.uv
    # 1. Triangular cada cara (fan) y calcular normales de triángulo
    tris = []
    for face in geo.f:
        if len(face) < 3:
            continue
        a0 = face[0]
        for k in range(1, len(face) - 1):
            a1, a2 = face[k], face[k + 1]
            if a0 == a1 or a1 == a2 or a2 == a0:
                continue
            p0, p1, p2 = verts[a0], verts[a1], verts[a2]
            e1 = _sub(p1, p0)
            e2 = _sub(p2, p0)
            cr = _cross(e1, e2)
            area2 = math.sqrt(cr[0] * cr[0] + cr[1] * cr[1] + cr[2] * cr[2])
            if area2 < 1e-12:
                continue
            tris.append((a0, a1, a2, (cr[0] / area2, cr[1] / area2, cr[2] / area2), area2))

    if not tris:
        return [], [], [], []

    # 2. Orientar globalmente hacia fuera si es una malla cerrada con volumen negativo
    if ensure_outward:
        vol6 = 0.0
        for a0, a1, a2, _, _ in tris:
            p0, p1, p2 = verts[a0], verts[a1], verts[a2]
            vol6 += _dot(p0, _cross(p1, p2))
        if vol6 < -1e-9:
            tris = [(a0, a2, a1, (-n[0], -n[1], -n[2]), ar) for (a0, a1, a2, n, ar) in tris]

    # 3. Soldar vértices coincidentes por posición (para suavizado real en costuras de lathe/loft)
    pos_key = {}
    v_to_cluster = {}
    for idx, (x, y, z) in enumerate(verts):
        k = (round(x, 6), round(y, 6), round(z, 6))
        if k not in pos_key:
            pos_key[k] = len(pos_key)
        v_to_cluster[idx] = pos_key[k]

    cluster_tris = defaultdict(list)
    for ti, (a0, a1, a2, _, _) in enumerate(tris):
        cluster_tris[v_to_cluster[a0]].append(ti)
        cluster_tris[v_to_cluster[a1]].append(ti)
        cluster_tris[v_to_cluster[a2]].append(ti)

    cos_thresh = math.cos(math.radians(smooth_deg))

    out_pos = []
    out_nor = []
    out_uv = []
    out_idx = []
    dedup = {}

    for ti, (a0, a1, a2, fn, _) in enumerate(tris):
        for vi in (a0, a1, a2):
            cl = v_to_cluster[vi]
            nx = ny = nz = 0.0
            for oti in cluster_tris[cl]:
                on = tris[oti][3]
                if _dot(fn, on) >= cos_thresh:
                    w = tris[oti][4]
                    nx += on[0] * w
                    ny += on[1] * w
                    nz += on[2] * w
            nn = _norm((nx, ny, nz)) if (nx * nx + ny * ny + nz * nz) > 1e-16 else fn
            p = verts[vi]
            uv = uvs_in[vi] if uvs_in is not None else (0.5, 0.5)
            key = (
                round(p[0], 5), round(p[1], 5), round(p[2], 5),
                round(nn[0], 3), round(nn[1], 3), round(nn[2], 3),
                round(uv[0], 4), round(uv[1], 4),
            )
            oi = dedup.get(key)
            if oi is None:
                oi = len(out_pos) // 3
                dedup[key] = oi
                out_pos.extend(p)
                out_nor.extend(nn)
                out_uv.extend(uv)
            out_idx.append(oi)

    return out_pos, out_nor, out_uv, out_idx


# --------------------------------------------------------------------------- Definición de Piezas Realistas
def build_all_realistic_parts():
    """Devuelve dict { part_name: [(mesh_name, geo, role, smooth_deg, outward), ...] }."""
    parts = {}

    def add(part_name, mesh_name, geo, role, smooth_deg=45.0, outward=True):
        parts.setdefault(part_name, []).append((mesh_name, geo, role, smooth_deg, outward))

    # =========================================================================
    # 1. UPGRADED CAR HEADLIGHT MODULES (usados por faros del coche y ópticas envolventes)
    # =========================================================================

    # 1A. Proyector Bi-LED / Xenón ultra-realista (radio de diseño 0.04, origen frente +Z)
    p = "lamp_projector"
    # Carcasa de aluminio con aletas disipadoras traseras
    barrel = cyl(0.025, 0.046, "z", (0, 0, -0.056), 36, bevel=0.002)
    fins = Geo()
    for k in range(5):
        fins.merge(cyl(0.031, 0.003, "z", (0, 0, -0.042 - k * 0.0075), 32))
    add(p, "barrel", barrel.merge(fins), "dark", 35)
    # Copa / Shroud cromado escalonado de proyector moderno
    shroud_prof = [
        (0.041, 0.001), (0.039, 0.002), (0.037, -0.004), (0.034, -0.007),
        (0.033, -0.015), (0.027, -0.022), (0.025, -0.034), (0.022, -0.036),
        (0.022, -0.024), (0.030, -0.012), (0.035, -0.002), (0.041, -0.002),
    ]
    add(p, "cup", lathe(shroud_prof, 48, closed=True), "chrome", 40)
    # Núcleo luminoso interno + anillo de corte óptico
    add(p, "glow", cyl(0.020, 0.005, "z", (0, 0, -0.025), 36), "light", 45)
    # Lente convexa de cristal óptico grueso (estilo proyector Bi-Xenon) con UV planas
    dome = lathe([
        (0.0, 0.001), (0.007, 0.0), (0.014, -0.004), (0.019, -0.010),
        (0.0225, -0.018), (0.0225, -0.023), (0.0, -0.023),
    ], 40, closed=False).planar_uv_xy(0.023)
    add(p, "lens", dome, "lens", 65)
    # Aro Angel-Eye LED nítido + micro-bisel cromado interior
    add(p, "ring", torus(0.0325, 0.0023, 48, 12, (0, 0, -0.006)), "light", 70)
    add(p, "inner_trim", torus(0.024, 0.0018, 40, 10, (0, 0, -0.018)), "chrome", 60)

    # 1B. Reflector parabólico multifaceta realista (radio de diseño 0.06, origen frente +Z)
    p = "lamp_reflector"
    # Parábola profunda multifaceta de cromo espejo
    outer = [(0.060 * t, -0.052 * (1.0 - t * t)) for t in [k / 12.0 for k in range(13)]]
    inner = [(rr, z - 0.003) for rr, z in reversed(outer)]
    add(p, "bowl", lathe(outer[1:] + inner[:-1], 56, closed=True), "chrome", 48)
    # Anillo embellecedor perimetral cromado
    add(p, "rim", torus(0.0595, 0.0032, 48, 12, (0, 0, 0.0)), "chrome", 60)
    # Bombilla halógena H4 realista: casquillo + filamento brillante + capuchón antideslumbrante
    add(p, "socket", cyl(0.015, 0.026, "z", (0, 0, -0.058), 24, bevel=0.002), "dark", 35)
    add(p, "collar", cyl(0.013, 0.012, "z", (0, 0, -0.044), 24), "rally_brass", 40)
    add(p, "bulb", sphere(0.0115, (0, 0, -0.030), 24, 14), "light", 75)
    # Capuchón metálico frontal + 2 varillas soporte
    cap = lathe([
        (0.0, -0.012), (0.007, -0.013), (0.010, -0.017), (0.010, -0.021), (0.0085, -0.021), (0.0085, -0.0175), (0.0, -0.015)
    ], 28, closed=False)
    add(p, "cap", cap, "chrome", 55)
    # Lente de cristal estriado frontal
    refl_lens = lathe([
        (0.0, 0.006), (0.020, 0.0055), (0.042, 0.0038), (0.058, 0.0005),
        (0.058, -0.002), (0.042, 0.0012), (0.0, 0.0035),
    ], 48, closed=False).planar_uv_xy(0.059)
    add(p, "glass", refl_lens, "lens", 65)

    # 1C. Celda Matrix LED realista (0.05 x 0.022)
    p = "lamp_led_cell"
    add(p, "frame", bevel_box(0.050, 0.022, 0.032, 0.0025, (0, 0, -0.016)), "dark", 35)
    add(p, "bezel", bevel_box(0.046, 0.018, 0.005, 0.0015, (0, 0, -0.002)), "chrome", 35)
    add(p, "face", bevel_box(0.038, 0.012, 0.004, 0.0012, (0, 0, -0.001)), "light", 45)
    optic = bevel_box(0.043, 0.015, 0.003, 0.0012, (0, 0, 0.002)).planar_uv_xy(0.025)
    add(p, "optic", optic, "lens", 55)

    # =========================================================================
    # 2. FOCO AUXILIAR RALLY HELLA / CIBIÉ / WRC ULTRA-REALISTA (r=0.085, cara +Z)
    # =========================================================================
    p = "rally_lamp_hella"
    R = 0.085
    # 2.1 Carcasa aerodinámica parabólica de carbono moldeado + aletas traseras de refrigeración
    shell_prof = [
        (0.0, -0.132),
        (0.024, -0.130),
        (0.046, -0.120),
        (0.064, -0.100),
        (0.077, -0.070),
        (0.085, -0.032),
        (0.087, -0.006),
        (0.081, -0.006),
        (0.079, -0.032),
        (0.065, -0.078),
        (0.035, -0.108),
        (0.0, -0.114),
    ]
    shell = lathe(shell_prof, 48, closed=False).box_uv(6.0)
    # 8 nervios disipadores aerodinámicos traseros
    ribs = Geo()
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        rib = prism([(-0.126, 0.022), (-0.112, 0.048), (-0.075, 0.078), (-0.055, 0.082), (-0.055, 0.073), (-0.118, 0.018)], 0.0045, "zy")
        rib.rot("z", ang)
        ribs.merge(rib)
    add(p, "housing", shell.merge(ribs), "rally_carbon", 48)

    # 2.2 Soporte inferior articulado CNC (horquilla + tornillo pasante + pasacables trasero)
    clevis = Geo()
    clevis.merge(bevel_box(0.034, 0.016, 0.028, 0.002, (0, -R - 0.004, -0.044)))
    for sx in (-0.013, 0.013):
        clevis.merge(bevel_box(0.007, 0.026, 0.024, 0.0018, (sx, -R - 0.018, -0.044)))
    clevis.merge(cyl(0.009, 0.014, "y", (0, -R - 0.030, -0.044), 20, bevel=0.0015))
    add(p, "mount", clevis, "rally_dark", 35)
    # Tornillo pasante inoxidable y pasacables goma
    bolt = cyl(0.0045, 0.038, "x", (0, -R - 0.018, -0.044), 6)
    bolt.merge(cyl(0.0075, 0.005, "x", (-0.020, -R - 0.018, -0.044), 6))
    bolt.merge(cyl(0.0075, 0.005, "x", (0.020, -R - 0.018, -0.044), 6))
    add(p, "mount_bolt", bolt, "chrome", 25)
    grommet = cyl(0.010, 0.018, "z", (0, -0.018, -0.132), 18, r2=0.007)
    add(p, "grommet", grommet, "rubber", 50)

    # 2.3 Bisel metálico CNC escalonado + junta de goma + 4 tornillos Allen
    bezel_prof = [
        (0.078, 0.011),
        (0.083, 0.014),
        (0.089, 0.012),
        (0.091, 0.004),
        (0.090, -0.010),
        (0.085, -0.012),
        (0.085, 0.004),
        (0.078, 0.006),
    ]
    add(p, "bezel", lathe(bezel_prof, 48, closed=True), "rally_dark", 42)
    add(p, "gasket", torus(0.0825, 0.0032, 48, 12, (0, 0, 0.007)), "rubber", 65)
    screws = ring_of(lambda: cyl(0.0032, 0.005, "z", (0, 0, 0), 6, bevel=0.0007), 4, 0.0855, 0.0125, math.pi / 4.0)
    add(p, "bezel_screws", screws, "chrome", 25)

    # 2.4 Reflector parabólico profundo de cromo espejo (56 segmentos)
    refl_pts = []
    for k in range(15):
        t = k / 14.0
        r_p = 0.012 + (0.0785 - 0.012) * t
        z_p = -0.068 * (1.0 - t * t) + 0.002
        refl_pts.append((r_p, z_p))
    refl_back = [(rr, zz - 0.0035) for (rr, zz) in reversed(refl_pts)]
    add(p, "reflector", lathe(refl_pts + refl_back, 56, closed=True), "rally_reflector", 55)

    # 2.5 Conjunto interno de bombilla H4 / Bi-LED + capuchón + anillo DRL + disco de rebote luminoso
    add(p, "bulb_collar", cyl(0.016, 0.014, "z", (0, 0, -0.062), 24, bevel=0.0015), "rally_brass", 40)
    # Disco reflector iluminado profundo (emite el resplandor parabólico cuando el foco está encendido)
    glow_dish = lathe([
        (0.0, -0.060), (0.022, -0.056), (0.044, -0.044), (0.064, -0.024), (0.074, -0.005),
        (0.074, -0.008), (0.044, -0.047), (0.0, -0.063),
    ], 48, closed=False)
    add(p, "glow_dish", glow_dish, "rally_lamp", 60)
    # Cápsula central del filamento (muy brillante)
    add(p, "filament", sphere(0.0135, (0, 0, -0.036), 24, 14), "rally_lamp", 75)
    # Capuchón metálico antideslumbrante + 3 patas finas hacia el reflector
    shield = lathe([
        (0.0, -0.011), (0.009, -0.012), (0.0155, -0.017), (0.017, -0.025),
        (0.015, -0.025), (0.0135, -0.018), (0.0, -0.014),
    ], 32, closed=False)
    legs = ring_of(lambda: box(0.018, 0.0025, 0.0025, (0.009, 0, -0.022)).rot("y", 0.45), 3, 0.013, 0.0, math.pi / 6.0)
    add(p, "glare_shield", shield.merge(legs), "chrome", 45)
    # Aro luminoso perimetral LED (DRL)
    add(p, "drl_ring", torus(0.073, 0.0026, 48, 12, (0, 0, 0.001)), "rally_lamp", 70)

    # 2.6 Cristal frontal óptico abombado (Fresnel / estriado via normalMap con UV planas)
    lens_prof = [
        (0.0, 0.018),
        (0.020, 0.0174),
        (0.040, 0.0155),
        (0.058, 0.0120),
        (0.072, 0.0076),
        (0.080, 0.0038),
        (0.080, 0.0005),
        (0.060, 0.0082),
        (0.030, 0.0132),
        (0.0, 0.0145),
    ]
    lens = lathe(lens_prof, 48, closed=False).planar_uv_xy(0.081)
    add(p, "lens", lens, "rally_lens", 70)

    # =========================================================================
    # 3. REJILLA PROTECTORA ABOMBADA 3D PARA FOCO RALLY (r=0.085)
    # =========================================================================
    p = "rally_lamp_guard"
    guard = Geo()
    # Aro perimetral principal
    guard.merge(torus(0.0865, 0.0034, 44, 10, (0, 0, 0.013)))
    # Aro intermedio concéntrico abombado
    guard.merge(torus(0.046, 0.0022, 36, 8, (0, 0, 0.0225)))
    # 3 barras horizontales y 3 verticales curvadas siguiendo el domo del cristal
    for off in (-0.044, 0.0, 0.044):
        span = math.sqrt(max(0.0001, 0.086 * 0.086 - off * off))
        pts_h = []
        pts_v = []
        for k in range(11):
            t = -1.0 + 2.0 * k / 10.0
            u = t * span
            r2 = u * u + off * off
            z_dome = 0.013 + 0.0135 * max(0.0, 1.0 - r2 / (0.087 * 0.087))
            pts_h.append((u, off, z_dome))
            pts_v.append((off, u, z_dome))
        guard.merge(tube(pts_h, 0.0020, 8, cap=True))
        guard.merge(tube(pts_v, 0.0020, 8, cap=True))
    # 4 pestañas de sujeción sobre el bisel
    clips = ring_of(lambda: bevel_box(0.014, 0.010, 0.014, 0.0015, (0, 0, 0)), 4, 0.088, 0.008, 0.0)
    add(p, "cage", guard.merge(clips), "rally_dark", 45)

    # =========================================================================
    # 4. CELDA ÓPTICA DE BARRA LED RALLY (TIR parabólico + disipador + lente)
    # =========================================================================
    p = "rally_led_cell"
    # Bloque disipador de aluminio con 4 aletas traseras
    body = bevel_box(0.052, 0.048, 0.044, 0.003, (0, 0, -0.024))
    for k in range(4):
        body.merge(box(0.052, 0.004, 0.018, (0, -0.016 + k * 0.0107, -0.052)))
    add(p, "heatsink", body, "rally_dark", 30)
    # Reflector TIR cónico cromado
    tir = lathe([
        (0.020, 0.0), (0.017, -0.005), (0.012, -0.016), (0.007, -0.024),
        (0.005, -0.024), (0.010, -0.016), (0.019, -0.002), (0.022, 0.0),
    ], 32, closed=True)
    add(p, "reflector", tir, "rally_reflector", 50)
    # Emisor SMD LED central brillante
    add(p, "emitter", bevel_box(0.011, 0.011, 0.004, 0.001, (0, 0, -0.021)), "rally_lamp", 40)
    # Lente colimadora convexa frontal
    col_lens = lathe([
        (0.0, 0.007), (0.010, 0.006), (0.018, 0.003), (0.021, 0.0), (0.021, -0.002), (0.0, 0.002)
    ], 32, closed=False).planar_uv_xy(0.022)
    add(p, "lens", col_lens, "rally_lens", 65)

    # =========================================================================
    # 5. TOMA DE TECHO WRC ESCULPIDA (aerodinámica lofted + rejilla + divisor + remaches)
    # =========================================================================
    p = "rally_scoop_wrc"
    # Loft aerodinámico desde boca frontal (+Z = +0.20) hasta cola lágrima (-Z = -0.34)
    stations = [
        # (z, half_w, top_y, bot_y)
        (0.20, 0.145, 0.098, 0.004),
        (0.16, 0.152, 0.108, 0.002),
        (0.08, 0.148, 0.114, 0.000),
        (-0.04, 0.132, 0.104, 0.000),
        (-0.16, 0.104, 0.078, 0.000),
        (-0.26, 0.068, 0.044, 0.000),
        (-0.33, 0.028, 0.016, 0.000),
    ]
    n_arc = 20
    rings = []
    for z, hw, ty, by in stations:
        ring = []
        # Arco superior suave tipo parábola/elipse + base plana
        for k in range(n_arc):
            ang = math.pi * k / (n_arc - 1)  # 0 (+X) a pi (-X)
            x = hw * math.cos(ang)
            s = math.sin(ang)
            y = by + (ty - by) * (s ** 0.72)
            ring.append((x, y, z))
        # Cerrar por debajo
        ring.append((-hw * 0.85, by, z))
        ring.append((0.0, by, z))
        ring.append((hw * 0.85, by, z))
        rings.append(ring)
    scoop_body = loft(rings, cap_start=True, cap_end=True).box_uv(3.5)
    # Brida perimetral de apoyo sobre el techo
    flange = prism([
        (-0.168, 0.18), (0.168, 0.18), (0.165, 0.04), (0.135, -0.14),
        (0.085, -0.28), (0.035, -0.35), (-0.035, -0.35), (-0.085, -0.28),
        (-0.135, -0.14), (-0.165, 0.04)
    ], 0.009, "xz", (0, 0.0045, 0)).box_uv(3.5)
    add(p, "shell", scoop_body.merge(flange), "rally_carbon", 55)

    # Boca de entrada hundida + marco interior oscuro + rejilla nido de abeja + aleta divisoria
    cavity = box(0.258, 0.078, 0.035, (0, 0.050, 0.182))
    add(p, "cavity", cavity, "dark", 25)
    grille = box(0.246, 0.068, 0.006, (0, 0.050, 0.194)).planar_uv_xy(0.13)
    add(p, "mesh", grille, "rally_mesh", 25)
    # Divisor horizontal central + 2 aletas verticales
    vanes = bevel_box(0.252, 0.006, 0.048, 0.0015, (0, 0.050, 0.182))
    for vx in (-0.065, 0.065):
        vanes.merge(bevel_box(0.006, 0.072, 0.042, 0.0015, (vx, 0.050, 0.182)))
    add(p, "vanes", vanes, "rally_dark", 35)
    # 8 remaches inoxidables sobre la brida
    rivets = Geo()
    for sx in (-1, 1):
        for rz, rx in ((0.12, 0.156), (-0.02, 0.144), (-0.16, 0.114), (-0.28, 0.062)):
            rivets.merge(cyl(0.0055, 0.006, "y", (sx * rx, 0.010, rz), 10, bevel=0.001))
    add(p, "rivets", rivets, "chrome", 35)

    # =========================================================================
    # 6. GANCHO DE REMOLQUE CNC BILLET (FIA TOW HOOK)
    # =========================================================================
    p = "rally_tow_hook"
    # Anilla D redondeada CNC de aluminio mecanizado (apuntando hacia +Z)
    loop_pts = []
    # Semicírculo delantero + laterales rectos + cierre
    for k in range(17):
        a = -math.pi / 2.0 + math.pi * k / 16.0
        loop_pts.append((0.034 * math.sin(a), 0.0, 0.062 + 0.030 * math.cos(a)))
    loop_pts.append((-0.034, 0.0, 0.030))
    loop_pts.append((0.034, 0.0, 0.030))
    loop_pts.append(loop_pts[0])
    ring_geo = sweep(loop_pts, rrect(0.011, 0.013, 0.003, 2), up=(0, 1, 0), cap=False)
    add(p, "ring", ring_geo, "rally_accent", 45)
    # Vástago roscado de acero + tuerca hexagonal + base atornillada
    stem = cyl(0.0085, 0.052, "z", (0, 0, 0.008), 18)
    stem.merge(cyl(0.014, 0.010, "z", (0, 0, 0.020), 6, bevel=0.0012))
    add(p, "stem", stem, "rally_dark", 30)
    add(p, "collar", cyl(0.016, 0.008, "z", (0, 0, -0.006), 24, bevel=0.0015), "chrome", 40)

    # =========================================================================
    # 7. CIERRE DE CAPÓ EMPOTRADO AEROCATCH + PIN DE SEGURIDAD
    # =========================================================================
    p = "rally_hood_pin"
    # Carcasa aerodinámica empotrada (plano XZ, cara hacia +Y)
    base_plate = prism([
        (-0.022, -0.055), (0.022, -0.055), (0.026, -0.010), (0.020, 0.048),
        (0.0, 0.058), (-0.020, 0.048), (-0.026, -0.010)
    ], 0.007, "xz", (0, 0.0035, 0)).box_uv(8.0)
    add(p, "plate", base_plate, "rally_carbon", 35)
    # Hueco interior oscuro y pestillo abatible de aluminio cepillado
    add(p, "recess", bevel_box(0.022, 0.005, 0.068, 0.0015, (0, 0.0065, -0.004)), "dark", 30)
    add(p, "latch", bevel_box(0.016, 0.006, 0.054, 0.002, (0, 0.0095, -0.002)), "alu", 35)
    # 6 tornillos inox perimetrales + pin pasador central
    bolts = Geo()
    for sx in (-0.017, 0.017):
        for sz in (-0.040, 0.0, 0.036):
            bolts.merge(cyl(0.0028, 0.004, "y", (sx, 0.0085, sz), 8))
    bolts.merge(cyl(0.0045, 0.014, "y", (0, 0.012, 0.022), 14, bevel=0.001))
    add(p, "bolts", bolts, "chrome", 30)

    # =========================================================================
    # 8. EXTINTOR FIA DE COMPETICIÓN (eje principal en X, origen en centro botella)
    # =========================================================================
    p = "rally_extinguisher"
    # Botella de acero torneada con hombros curvos
    bottle_prof = [
        (0.0, -0.175), (0.042, -0.175), (0.050, -0.168), (0.052, -0.155),
        (0.052, 0.105), (0.048, 0.132), (0.034, 0.154), (0.016, 0.168),
        (0.015, 0.182), (0.0, 0.182),
    ]
    bottle = lathe(bottle_prof, 32, closed=False).rot("y", math.pi / 2.0)
    add(p, "bottle", bottle, "red", 55)
    # Válvula de latón + manómetro + anilla de seguridad
    valve = cyl(0.016, 0.030, "x", (0.194, 0, 0), 18, bevel=0.002)
    valve.merge(cyl(0.013, 0.010, "y", (0.194, 0.020, 0), 18))  # manómetro
    add(p, "valve", valve, "rally_brass", 40)
    # Palanca disparadora doble + boquilla difusora cónica
    trig = bevel_box(0.068, 0.006, 0.014, 0.0015, (0.172, 0.024, 0)).rot("z", 0.24, (0.194, 0.015, 0))
    trig.merge(bevel_box(0.064, 0.006, 0.014, 0.0015, (0.170, 0.008, 0)))
    nozzle = cyl(0.008, 0.055, "x", (0.228, 0.004, 0.012), 18, r2=0.018)
    add(p, "nozzle", trig.merge(nozzle), "rally_dark", 35)
    # Doble abrazadera de acero con tornillos de liberación rápida
    straps = Geo()
    for sx in (-0.09, 0.06):
        straps.merge(torus(0.0545, 0.005, 32, 8, (0, 0, 0)).rot("y", math.pi / 2.0).move(sx, 0, 0))
        straps.merge(bevel_box(0.022, 0.014, 0.125, 0.002, (sx, -0.056, 0)))
    add(p, "brackets", straps, "chrome", 35)

    # =========================================================================
    # 9. FRENO DE MANO HIDRÁULICO CNC VERTICAL (origen en base)
    # =========================================================================
    p = "rally_handbrake"
    # Base mecanizada en aluminio CNC + bomba hidráulica horizontal
    base = bevel_box(0.044, 0.014, 0.140, 0.002, (0, 0.007, 0))
    for sx in (-0.018, 0.018):
        base.merge(bevel_box(0.008, 0.075, 0.088, 0.002, (sx, 0.044, 0.005)))
    add(p, "bracket", base, "rally_dark", 30)
    # Cilindro maestro hidráulico + depósito
    mc = cyl(0.015, 0.110, "z", (0, 0.036, -0.055), 24, bevel=0.002)
    mc.merge(cyl(0.011, 0.026, "y", (0, 0.060, -0.075), 18, bevel=0.0015))
    add(p, "master_cyl", mc, "alu", 45)
    add(p, "fitting", cyl(0.008, 0.018, "z", (0, 0.036, -0.115), 6), "rally_brass", 25)
    # Palanca ergonómica vertical CNC
    lever = bevel_box(0.014, 0.28, 0.024, 0.003, (0, 0.19, 0.012)).rot("x", -0.14, (0, 0.05, 0.012))
    add(p, "lever", lever, "alu", 35)
    # Empuñadura acanalada de Alcantara / espuma + tapón anodizado
    grip = cyl(0.0165, 0.125, "y", (0, 0.34, -0.026), 24, bevel=0.004).rot("x", -0.14, (0, 0.34, -0.026))
    add(p, "grip", grip, "rally_alcantara", 55)
    add(p, "cap", cyl(0.016, 0.014, "y", (0, 0.405, -0.035), 24, bevel=0.003), "rally_accent", 45)

    # =========================================================================
    # 10. PALANCA DE CAMBIO SECUENCIAL RALLY (origen en base)
    # =========================================================================
    p = "rally_shifter"
    add(p, "tower", bevel_box(0.082, 0.062, 0.092, 0.004, (0, 0.031, 0)), "rally_dark", 35)
    add(p, "boot", cyl(0.032, 0.048, "y", (0, 0.075, 0), 20, r2=0.014), "rubber", 50)
    add(p, "shaft", cyl(0.0085, 0.24, "y", (0, 0.21, 0), 20), "chrome", 45)
    # Pomo ergonómico tipo lágrima de competición
    knob_prof = [
        (0.0, 0.0), (0.012, 0.0), (0.016, 0.018), (0.021, 0.042),
        (0.022, 0.062), (0.018, 0.076), (0.010, 0.082), (0.0, 0.084),
    ]
    knob = lathe(knob_prof, 28, closed=False).rot("x", -math.pi / 2.0).move(0, 0.32, 0)
    add(p, "knob", knob, "rally_alcantara", 60)
    add(p, "ring", cyl(0.014, 0.014, "y", (0, 0.312, 0), 20, bevel=0.002), "rally_accent", 40)

    # =========================================================================
    # 11. ASIENTO BAQUET FIA DE CARBONO CON OREJERAS (origen base centro, cara +Z)
    # =========================================================================
    p = "rally_bucket_seat"
    # Carcasa exterior de carbono anatómica (base + respaldo inclinado + pétalos laterales + orejeras Halo)
    shell = Geo()
    # Base del baquet
    shell.merge(bevel_box(0.45, 0.065, 0.48, 0.022, (0, 0.055, 0.02)))
    # Respaldo curvado hacia atrás
    shell.merge(bevel_box(0.44, 0.78, 0.075, 0.026, (0, 0.44, -0.20)).rot("x", -0.18, (0, 0.08, -0.18)))
    # Pétalos laterales de muslo, cintura y hombros
    for sx in (-1, 1):
        # Soporte lateral de muslos
        shell.merge(bevel_box(0.065, 0.14, 0.44, 0.018, (sx * 0.215, 0.11, 0.02)).rot("z", -sx * 0.16, (sx * 0.215, 0.06, 0.02)))
        # Soporte lateral de costillas
        shell.merge(bevel_box(0.068, 0.44, 0.19, 0.020, (sx * 0.215, 0.34, -0.12)).rot("x", -0.18, (0, 0.08, -0.18)).rot("y", -sx * 0.18, (sx * 0.215, 0.34, -0.12)))
        # Orejeras FIA Halo protectoras de cabeza
        shell.merge(bevel_box(0.058, 0.22, 0.21, 0.018, (sx * 0.185, 0.72, -0.16)).rot("x", -0.14, (0, 0.72, -0.16)).rot("y", -sx * 0.22, (sx * 0.185, 0.72, -0.16)))
        # Guías laterales metálicas de anclaje al suelo
        add(p, f"rail_{sx}", bevel_box(0.012, 0.065, 0.42, 0.002, (sx * 0.19, 0.028, 0.01)), "rally_dark", 30)
    add(p, "shell", shell.box_uv(2.5), "rally_carbon", 50)

    # Cojines interiores de Alcantara acolchados (base partida + respaldo + reposacabezas)
    pads = Geo()
    pads.merge(bevel_box(0.35, 0.055, 0.34, 0.018, (0, 0.095, -0.02)))
    for sx in (-0.095, 0.095):
        pads.merge(bevel_box(0.155, 0.062, 0.14, 0.020, (sx, 0.105, 0.18)))
    pads.merge(bevel_box(0.34, 0.56, 0.052, 0.018, (0, 0.39, -0.155)).rot("x", -0.18, (0, 0.08, -0.18)))
    pads.merge(bevel_box(0.24, 0.18, 0.055, 0.018, (0, 0.73, -0.225)).rot("x", -0.14, (0, 0.73, -0.225)))
    add(p, "cushions", pads, "rally_alcantara", 55)

    # Marcos pasacinturones FIA en los hombros
    grommets = Geo()
    for sx in (-0.095, 0.095):
        grommets.merge(bevel_box(0.075, 0.042, 0.095, 0.008, (sx, 0.59, -0.22)).rot("x", -0.18, (0, 0.08, -0.18)))
    add(p, "harness_slots", grommets, "darkchrome", 35)

    # =========================================================================
    # 12. BIDÓN METÁLICO SAFARI / JERRY CAN 20L (origen centro, de pie en Y)
    # =========================================================================
    p = "rally_jerrycan"
    # Cuerpo biselado de acero estampado (ancho X=0.165, alto Y=0.44, fondo Z=0.33)
    can = bevel_box(0.162, 0.41, 0.325, 0.018, (0, 0, 0))
    # Estampado en X característico en ambas caras laterales
    for sx in (-0.082, 0.082):
        for ang in (0.68, -0.68):
            can.merge(bevel_box(0.010, 0.026, 0.25, 0.004, (sx, -0.02, 0)).rot("x", ang, (sx, -0.02, 0)))
    # Triple asa superior tubular
    for sx in (-0.052, 0.0, 0.052):
        can.merge(cyl(0.008, 0.175, "z", (sx, 0.232, -0.03), 12))
    for sz in (-0.115, 0.055):
        can.merge(bevel_box(0.132, 0.042, 0.018, 0.004, (0, 0.214, sz)))
    add(p, "body", can, "red", 40)
    # Boca de llenado inclinada + tapón de cierre de leva metálico
    spout = cyl(0.022, 0.058, "y", (0, 0.228, 0.112), 20, bevel=0.003).rot("x", 0.34, (0, 0.205, 0.105))
    spout.merge(bevel_box(0.036, 0.016, 0.052, 0.003, (0, 0.255, 0.124)).rot("x", 0.34, (0, 0.255, 0.124)))
    add(p, "cap", spout, "rally_dark", 35)

    # =========================================================================
    # 13. DISCO AERODINÁMICO TURBOFAN RALLY (radio de diseño 0.22, cara exterior +Z)
    # =========================================================================
    p = "rally_turbofan"
    # Plato cóncavo aerodinámico torneado (48 seg) con labio exterior y anillo de extracción
    disc_prof = [
        (0.042, 0.020),
        (0.074, 0.018),
        (0.082, 0.012),
        (0.132, 0.006),
        (0.188, 0.012),
        (0.216, 0.024),
        (0.220, 0.022),
        (0.220, 0.004),
        (0.195, -0.002),
        (0.082, -0.004),
        (0.042, 0.002),
    ]
    add(p, "dish", lathe(disc_prof, 48, closed=True), "rally_accent", 48)
    # 20 álabes radiales curvos de extracción de aire caliente de los frenos
    vanes = Geo()
    for k in range(20):
        a = 2.0 * math.pi * k / 20.0
        vane = bevel_box(0.072, 0.011, 0.016, 0.002, (0.148, 0, 0.016))
        vane.rot("z", 0.32, (0.148, 0, 0.016))
        vane.rot("z", a)
        vanes.merge(vane)
    add(p, "vanes", vanes, "rally_dark", 35)
    # Aro de carbono perimetral con 10 micro-tornillos
    add(p, "outer_ring", torus(0.214, 0.006, 48, 10, (0, 0, 0.022)), "rally_carbon", 50)
    bolts = ring_of(lambda: cyl(0.004, 0.006, "z", (0, 0, 0), 6), 10, 0.095, 0.015, 0.0)
    add(p, "bolts", bolts, "chrome", 25)
    # Tuerca monotuerca hexagonal anodizada central + clip de seguridad rojo
    nut = cyl(0.040, 0.020, "z", (0, 0, 0.022), 6, bevel=0.003)
    nut.merge(cyl(0.026, 0.018, "z", (0, 0, 0.032), 24, bevel=0.002))
    add(p, "centerlock", nut, "rally_brass", 30)
    add(p, "clip", torus(0.022, 0.0032, 24, 8, (0, 0, 0.039)), "red", 50)

    return parts


# --------------------------------------------------------------------------- Fusión en GLB 2.0
def merge_parts_into_glb(glb_path, new_parts):
    raw = glb_path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, "GLB inválido"

    j_len, j_type = struct.unpack_from("<II", raw, 12)
    assert j_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + j_len].decode("utf-8"))

    b_off = 20 + j_len
    b_len, b_type = struct.unpack_from("<II", raw, b_off)
    assert b_type == 0x004E4942
    bin_buf = bytearray(raw[b_off + 8 : b_off + 8 + b_len])

    def pad4(buf):
        while len(buf) % 4 != 0:
            buf.append(0)

    pad4(bin_buf)

    # Índice de materiales por nombre
    mat_index = {m["name"]: i for i, m in enumerate(gltf.get("materials", []))}

    ROLE_COLORS = {
        "rally_lamp": [1.0, 0.96, 0.85, 1.0],
        "rally_lens": [0.92, 0.96, 1.0, 1.0],
        "rally_carbon": [0.05, 0.05, 0.06, 1.0],
        "rally_dark": [0.09, 0.10, 0.12, 1.0],
        "rally_reflector": [0.95, 0.96, 0.98, 1.0],
        "rally_brass": [0.82, 0.64, 0.22, 1.0],
        "rally_alcantara": [0.08, 0.08, 0.09, 1.0],
        "rally_mesh": [0.06, 0.06, 0.07, 1.0],
        "rally_accent": [0.95, 0.62, 0.05, 1.0],
    }

    def get_mat(role):
        if role in mat_index:
            return mat_index[role]
        col = ROLE_COLORS.get(role, [0.5, 0.5, 0.5, 1.0])
        idx = len(gltf["materials"])
        gltf["materials"].append({
            "name": role,
            "pbrMetallicRoughness": {"baseColorFactor": col, "metallicFactor": 0.2, "roughnessFactor": 0.5},
        })
        mat_index[role] = idx
        return idx

    def append_accessor(data_bytes, count, comp_type, acc_type, target, minmax=None):
        pad4(bin_buf)
        bv_idx = len(gltf["bufferViews"])
        bv = {"buffer": 0, "byteOffset": len(bin_buf), "byteLength": len(data_bytes)}
        if target is not None:
            bv["target"] = target
        gltf["bufferViews"].append(bv)
        bin_buf.extend(data_bytes)
        acc_idx = len(gltf["accessors"])
        acc = {
            "bufferView": bv_idx,
            "componentType": comp_type,
            "count": count,
            "type": acc_type,
        }
        if minmax is not None:
            acc["min"] = minmax[0]
            acc["max"] = minmax[1]
        gltf["accessors"].append(acc)
        return acc_idx

    # Quitar nodos raíz antiguos si estamos reemplazando una pieza existente (p.ej. lamp_projector)
    replace_names = {"part_" + k for k in new_parts.keys()}
    scene_nodes = gltf["scenes"][0]["nodes"]
    gltf["scenes"][0]["nodes"] = [ni for ni in scene_nodes if gltf["nodes"][ni].get("name") not in replace_names]

    added_meshes = 0
    for part_name, items in new_parts.items():
        child_indices = []
        for mesh_name, geo, role, smooth_deg, outward in items:
            pos, nor, uv, idx = geo_to_buffers(geo, smooth_deg=smooth_deg, ensure_outward=outward)
            if not idx:
                continue
            nv = len(pos) // 3
            xs, ys, zs = pos[0::3], pos[1::3], pos[2::3]
            pos_b = struct.pack(f"<{len(pos)}f", *pos)
            nor_b = struct.pack(f"<{len(nor)}f", *nor)
            uv_b = struct.pack(f"<{len(uv)}f", *uv)
            if nv <= 65535:
                idx_b = struct.pack(f"<{len(idx)}H", *idx)
                idx_ct = 5123  # UNSIGNED_SHORT
            else:
                idx_b = struct.pack(f"<{len(idx)}I", *idx)
                idx_ct = 5125  # UNSIGNED_INT

            acc_pos = append_accessor(pos_b, nv, 5126, "VEC3", 34962, ([min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]))
            acc_nor = append_accessor(nor_b, nv, 5126, "VEC3", 34962)
            acc_uv = append_accessor(uv_b, nv, 5126, "VEC2", 34962)
            acc_idx = append_accessor(idx_b, len(idx), idx_ct, "SCALAR", 34963)

            mesh_idx = len(gltf["meshes"])
            full_name = f"part_{part_name}_{mesh_name}"
            gltf["meshes"].append({
                "name": full_name,
                "primitives": [{
                    "attributes": {"POSITION": acc_pos, "NORMAL": acc_nor, "TEXCOORD_0": acc_uv},
                    "indices": acc_idx,
                    "material": get_mat(role),
                }],
            })
            node_idx = len(gltf["nodes"])
            gltf["nodes"].append({"name": full_name, "mesh": mesh_idx})
            child_indices.append(node_idx)
            added_meshes += 1

        root_idx = len(gltf["nodes"])
        gltf["nodes"].append({"name": f"part_{part_name}", "children": child_indices})
        gltf["scenes"][0]["nodes"].append(root_idx)

    pad4(bin_buf)
    gltf["buffers"][0]["byteLength"] = len(bin_buf)

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    out = bytearray()
    out += struct.pack("<III", 0x46546C67, 2, total)
    out += struct.pack("<II", len(json_bytes), 0x4E4F534A)
    out += json_bytes
    out += struct.pack("<II", len(bin_buf), 0x004E4942)
    out += bin_buf

    glb_path.write_bytes(out)
    print(f"GLB actualizado: {len(new_parts)} piezas ({added_meshes} mallas), total {len(out)} bytes")


if __name__ == "__main__":
    parts = build_all_realistic_parts()
    merge_parts_into_glb(GLB_PATH, parts)
