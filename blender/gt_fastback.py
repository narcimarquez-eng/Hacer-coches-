"""Genera la carrocería completa GT Fastback 2026 en Blender 4.0 con SubSurf y shape keys paramétricas.

Uso (sin interfaz):
    blender -b --factory-startup --python blender/gt_fastback.py

Coordenadas de diseño = app (three.js):
    +X = derecha del coche (o izquierda según simetría), +Y = arriba, +Z = morro delantero
    Conversión interna a Blender (Z arriba): (x, y, z) -> (x, -z, y)
    Al exportar con export_yup=True vuelve a three.js exactamente igual.

Shape keys paramétricas sincronizadas en TODAS las mallas:
    - length   (-1..+1): alarga/acorta batalla y carrocería manteniendo pasos de rueda circulares
    - width    ( 0..+1): ensanche widebody en aletas delanteras, traseras, taloneras y difusor
    - roofLow  (-1..+1): rebaja o eleva la cúpula fastback y acristalamiento
    - noseDrop ( 0..+1): baja y afila el morro shark-nose y el visor frontal
    - ducktail ( 0..+1): eleva el labio ducktail integrado y proyecta las aletas del difusor
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gt_fastback.glb')

# ── Dimensiones base del GT Fastback 2026 (metros) ──
Z_REAR = -2.42
Z_FRONT = 2.42
AXLE_F = 1.46
AXLE_R = -1.46
WHEEL_R = 0.362
ARCH_R = 0.398
ARCH_CY = WHEEL_R

ROLES = {
    'paint':      (0.18, 0.24, 0.34),
    'roof':       (0.04, 0.045, 0.055),
    'glass':      (0.06, 0.09, 0.13),
    'gloss':      (0.015, 0.016, 0.02),
    'dark':       (0.03, 0.032, 0.036),
    'plastic':    (0.06, 0.065, 0.07),
    'carbon':     (0.05, 0.05, 0.055),
    'chrome':     (0.92, 0.93, 0.95),
    'darkchrome': (0.24, 0.26, 0.30),
    'alu':        (0.76, 0.78, 0.82),
    'light':      (0.96, 0.98, 1.0),
    'light_red':  (0.98, 0.06, 0.03),
    'amber':      (1.0, 0.52, 0.04),
    'lens':       (0.82, 0.88, 0.94),
    'mirror':     (0.85, 0.88, 0.92),
    'rubber':     (0.05, 0.05, 0.055),
    'leather':    (0.14, 0.10, 0.08),
    'dash':       (0.07, 0.07, 0.075),
    'screen_wide': (0.04, 0.12, 0.28),
    'ambient':    (0.12, 0.55, 1.0),
    'plate':      (0.95, 0.95, 0.96),
    'panel_gap':  (0.02, 0.02, 0.025),
}

MATS = {}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    for name, col in ROLES.items():
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*col, 1.0)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            bsdf.inputs['Base Color'].default_value = (*col, 1.0)
        MATS[name] = m


def smooth01(x, a, b):
    if b == a:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def lerp(a, b, t):
    return a + (b - a) * t


def interp_curve(z, pts):
    """Interpolación Catmull-Rom monótona/suave por tramos con control en extremos."""
    if z <= pts[0][0]:
        return pts[0][1]
    if z >= pts[-1][0]:
        return pts[-1][1]
    n = len(pts)
    for i in range(n - 1):
        z0, y0 = pts[i]
        z1, y1 = pts[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / max(1e-9, z1 - z0)
            p_prev = pts[max(0, i - 1)]
            p_next = pts[min(n - 1, i + 2)]
            m0 = (y1 - p_prev[1]) / max(1e-6, z1 - p_prev[0]) * (z1 - z0)
            m1 = (p_next[1] - y0) / max(1e-6, p_next[0] - z0) * (z1 - z0)
            # Evitar sobrepasos bruscos en mesetas
            m0 = clamp(m0, -2.5 * abs(y1 - y0) - 0.02, 2.5 * abs(y1 - y0) + 0.02)
            m1 = clamp(m1, -2.5 * abs(y1 - y0) - 0.02, 2.5 * abs(y1 - y0) + 0.02)
            t2 = t * t
            t3 = t2 * t
            return (2*t3 - 3*t2 + 1)*y0 + (t3 - 2*t2 + t)*m0 + (-2*t3 + 3*t2)*y1 + (t3 - t2)*m1
    return pts[-1][1]


# ── Curvas maestras de perfil y planta del GT Fastback 2026 ──
BELT_PTS = [
    (-2.42, 0.735),
    (-2.34, 0.855),
    (-2.12, 0.875),
    (-1.68, 0.888),
    (-1.42, 0.892),  # cadera musculosa trasera
    (-0.92, 0.866),
    (-0.20, 0.838),
    ( 0.55, 0.818),
    ( 0.92, 0.812),  # base del parabrisas
    ( 1.22, 0.812),
    ( 1.46, 0.808),  # corona fluida de aleta delantera (sin efecto globo)
    ( 1.84, 0.770),
    ( 2.14, 0.704),
    ( 2.32, 0.628),
    ( 2.42, 0.542),  # morro shark-nose afilado
]

CENTER_DECK_PTS = [
    (-2.42, 0.745),
    (-2.35, 0.885),  # pequeño labio ducktail integrado
    (-2.22, 0.875),
    (-2.00, 0.882),  # base de la luneta fastback
    ( 0.92, 0.806),  # base parabrisas (entre capó y cristal)
    ( 1.24, 0.792),
    ( 1.50, 0.768),  # valle sutil del capó entre aletas fluidas
    ( 1.84, 0.722),
    ( 2.14, 0.654),
    ( 2.32, 0.590),
    ( 2.42, 0.525),
]

SILL_PTS = [
    (-2.42, 0.270),  # recogida limpia para el difusor
    (-2.20, 0.202),
    (-1.86, 0.162),
    (-1.05, 0.145),
    ( 0.00, 0.142),
    ( 1.05, 0.145),
    ( 1.86, 0.155),
    ( 2.22, 0.164),
    ( 2.42, 0.180),  # labio delantero bajo
]

WIDTH_MID_PTS = [
    (-2.42, 0.695),
    (-2.28, 0.848),
    (-2.04, 0.932),
    (-1.66, 0.984),
    (-1.46, 0.996),  # máxima anchura trasera
    (-0.96, 0.954),
    (-0.35, 0.932),  # cintura de avispa en puertas
    ( 0.45, 0.932),
    ( 0.96, 0.952),
    ( 1.46, 0.980),  # aleta delantera enrasada con llanta 21"
    ( 1.90, 0.946),
    ( 2.16, 0.876),
    ( 2.32, 0.778),
    ( 2.42, 0.618),
]

ROOF_CENTER_PTS = [
    (-2.02, 0.882),
    (-1.72, 0.986),
    (-1.35, 1.116),
    (-0.96, 1.232),
    (-0.56, 1.304),
    (-0.18, 1.326),  # ápice fastback
    ( 0.16, 1.308),
    ( 0.42, 1.252),  # cabecera superior del parabrisas (curva continua sin escalón!)
    ( 0.66, 1.065),
    ( 0.92, 0.812),
]

ROOF_WIDTH_PTS = [
    (-2.02, 0.668),
    (-1.68, 0.642),
    (-1.30, 0.624),
    (-0.90, 0.618),
    (-0.48, 0.618),
    (-0.12, 0.622),
    ( 0.22, 0.624),
    ( 0.44, 0.620),
    ( 0.70, 0.695),
    ( 0.92, 0.785),
]


def y_belt(z):
    return interp_curve(z, BELT_PTS)


def y_center_deck(z):
    return interp_curve(z, CENTER_DECK_PTS)


def y_sill(z):
    return interp_curve(z, SILL_PTS)


def half_w(z):
    return interp_curve(z, WIDTH_MID_PTS)


def y_roof(z):
    return interp_curve(z, ROOF_CENTER_PTS)


def x_roof(z):
    return interp_curve(z, ROOF_WIDTH_PTS)


def arch_info(z):
    """Devuelve (altura_minima_del_paso_rueda, peso_flare_aleta, en_arco)."""
    y_bot = y_sill(z)
    flare = 0.0
    in_arch = False
    for az, f_amp in ((AXLE_F, 0.030), (AXLE_R, 0.042)):
        dz = abs(z - az)
        if dz < ARCH_R:
            ya = ARCH_CY + math.sqrt(max(0.0, ARCH_R * ARCH_R - dz * dz))
            if ya > y_bot:
                y_bot = ya
                in_arch = True
        # Ensanchamiento muscular suave C1 alrededor de todo el paso de rueda
        u = dz / (ARCH_R * 1.62)
        if u < 1.0:
            flare = max(flare, f_amp * (1.0 - u * u) ** 2)
    return y_bot, flare, in_arch


def body_surface_point(z, v):
    """Punto de la chapa exterior (lado +X >= 0) continuo sin saltos en arcos.
    v=0: borde inferior (talonera o labio circular del paso de rueda)
    v=0.62: hombro principal / cresta de cintura
    v=1.0: eje central (x=0) sobre capó o maletero
    """
    yb, flare, _in_arch = arch_info(z)
    yt = y_belt(z)
    yc = y_center_deck(z)
    hw = half_w(z)

    # Recogida delantera/trasera suave hacia las fascias
    end_f = smooth01(z, 2.02, 2.42)
    end_r = smooth01(-z, 2.02, 2.42)
    end_k = max(end_f, end_r)

    # v_sh FIJO en todo el coche para evitar cualquier pliegue/escalón en inicio y fin de arco
    h_span = max(0.04, yt - yb)
    v_sh = 0.62

    # Altura suave de la línea de hombro: en zonas bajas (puertas) usa 88% del flanco; sobre el arco se acerca a yt
    sh_frac = lerp(0.88, 0.94, smooth01(h_span, 0.14, 0.06))
    y_sh = yb + h_span * sh_frac

    # Sección lateral continua con undercut inferior en puertas + panza tensa + flare suave en arcos
    door_zone = smooth01(z, -1.08, -0.52) * (1.0 - smooth01(z, 0.52, 1.08))
    # Amortiguamos el undercut cuando h_span es corto sobre el paso de rueda para que el labio sea tenso y limpio
    arch_damp = smooth01(h_span, 0.12, 0.45)

    x_sh = max(0.04, hw - 0.028 * (1.0 - 0.45 * end_k) + flare * 0.62 * (1.0 - 0.35 * end_k))

    if v <= v_sh:
        t = v / v_sh
        y = lerp(yb, y_sh, t)
        undercut = -0.036 * (1.0 - smooth01(t, 0.0, 0.44)) * (0.28 + 0.72 * door_zone) * arch_damp
        bulge = 0.022 * math.sin(math.pi * clamp(t * 0.92, 0.0, 1.0)) * (1.0 - 0.55 * end_k)
        arch_lip = flare * math.sin(math.pi * clamp(t * 0.78 + 0.14, 0.0, 1.0)) * (1.0 - 0.35 * end_k)
        top_tuck = -0.028 * (1.0 - 0.45 * end_k) * (smooth01(t, 0.65, 1.0) ** 1.35)
        x = max(0.04, hw + undercut + bulge + arch_lip + top_tuck)
        return (x, y, z)
    else:
        t = (v - v_sh) / (1.0 - v_sh)  # 0 = hombro, 1 = eje central x=0
        x = x_sh * (1.0 - t)
        # Cresta sutil y fluida sobre las aletas delanteras (sin efecto globo)
        fender_ridge = 0.0
        if 0.65 < z < 2.38:
            fz = smooth01(z, 0.65, 1.35) * (1.0 - smooth01(z, 1.72, 2.38))
            fender_ridge = 0.018 * fz * math.exp(-((t - 0.24) / 0.24) ** 2)
        # Músculo progresivo sobre las caderas traseras
        haunch_ridge = 0.0
        if -2.32 < z < -0.68:
            rz = smooth01(-z, 0.68, 1.38) * (1.0 - smooth01(-z, 1.75, 2.32))
            haunch_ridge = 0.024 * rz * math.exp(-((t - 0.24) / 0.26) ** 2)
        s = smooth01(t, 0.0, 0.46)
        base_y = lerp(y_sh, yt, s)
        c_blend = smooth01(t, 0.28, 1.0)
        y = lerp(base_y, yc, c_blend) + fender_ridge + haunch_ridge
        # En el habitáculo (-1.92..0.90) bajamos el panel interior bajo el acristalamiento sin z-fighting
        if -1.92 < z < 0.86 and t > 0.42:
            cab_dip = smooth01(z, -1.92, -1.55) * (1.0 - smooth01(z, 0.65, 0.86)) * smooth01(t, 0.42, 0.68)
            y -= 0.08 * cab_dip
        return (x, y, z)


def build_z_stations():
    """Genera estaciones Z densas y circulares exactas en ambos pasos de rueda."""
    def arc_zs(az):
        # 41 estaciones por arco concentradas angularmente -> círculo suave sin facetado
        return [az - ARCH_R * math.cos(math.pi * i / 40) for i in range(41)]

    zs = []
    r_a0 = AXLE_R - ARCH_R
    r_a1 = AXLE_R + ARCH_R
    f_a0 = AXLE_F - ARCH_R
    f_a1 = AXLE_F + ARCH_R

    for i in range(20):
        zs.append(lerp(Z_REAR, r_a0 - 0.010, i / 19))
    zs.extend(arc_zs(AXLE_R))
    for i in range(28):
        zs.append(lerp(r_a1 + 0.012, f_a0 - 0.012, i / 27))
    zs.extend(arc_zs(AXLE_F))
    for i in range(20):
        zs.append(lerp(f_a1 + 0.010, Z_FRONT, i / 19))

    out = []
    for z in zs:
        if not out or z - out[-1] > 1e-4:
            out.append(z)
    return out


# ── Utilidad de malla: app (x,y,z) -> Blender (x, -z, y) + mirroring opcional + normales limpias ──
class MeshBuilder:
    def __init__(self):
        self.v = []
        self.f = []
        self.uv = []

    def add_v(self, p, uv=(0.0, 0.0)):
        self.v.append(p)
        self.uv.append(uv)
        return len(self.v) - 1

    def add_quad(self, a, b, c, d):
        self.f.append([a, b, c, d])

    def add_tri(self, a, b, c):
        self.f.append([a, b, c])

    def mirror_x(self):
        """Duplica todas las caras reflejadas en X=0 invirtiendo el orden para mantener normales hacia fuera."""
        n = len(self.v)
        for i in range(n):
            x, y, z = self.v[i]
            self.v.append((-x, y, z))
            self.uv.append(self.uv[i])
        nf = len(self.f)
        for i in range(nf):
            face = self.f[i]
            self.f.append([idx + n for idx in reversed(face)])

    def add_box(self, cx, cy, cz, sx, sy, sz, rot_x=0.0, rot_y=0.0, rot_z=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        corners = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy,  hz), (hx, -hy,  hz), (hx, hy,  hz), (-hx, hy,  hz),
        ]
        cxr, sxr = math.cos(rot_x), math.sin(rot_x)
        cyr, syr = math.cos(rot_y), math.sin(rot_y)
        czr, szr = math.cos(rot_z), math.sin(rot_z)
        base = len(self.v)
        for (x, y, z) in corners:
            if rot_x:
                y, z = y * cxr - z * sxr, y * sxr + z * cxr
            if rot_y:
                x, z = x * cyr + z * syr, -x * syr + z * cyr
            if rot_z:
                x, y = x * czr - y * szr, x * szr + y * czr
            self.add_v((x + cx, y + cy, z + cz))
        quads = [
            (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
            (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7),
        ]
        for q in quads:
            self.f.append([base + i for i in q])

    def add_grid(self, rows, closed_v=False):
        """rows: lista de filas de tuplas (x, y, z)."""
        nr = len(rows)
        nc = len(rows[0])
        idx = []
        for r in range(nr):
            row_i = []
            for c in range(nc):
                row_i.append(self.add_v(rows[r][c], (c / max(1, nc - 1), r / max(1, nr - 1))))
            idx.append(row_i)
        for r in range(nr - 1):
            c_lim = nc if closed_v else nc - 1
            for c in range(c_lim):
                c1 = (c + 1) % nc
                self.add_quad(idx[r][c], idx[r + 1][c], idx[r + 1][c1], idx[r][c1])


def sweep_tube(mb, pts, rx, ry, segs=12, closed_caps=True):
    """Barre una sección elíptica a lo largo de una polilínea en coords app."""
    rings = []
    up_ref = Vector((0.0, 1.0, 0.0))
    for i, pt in enumerate(pts):
        p = Vector(pt)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            t = (p - Vector(pts[-2])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        ref = up_ref if abs(t.dot(up_ref)) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = t.cross(ref).normalized()
        up = side.cross(t).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            q = p + side * (math.cos(a) * rx) + up * (math.sin(a) * ry)
            ring.append(mb.add_v((q.x, q.y, q.z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            k1 = (k + 1) % segs
            mb.add_quad(r0[k], r1[k], r1[k1], r0[k1])
    if closed_caps and len(rings) >= 2:
        c0 = mb.add_v(pts[0])
        c1 = mb.add_v(pts[-1])
        for k in range(segs):
            k1 = (k + 1) % segs
            mb.add_tri(c0, rings[0][k1], rings[0][k])
            mb.add_tri(c1, rings[-1][k], rings[-1][k1])


def create_mesh_obj(root, name, mb, role, weld=True, smooth_angle=48.0, subsurf=0, bevel=0.0, bevel_segs=2, recalc=True, preserve_uv=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, -z, y) for (x, y, z) in mb.v], [], mb.f)
    me.validate()
    if preserve_uv and len(mb.uv) == len(mb.v):
        uv_layer = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                uv_layer.data[li].uv = mb.uv[vi]
    bm = bmesh.new()
    bm.from_mesh(me)
    if weld:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5e-4)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    for p in me.polygons:
        p.use_smooth = True

    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    me.materials.append(MATS[role])

    if bevel > 0.0:
        bv = ob.modifiers.new('Bevel', 'BEVEL')
        bv.width = bevel
        bv.segments = bevel_segs
        bv.limit_method = 'ANGLE'
        bv.angle_limit = math.radians(40)
    if subsurf > 0:
        ss = ob.modifiers.new('Subsurf', 'SUBSURF')
        ss.levels = subsurf
        ss.render_levels = subsurf
    if smooth_angle < 179.0:
        es = ob.modifiers.new('EdgeSplit', 'EDGE_SPLIT')
        es.split_angle = math.radians(smooth_angle)

    # Aplicamos modificadores ANTES de crear las shape keys (requisito de glTF morph targets)
    if ob.modifiers:
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        for mod in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


# ── Deformación paramétrica compartida (shape keys sincronizadas en TODAS las mallas) ──
def deform_gt(key, x, y, z):
    """Aplica la deformación analítica en coords app (x, y, z)."""
    ax = abs(x)
    sx = -1.0 if x < 0 else 1.0

    if key == 'length':
        # Alarga/acorta batalla y carrocería manteniendo circulares los pasos de rueda alrededor de ±1.46
        dz = 0.0
        if z > AXLE_F - ARCH_R:
            t = smooth01(z, AXLE_F - ARCH_R - 0.16, AXLE_F - ARCH_R)
            dz = 0.14 * t
        elif z < AXLE_R + ARCH_R:
            t = smooth01(-z, -(AXLE_R + ARCH_R) - 0.16, -(AXLE_R + ARCH_R))
            dz = -0.14 * t
        else:
            # Interpolación lineal suave dentro de la cabina entre ejes
            dz = 0.14 * (z / (AXLE_F - ARCH_R))
        return (x, y, z + dz)

    if key == 'width':
        # Widebody GT3 / Touring: ensancha aletas, pasos de rueda y bajos sin engordar el techo
        low_w = 1.0 - smooth01(y, 0.78, 1.04)
        outer_w = smooth01(ax, 0.25, 0.85)
        # Mayor ensanche sobre pasos de rueda traseros y delanteros
        f_arch = math.exp(-((z - AXLE_F) / 0.68) ** 2)
        r_arch = math.exp(-((z - AXLE_R) / 0.72) ** 2)
        mid_k = 0.42 + 0.58 * max(f_arch, r_arch * 1.15)
        dx = 0.072 * low_w * outer_w * mid_k
        return (sx * (ax + dx), y, z)

    if key == 'roofLow':
        # Rebaja la cúpula fastback y ventanillas manteniendo intacta la cintura
        if y > 0.78 and -2.06 < z < 0.96:
            ky = smooth01(y, 0.80, 1.24)
            kz = smooth01(z, -2.06, -1.55) * (1.0 - smooth01(z, 0.68, 0.96))
            dy = -0.078 * ky * kz
            return (x, y + dy, z)
        return (x, y, z)

    if key == 'noseDrop':
        # Morro Shark-Nose más bajo y agresivo
        if z > 1.38:
            kz = smooth01(z, 1.38, 2.42)
            ky = smooth01(y, 0.16, 0.72)
            dy = -0.058 * kz * ky
            dz = 0.048 * (kz ** 1.4) * (0.45 + 0.55 * smooth01(y, 0.25, 0.58))
            return (x, y + dy, z + dz)
        return (x, y, z)

    if key == 'ducktail':
        # Eleva y proyecta el labio ducktail integrado y enfatiza la caída del difusor
        dy = 0.0
        dz = 0.0
        if z < -1.86 and y > 0.66:
            kz = smooth01(-z, 1.86, 2.38)
            ky = smooth01(y, 0.66, 0.86)
            dy += 0.076 * (kz ** 1.35) * ky
            dz -= 0.048 * (kz ** 1.5) * ky
        elif z < -1.96 and y < 0.36:
            kz = smooth01(-z, 1.96, 2.42)
            dz -= 0.036 * kz * (1.0 - smooth01(y, 0.18, 0.36))
        return (x, y + dy, z + dz)

    return (x, y, z)


def apply_shape_keys(objs):
    """Añade Basis + las 5 shape keys sincronizadas a todas las mallas."""
    key_names = ['length', 'width', 'roofLow', 'noseDrop', 'ducktail']
    for ob in objs:
        me = ob.data
        ob.shape_key_add(name='Basis', from_mix=False)
        basis_coords = [v.co.copy() for v in me.vertices]
        for kn in key_names:
            sk = ob.shape_key_add(name=kn, from_mix=False)
            for i, bc in enumerate(basis_coords):
                # Blender (bx, by, bz) -> app (x=bx, y=bz, z=-by)
                ax, ay, az = bc.x, bc.z, -bc.y
                nx, ny, nz = deform_gt(kn, ax, ay, az)
                # app (nx, ny, nz) -> Blender (nx, -nz, ny)
                sk.data[i].co = (nx, -nz, ny)
        # Aseguramos valores por defecto a 0
        for kb in me.shape_keys.key_blocks[1:]:
            kb.value = 0.0
            kb.slider_min = -1.0 if kb.name in ('length', 'roofLow') else 0.0
            kb.slider_max = 1.0


def build_body_shell(root):
    """Construye la chapa principal continua (morro, capó valle, aletas fluidas, puertas, caderas, ducktail, labios de arco)."""
    zs = build_z_stations()
    vs = [0.0, 0.04, 0.10, 0.18, 0.27, 0.36, 0.46, 0.56, 0.62, 0.69, 0.76, 0.83, 0.90, 0.955, 1.0]
    rows = []
    for z in zs:
        _yb, _flare, in_arch = arch_info(z)
        p0 = body_surface_point(z, 0.0)
        lip_depth = 0.056 if in_arch else 0.040
        p_lip = (max(0.02, p0[0] - lip_depth), p0[1] - (0.008 if in_arch else 0.022), z)
        row = [p_lip]
        for v in vs:
            row.append(body_surface_point(z, v))
        rows.append(row)

    mb = MeshBuilder()
    mb.add_grid(rows)

    # Tapa frontal cerrada cosida EXACTAMENTE al borde lateral (v=0..0.62) y superior (v=0.62..1.0)
    zf = Z_FRONT
    vs_cap = [v for v in vs if v >= 0.62]
    f_top = [body_surface_point(zf, v) for v in vs_cap]
    x_sh_f = max(1e-4, f_top[0][0])
    ys_f = y_sill(zf)
    f_rows = []
    for k in range(9):
        t = k / 8.0
        pe = body_surface_point(zf, 0.62 * t)
        row = []
        for (px_t, py_t, _pz) in f_top:
            frac = px_t / x_sh_f  # 1 en borde exterior, 0 en centro x=0
            center_k = 1.0 - frac
            x_cur = pe[0] * frac
            y_cur = lerp(pe[1], lerp(ys_f, py_t, t), center_k ** 0.65)
            # Abombamiento aerodinámico que se anula exactamente en los 4 bordes cosidos
            edge_fade = math.sin(math.pi * t) * (1.0 - frac * frac)
            z_bulge = 0.036 * edge_fade - 0.014 * (1.0 - t) ** 2 * (1.0 - frac * frac)
            row.append((x_cur, y_cur, zf + z_bulge))
        f_rows.append(row)
    mb.add_grid(f_rows)
    f_bot = [(r[0], ys_f - 0.008, r[2] - 0.075) for r in f_rows[0]]
    mb.add_grid([f_bot, f_rows[0]])

    # Tapa trasera cerrada cosida EXACTAMENTE al borde lateral y superior (sin costura en esquina)
    zr = Z_REAR
    r_top = [body_surface_point(zr, v) for v in vs_cap]
    x_sh_r = max(1e-4, r_top[0][0])
    ys_r = y_sill(zr)
    r_rows = []
    for k in range(9):
        t = k / 8.0
        pe = body_surface_point(zr, 0.62 * t)
        row = []
        for (px_t, py_t, _pz) in r_top:
            frac = px_t / x_sh_r
            center_k = 1.0 - frac
            x_cur = pe[0] * frac
            y_cur = lerp(pe[1], lerp(ys_r, py_t, t), center_k ** 0.65)
            edge_fade = math.sin(math.pi * t) * (1.0 - frac * frac)
            z_tuck = 0.046 * (1.0 - t) ** 1.3 * (1.0 - frac * frac) - 0.018 * edge_fade
            row.append((x_cur, y_cur, zr + z_tuck))
        r_rows.append(row)
    mb.add_grid(r_rows)
    r_bot = [(r[0], ys_r - 0.008, r[2] + 0.075) for r in r_rows[0]]
    mb.add_grid([r_bot, r_rows[0]])

    # Simetría X, soldado central y ángulo suave 72° para conservar filo de arco pero fluir en morro/zaga
    mb.mirror_x()
    return create_mesh_obj(root, 'gt_body_paint', mb, 'paint', weld=True, smooth_angle=72.0, subsurf=1)


def build_wheel_wells_and_floor(root):
    """Pasos de rueda cerrados profundos + suelo plano inferior para cero huecos transparentes."""
    mb = MeshBuilder()
    for az in (AXLE_F, AXLE_R):
        rows_well = []
        x_in = 0.52
        x_out = 0.992
        for i in range(41):
            ang = math.pi * i / 40.0
            z = az - ARCH_R * math.cos(ang)
            y = ARCH_CY + (ARCH_R - 0.010) * math.sin(ang)
            rows_well.append([(x_in, y, z), (x_out, y, z)])
        mb.add_grid(rows_well)
        cx_i = mb.add_v((x_in, ARCH_CY, az))
        rim_i = []
        for i in range(41):
            ang = math.pi * i / 40.0
            rim_i.append(mb.add_v((x_in, ARCH_CY + (ARCH_R - 0.010) * math.sin(ang), az - ARCH_R * math.cos(ang))))
        for i in range(40):
            mb.add_tri(cx_i, rim_i[i], rim_i[i + 1])

    zs = [Z_REAR + 0.08, -1.92, -1.04, 0.0, 1.04, 1.92, Z_FRONT - 0.08]
    floor_rows = []
    for z in zs:
        w = 0.50 if abs(abs(z) - AXLE_F) < 0.45 else max(0.45, half_w(z) - 0.14)
        floor_rows.append([(0.0, 0.148, z), (w, 0.148, z)])
    mb.add_grid(floor_rows)
    mb.mirror_x()
    return create_mesh_obj(root, 'gt_wheel_wells', mb, 'plastic', weld=True, smooth_angle=60.0)


def build_greenhouse(root):
    """Habitáculo continuo tipo gota (parabrisas, cristal lateral curvo, techo panorámico, arcos de techo/pilar C, molduras shadowline)."""
    objs = []

    # 1. Parabrisas envolvente curvo (z: 0.92 -> 0.42)
    mb_ws = MeshBuilder()
    ws_rows = []
    for iz in range(11):
        t = iz / 10.0
        z_nom = lerp(0.92, 0.42, t)
        y_nom = y_roof(z_nom)
        xr = x_roof(z_nom) - 0.022
        row = []
        for ix in range(9):
            u = ix / 8.0  # 0 centro -> 1 pilar A
            x = xr * u
            wrap = 0.068 * (1.0 - u * u) * (1.0 - 0.35 * t)
            crown = 0.022 * (1.0 - u * u)
            row.append((x, y_nom + crown - 0.004, z_nom + wrap))
        ws_rows.append(row)
    mb_ws.add_grid(ws_rows)
    mb_ws.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_windshield', mb_ws, 'glass', weld=True, smooth_angle=80.0))

    # 2. Techo panorámico oscuro continuo (z: 0.42 -> -1.16)
    mb_pr = MeshBuilder()
    pr_rows = []
    for iz in range(15):
        t = iz / 14.0
        z_nom = lerp(0.42, -1.16, t)
        y_nom = y_roof(z_nom)
        xr = x_roof(z_nom) - 0.055
        row = []
        for ix in range(9):
            u = ix / 8.0
            x = xr * u
            wrap = (0.044 * (1.0 - t) - 0.038 * t) * (1.0 - u * u)
            crown = 0.024 * (1.0 - u * u)
            row.append((x, y_nom + crown, z_nom + wrap))
        pr_rows.append(row)
    mb_pr.add_grid(pr_rows)
    mb_pr.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_panoramic_roof', mb_pr, 'glass', weld=True, smooth_angle=80.0))

    # 3. Luneta fastback envolvente continua (z: -1.16 -> -2.02)
    mb_rw = MeshBuilder()
    rw_rows = []
    for iz in range(11):
        t = iz / 10.0
        z_nom = lerp(-1.16, -2.02, t)
        y_nom = y_roof(z_nom)
        xr = x_roof(z_nom) - 0.022
        row = []
        for ix in range(9):
            u = ix / 8.0
            x = xr * u
            wrap = -0.052 * (1.0 - u * u) * (0.75 + 0.25 * t)
            crown = 0.018 * (1.0 - u * u)
            row.append((x, y_nom + crown - 0.002, z_nom + wrap))
        rw_rows.append(row)
    mb_rw.add_grid(rw_rows)
    mb_rw.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_glass', mb_rw, 'glass', weld=True, smooth_angle=80.0))

    # 4. Ventanillas laterales CON CURVATURA TRANSVERSAL REAL (tumblehome fluido sin facetado)
    mb_sw = MeshBuilder()
    sw_rows = []
    z_sw0, z_sw1 = -1.58, 0.86
    for iz in range(33):
        tz = iz / 32.0
        z = lerp(z_sw0, z_sw1, tz)
        yb_g = y_belt(z) - 0.010
        yt_g = min(y_roof(z) - 0.016, y_belt(z) + 0.48)
        # Transición suave C1 en cola (estilo fastback) y proa (pilar A)
        if tz < 0.18:
            yt_g = lerp(yb_g + 0.025, yt_g, smooth01(tz, 0.0, 0.18))
        if tz > 0.84:
            yt_g = lerp(yb_g + 0.020, yt_g, smooth01(1.0 - tz, 0.0, 0.16))
        xb = half_w(z) - 0.072
        xt = x_roof(z) - 0.008
        row = []
        for iv in range(9):
            v = iv / 8.0
            bow = 0.026 * math.sin(math.pi * v)
            x = lerp(xb, xt, v) + bow
            y = lerp(yb_g, yt_g, v)
            row.append((x, y, z))
        sw_rows.append(row)
    mb_sw.add_grid(sw_rows)
    mb_sw.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_side_windows', mb_sw, 'glass', weld=True, smooth_angle=85.0))

    # 5. Arcos de techo enrasados (cantrail estilizado) + vela del pilar C curva y continua
    mb_arc = MeshBuilder()
    arc_pts = []
    for i in range(41):
        t = i / 40.0
        z = lerp(-1.98, 0.92, t)
        y = y_roof(z) - 0.004
        x = x_roof(z) - 0.002
        arc_pts.append((x, y, z))
    sweep_tube(mb_arc, arc_pts, 0.024, 0.015, segs=12)
    # Vela del pilar C curva enrasada que funde el marco del cristal lateral con la luneta y la cadera trasera
    cp_rows = []
    for iz in range(11):
        tz = iz / 10.0
        z = lerp(-1.98, -1.42, tz)
        xb = half_w(z) - 0.068
        yb_c = y_belt(z) - 0.008
        xt = x_roof(z) - 0.006
        yt_c = y_roof(z) - 0.008
        row = []
        for iv in range(7):
            v = iv / 6.0
            bow = 0.022 * math.sin(math.pi * v)
            row.append((lerp(xb, xt, v) + bow, lerp(yb_c, yt_c, v), z))
        cp_rows.append(row)
    mb_arc.add_grid(cp_rows)
    mb_arc.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_roof_arches', mb_arc, 'roof', weld=True, smooth_angle=72.0))

    # 6. Moldura shadowline negro brillo: pilar B enrasado, burlete inferior de ventanas, base limpiaparabrisas
    mb_sh = MeshBuilder()
    b_pts = []
    z_b = -0.18
    yb_b = y_belt(z_b) - 0.008
    yt_b = y_roof(z_b) - 0.016
    xb_b = half_w(z_b) - 0.070
    xt_b = x_roof(z_b) - 0.006
    for iv in range(9):
        v = iv / 8.0
        bow = 0.027 * math.sin(math.pi * v)
        b_pts.append((lerp(xb_b, xt_b, v) + bow, lerp(yb_b, yt_b, v), z_b + 0.05 * v))
    sweep_tube(mb_sh, b_pts, 0.015, 0.030, segs=10)
    belt_pts = [(half_w(z) - 0.068, y_belt(z) - 0.004, z) for z in [lerp(-1.58, 0.88, i / 26.0) for i in range(27)]]
    sweep_tube(mb_sh, belt_pts, 0.012, 0.010, segs=8)
    cowl_pts = [(lerp(0.0, 0.80, i / 12.0), y_center_deck(0.92) + 0.005, 0.92 + 0.065 * (1.0 - (i / 12.0) ** 2)) for i in range(13)]
    sweep_tube(mb_sh, cowl_pts, 0.020, 0.012, segs=8)
    mb_sh.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_shadowline_trim', mb_sh, 'gloss', weld=True, smooth_angle=60.0))

    return objs


def build_front_fascia(root):
    """Frontal moderno 2026: visor negro piano, toma baja trapezoidal con lamas, air curtains verticales, splitter moldeado y faros blade Matrix-LED."""
    objs = []

    mb_gl = MeshBuilder()
    intake_rows = []
    for iy in range(4):
        ty = iy / 3.0
        y = lerp(0.220, 0.370, ty)
        rows = []
        for ix in range(13):
            u = ix / 12.0
            x = lerp(0.0, 0.54 - 0.05 * ty, u)
            z = Z_FRONT + 0.032 * math.sin(math.pi * (0.28 + 0.38 * ty)) * (1.0 - 0.55 * u * u) + 0.008
            rows.append((x, y, z))
        intake_rows.append(rows)
    mb_gl.add_grid(intake_rows)
    # Air curtains verticales enrasados en las esquinas
    curtain_pts = []
    for i in range(8):
        t = i / 7.0
        y = lerp(0.24, 0.49, t)
        x = lerp(0.60, 0.66, t)
        z = Z_FRONT - 0.008 - 0.048 * (x / 0.72) ** 2
        curtain_pts.append((x, y, z))
    sweep_tube(mb_gl, curtain_pts, 0.028, 0.015, segs=8)
    # Aleta splitter inferior integrada y recogida en extremos (sin pestaña saliente)
    sp_pts = [(lerp(0.0, 0.68, i / 14.0), 0.164, Z_FRONT + 0.020 - 0.088 * (i / 14.0) ** 2.15) for i in range(15)]
    sweep_tube(mb_gl, sp_pts, 0.010, 0.032, segs=8)
    # Visor superior continuo que une ambos faros ultrafinos
    visor_pts = [(lerp(0.0, 0.70, i / 14.0), lerp(0.512, 0.562, i / 14.0), Z_FRONT + 0.014 - 0.084 * (i / 14.0) ** 2.0) for i in range(15)]
    sweep_tube(mb_gl, visor_pts, 0.019, 0.028, segs=10)
    mb_gl.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_visor', mb_gl, 'gloss', weld=True, smooth_angle=50.0))

    mb_slat = MeshBuilder()
    for y_s in (0.260, 0.300, 0.340):
        pts = [(lerp(0.0, 0.47, i / 10.0), y_s, Z_FRONT + 0.038 - 0.024 * (i / 10.0) ** 2) for i in range(11)]
        sweep_tube(mb_slat, pts, 0.004, 0.008, segs=6)
    mb_slat.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_intake_slats', mb_slat, 'darkchrome', weld=True, smooth_angle=45.0))

    mb_drl = MeshBuilder()
    mb_lens = MeshBuilder()
    drl_top = [
        (0.30, 0.530, Z_FRONT + 0.010),
        (0.47, 0.548, Z_FRONT - 0.004),
        (0.63, 0.568, Z_FRONT - 0.036),
        (0.73, 0.584, Z_FRONT - 0.082),
    ]
    sweep_tube(mb_drl, drl_top, 0.008, 0.0065, segs=8)
    for k in range(4):
        u = k / 3.0
        px = lerp(0.43, 0.65, u)
        py = lerp(0.514, 0.542, u)
        pz = Z_FRONT + 0.010 - 0.062 * u * u
        mb_drl.add_box(px, py, pz, 0.034, 0.013, 0.014, rot_y=0.22 * u)
    sweep_tube(mb_lens, [(p[0], p[1] - 0.006, p[2] + 0.010) for p in drl_top], 0.020, 0.008, segs=8)
    mb_drl.mirror_x()
    mb_lens.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_led', mb_drl, 'light', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'gt_front_lens', mb_lens, 'lens', weld=True, smooth_angle=80.0))

    mb_em = MeshBuilder()
    em_pts = [(0.042 * math.cos(2 * math.pi * k / 24), 0.566 + 0.020 * math.sin(2 * math.pi * k / 24) * 0.65, Z_FRONT - 0.024 + 0.014 * (1 - math.sin(2 * math.pi * k / 24))) for k in range(25)]
    sweep_tube(mb_em, em_pts, 0.004, 0.004, segs=8)
    mb_em.add_box(0.0, 0.566, Z_FRONT - 0.022, 0.056, 0.006, 0.006, rot_x=0.45)
    objs.append(create_mesh_obj(root, 'gt_front_emblem', mb_em, 'chrome', weld=True, smooth_angle=50.0))

    return objs


def build_rear_fascia(root):
    """Zaga moderna 2026: barra OLED continua ahumada de lado a lado, difusor con aletas, matrícula con UV real y dobles salidas ovaladas."""
    objs = []

    mb_cav = MeshBuilder()
    cav_pts = [(lerp(0.0, 0.80, i / 16.0), 0.785 - 0.018 * (i / 16.0) ** 2, Z_REAR - 0.012 + 0.145 * (i / 16.0) ** 2.2) for i in range(17)]
    sweep_tube(mb_cav, cav_pts, 0.024, 0.036, segs=10)
    mb_cav.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_housing', mb_cav, 'gloss', weld=True, smooth_angle=55.0))

    mb_red = MeshBuilder()
    red_pts = [(lerp(0.0, 0.78, i / 16.0), 0.785 - 0.018 * (i / 16.0) ** 2, Z_REAR - 0.024 + 0.145 * (i / 16.0) ** 2.2) for i in range(17)]
    sweep_tube(mb_red, red_pts, 0.008, 0.009, segs=8)
    for k in range(4):
        u = k / 3.0
        bx = lerp(0.54, 0.74, u)
        bz = Z_REAR - 0.020 + 0.145 * (bx / 0.78) ** 2.2
        mb_red.add_box(bx, 0.778 - 0.012 * u, bz, 0.014, 0.038, 0.012, rot_y=-0.38 * u)
    mb_red.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_lightbar', mb_red, 'light_red', weld=True, smooth_angle=60.0))

    mb_rlens = MeshBuilder()
    sweep_tube(mb_rlens, [(p[0], p[1], p[2] - 0.009) for p in red_pts], 0.020, 0.016, segs=8)
    mb_rlens.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_lens', mb_rlens, 'lens', weld=True, smooth_angle=80.0))

    mb_diff = MeshBuilder()
    diff_rows = []
    for iy in range(4):
        t = iy / 3.0
        y = lerp(0.185, 0.345, t)
        row = []
        for ix in range(11):
            u = ix / 10.0
            x = lerp(0.0, 0.72, u)
            z = Z_REAR + 0.088 * (1.0 - t) ** 1.2 + 0.092 * u * u
            row.append((x, y, z))
        diff_rows.append(row)
    mb_diff.add_grid(diff_rows)
    for fx in (0.14, 0.34, 0.50):
        fz = Z_REAR + 0.055 + 0.090 * (fx / 0.72) ** 2
        mb_diff.add_box(fx, 0.235, fz, 0.012, 0.115, 0.165, rot_x=0.22)
    mb_diff.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_diffuser', mb_diff, 'carbon', weld=True, smooth_angle=42.0))

    # Dobles salidas ovaladas más definidas y ligeramente más proyectadas en acabado aluminio/cromo satinado
    mb_ex = MeshBuilder()
    mb_ex_in = MeshBuilder()
    for ex_x in (0.48, 0.61):
        ez = Z_REAR + 0.044 + 0.062 * (ex_x / 0.68) ** 2
        ring_pts = [(ex_x + 0.052 * math.cos(2 * math.pi * k / 24), 0.282 + 0.030 * math.sin(2 * math.pi * k / 24), ez - 0.058) for k in range(25)]
        sweep_tube(mb_ex, ring_pts, 0.0085, 0.018, segs=10)
        mb_ex_in.add_box(ex_x, 0.282, ez - 0.046, 0.088, 0.048, 0.032)
    mb_ex.mirror_x()
    mb_ex_in.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_exhaust_tips', mb_ex, 'alu', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'gt_exhaust_bores', mb_ex_in, 'dark', weld=True, smooth_angle=50.0))

    # Marco oscuro fino + matrícula trasera centrada con UVs explícitos (banda azul a la izquierda mirando desde atrás)
    mb_pl_frame = MeshBuilder()
    mb_pl_frame.add_box(0.0, 0.562, Z_REAR - 0.016, 0.538, 0.124, 0.014, rot_x=-0.06)
    objs.append(create_mesh_obj(root, 'gt_rear_plate_frame', mb_pl_frame, 'gloss', weld=True, smooth_angle=45.0))

    mb_pl = MeshBuilder()
    pz_top = Z_REAR - 0.027
    pz_bot = Z_REAR - 0.021
    # flipY=true en CanvasTexture: v_blender=1.0 mapea al borde superior del canvas tras la exportación glTF
    i0 = mb_pl.add_v(( 0.26, 0.617, pz_top), (0.0, 1.0))
    i1 = mb_pl.add_v((-0.26, 0.617, pz_top), (1.0, 1.0))
    i2 = mb_pl.add_v((-0.26, 0.507, pz_bot), (1.0, 0.0))
    i3 = mb_pl.add_v(( 0.26, 0.507, pz_bot), (0.0, 0.0))
    mb_pl.add_quad(i0, i3, i2, i1)
    objs.append(create_mesh_obj(root, 'gt_rear_plate', mb_pl, 'plate', weld=False, smooth_angle=45.0, recalc=False, preserve_uv=True))

    return objs


def build_side_details(root):
    """Taloneras esculpidas, branquias verticales tras arco delantero, retrovisores en puerta, manillas enrasadas, antena tiburón y shutlines."""
    objs = []

    mb_sk = MeshBuilder()
    sk_pts = [(half_w(z) - 0.018, y_sill(z) + 0.014, z) for z in [lerp(-0.98, 0.98, i / 18.0) for i in range(19)]]
    sweep_tube(mb_sk, sk_pts, 0.036, 0.016, segs=8)
    gill_pts = [(half_w(z) + 0.012, y, z) for (z, y) in [(0.98, 0.30), (0.95, 0.42), (0.93, 0.54), (0.91, 0.64)]]
    sweep_tube(mb_sk, gill_pts, 0.012, 0.022, segs=6)
    mb_sk.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_side_skirts', mb_sk, 'gloss', weld=True, smooth_angle=48.0))

    mb_ms = MeshBuilder()
    mb_mc = MeshBuilder()
    mb_mg = MeshBuilder()
    mb_ma = MeshBuilder()
    z_m = 0.64
    p_m = body_surface_point(z_m, 0.58)
    x_door = p_m[0] - 0.012
    y_door = p_m[1] - 0.015
    sweep_tube(mb_ms, [(x_door, y_door, z_m), (x_door + 0.075, y_door + 0.075, z_m - 0.03), (x_door + 0.135, y_door + 0.095, z_m - 0.06)], 0.015, 0.022, segs=8)
    cap_pts = [(x_door + 0.095, y_door + 0.095, z_m - 0.02), (x_door + 0.165, y_door + 0.102, z_m - 0.055), (x_door + 0.225, y_door + 0.106, z_m - 0.088)]
    sweep_tube(mb_mc, cap_pts, 0.044, 0.034, segs=12)
    mb_mg.add_box(x_door + 0.162, y_door + 0.099, z_m - 0.092, 0.130, 0.054, 0.008, rot_y=0.32)
    sweep_tube(mb_ma, [(x_door + 0.115, y_door + 0.100, z_m - 0.015), (x_door + 0.205, y_door + 0.105, z_m - 0.060)], 0.004, 0.004, segs=6)
    for mb in (mb_ms, mb_mc, mb_mg, mb_ma):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_mirror_stalks', mb_ms, 'gloss', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, 'gt_mirror_caps', mb_mc, 'paint', weld=True, smooth_angle=65.0))
    objs.append(create_mesh_obj(root, 'gt_mirror_glass', mb_mg, 'mirror', weld=True, smooth_angle=40.0))
    objs.append(create_mesh_obj(root, 'gt_mirror_led', mb_ma, 'amber', weld=True, smooth_angle=60.0))

    # Cuatro manillas enrasadas motorizadas en la parte alta limpia de cada puerta (v=0.50)
    mb_hd = MeshBuilder()
    for zh in (0.04, -0.78):
        p_s = body_surface_point(zh, 0.50)
        mb_hd.add_box(p_s[0] + 0.003, p_s[1], zh, 0.012, 0.024, 0.148)
    mb_hd.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_flush_handles', mb_hd, 'gloss', weld=True, smooth_angle=45.0))

    # Shutlines sutiles (puertas y capó clamshell)
    mb_sl = MeshBuilder()
    for z_cut in (0.76, -0.14, -1.04):
        pts = [(body_surface_point(z_cut, v)[0] + 0.0025, body_surface_point(z_cut, v)[1], z_cut) for v in (0.04, 0.18, 0.34, 0.50, 0.62)]
        sweep_tube(mb_sl, pts, 0.0022, 0.0022, segs=6)
    hood_pts = [(body_surface_point(z, 0.78)[0], body_surface_point(z, 0.78)[1] + 0.002, z) for z in [lerp(0.92, 2.28, i / 14.0) for i in range(15)]]
    sweep_tube(mb_sl, hood_pts, 0.0022, 0.0022, segs=6)
    mb_sl.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_shutlines', mb_sl, 'panel_gap', weld=True, smooth_angle=40.0))

    mb_ant = MeshBuilder()
    ant_pts = [(-0.88, y_roof(-0.88) + 0.015), (-0.78, y_roof(-0.78) + 0.072), (-0.70, y_roof(-0.70) + 0.025)]
    sweep_tube(mb_ant, [(0.0, y, z) for (z, y) in ant_pts], 0.014, 0.020, segs=8)
    objs.append(create_mesh_obj(root, 'gt_shark_antenna', mb_ant, 'gloss', weld=True, smooth_angle=48.0))

    mb_wp = MeshBuilder()
    sweep_tube(mb_wp, [(-0.56, y_center_deck(0.92) + 0.022, 0.94), (-0.02, y_center_deck(0.92) + 0.024, 0.975)], 0.006, 0.008, segs=6)
    sweep_tube(mb_wp, [(0.04, y_center_deck(0.92) + 0.020, 0.945), (0.56, y_center_deck(0.92) + 0.022, 0.925)], 0.006, 0.008, segs=6)
    objs.append(create_mesh_obj(root, 'gt_wipers', mb_wp, 'rubber', weld=True, smooth_angle=45.0))

    return objs


def build_interior_silhouette(root):
    """Interior oscuro legible a través de los cristales tintados: salpicadero, pantalla panorámica, consola, 4 asientos bucket."""
    objs = []
    mb_d = MeshBuilder()
    # Salpicadero curvo + túnel central
    mb_d.add_box(0.0, 0.72, 0.62, 1.38, 0.24, 0.42, rot_x=0.12)
    mb_d.add_box(0.0, 0.46, -0.05, 0.28, 0.32, 1.65)
    # Bañera suelo oscura
    mb_d.add_box(0.0, 0.26, -0.25, 1.48, 0.08, 2.25)
    objs.append(create_mesh_obj(root, 'gt_interior_dash', mb_d, 'dash', weld=True, smooth_angle=42.0))

    # Pantalla curva panorámica
    mb_sc = MeshBuilder()
    mb_sc.add_box(0.0, 0.85, 0.48, 1.02, 0.11, 0.025, rot_x=-0.18)
    objs.append(create_mesh_obj(root, 'gt_interior_screen', mb_sc, 'screen_wide', weld=True, smooth_angle=40.0))

    # 4 asientos deportivos bucket + reposacabezas
    mb_st = MeshBuilder()
    for sx in (-1.0, 1.0):
        for zs, ys in ((0.18, 0.36), (-0.72, 0.38)):
            mb_st.add_box(sx * 0.36, ys, zs, 0.44, 0.12, 0.46)
            mb_st.add_box(sx * 0.36, ys + 0.30, zs - 0.18, 0.42, 0.56, 0.12, rot_x=-0.26)
            mb_st.add_box(sx * 0.36, ys + 0.63, zs - 0.26, 0.20, 0.18, 0.10, rot_x=-0.20)
    objs.append(create_mesh_obj(root, 'gt_interior_seats', mb_st, 'leather', weld=True, smooth_angle=55.0))

    # Volante deportivo
    mb_sw = MeshBuilder()
    sw_pts = [(0.36 + 0.145 * math.cos(2 * math.pi * k / 20), 0.78 + 0.145 * math.sin(2 * math.pi * k / 20), 0.32 - 0.04 * math.sin(2 * math.pi * k / 20)) for k in range(21)]
    sweep_tube(mb_sw, sw_pts, 0.016, 0.016, segs=8)
    objs.append(create_mesh_obj(root, 'gt_steering_wheel', mb_sw, 'dash', weld=True, smooth_angle=60.0))

    return objs


def main():
    reset_scene()
    root = bpy.data.objects.new('gt_fastback', None)
    bpy.context.scene.collection.objects.link(root)

    objs = []
    objs.append(build_body_shell(root))
    objs.append(build_wheel_wells_and_floor(root))
    objs.extend(build_greenhouse(root))
    objs.extend(build_front_fascia(root))
    objs.extend(build_rear_fascia(root))
    objs.extend(build_side_details(root))
    objs.extend(build_interior_silhouette(root))

    apply_shape_keys(objs)

    # Exportamos conservando shape keys y normales de morph
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format='GLB',
        export_apply=False,
        export_yup=True,
        export_morph=True,
        export_morph_normal=True,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_texcoords=True,
    )
    total_v = sum(len(o.data.vertices) for o in objs)
    print(f'GT_FASTBACK objects={len(objs)} total_verts={total_v} size={os.path.getsize(OUT)} -> {OUT}')


main()
