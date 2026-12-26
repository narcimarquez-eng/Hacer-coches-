"""Genera 3 carrocerías completas de diseño 2026 en Blender 4.0 con SubSurf Clase-A y 5 shape keys sincronizadas:
  1. gt_fastback   — GT Fastback 2026 (berlina gran turismo baja, visor Matrix-Laser, alerón activo, LiDAR)
  2. suv_coupe     — SUV Coupé EV 2026 (faros split-level, techo flotante, pasos de rueda esculpidos, alerón partido)
  3. hypercar_aero — Hypercar Aero 2026 (cúpula de caza, contrafuertes flotantes, S-duct, escapes centrales, alerón cuello de cisne)

Uso (sin interfaz):
    blender -b --factory-startup --python blender/modern_cars.py

Coordenadas de diseño = app (three.js):
    +X = derecha, +Y = arriba, +Z = morro delantero
    Conversión interna a Blender (Z arriba): (x, y, z) -> (x, -z, y)
    Al exportar con export_yup=True vuelve a three.js exactamente igual.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modern_cars.glb')

ROLES = {
    'paint':       (0.16, 0.24, 0.34),
    'roof':        (0.04, 0.045, 0.055),
    'glass':       (0.06, 0.09, 0.13),
    'gloss':       (0.015, 0.016, 0.02),
    'dark':        (0.03, 0.032, 0.036),
    'plastic':     (0.06, 0.065, 0.07),
    'carbon':      (0.05, 0.05, 0.055),
    'chrome':      (0.92, 0.93, 0.95),
    'darkchrome':  (0.24, 0.26, 0.30),
    'alu':         (0.76, 0.78, 0.82),
    'light':       (0.96, 0.98, 1.0),
    'light_red':   (0.98, 0.06, 0.03),
    'amber':       (1.0, 0.52, 0.04),
    'lens':        (0.82, 0.88, 0.94),
    'mirror':      (0.85, 0.88, 0.92),
    'rubber':      (0.05, 0.05, 0.055),
    'leather':     (0.14, 0.10, 0.08),
    'dash':        (0.07, 0.07, 0.075),
    'screen_wide': (0.04, 0.12, 0.28),
    'ambient':     (0.12, 0.55, 1.0),
    'plate':       (0.95, 0.95, 0.96),
    'panel_gap':   (0.02, 0.02, 0.025),
    'red':         (0.88, 0.08, 0.05),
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
    """Interpolación Catmull-Rom monótona/suave por tramos."""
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
            m0 = clamp(m0, -2.2 * abs(y1 - y0) - 0.015, 2.2 * abs(y1 - y0) + 0.015)
            m1 = clamp(m1, -2.2 * abs(y1 - y0) - 0.015, 2.2 * abs(y1 - y0) + 0.015)
            t2 = t * t
            t3 = t2 * t
            return (2*t3 - 3*t2 + 1)*y0 + (t3 - 2*t2 + t)*m0 + (-2*t3 + 3*t2)*y1 + (t3 - t2)*m1
    return pts[-1][1]


def eval_bezier4(p0, p1, p2, p3, t):
    u = 1.0 - t
    u2, t2 = u * u, t * t
    c0, c1, c2, c3 = u2 * u, 3.0 * u2 * t, 3.0 * u * t2, t2 * t
    return (
        c0 * p0[0] + c1 * p1[0] + c2 * p2[0] + c3 * p3[0],
        c0 * p0[1] + c1 * p1[1] + c2 * p2[1] + c3 * p3[1],
    )


# ── Utilidad de malla: app (x,y,z) -> Blender (x, -z, y) + mirroring + UVs ──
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


def sweep_tube(mb, pts, rx, ry, segs=10, closed_caps=True):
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


def add_cyl(mb, cx, cy, cz, r, length, axis='z', segs=16):
    rings = []
    for end in (-0.5, 0.5):
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ca, sa = r * math.cos(a), r * math.sin(a)
            if axis == 'z':
                pt = (cx + ca, cy + sa, cz + end * length)
            elif axis == 'y':
                pt = (cx + ca, cy + end * length, cz + sa)
            else:
                pt = (cx + end * length, cy + ca, cz + sa)
            ring.append(mb.add_v(pt))
        rings.append(ring)
    for k in range(segs):
        k1 = (k + 1) % segs
        mb.add_quad(rings[0][k], rings[1][k], rings[1][k1], rings[0][k1])
    c0 = mb.add_v((cx - 0.5 * length if axis == 'x' else cx, cy - 0.5 * length if axis == 'y' else cy, cz - 0.5 * length if axis == 'z' else cz))
    c1 = mb.add_v((cx + 0.5 * length if axis == 'x' else cx, cy + 0.5 * length if axis == 'y' else cy, cz + 0.5 * length if axis == 'z' else cz))
    for k in range(segs):
        k1 = (k + 1) % segs
        mb.add_tri(c0, rings[0][k1], rings[0][k])
        mb.add_tri(c1, rings[1][k], rings[1][k1])


def create_mesh_obj(root, name, mb, role, weld=True, smooth_angle=62.0, subsurf=0, recalc=True, preserve_uv=False):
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

    if subsurf > 0:
        ss = ob.modifiers.new('Subsurf', 'SUBSURF')
        ss.levels = subsurf
        ss.render_levels = subsurf
    if smooth_angle < 179.0:
        es = ob.modifiers.new('EdgeSplit', 'EDGE_SPLIT')
        es.split_angle = math.radians(smooth_angle)

    if ob.modifiers:
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        for mod in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


# ── Motor paramétrico Clase-A compartido por los 3 modelos 2026 ──
class ModernCarSpec:
    def __init__(self, cfg):
        self.__dict__.update(cfg)

    def y_belt(self, z): return interp_curve(z, self.belt_pts)
    def y_center(self, z): return interp_curve(z, self.center_pts)
    def y_sill(self, z): return interp_curve(z, self.sill_pts)
    def half_w(self, z): return interp_curve(z, self.width_pts)
    def y_roof(self, z): return interp_curve(z, self.roof_y_pts)
    def x_roof(self, z): return interp_curve(z, self.roof_x_pts)

    def arch_info(self, z):
        y_bot = self.y_sill(z)
        flare = 0.0
        in_arch = False
        for az, f_amp in ((self.axle_f, self.flare_f), (self.axle_r, self.flare_r)):
            dz = abs(z - az)
            if dz < self.arch_r:
                ya = self.arch_cy + math.sqrt(max(0.0, self.arch_r * self.arch_r - dz * dz))
                if ya > y_bot:
                    y_bot = ya
                    in_arch = True
            u = dz / (self.arch_r * 1.65)
            if u < 1.0:
                flare = max(flare, f_amp * (1.0 - u * u) ** 2)
        return y_bot, flare, in_arch

    def plan_z_shift(self, z, x, hw_ref):
        """Barrido 3D curvo en planta en morro y zaga (sin tocar los pasos de rueda circulares)."""
        u_x = clamp(abs(x) / max(0.24, hw_ref), 0.0, 1.0)
        z_sh = 0.0
        f_start = self.axle_f + self.arch_r + 0.02
        if z > f_start:
            kf = smooth01(z, f_start, self.z_front)
            z_sh -= kf * self.nose_sweep * (u_x ** 2.05)
        r_start = self.axle_r - self.arch_r - 0.02
        if z < r_start:
            kr = smooth01(-z, -r_start, -self.z_rear)
            z_sh += kr * self.tail_sweep * (u_x ** 2.05)
        return z_sh

    def body_point(self, z, v):
        """Superficie exterior continua C2 mediante dos Bézier cúbicos enlazados tangencialmente
        (flanco lateral -> hombro fluido independiente del salto vertical del arco -> centro x=0 horizontal).
        """
        yb, flare, _in_arch = self.arch_info(z)
        ys_z = self.y_sill(z)
        yt = self.y_belt(z)
        yc = self.y_center(z)
        hw = self.half_w(z)

        end_f = smooth01(z, self.z_front - 0.44, self.z_front)
        end_r = smooth01(-z, -self.z_rear - 0.44, -self.z_rear)
        end_k = max(end_f, end_r)

        # Amortiguación suave C1 basada en distancia al eje (sin depender del salto vertical sqrt en dz=arch_r!)
        min_dz = min(abs(z - self.axle_f), abs(z - self.axle_r))
        arch_damp = smooth01(min_dz, self.arch_r * 0.78, self.arch_r * 1.48)
        door_zone = smooth01(z, self.axle_r + 0.38, self.axle_r + 0.88) * (1.0 - smooth01(z, self.axle_f - 0.88, self.axle_f - 0.38))

        # Flanco con undercut escultórico en puertas + músculo progresivo en arcos
        x_bot = max(0.06, hw - self.undercut * (0.28 + 0.72 * door_zone) * arch_damp + flare * 0.48 * (1.0 - 0.35 * end_k))
        x_mid = max(0.06, hw + self.flank_bulge * (1.0 - 0.48 * end_k) + flare * (1.0 - 0.32 * end_k))
        x_sh_top = max(0.05, hw - self.shoulder_tuck * (1.0 - 0.40 * end_k) + flare * 0.54 * (1.0 - 0.35 * end_k))

        # Altura del hombro calculada sobre la talonera continua (NO sobre yb del arco!) -> cero pliegue vertical en entrada/salida de rueda
        full_span = max(0.08, yt - ys_z)
        y_sh = max(yb + 0.036, ys_z + full_span * 0.86)
        local_span = max(0.036, y_sh - yb)
        tx = -x_sh_top * 0.16
        ty = max(0.014, full_span * 0.12)

        fender_add = 0.0
        if self.fender_z0 < z < self.z_front - 0.04:
            fz = smooth01(z, self.fender_z0, self.axle_f - 0.08) * (1.0 - smooth01(z, self.axle_f + 0.25, self.z_front - 0.04))
            fender_add = self.fender_ridge * fz
        haunch_add = 0.0
        if self.z_rear + 0.04 < z < self.haunch_z1:
            rz = smooth01(-z, -self.haunch_z1, -self.axle_r - 0.08) * (1.0 - smooth01(-z, -self.axle_r + 0.28, -self.z_rear - 0.04))
            haunch_add = self.haunch_ridge * rz

        v_split = 0.56
        if v <= v_split:
            t = v / v_split
            p0 = (x_bot, yb)
            p1 = (lerp(x_bot, x_mid, 0.85), yb + local_span * 0.38)
            p2 = (x_sh_top - tx * 0.65, y_sh - ty * 0.75)
            p3 = (x_sh_top, y_sh)
            x, y = eval_bezier4(p0, p1, p2, p3, t)
        else:
            t = (v - v_split) / (1.0 - v_split)
            p0 = (x_sh_top, y_sh)
            p1 = (x_sh_top + tx * 1.45, min(yt + fender_add + haunch_add, y_sh + ty * 1.45))
            y_crest = yt + fender_add + haunch_add
            p2 = (x_sh_top * 0.42, lerp(y_crest, yc, 0.72))
            p3 = (0.0, yc)
            x, y = eval_bezier4(p0, p1, p2, p3, t)

        if self.cab_dip_z0 < z < self.cab_dip_z1 and v > 0.72:
            cab_dip = smooth01(z, self.cab_dip_z0, self.cab_dip_z0 + 0.35) * (1.0 - smooth01(z, self.cab_dip_z1 - 0.22, self.cab_dip_z1)) * smooth01(v, 0.72, 0.88)
            y -= self.cab_dip_depth * cab_dip

        if self.s_duct and 1.15 < z < 1.88 and x < 0.34:
            sd_z = smooth01(z, 1.15, 1.42) * (1.0 - smooth01(z, 1.62, 1.88))
            sd_x = 1.0 - smooth01(x, 0.16, 0.34)
            y -= 0.068 * sd_z * sd_x

        if self.side_scoop and -1.02 < z < -0.18 and 0.16 < v < 0.54:
            sc_z = smooth01(z, -1.02, -0.78) * (1.0 - smooth01(z, -0.45, -0.18))
            sc_v = math.sin(math.pi * clamp((v - 0.16) / 0.38, 0.0, 1.0))
            x -= 0.088 * sc_z * sc_v

        z_real = z + self.plan_z_shift(z, x, hw)
        return (x, y, z_real)

    def build_z_stations(self):
        def arc_zs(az):
            return [az - self.arch_r * math.cos(math.pi * i / 24) for i in range(25)]

        zs = []
        r_a0, r_a1 = self.axle_r - self.arch_r, self.axle_r + self.arch_r
        f_a0, f_a1 = self.axle_f - self.arch_r, self.axle_f + self.arch_r
        for i in range(11):
            zs.append(lerp(self.z_rear, r_a0 - 0.012, i / 10))
        zs.extend(arc_zs(self.axle_r))
        for i in range(17):
            zs.append(lerp(r_a1 + 0.014, f_a0 - 0.014, i / 16))
        zs.extend(arc_zs(self.axle_f))
        for i in range(11):
            zs.append(lerp(f_a1 + 0.012, self.z_front, i / 10))

        out = []
        for z in zs:
            if not out or z - out[-1] > 1e-4:
                out.append(z)
        return out

    def deform(self, key, x, y, z, is_active_wing=False):
        ax = abs(x)
        sx = -1.0 if x < 0 else 1.0

        if key == 'length':
            lim_f = self.axle_f - self.arch_r
            lim_r = self.axle_r + self.arch_r
            if z > lim_f:
                t = smooth01(z, lim_f - 0.14, lim_f)
                dz = 0.14 * t
            elif z < lim_r:
                t = smooth01(-z, -lim_r - 0.14, -lim_r)
                dz = -0.14 * t
            else:
                dz = 0.14 * (z / max(0.4, lim_f))
            return (x, y, z + dz)

        if key == 'width':
            low_w = 1.0 - smooth01(y, self.belt_y_ref - 0.06, self.belt_y_ref + 0.24)
            outer_w = smooth01(ax, 0.22, 0.84)
            f_arch = math.exp(-((z - self.axle_f) / 0.86) ** 2)
            r_arch = math.exp(-((z - self.axle_r) / 0.92) ** 2)
            mid_k = 0.46 + 0.54 * max(f_arch, r_arch * 1.12)
            dx = 0.072 * low_w * outer_w * mid_k
            return (sx * (ax + dx), y, z)

        if key == 'roofLow':
            if y > self.belt_y_ref - 0.06 and self.roof_z0 - 0.08 < z < self.roof_z1 + 0.06:
                ky = smooth01(y, self.belt_y_ref - 0.04, self.roof_peak_y - 0.06)
                kz = smooth01(z, self.roof_z0 - 0.08, self.roof_z0 + 0.42) * (1.0 - smooth01(z, self.roof_z1 - 0.26, self.roof_z1 + 0.06))
                dy = -self.roof_morph_amp * ky * kz
                return (x, y + dy, z)
            return (x, y, z)

        if key == 'noseDrop':
            if z > self.axle_f - 0.08:
                kz = smooth01(z, self.axle_f - 0.08, self.z_front)
                ky = smooth01(y, self.sill_pts[-1][1] - 0.02, self.belt_y_ref - 0.08)
                dy = -0.058 * kz * ky
                dz = 0.052 * (kz ** 1.35) * (0.45 + 0.55 * smooth01(y, self.sill_pts[-1][1] + 0.05, self.belt_y_ref - 0.16))
                return (x, y + dy, z + dz)
            return (x, y, z)

        if key == 'ducktail':
            if is_active_wing:
                # El alerón activo trasero sube hidráulicamente y gana ángulo de carga aerodinámica!
                return (x, y + self.wing_deploy_y, z - self.wing_deploy_z)
            dy, dz = 0.0, 0.0
            if z < self.z_rear + 0.58 and y > self.belt_y_ref - 0.18:
                kz = smooth01(-z, -(self.z_rear + 0.58), -self.z_rear)
                ky = smooth01(y, self.belt_y_ref - 0.18, self.belt_y_ref + 0.04)
                dy += 0.068 * (kz ** 1.35) * ky
                dz -= 0.045 * (kz ** 1.45) * ky
            elif z < self.z_rear + 0.48 and y < self.sill_pts[0][1] + 0.16:
                kz = smooth01(-z, -(self.z_rear + 0.48), -self.z_rear)
                dz -= 0.038 * kz * (1.0 - smooth01(y, self.sill_pts[0][1] - 0.04, self.sill_pts[0][1] + 0.16))
            return (x, y + dy, z + dz)

        return (x, y, z)


def build_shared_body_shell(root, spec, prefix):
    """Construye la carrocería continua SubSurf Clase-A con tapas frontal y trasera barridas en 3D."""
    zs = spec.build_z_stations()
    vs = [0.0, 0.05, 0.12, 0.21, 0.31, 0.42, 0.50, 0.56, 0.64, 0.72, 0.80, 0.88, 0.945, 1.0]
    rows = []
    for z in zs:
        _yb, _fl, in_arch = spec.arch_info(z)
        p0 = spec.body_point(z, 0.0)
        lip_d = 0.055 if in_arch else 0.042
        p_lip = (max(0.02, p0[0] - lip_d), p0[1] - (0.008 if in_arch else 0.022), p0[2])
        row = [p_lip] + [spec.body_point(z, v) for v in vs]
        rows.append(row)

    mb = MeshBuilder()
    mb.add_grid(rows)

    # Tapa frontal cosida EXACTAMENTE al borde barrido 3D (v=0..0.56 y v=0.56..1.0)
    zf = spec.z_front
    vs_cap = [v for v in vs if v >= 0.56]
    f_top = [spec.body_point(zf, v) for v in vs_cap]
    x_sh_f = max(1e-4, f_top[0][0])
    ys_f = spec.y_sill(zf)
    hw_f = spec.half_w(zf)
    f_rows = []
    for k in range(8):
        t = k / 7.0
        pe = spec.body_point(zf, 0.56 * t)
        row = []
        for (px_t, py_t, pz_t) in f_top:
            frac = px_t / x_sh_f
            ck = 1.0 - frac
            x_cur = pe[0] * frac
            y_cur = lerp(pe[1], lerp(ys_f, py_t, t), ck ** 0.68)
            z_base = lerp(pe[2], pz_t, ck)
            edge_fade = math.sin(math.pi * t) * (1.0 - frac * frac)
            z_bulge = 0.038 * edge_fade - 0.018 * (1.0 - t) ** 2 * (1.0 - frac * frac)
            row.append((x_cur, y_cur, z_base + z_bulge))
        f_rows.append(row)
    mb.add_grid(f_rows)
    f_bot = [(r[0], ys_f - 0.010, r[2] - 0.085) for r in f_rows[0]]
    mb.add_grid([f_bot, f_rows[0]])

    # Tapa trasera cosida EXACTAMENTE al borde barrido 3D
    zr = spec.z_rear
    r_top = [spec.body_point(zr, v) for v in vs_cap]
    x_sh_r = max(1e-4, r_top[0][0])
    ys_r = spec.y_sill(zr)
    r_rows = []
    for k in range(8):
        t = k / 7.0
        pe = spec.body_point(zr, 0.56 * t)
        row = []
        for (px_t, py_t, pz_t) in r_top:
            frac = px_t / x_sh_r
            ck = 1.0 - frac
            x_cur = pe[0] * frac
            y_cur = lerp(pe[1], lerp(ys_r, py_t, t), ck ** 0.68)
            z_base = lerp(pe[2], pz_t, ck)
            edge_fade = math.sin(math.pi * t) * (1.0 - frac * frac)
            z_tuck = 0.052 * (1.0 - t) ** 1.3 * (1.0 - frac * frac) - 0.018 * edge_fade
            row.append((x_cur, y_cur, z_base + z_tuck))
        r_rows.append(row)
    mb.add_grid(r_rows)
    r_bot = [(r[0], ys_r - 0.010, r[2] + 0.085) for r in r_rows[0]]
    mb.add_grid([r_bot, r_rows[0]])

    mb.mirror_x()
    return create_mesh_obj(root, f'{prefix}_body_paint', mb, 'paint', weld=True, smooth_angle=74.0, subsurf=1)


def build_shared_wells(root, spec, prefix):
    mb = MeshBuilder()
    for az in (spec.axle_f, spec.axle_r):
        rows_well = []
        x_in = 0.52
        x_out = spec.half_w(az) + 0.015
        for i in range(33):
            ang = math.pi * i / 32.0
            z = az - spec.arch_r * math.cos(ang)
            y = spec.arch_cy + (spec.arch_r - 0.010) * math.sin(ang)
            rows_well.append([(x_in, y, z), (x_out, y, z)])
        mb.add_grid(rows_well)
        cx_i = mb.add_v((x_in, spec.arch_cy, az))
        rim_i = [mb.add_v((x_in, spec.arch_cy + (spec.arch_r - 0.010) * math.sin(math.pi * i / 32.0), az - spec.arch_r * math.cos(math.pi * i / 32.0))) for i in range(33)]
        for i in range(32):
            mb.add_tri(cx_i, rim_i[i], rim_i[i + 1])

    zs = [spec.z_rear + 0.12, spec.axle_r - 0.44, spec.axle_r + 0.44, 0.0, spec.axle_f - 0.44, spec.axle_f + 0.44, spec.z_front - 0.12]
    floor_y = spec.y_sill(0.0) + 0.008
    floor_rows = [[(0.0, floor_y, z), (0.50 if abs(abs(z) - spec.axle_f) < 0.45 else max(0.46, spec.half_w(z) - 0.16), floor_y, z)] for z in zs]
    mb.add_grid(floor_rows)
    mb.mirror_x()
    return create_mesh_obj(root, f'{prefix}_wheel_wells', mb, 'plastic', weld=True, smooth_angle=60.0)


def build_shared_lidar_pod(root, spec, prefix):
    """Pod LiDAR + cámaras ADAS estéreo integrado en la cabecera del parabrisas (2026)."""
    z_hdr = spec.ws_top_z
    y_hdr = spec.y_roof(z_hdr) + 0.016
    mb_sh = MeshBuilder()
    rows = []
    for iz in range(6):
        t = iz / 5.0
        z = lerp(z_hdr - 0.13, z_hdr + 0.055, t)
        w = lerp(0.145, 0.125, t) * (0.85 if t == 0 else 1.0)
        h = 0.032 * math.sin(math.pi * clamp(t * 0.92 + 0.06, 0.0, 1.0))
        row = []
        for ix in range(7):
            u = ix / 6.0
            x = w * u
            y_cur = spec.y_roof(clamp(z, spec.roof_z0, spec.roof_z1)) + 0.016 + h * (1.0 - 0.45 * u * u)
            row.append((x, y_cur, z))
        rows.append(row)
    mb_sh.add_grid(rows)
    mb_sh.mirror_x()
    ob_sh = create_mesh_obj(root, f'{prefix}_lidar_shell', mb_sh, 'gloss', weld=True, smooth_angle=65.0)

    mb_vs = MeshBuilder()
    mb_vs.add_box(0.0, y_hdr + 0.010, z_hdr + 0.052, 0.23, 0.015, 0.014, rot_x=0.18)
    ob_vs = create_mesh_obj(root, f'{prefix}_lidar_glass', mb_vs, 'glass', weld=True, smooth_angle=60.0)

    mb_cm = MeshBuilder()
    mb_cm.add_box(0.0, y_hdr + 0.010, z_hdr + 0.047, 0.12, 0.007, 0.008)
    for sx in (-0.085, 0.085):
        add_cyl(mb_cm, sx, y_hdr + 0.010, z_hdr + 0.050, 0.0055, 0.008, 'z', 12)
    ob_cm = create_mesh_obj(root, f'{prefix}_lidar_optics', mb_cm, 'darkchrome', weld=True, smooth_angle=50.0)
    return [ob_sh, ob_vs, ob_cm]


def build_shared_mirrors_and_handles(root, spec, prefix, mirror_z, handle_zs, mirror_role='carbon'):
    """Retrovisores aero 2026 de doble brazo con cámara 360° + manillas enrasadas con LED de bienvenida."""
    objs = []
    p_m = spec.body_point(mirror_z, 0.54)
    xd, yd = p_m[0] - 0.012, p_m[1] - 0.012

    mb_ms, mb_mc, mb_mg, mb_ma = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    # Doble brazo aerodinámico en negro brillo
    sweep_tube(mb_ms, [(xd, yd, mirror_z), (xd + 0.070, yd + 0.062, mirror_z - 0.025), (xd + 0.132, yd + 0.082, mirror_z - 0.052)], 0.012, 0.018, segs=8)
    sweep_tube(mb_ms, [(xd + 0.004, yd + 0.022, mirror_z + 0.004), (xd + 0.065, yd + 0.088, mirror_z - 0.022), (xd + 0.128, yd + 0.104, mirror_z - 0.048)], 0.009, 0.013, segs=8)
    # Micro-cámara 360° bajo el brazo
    add_cyl(mb_ms, xd + 0.145, yd + 0.064, mirror_z - 0.052, 0.008, 0.012, 'y', 10)
    # Carcasa aero en carbono/pintura
    cap_pts = [(xd + 0.095, yd + 0.094, mirror_z - 0.018), (xd + 0.168, yd + 0.100, mirror_z - 0.050), (xd + 0.232, yd + 0.102, mirror_z - 0.082)]
    sweep_tube(mb_mc, cap_pts, 0.040, 0.030, segs=12)
    mb_mg.add_box(xd + 0.165, yd + 0.097, mirror_z - 0.086, 0.132, 0.050, 0.007, rot_y=0.30)
    sweep_tube(mb_ma, [(xd + 0.112, yd + 0.097, mirror_z - 0.012), (xd + 0.214, yd + 0.101, mirror_z - 0.058)], 0.004, 0.0045, segs=6)
    for mb in (mb_ms, mb_mc, mb_mg, mb_ma):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, f'{prefix}_mirror_stalks', mb_ms, 'gloss', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, f'{prefix}_mirror_caps', mb_mc, mirror_role, weld=True, smooth_angle=65.0))
    objs.append(create_mesh_obj(root, f'{prefix}_mirror_glass', mb_mg, 'mirror', weld=True, smooth_angle=40.0))
    objs.append(create_mesh_obj(root, f'{prefix}_mirror_led', mb_ma, 'amber', weld=True, smooth_angle=60.0))

    # Manillas enrasadas con tira LED blanca de bienvenida
    mb_hr, mb_hl = MeshBuilder(), MeshBuilder()
    for zh in handle_zs:
        ps = spec.body_point(zh, 0.47)
        mb_hr.add_box(ps[0] + 0.002, ps[1], zh, 0.012, 0.025, 0.152)
        mb_hl.add_box(ps[0] + 0.007, ps[1] - 0.012, zh, 0.004, 0.0045, 0.128)
    mb_hr.mirror_x()
    mb_hl.mirror_x()
    objs.append(create_mesh_obj(root, f'{prefix}_flush_handles', mb_hr, 'gloss', weld=True, smooth_angle=45.0))
    objs.append(create_mesh_obj(root, f'{prefix}_handle_leds', mb_hl, 'light', weld=True, smooth_angle=45.0))
    return objs


def build_shared_plate(root, z_rear, y_plate, prefix, tilt_top_out=0.006):
    """Marco negro piano + matrícula europea 2026 PCS con UVs derechos + cámara de marcha atrás."""
    objs = []
    mb_fr = MeshBuilder()
    mb_fr.add_box(0.0, y_plate, z_rear - 0.018, 0.538, 0.124, 0.014, rot_x=-0.06)
    # Microcámara de marcha atrás justo encima de la matrícula
    add_cyl(mb_fr, 0.0, y_plate + 0.076, z_rear - 0.020, 0.010, 0.016, 'z', 12)
    objs.append(create_mesh_obj(root, f'{prefix}_rear_plate_frame', mb_fr, 'gloss', weld=True, smooth_angle=45.0))

    mb_pl = MeshBuilder()
    pz_top = z_rear - 0.025 - tilt_top_out
    pz_bot = z_rear - 0.025
    # flipY=true en CanvasTexture: v_blender=1.0 mapea al borde superior del canvas tras glTF
    i0 = mb_pl.add_v(( 0.26, y_plate + 0.055, pz_top), (0.0, 1.0))
    i1 = mb_pl.add_v((-0.26, y_plate + 0.055, pz_top), (1.0, 1.0))
    i2 = mb_pl.add_v((-0.26, y_plate - 0.055, pz_bot), (1.0, 0.0))
    i3 = mb_pl.add_v(( 0.26, y_plate - 0.055, pz_bot), (0.0, 0.0))
    mb_pl.add_quad(i0, i3, i2, i1)
    objs.append(create_mesh_obj(root, f'{prefix}_rear_plate', mb_pl, 'plate', weld=False, smooth_angle=45.0, recalc=False, preserve_uv=True))
    return objs


def build_shared_cockpit(root, spec, prefix, y_base, z_dash, z_seats, two_seat=False):
    """Interior moderno visible a través de los cristales ahumados: doble pantalla curva, volante GT con marca roja, bucket seats y luz ambiental."""
    objs = []
    mb_d = MeshBuilder()
    mb_d.add_box(0.0, y_base + 0.44, z_dash, 1.36, 0.22, 0.40, rot_x=0.12)
    mb_d.add_box(0.0, y_base + 0.18, z_dash - 0.62, 0.26, 0.28, 1.48)
    mb_d.add_box(0.0, y_base, z_dash - 0.72, 1.44, 0.07, 1.95)
    objs.append(create_mesh_obj(root, f'{prefix}_interior_dash', mb_d, 'dash', weld=True, smooth_angle=42.0))

    # Pantalla curva panorámica + línea LED ambiental cian
    mb_sc = MeshBuilder()
    mb_sc.add_box(0.0, y_base + 0.56, z_dash - 0.14, 1.04, 0.115, 0.022, rot_x=-0.16)
    objs.append(create_mesh_obj(root, f'{prefix}_interior_screen', mb_sc, 'screen_wide', weld=True, smooth_angle=40.0))

    mb_am = MeshBuilder()
    mb_am.add_box(0.0, y_base + 0.34, z_dash - 0.62, 0.28, 0.012, 1.24)
    mb_am.add_box(0.0, y_base + 0.50, z_dash - 0.12, 1.24, 0.010, 0.014)
    objs.append(create_mesh_obj(root, f'{prefix}_interior_ambient', mb_am, 'ambient', weld=True, smooth_angle=45.0))

    # Asientos bucket deportivos con orejas laterales
    mb_st = MeshBuilder()
    for sx in (-1.0, 1.0):
        for zs in z_seats:
            mb_st.add_box(sx * 0.36, y_base + 0.10, zs, 0.44, 0.11, 0.46)
            mb_st.add_box(sx * 0.36, y_base + 0.40, zs - 0.18, 0.42, 0.56, 0.11, rot_x=-0.26)
            mb_st.add_box(sx * 0.36, y_base + 0.72, zs - 0.26, 0.20, 0.18, 0.09, rot_x=-0.20)
    objs.append(create_mesh_obj(root, f'{prefix}_interior_seats', mb_st, 'leather', weld=True, smooth_angle=55.0))

    # Volante deportivo achatado + marcador rojo a las 12 en punto
    mb_sw = MeshBuilder()
    sw_pts = [(0.36 + 0.145 * math.cos(2 * math.pi * k / 20), y_base + 0.50 + 0.135 * math.sin(2 * math.pi * k / 20), z_dash - 0.28 - 0.04 * math.sin(2 * math.pi * k / 20)) for k in range(21)]
    sweep_tube(mb_sw, sw_pts, 0.016, 0.016, segs=8)
    objs.append(create_mesh_obj(root, f'{prefix}_steering_wheel', mb_sw, 'dash', weld=True, smooth_angle=60.0))

    mb_mk = MeshBuilder()
    mb_mk.add_box(0.36, y_base + 0.635, z_dash - 0.32, 0.022, 0.020, 0.022)
    objs.append(create_mesh_obj(root, f'{prefix}_wheel_marker', mb_mk, 'red', weld=True, smooth_angle=45.0))
    return objs


def apply_all_shape_keys(objs, spec, active_wing_names):
    key_names = ['length', 'width', 'roofLow', 'noseDrop', 'ducktail']
    for ob in objs:
        me = ob.data
        is_wing = ob.name in active_wing_names
        ob.shape_key_add(name='Basis', from_mix=False)
        basis_coords = [v.co.copy() for v in me.vertices]
        for kn in key_names:
            sk = ob.shape_key_add(name=kn, from_mix=False)
            for i, bc in enumerate(basis_coords):
                ax, ay, az = bc.x, bc.z, -bc.y
                nx, ny, nz = spec.deform(kn, ax, ay, az, is_active_wing=is_wing)
                sk.data[i].co = (nx, -nz, ny)
        for kb in me.shape_keys.key_blocks[1:]:
            kb.value = 0.0
            kb.slider_min = -1.0 if kb.name in ('length', 'roofLow') else 0.0
            kb.slider_max = 1.0


# ==============================================================================
#  MODELO 1: GT FASTBACK 2026 (v2 Clase-A, morro barrido 3D, alerón activo, LiDAR)
# ==============================================================================
def build_gt_fastback():
    spec = ModernCarSpec(dict(
        z_rear=-2.43, z_front=2.43, axle_f=1.46, axle_r=-1.46,
        wheel_r=0.362, arch_r=0.398, arch_cy=0.362,
        flare_f=0.028, flare_r=0.044,
        nose_sweep=0.165, tail_sweep=0.135,
        undercut=0.036, flank_bulge=0.024, shoulder_tuck=0.034,
        fender_z0=0.68, fender_ridge=0.014, haunch_z1=-0.62, haunch_ridge=0.024,
        cab_dip_z0=-1.92, cab_dip_z1=0.86, cab_dip_depth=0.08,
        s_duct=False, side_scoop=False,
        belt_y_ref=0.84, roof_z0=-2.02, roof_z1=0.92, ws_top_z=0.42,
        roof_peak_y=1.325, roof_morph_amp=0.078,
        wing_deploy_y=0.095, wing_deploy_z=0.062,
        belt_pts=[
            (-2.43, 0.742), (-2.34, 0.858), (-2.12, 0.876), (-1.68, 0.892),
            (-1.42, 0.895), (-0.92, 0.864), (-0.20, 0.836), (0.55, 0.816),
            (0.92, 0.808),  (1.24, 0.804),  (1.46, 0.798),  (1.84, 0.762),
            (2.14, 0.698),  (2.32, 0.624),  (2.43, 0.538),
        ],
        center_pts=[
            (-2.43, 0.752), (-2.34, 0.884), (-2.22, 0.874), (-2.00, 0.882),
            (0.92, 0.804),  (1.24, 0.788),  (1.52, 0.764),  (1.86, 0.718),
            (2.16, 0.652),  (2.33, 0.588),  (2.43, 0.522),
        ],
        sill_pts=[
            (-2.43, 0.268), (-2.20, 0.198), (-1.86, 0.160), (-1.05, 0.144),
            (0.00, 0.140),  (1.05, 0.144),  (1.86, 0.152),  (2.22, 0.160), (2.43, 0.175),
        ],
        width_pts=[
            (-2.43, 0.720), (-2.26, 0.864), (-2.02, 0.942), (-1.66, 0.986),
            (-1.46, 0.998), (-0.96, 0.954), (-0.35, 0.930), (0.45, 0.930),
            (0.96, 0.952),  (1.46, 0.980),  (1.88, 0.948),  (2.16, 0.884),
            (2.32, 0.796),  (2.43, 0.678),
        ],
        roof_y_pts=[
            (-2.02, 0.882), (-1.72, 0.986), (-1.35, 1.116), (-0.96, 1.232),
            (-0.56, 1.304), (-0.18, 1.325), (0.16, 1.306),  (0.42, 1.250),
            (0.66, 1.064),  (0.92, 0.810),
        ],
        roof_x_pts=[
            (-2.02, 0.672), (-1.68, 0.642), (-1.30, 0.624), (-0.90, 0.618),
            (-0.48, 0.618), (-0.12, 0.622), (0.22, 0.624),  (0.44, 0.620),
            (0.70, 0.695),  (0.92, 0.785),
        ],
    ))

    root = bpy.data.objects.new('gt_fastback', None)
    bpy.context.scene.collection.objects.link(root)
    objs = []
    objs.append(build_shared_body_shell(root, spec, 'gt'))
    objs.append(build_shared_wells(root, spec, 'gt'))

    # ── Habitáculo continuo tipo gota ──
    for name, z0, z1, x_in, wrap_f, wrap_r, crown_h, iz_n in (
        ('gt_windshield',     0.92,  0.42, 0.020, 0.068, 0.044, 0.022, 10),
        ('gt_panoramic_roof', 0.42, -1.16, 0.052, 0.044, -0.038, 0.024, 14),
        ('gt_rear_glass',    -1.16, -2.02, 0.020, -0.038, -0.052, 0.018, 10),
    ):
        mb = MeshBuilder()
        rows = []
        for iz in range(iz_n + 1):
            t = iz / float(iz_n)
            zn = lerp(z0, z1, t)
            yn = spec.y_roof(zn)
            xr = spec.x_roof(zn) - x_in
            row = []
            for ix in range(9):
                u = ix / 8.0
                wrap = lerp(wrap_f, wrap_r, t) * (1.0 - u * u)
                row.append((xr * u, yn + crown_h * (1.0 - u * u) - 0.002, zn + wrap))
            rows.append(row)
        mb.add_grid(rows)
        mb.mirror_x()
        objs.append(create_mesh_obj(root, name, mb, 'glass', weld=True, smooth_angle=82.0))

    # Ventanillas laterales abombadas
    mb_sw = MeshBuilder()
    sw_rows = []
    for iz in range(29):
        tz = iz / 28.0
        z = lerp(-1.58, 0.86, tz)
        yb_g = spec.y_belt(z) - 0.010
        yt_g = min(spec.y_roof(z) - 0.015, spec.y_belt(z) + 0.48)
        if tz < 0.18:
            yt_g = lerp(yb_g + 0.024, yt_g, smooth01(tz, 0.0, 0.18))
        if tz > 0.84:
            yt_g = lerp(yb_g + 0.020, yt_g, smooth01(1.0 - tz, 0.0, 0.16))
        xb, xt = spec.half_w(z) - 0.070, spec.x_roof(z) - 0.006
        sw_rows.append([(lerp(xb, xt, iv / 8.0) + 0.026 * math.sin(math.pi * iv / 8.0), lerp(yb_g, yt_g, iv / 8.0), z) for iv in range(9)])
    mb_sw.add_grid(sw_rows)
    mb_sw.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_side_windows', mb_sw, 'glass', weld=True, smooth_angle=85.0))

    # Arcos de techo + vela pilar C enrasada
    mb_arc = MeshBuilder()
    sweep_tube(mb_arc, [(spec.x_roof(lerp(-1.98, 0.92, i / 36.0)) - 0.002, spec.y_roof(lerp(-1.98, 0.92, i / 36.0)) - 0.004, lerp(-1.98, 0.92, i / 36.0)) for i in range(37)], 0.024, 0.015, segs=10)
    cp_rows = []
    for iz in range(10):
        z = lerp(-1.98, -1.42, iz / 9.0)
        xb, xt = spec.half_w(z) - 0.066, spec.x_roof(z) - 0.005
        cp_rows.append([(lerp(xb, xt, iv / 6.0) + 0.022 * math.sin(math.pi * iv / 6.0), lerp(spec.y_belt(z) - 0.008, spec.y_roof(z) - 0.008, iv / 6.0), z) for iv in range(7)])
    mb_arc.add_grid(cp_rows)
    mb_arc.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_roof_arches', mb_arc, 'roof', weld=True, smooth_angle=72.0))

    # Shadowline negro brillo + pilar B + burlete + cowl + moldura DLO satinada
    mb_sh = MeshBuilder()
    z_b = -0.18
    xb_b, xt_b = spec.half_w(z_b) - 0.068, spec.x_roof(z_b) - 0.005
    b_pts = [(lerp(xb_b, xt_b, iv / 8.0) + 0.027 * math.sin(math.pi * iv / 8.0), lerp(spec.y_belt(z_b) - 0.008, spec.y_roof(z_b) - 0.015, iv / 8.0), z_b + 0.05 * iv / 8.0) for iv in range(9)]
    sweep_tube(mb_sh, b_pts, 0.015, 0.030, segs=8)
    sweep_tube(mb_sh, [(spec.half_w(lerp(-1.58, 0.88, i / 22.0)) - 0.066, spec.y_belt(lerp(-1.58, 0.88, i / 22.0)) - 0.004, lerp(-1.58, 0.88, i / 22.0)) for i in range(23)], 0.012, 0.010, segs=8)
    sweep_tube(mb_sh, [(lerp(0.0, 0.80, i / 10.0), spec.y_center(0.92) + 0.005, 0.92 + 0.065 * (1.0 - (i / 10.0) ** 2)) for i in range(11)], 0.020, 0.012, segs=8)
    mb_sh.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_shadowline_trim', mb_sh, 'gloss', weld=True, smooth_angle=60.0))

    # Pod LiDAR de techo
    objs.extend(build_shared_lidar_pod(root, spec, 'gt'))

    # ── Frontal 2026 barrido en 3D: visor negro piano, splitter de carbono con aletas canard, radar ADAS, faros Matrix-Laser ──
    zf = spec.z_front
    hw_f = spec.half_w(zf)

    def nose_z(x, z_off=0.0):
        return zf + spec.plan_z_shift(zf, x, hw_f) + z_off

    mb_gl = MeshBuilder()
    # Toma inferior trapezoidal con marco esculpido
    intake_rows = []
    for iy in range(4):
        ty = iy / 3.0
        y = lerp(0.205, 0.365, ty)
        row = []
        for ix in range(11):
            u = ix / 10.0
            x = lerp(0.0, 0.56 - 0.05 * ty, u)
            row.append((x, y, nose_z(x, 0.030 * math.sin(math.pi * (0.28 + 0.38 * ty)) + 0.006)))
        intake_rows.append(row)
    mb_gl.add_grid(intake_rows)
    # Cortinas de aire verticales enrasadas dentro del ancho de las mejillas frontales
    curtain_pts = [(lerp(0.54, 0.60, i / 7.0), lerp(0.22, 0.48, i / 7.0), nose_z(lerp(0.54, 0.60, i / 7.0), 0.006)) for i in range(8)]
    sweep_tube(mb_gl, curtain_pts, 0.022, 0.014, segs=8)
    # Visor óptico superior continuo enrasado dentro del ancho frontal (sin puntas salientes)
    visor_pts = [(lerp(0.0, 0.635, i / 14.0), lerp(0.504, 0.546, i / 14.0), nose_z(lerp(0.0, 0.635, i / 14.0), 0.008)) for i in range(15)]
    sweep_tube(mb_gl, visor_pts, 0.017, 0.024, segs=10)
    mb_gl.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_visor', mb_gl, 'gloss', weld=True, smooth_angle=50.0))

    # Splitter delantero continuo en carbono enrasado con las esquinas (sin pestañas salientes)
    mb_sp = MeshBuilder()
    sp_pts = [(lerp(0.0, 0.645, i / 14.0), 0.160, nose_z(lerp(0.0, 0.645, i / 14.0), 0.022)) for i in range(15)]
    sweep_tube(mb_sp, sp_pts, 0.010, 0.030, segs=8)
    mb_sp.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_splitter', mb_sp, 'carbon', weld=True, smooth_angle=45.0))

    # Lamas activas dark-chrome + módulo radar ADAS central
    mb_slat = MeshBuilder()
    for y_s in (0.245, 0.285, 0.325):
        pts = [(lerp(0.0, 0.47, i / 10.0), y_s, nose_z(lerp(0.0, 0.47, i / 10.0), 0.034)) for i in range(11)]
        sweep_tube(mb_slat, pts, 0.004, 0.008, segs=6)
    mb_slat.add_box(0.0, 0.285, nose_z(0.0, 0.040), 0.160, 0.076, 0.016)
    mb_slat.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_intake_slats', mb_slat, 'darkchrome', weld=True, smooth_angle=45.0))

    # Faros Matrix-Laser 2026 enrasados dentro del visor frontal
    mb_drl, mb_lens, mb_amb = MeshBuilder(), MeshBuilder(), MeshBuilder()
    drl_top = [(lerp(0.26, 0.635, i / 6.0), lerp(0.518, 0.562, i / 6.0), nose_z(lerp(0.26, 0.635, i / 6.0), 0.016)) for i in range(7)]
    sweep_tube(mb_drl, drl_top, 0.007, 0.006, segs=8)
    drl_l = [(0.48, 0.526, nose_z(0.48, 0.018)), (0.58, 0.536, nose_z(0.58, 0.016)), (0.625, 0.506, nose_z(0.625, 0.014))]
    sweep_tube(mb_drl, drl_l, 0.0055, 0.0045, segs=8)
    for k in range(3):
        u = k / 2.0
        px = lerp(0.38, 0.55, u)
        add_cyl(mb_drl, px, lerp(0.504, 0.520, u), nose_z(px, 0.015), 0.010, 0.014, 'z', 14)
    sweep_tube(mb_amb, [(lerp(0.50, 0.635, i / 4.0), lerp(0.546, 0.560, i / 4.0), nose_z(lerp(0.50, 0.635, i / 4.0), 0.014)) for i in range(5)], 0.0042, 0.0038, segs=6)
    sweep_tube(mb_lens, [(p[0], p[1] - 0.005, p[2] + 0.012) for p in drl_top], 0.020, 0.008, segs=8)
    for mb in (mb_drl, mb_lens, mb_amb):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_front_led', mb_drl, 'light', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'gt_front_turn_led', mb_amb, 'amber', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, 'gt_front_lens', mb_lens, 'lens', weld=True, smooth_angle=80.0))

    # Emblema minimalista cromado + cámara frontal 360°
    mb_em = MeshBuilder()
    em_pts = [(0.042 * math.cos(2 * math.pi * k / 24), 0.562 + 0.013 * math.sin(2 * math.pi * k / 24), nose_z(0.0, -0.026) + 0.014 * (1 - math.sin(2 * math.pi * k / 24))) for k in range(25)]
    sweep_tube(mb_em, em_pts, 0.004, 0.004, segs=8)
    mb_em.add_box(0.0, 0.562, nose_z(0.0, -0.024), 0.056, 0.006, 0.006, rot_x=0.45)
    add_cyl(mb_em, 0.0, 0.342, nose_z(0.0, 0.044), 0.010, 0.010, 'z', 14)
    objs.append(create_mesh_obj(root, 'gt_front_emblem', mb_em, 'chrome', weld=True, smooth_angle=50.0))

    # ── Zaga 2026: barra OLED con 12 láminas flotantes, alerón activo desplegable, difusor carbono + luz F1, cuádruple escape ──
    zr = spec.z_rear
    hw_r = spec.half_w(zr)

    def tail_z(x, z_off=0.0):
        return zr + spec.plan_z_shift(zr, x, hw_r) + z_off

    mb_cav, mb_red, mb_rlens = MeshBuilder(), MeshBuilder(), MeshBuilder()
    cav_pts = [(lerp(0.0, 0.80, i / 16.0), 0.785 - 0.016 * (i / 16.0) ** 2, tail_z(lerp(0.0, 0.80, i / 16.0), -0.010)) for i in range(17)]
    sweep_tube(mb_cav, cav_pts, 0.024, 0.036, segs=10)
    red_pts = [(p[0], p[1], p[2] - 0.012) for p in cav_pts]
    sweep_tube(mb_red, red_pts, 0.0075, 0.009, segs=8)
    # 6 láminas OLED verticales flotantes por lado (12 en total!)
    for k in range(6):
        u = k / 5.0
        bx = lerp(0.42, 0.76, u)
        mb_red.add_box(bx, 0.778 - 0.012 * u, tail_z(bx, -0.020), 0.012, 0.038, 0.012, rot_y=-0.34 * u)
    # Luz trasera central vertical tipo F1 en el difusor
    mb_red.add_box(0.0, 0.242, tail_z(0.0, 0.026), 0.024, 0.062, 0.014)
    sweep_tube(mb_rlens, [(p[0], p[1], p[2] - 0.009) for p in red_pts], 0.020, 0.016, segs=8)
    for mb in (mb_cav, mb_red, mb_rlens):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_housing', mb_cav, 'gloss', weld=True, smooth_angle=55.0))
    objs.append(create_mesh_obj(root, 'gt_rear_lightbar', mb_red, 'light_red', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'gt_rear_lens', mb_rlens, 'lens', weld=True, smooth_angle=80.0))

    # Alerón trasero ACTIVO en carbono (100% enrasado en ducktail=0; se eleva sobre actuadores con el slider!)
    mb_aw = MeshBuilder()
    aw_pts = [(lerp(0.0, 0.62, i / 12.0), 0.878 - 0.015 * (i / 12.0) ** 2, tail_z(lerp(0.0, 0.62, i / 12.0), 0.058)) for i in range(13)]
    sweep_tube(mb_aw, aw_pts, 0.010, 0.044, segs=8)
    mb_aw.add_box(0.34, 0.832, tail_z(0.34, 0.088), 0.018, 0.092, 0.040, rot_x=0.22)
    mb_aw.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_active_wing', mb_aw, 'carbon', weld=True, smooth_angle=50.0))

    # Difusor deportivo en carbono con 6 aletas verticales
    mb_diff = MeshBuilder()
    diff_rows = []
    for iy in range(4):
        t = iy / 3.0
        y = lerp(0.180, 0.342, t)
        diff_rows.append([(lerp(0.0, 0.74, ix / 10.0), y, tail_z(lerp(0.0, 0.74, ix / 10.0), 0.078 * (1.0 - t) ** 1.2 + 0.012)) for ix in range(11)])
    mb_diff.add_grid(diff_rows)
    for fx in (0.12, 0.28, 0.44):
        mb_diff.add_box(fx, 0.232, tail_z(fx, 0.042), 0.012, 0.118, 0.165, rot_x=0.22)
    mb_diff.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_rear_diffuser', mb_diff, 'carbon', weld=True, smooth_angle=42.0))

    # Cuádruples salidas ovaladas en aluminio/titanio satinado + interior oscuro
    mb_ex, mb_ex_in = MeshBuilder(), MeshBuilder()
    for ex_x in (0.50, 0.625):
        ez = tail_z(ex_x, -0.022)
        ring_pts = [(ex_x + 0.048 * math.cos(2 * math.pi * k / 22), 0.278 + 0.028 * math.sin(2 * math.pi * k / 22), ez) for k in range(23)]
        sweep_tube(mb_ex, ring_pts, 0.008, 0.016, segs=10)
        mb_ex_in.add_box(ex_x, 0.278, ez + 0.012, 0.082, 0.044, 0.030)
    mb_ex.mirror_x()
    mb_ex_in.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_exhaust_tips', mb_ex, 'alu', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'gt_exhaust_bores', mb_ex_in, 'dark', weld=True, smooth_angle=50.0))

    objs.extend(build_shared_plate(root, zr, 0.562, 'gt'))

    # ── Detalles laterales 2026: talonera carbono con aleta trasera, branquia 3D carbono+alu, retrovisores, manillas LED, shutlines ──
    mb_sk = MeshBuilder()
    sweep_tube(mb_sk, [(spec.half_w(lerp(-0.98, 0.98, i / 16.0)) - 0.016, spec.y_sill(lerp(-0.98, 0.98, i / 16.0)) + 0.014, lerp(-0.98, 0.98, i / 16.0)) for i in range(17)], 0.036, 0.016, segs=8)
    # Aleta aero vertical de carbono delante del paso de rueda trasero
    mb_sk.add_box(spec.half_w(-0.96) + 0.006, 0.215, -0.96, 0.020, 0.135, 0.115, rot_x=-0.18)
    # Branquia 3D de carbono tras el paso de rueda delantero
    gill_pts = [(spec.half_w(z) + 0.012, y, z) for (z, y) in [(0.98, 0.28), (0.95, 0.42), (0.93, 0.54), (0.91, 0.65)]]
    sweep_tube(mb_sk, gill_pts, 0.014, 0.024, segs=6)
    mb_sk.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_side_skirts', mb_sk, 'carbon', weld=True, smooth_angle=48.0))

    # Hoja satinada en la branquia lateral
    mb_gb = MeshBuilder()
    sweep_tube(mb_gb, [(spec.half_w(z) + 0.022, y, z + 0.016) for (z, y) in [(0.98, 0.30), (0.94, 0.48), (0.91, 0.63)]], 0.005, 0.008, segs=6)
    mb_gb.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_fender_blade', mb_gb, 'alu', weld=True, smooth_angle=50.0))

    objs.extend(build_shared_mirrors_and_handles(root, spec, 'gt', 0.64, (0.04, -0.78), mirror_role='carbon'))

    # Shutlines de puertas y capó clamshell + antena + limpiaparabrisas
    mb_sl = MeshBuilder()
    for z_cut in (0.76, -0.14, -1.04):
        pts = [(spec.body_point(z_cut, v)[0] + 0.0025, spec.body_point(z_cut, v)[1], spec.body_point(z_cut, v)[2]) for v in (0.04, 0.18, 0.34, 0.48, 0.56)]
        sweep_tube(mb_sl, pts, 0.0022, 0.0022, segs=6)
    hood_pts = [(spec.body_point(lerp(0.92, 2.26, i / 12.0), 0.72)[0], spec.body_point(lerp(0.92, 2.26, i / 12.0), 0.72)[1] + 0.002, spec.body_point(lerp(0.92, 2.26, i / 12.0), 0.72)[2]) for i in range(13)]
    sweep_tube(mb_sl, hood_pts, 0.0022, 0.0022, segs=6)
    mb_sl.mirror_x()
    objs.append(create_mesh_obj(root, 'gt_shutlines', mb_sl, 'panel_gap', weld=True, smooth_angle=40.0))

    mb_ant = MeshBuilder()
    sweep_tube(mb_ant, [(0.0, spec.y_roof(z) + dy, z) for (z, dy) in ((-0.88, 0.015), (-0.78, 0.070), (-0.70, 0.025))], 0.014, 0.018, segs=8)
    objs.append(create_mesh_obj(root, 'gt_shark_antenna', mb_ant, 'gloss', weld=True, smooth_angle=48.0))

    mb_wp = MeshBuilder()
    sweep_tube(mb_wp, [(-0.56, spec.y_center(0.92) + 0.022, 0.94), (-0.02, spec.y_center(0.92) + 0.024, 0.975)], 0.006, 0.008, segs=6)
    sweep_tube(mb_wp, [(0.04, spec.y_center(0.92) + 0.020, 0.945), (0.56, spec.y_center(0.92) + 0.022, 0.925)], 0.006, 0.008, segs=6)
    objs.append(create_mesh_obj(root, 'gt_wipers', mb_wp, 'rubber', weld=True, smooth_angle=45.0))

    objs.extend(build_shared_cockpit(root, spec, 'gt', 0.26, 0.62, (0.18, -0.72)))
    apply_all_shape_keys(objs, spec, active_wing_names={'gt_active_wing'})
    return objs


# ==============================================================================
#  MODELO 2: SUV COUPÉ EV 2026 (Lotus Eletre / Macan EV / Purosangue 2026)
# ==============================================================================
def build_suv_coupe():
    spec = ModernCarSpec(dict(
        z_rear=-2.46, z_front=2.46, axle_f=1.48, axle_r=-1.48,
        wheel_r=0.402, arch_r=0.442, arch_cy=0.402,
        flare_f=0.036, flare_r=0.046,
        nose_sweep=0.145, tail_sweep=0.125,
        undercut=0.034, flank_bulge=0.026, shoulder_tuck=0.030,
        fender_z0=0.72, fender_ridge=0.012, haunch_z1=-0.65, haunch_ridge=0.022,
        cab_dip_z0=-2.02, cab_dip_z1=0.88, cab_dip_depth=0.09,
        s_duct=False, side_scoop=False,
        belt_y_ref=1.05, roof_z0=-2.18, roof_z1=0.92, ws_top_z=0.44,
        roof_peak_y=1.565, roof_morph_amp=0.095,
        wing_deploy_y=0.065, wing_deploy_z=0.085,
        belt_pts=[
            (-2.46, 0.960), (-2.36, 1.075), (-2.12, 1.095), (-1.68, 1.105),
            (-1.42, 1.100), (-0.90, 1.078), (-0.15, 1.055), (0.58, 1.040),
            (0.94, 1.032),  (1.26, 1.028),  (1.50, 1.018),  (1.88, 0.980),
            (2.18, 0.924),  (2.36, 0.858),  (2.46, 0.775),
        ],
        center_pts=[
            (-2.46, 0.965), (-2.36, 1.092), (-2.18, 1.095), (0.94, 1.028),
            (1.28, 1.022),  (1.56, 1.008),  (1.90, 0.964),  (2.20, 0.904),
            (2.38, 0.838),  (2.46, 0.765),
        ],
        sill_pts=[
            (-2.46, 0.365), (-2.22, 0.275), (-1.92, 0.235), (-1.05, 0.222),
            (0.00, 0.220),  (1.05, 0.222),  (1.92, 0.232),  (2.26, 0.248), (2.46, 0.278),
        ],
        width_pts=[
            (-2.46, 0.768), (-2.28, 0.908), (-2.04, 0.972), (-1.68, 1.006),
            (-1.48, 1.015), (-0.96, 0.976), (-0.30, 0.962), (0.48, 0.962),
            (0.96, 0.978),  (1.48, 1.005),  (1.92, 0.974),  (2.20, 0.910),
            (2.36, 0.824),  (2.46, 0.720),
        ],
        roof_y_pts=[
            (-2.18, 1.095), (-1.86, 1.245), (-1.48, 1.415), (-1.06, 1.522),
            (-0.60, 1.562), (-0.12, 1.568), (0.24, 1.546),  (0.46, 1.485),
            (0.70, 1.275),  (0.94, 1.032),
        ],
        roof_x_pts=[
            (-2.18, 0.710), (-1.80, 0.692), (-1.36, 0.675), (-0.92, 0.672),
            (-0.46, 0.674), (-0.08, 0.676), (0.24, 0.678),  (0.46, 0.676),
            (0.72, 0.742),  (0.94, 0.825),
        ],
    ))

    root = bpy.data.objects.new('suv_coupe', None)
    bpy.context.scene.collection.objects.link(root)
    objs = []
    objs.append(build_shared_body_shell(root, spec, 'suv'))
    objs.append(build_shared_wells(root, spec, 'suv'))

    # ── Habitáculo SUV Coupé con techo flotante oscuro y ventanillas envolventes ──
    for name, z0, z1, x_in, wrap_f, wrap_r, crown_h, iz_n in (
        ('suv_windshield',     0.94,  0.46, 0.022, 0.072, 0.044, 0.024, 10),
        ('suv_panoramic_roof', 0.46, -1.28, 0.056, 0.044, -0.036, 0.024, 14),
        ('suv_rear_glass',    -1.28, -2.18, 0.024, -0.036, -0.048, 0.018, 10),
    ):
        mb = MeshBuilder()
        rows = []
        for iz in range(iz_n + 1):
            t = iz / float(iz_n)
            zn = lerp(z0, z1, t)
            yn = spec.y_roof(zn)
            xr = spec.x_roof(zn) - x_in
            rows.append([(xr * (ix / 8.0), yn + crown_h * (1.0 - (ix / 8.0) ** 2) - 0.002, zn + lerp(wrap_f, wrap_r, t) * (1.0 - (ix / 8.0) ** 2)) for ix in range(9)])
        mb.add_grid(rows)
        mb.mirror_x()
        objs.append(create_mesh_obj(root, name, mb, 'glass', weld=True, smooth_angle=82.0))

    mb_sw = MeshBuilder()
    sw_rows = []
    for iz in range(29):
        tz = iz / 28.0
        z = lerp(-1.82, 0.88, tz)
        yb_g = spec.y_belt(z) - 0.012
        yt_g = min(spec.y_roof(z) - 0.018, spec.y_belt(z) + 0.50)
        if tz < 0.14:
            yt_g = lerp(yb_g + 0.035, yt_g, smooth01(tz, 0.0, 0.14))
        if tz > 0.86:
            yt_g = lerp(yb_g + 0.022, yt_g, smooth01(1.0 - tz, 0.0, 0.14))
        xb, xt = spec.half_w(z) - 0.068, spec.x_roof(z) - 0.008
        sw_rows.append([(lerp(xb, xt, iv / 8.0) + 0.024 * math.sin(math.pi * iv / 8.0), lerp(yb_g, yt_g, iv / 8.0), z) for iv in range(9)])
    mb_sw.add_grid(sw_rows)
    mb_sw.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_side_windows', mb_sw, 'glass', weld=True, smooth_angle=85.0))

    # Techo flotante negro brillo (arcos + pilares A/D) + raíles de techo en aluminio satinado
    mb_arc = MeshBuilder()
    sweep_tube(mb_arc, [(spec.x_roof(lerp(-2.14, 0.94, i / 36.0)), spec.y_roof(lerp(-2.14, 0.94, i / 36.0)) - 0.004, lerp(-2.14, 0.94, i / 36.0)) for i in range(37)], 0.032, 0.020, segs=10)
    dp_rows = []
    for iz in range(10):
        z = lerp(-2.14, -1.66, iz / 9.0)
        xb, xt = spec.half_w(z) - 0.064, spec.x_roof(z) - 0.004
        dp_rows.append([(lerp(xb, xt, iv / 6.0) + 0.020 * math.sin(math.pi * iv / 6.0), lerp(spec.y_belt(z) - 0.010, spec.y_roof(z) - 0.006, iv / 6.0), z) for iv in range(7)])
    mb_arc.add_grid(dp_rows)
    mb_arc.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_roof_arches', mb_arc, 'roof', weld=True, smooth_angle=70.0))

    # Raíles de techo enrasados en aluminio satinado
    mb_rail = MeshBuilder()
    rail_pts = [(spec.x_roof(z) - 0.035, spec.y_roof(z) + 0.024, z) for z in [lerp(-1.26, 0.36, i / 14.0) for i in range(15)]]
    sweep_tube(mb_rail, rail_pts, 0.014, 0.011, segs=8)
    mb_rail.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_roof_rails', mb_rail, 'alu', weld=True, smooth_angle=55.0))

    # Shadowline + pilar B + pilar C
    mb_sh = MeshBuilder()
    for z_p in (-0.16, -1.16):
        xb_p, xt_p = spec.half_w(z_p) - 0.066, spec.x_roof(z_p) - 0.006
        sweep_tube(mb_sh, [(lerp(xb_p, xt_p, iv / 6.0) + 0.025 * math.sin(math.pi * iv / 6.0), lerp(spec.y_belt(z_p) - 0.008, spec.y_roof(z_p) - 0.018, iv / 6.0), z_p + 0.04 * iv / 6.0) for iv in range(7)], 0.016, 0.034, segs=8)
    sweep_tube(mb_sh, [(spec.half_w(lerp(-1.82, 0.88, i / 24.0)) - 0.064, spec.y_belt(lerp(-1.82, 0.88, i / 24.0)) - 0.004, lerp(-1.82, 0.88, i / 24.0)) for i in range(25)], 0.012, 0.010, segs=8)
    mb_sh.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_shadowline_trim', mb_sh, 'gloss', weld=True, smooth_angle=60.0))

    objs.extend(build_shared_lidar_pod(root, spec, 'suv'))

    # ── Molduras de pasos de rueda SUV negro piano + taloneras con filo de aluminio ──
    mb_cl = MeshBuilder()
    for az in (spec.axle_f, spec.axle_r):
        arc_pts = [(spec.half_w(az - spec.arch_r * math.cos(math.pi * i / 26.0)) + 0.018, spec.arch_cy + (spec.arch_r + 0.014) * math.sin(math.pi * i / 26.0), az - spec.arch_r * math.cos(math.pi * i / 26.0)) for i in range(27)]
        sweep_tube(mb_cl, arc_pts, 0.024, 0.028, segs=8)
    sweep_tube(mb_cl, [(spec.half_w(lerp(-1.02, 1.02, i / 16.0)) - 0.012, spec.y_sill(lerp(-1.02, 1.02, i / 16.0)) + 0.028, lerp(-1.02, 1.02, i / 16.0)) for i in range(17)], 0.036, 0.038, segs=8)
    mb_cl.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_cladding', mb_cl, 'gloss', weld=True, smooth_angle=55.0))

    mb_sill_alu = MeshBuilder()
    sweep_tube(mb_sill_alu, [(spec.half_w(lerp(-0.96, 0.96, i / 14.0)) + 0.014, spec.y_sill(lerp(-0.96, 0.96, i / 14.0)) + 0.034, lerp(-0.96, 0.96, i / 14.0)) for i in range(15)], 0.008, 0.012, segs=6)
    mb_sill_alu.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_sill_trim', mb_sill_alu, 'alu', weld=True, smooth_angle=50.0))

    # ── Frontal SUV 2026 Split-Level: cejas DRL superiores + barra luminosa + faros Matrix verticales bajos + skid aluminio ──
    zf, hw_f = spec.z_front, spec.half_w(spec.z_front)
    def nose_z(x, z_off=0.0): return zf + spec.plan_z_shift(zf, x, hw_f) + z_off

    mb_fg, mb_alu, mb_led, mb_lens = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    # Gran parrilla activa inferior EV + marcos verticales de faros bajos
    g_rows = []
    for iy in range(4):
        ty = iy / 3.0
        y = lerp(0.32, 0.56, ty)
        g_rows.append([(lerp(0.0, 0.62 - 0.05 * ty, ix / 10.0), y, nose_z(lerp(0.0, 0.62 - 0.05 * ty, ix / 10.0), 0.026)) for ix in range(11)])
    mb_fg.add_grid(g_rows)
    # Bolsillos verticales negro piano enrasados dentro de las esquinas frontales
    sweep_tube(mb_fg, [(lerp(0.57, 0.62, i / 7.0), lerp(0.44, 0.70, i / 7.0), nose_z(lerp(0.57, 0.62, i / 7.0), 0.006)) for i in range(8)], 0.038, 0.018, segs=8)
    # Visor superior fino enrasado bajo el capó (sin puntas salientes)
    sweep_tube(mb_fg, [(lerp(0.0, 0.665, i / 14.0), lerp(0.752, 0.790, i / 14.0), nose_z(lerp(0.0, 0.665, i / 14.0), 0.008)) for i in range(15)], 0.015, 0.022, segs=8)
    # Radar ADAS central
    mb_fg.add_box(0.0, 0.44, nose_z(0.0, 0.034), 0.165, 0.084, 0.016)

    # Protector inferior satinado en aluminio integrado y recogido + lamas activas
    sweep_tube(mb_alu, [(lerp(0.0, 0.56, i / 12.0), 0.278, nose_z(lerp(0.0, 0.56, i / 12.0), 0.014)) for i in range(13)], 0.018, 0.024, segs=8)
    for y_s in (0.37, 0.43, 0.49):
        sweep_tube(mb_alu, [(lerp(0.11, 0.50, i / 8.0), y_s, nose_z(lerp(0.11, 0.50, i / 8.0), 0.032)) for i in range(9)], 0.004, 0.008, segs=6)

    # Cejas DRL superiores ultra-finas enrasadas + dobles proyectores Matrix verticales bajos
    drl_pts = [(lerp(0.0, 0.665, i / 14.0), lerp(0.758, 0.796, i / 14.0), nose_z(lerp(0.0, 0.665, i / 14.0), 0.017)) for i in range(15)]
    sweep_tube(mb_led, drl_pts, 0.0075, 0.0065, segs=8)
    for py in (0.52, 0.61):
        add_cyl(mb_led, 0.59, py, nose_z(0.59, 0.018), 0.020, 0.016, 'z', 14)
    sweep_tube(mb_lens, [(p[0], p[1], p[2] + 0.010) for p in drl_pts], 0.016, 0.008, segs=8)

    for mb in (mb_fg, mb_alu, mb_led, mb_lens):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_front_visor', mb_fg, 'gloss', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, 'suv_front_skid', mb_alu, 'alu', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, 'suv_front_led', mb_led, 'light', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'suv_front_lens', mb_lens, 'lens', weld=True, smooth_angle=80.0))

    # ── Zaga SUV 2026: barra OLED 3D continua, alerón de techo partido activo (Lotus Eletre), difusor + skid aluminio ──
    zr, hw_r = spec.z_rear, spec.half_w(spec.z_rear)
    def tail_z(x, z_off=0.0): return zr + spec.plan_z_shift(zr, x, hw_r) + z_off

    mb_rc, mb_rr, mb_rl = MeshBuilder(), MeshBuilder(), MeshBuilder()
    rc_pts = [(lerp(0.0, 0.84, i / 16.0), 1.005 - 0.014 * (i / 16.0) ** 2, tail_z(lerp(0.0, 0.84, i / 16.0), -0.010)) for i in range(17)]
    sweep_tube(mb_rc, rc_pts, 0.026, 0.038, segs=10)
    rr_pts = [(p[0], p[1], p[2] - 0.012) for p in rc_pts]
    sweep_tube(mb_rr, rr_pts, 0.0085, 0.009, segs=8)
    for k in range(5):
        u = k / 4.0
        bx = lerp(0.50, 0.80, u)
        mb_rr.add_box(bx, 0.996 - 0.012 * u, tail_z(bx, -0.020), 0.014, 0.044, 0.012, rot_y=-0.30 * u)
    mb_rr.add_box(0.0, 0.345, tail_z(0.0, 0.022), 0.026, 0.056, 0.014)
    sweep_tube(mb_rl, [(p[0], p[1], p[2] - 0.009) for p in rr_pts], 0.022, 0.016, segs=8)
    for mb in (mb_rc, mb_rr, mb_rl):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_rear_housing', mb_rc, 'gloss', weld=True, smooth_angle=55.0))
    objs.append(create_mesh_obj(root, 'suv_rear_lightbar', mb_rr, 'light_red', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'suv_rear_lens', mb_rl, 'lens', weld=True, smooth_angle=80.0))

    # Alerón de techo partido FIJO sobre el borde trasero del techo (nunca flota al mover ducktail!)
    mb_rs = MeshBuilder()
    rw_pts = [(lerp(0.22, 0.64, i / 8.0), 1.490 - 0.022 * (i / 8.0) ** 2, -1.32 - 0.05 * (i / 8.0)) for i in range(9)]
    sweep_tube(mb_rs, rw_pts, 0.014, 0.076, segs=8)
    mb_rs.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_roof_spoiler', mb_rs, 'carbon', weld=True, smooth_angle=50.0))

    # Alerón inferior de portón ACTIVO desplegable con actuadores hidráulicos
    mb_rw = MeshBuilder()
    lip_pts = [(lerp(0.0, 0.66, i / 12.0), 1.090 - 0.014 * (i / 12.0) ** 2, tail_z(lerp(0.0, 0.66, i / 12.0), 0.055)) for i in range(13)]
    sweep_tube(mb_rw, lip_pts, 0.011, 0.046, segs=8)
    mb_rw.add_box(0.36, 1.050, tail_z(0.36, 0.088), 0.018, 0.085, 0.038, rot_x=0.20)
    mb_rw.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_active_wing', mb_rw, 'carbon', weld=True, smooth_angle=50.0))

    # Difusor trasero + protector aluminio satinado
    mb_rd, mb_rsk = MeshBuilder(), MeshBuilder()
    for iy in range(4):
        t = iy / 3.0
        y = lerp(0.275, 0.445, t)
        if iy == 0:
            rd_rows = []
        rd_rows.append([(lerp(0.0, 0.76, ix / 10.0), y, tail_z(lerp(0.0, 0.76, ix / 10.0), 0.075 * (1.0 - t) + 0.010)) for ix in range(11)])
    mb_rd.add_grid(rd_rows)
    for fx in (0.16, 0.36, 0.56):
        mb_rd.add_box(fx, 0.330, tail_z(fx, 0.036), 0.014, 0.115, 0.155, rot_x=0.22)
    sweep_tube(mb_rsk, [(lerp(0.0, 0.64, i / 12.0), 0.312, tail_z(lerp(0.0, 0.64, i / 12.0), 0.020)) for i in range(13)], 0.022, 0.030, segs=8)
    mb_rd.mirror_x()
    mb_rsk.mirror_x()
    objs.append(create_mesh_obj(root, 'suv_rear_diffuser', mb_rd, 'carbon', weld=True, smooth_angle=45.0))
    objs.append(create_mesh_obj(root, 'suv_rear_skid', mb_rsk, 'alu', weld=True, smooth_angle=50.0))

    objs.extend(build_shared_plate(root, zr, 0.725, 'suv'))
    objs.extend(build_shared_mirrors_and_handles(root, spec, 'suv', 0.64, (0.08, -0.78), mirror_role='gloss'))
    objs.extend(build_shared_cockpit(root, spec, 'suv', 0.44, 0.64, (0.16, -0.78)))
    apply_all_shape_keys(objs, spec, active_wing_names={'suv_active_wing'})
    return objs


# ==============================================================================
#  MODELO 3: HYPERCAR AERO 2026 (Ferrari F80 / Rimac Nevera R / Aston Valhalla)
# ==============================================================================
def build_hypercar_aero():
    spec = ModernCarSpec(dict(
        z_rear=-2.35, z_front=2.35, axle_f=1.37, axle_r=-1.37,
        wheel_r=0.365, arch_r=0.402, arch_cy=0.365,
        flare_f=0.042, flare_r=0.062,
        nose_sweep=0.205, tail_sweep=0.145,
        undercut=0.044, flank_bulge=0.028, shoulder_tuck=0.036,
        fender_z0=0.58, fender_ridge=0.022, haunch_z1=-0.35, haunch_ridge=0.034,
        cab_dip_z0=-1.68, cab_dip_z1=0.82, cab_dip_depth=0.075,
        s_duct=True, side_scoop=True,
        belt_y_ref=0.76, roof_z0=-1.64, roof_z1=0.86, ws_top_z=0.32,
        roof_peak_y=1.145, roof_morph_amp=0.062,
        wing_deploy_y=0.145, wing_deploy_z=0.045,
        belt_pts=[
            (-2.35, 0.715), (-2.22, 0.818), (-1.92, 0.848), (-1.52, 0.858),
            (-1.26, 0.852), (-0.78, 0.798), (-0.15, 0.752), (0.50, 0.742),
            (0.86, 0.738),  (1.18, 0.754),  (1.38, 0.762),  (1.76, 0.718),
            (2.06, 0.635),  (2.24, 0.548),  (2.35, 0.452),
        ],
        center_pts=[
            (-2.35, 0.720), (-2.22, 0.825), (-1.94, 0.836), (-1.62, 0.845),
            (0.86, 0.732),  (1.18, 0.718),  (1.48, 0.688),  (1.82, 0.642),
            (2.10, 0.568),  (2.26, 0.502),  (2.35, 0.435),
        ],
        sill_pts=[
            (-2.35, 0.245), (-2.12, 0.165), (-1.78, 0.128), (-0.98, 0.118),
            (0.00, 0.116),  (0.98, 0.118),  (1.78, 0.122),  (2.14, 0.130), (2.35, 0.145),
        ],
        width_pts=[
            (-2.35, 0.785), (-2.18, 0.935), (-1.94, 1.005), (-1.56, 1.036),
            (-1.36, 1.044), (-0.84, 0.988), (-0.28, 0.945), (0.42, 0.948),
            (0.88, 0.974),  (1.37, 1.022),  (1.80, 0.986),  (2.08, 0.916),
            (2.24, 0.822),  (2.35, 0.695),
        ],
        roof_y_pts=[
            (-1.64, 0.845), (-1.34, 0.945), (-0.98, 1.058), (-0.60, 1.125),
            (-0.22, 1.145), (0.10, 1.128),  (0.32, 1.078),  (0.58, 0.932), (0.86, 0.738),
        ],
        roof_x_pts=[
            (-1.64, 0.515), (-1.30, 0.542), (-0.92, 0.558), (-0.52, 0.568),
            (-0.14, 0.574), (0.16, 0.576),  (0.36, 0.574),  (0.62, 0.662), (0.86, 0.752),
        ],
    ))

    root = bpy.data.objects.new('hypercar_aero', None)
    bpy.context.scene.collection.objects.link(root)
    objs = []
    objs.append(build_shared_body_shell(root, spec, 'hyp'))
    objs.append(build_shared_wells(root, spec, 'hyp'))

    # ── Cúpula de caza envolvente + cubierta motor acristalada con lamas + contrafuertes flotantes + aleta dorsal Le Mans ──
    for name, z0, z1, x_in, wrap_f, wrap_r, crown_h, iz_n in (
        ('hyp_windshield',     0.86,  0.32, 0.018, 0.075, 0.044, 0.020, 10),
        ('hyp_panoramic_roof', 0.32, -0.78, 0.042, 0.044, -0.025, 0.022, 12),
        ('hyp_rear_glass',    -0.78, -1.64, 0.025, -0.025, -0.042, 0.016, 10),
    ):
        mb = MeshBuilder()
        rows = []
        for iz in range(iz_n + 1):
            t = iz / float(iz_n)
            zn = lerp(z0, z1, t)
            yn = spec.y_roof(zn)
            xr = spec.x_roof(zn) - x_in
            rows.append([(xr * (ix / 8.0), yn + crown_h * (1.0 - (ix / 8.0) ** 2) - 0.002, zn + lerp(wrap_f, wrap_r, t) * (1.0 - (ix / 8.0) ** 2)) for ix in range(9)])
        mb.add_grid(rows)
        mb.mirror_x()
        objs.append(create_mesh_obj(root, name, mb, 'glass', weld=True, smooth_angle=84.0))

    # Ventanillas laterales rasgadas estilo jet
    mb_sw = MeshBuilder()
    sw_rows = []
    for iz in range(25):
        tz = iz / 24.0
        z = lerp(-0.96, 0.80, tz)
        yb_g = spec.y_belt(z) - 0.010
        yt_g = min(spec.y_roof(z) - 0.014, spec.y_belt(z) + 0.38)
        if tz < 0.22:
            yt_g = lerp(yb_g + 0.022, yt_g, smooth01(tz, 0.0, 0.22))
        if tz > 0.80:
            yt_g = lerp(yb_g + 0.018, yt_g, smooth01(1.0 - tz, 0.0, 0.20))
        xb, xt = spec.half_w(z) - 0.088, spec.x_roof(z) - 0.008
        sw_rows.append([(lerp(xb, xt, iv / 8.0) + 0.028 * math.sin(math.pi * iv / 8.0), lerp(yb_g, yt_g, iv / 8.0), z) for iv in range(9)])
    mb_sw.add_grid(sw_rows)
    mb_sw.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_side_windows', mb_sw, 'glass', weld=True, smooth_angle=85.0))

    # Arcos de carbono + contrafuertes flotantes aerodinámicos (flying buttresses) + aleta dorsal central Le Mans
    mb_bt = MeshBuilder()
    sweep_tube(mb_bt, [(spec.x_roof(lerp(-1.62, 0.86, i / 30.0)), spec.y_roof(lerp(-1.62, 0.86, i / 30.0)) - 0.003, lerp(-1.62, 0.86, i / 30.0)) for i in range(31)], 0.022, 0.015, segs=10)
    # Contrafuerte flotante aterrizando limpiamente sobre la cadera trasera
    butt_pts = [(lerp(0.54, 0.69, i / 10.0), lerp(1.05, 0.858, i / 10.0), lerp(-0.88, -1.84, i / 10.0)) for i in range(11)]
    sweep_tube(mb_bt, butt_pts, 0.032, 0.024, segs=10)
    # Lamas de ventilación motor V12/híbrido en carbono sobre la luneta trasera
    for zl in (-1.05, -1.24, -1.43, -1.62, -1.82):
        mb_bt.add_box(0.22, spec.y_roof(clamp(zl, -1.64, 0.86)) - 0.008, zl, 0.36, 0.012, 0.055, rot_x=0.22)
    mb_bt.mirror_x()
    # Aleta dorsal central estilo LMP1 / Valkyrie
    mb_bt.add_box(0.0, 0.995, -1.35, 0.016, 0.145, 0.86, rot_x=-0.16)
    objs.append(create_mesh_obj(root, 'hyp_roof_arches', mb_bt, 'carbon', weld=True, smooth_angle=60.0))

    # Entradas laterales masivas en carbono + conducto S-duct en el capó + talonera efecto suelo
    mb_aero = MeshBuilder()
    # Borde y divisor de la toma lateral delante de la cadera trasera
    scoop_pts = [(spec.half_w(z) - 0.015, y, z) for (z, y) in ((-0.74, 0.24), (-0.78, 0.44), (-0.82, 0.64), (-0.72, 0.73))]
    sweep_tube(mb_aero, scoop_pts, 0.024, 0.030, segs=8)
    mb_aero.add_box(spec.half_w(-0.76) - 0.035, 0.48, -0.76, 0.075, 0.36, 0.08, rot_y=0.28)
    # Talonera de carbono efecto suelo + winglets delanteros y traseros
    sweep_tube(mb_aero, [(spec.half_w(lerp(-0.92, 0.90, i / 14.0)) - 0.010, 0.130, lerp(-0.92, 0.90, i / 14.0)) for i in range(15)], 0.048, 0.016, segs=8)
    mb_aero.add_box(spec.half_w(-0.92) + 0.025, 0.21, -0.92, 0.018, 0.175, 0.15, rot_x=-0.20)
    # Rejilla interna del S-Duct en el capó
    mb_aero.add_box(0.14, 0.645, 1.54, 0.26, 0.020, 0.34, rot_x=0.14)
    mb_aero.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_side_aero', mb_aero, 'carbon', weld=True, smooth_angle=48.0))

    # ── Frontal Hypercar 2026: visor carbono continuo (F80), faros Laser razor, splitter + dobles canards ──
    zf, hw_f = spec.z_front, spec.half_w(spec.z_front)
    def nose_z(x, z_off=0.0): return zf + spec.plan_z_shift(zf, x, hw_f) + z_off

    mb_fv, mb_sp, mb_led, mb_lens = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    # Visor negro continuo enrasado dentro de las esquinas del morro (sin puntas salientes)
    visor_pts = [(lerp(0.0, 0.65, i / 14.0), lerp(0.432, 0.478, i / 14.0), nose_z(lerp(0.0, 0.65, i / 14.0), 0.010)) for i in range(15)]
    sweep_tube(mb_fv, visor_pts, 0.020, 0.028, segs=10)
    # Gran boca aerodinámica inferior
    f_rows = []
    for iy in range(4):
        ty = iy / 3.0
        y = lerp(0.165, 0.340, ty)
        f_rows.append([(lerp(0.0, 0.60 - 0.04 * ty, ix / 10.0), y, nose_z(lerp(0.0, 0.60 - 0.04 * ty, ix / 10.0), 0.018)) for ix in range(11)])
    mb_fv.add_grid(f_rows)
    # Splitter de carbono afilado + canards laterales estilizados y recogidos
    sweep_tube(mb_sp, [(lerp(0.0, 0.675, i / 14.0), 0.128, nose_z(lerp(0.0, 0.675, i / 14.0), 0.036)) for i in range(15)], 0.011, 0.044, segs=8)
    mb_sp.add_box(0.680, 0.175, nose_z(0.675, -0.028), 0.012, 0.095, 0.135, rot_y=0.28)
    mb_sp.add_box(0.715, 0.285, nose_z(0.69, -0.068), 0.055, 0.011, 0.120, rot_z=0.26, rot_x=0.16)
    # Faros Laser razor ultrafinos enrasados dentro del visor
    drl_pts = [(lerp(0.32, 0.645, i / 6.0), lerp(0.445, 0.486, i / 6.0), nose_z(lerp(0.32, 0.645, i / 6.0), 0.020)) for i in range(7)]
    sweep_tube(mb_led, drl_pts, 0.0068, 0.0058, segs=8)
    sweep_tube(mb_led, [(0.48, 0.446, nose_z(0.48, 0.022)), (0.63, 0.458, nose_z(0.63, 0.018))], 0.0052, 0.0046, segs=6)
    sweep_tube(mb_lens, [(p[0], p[1], p[2] + 0.010) for p in drl_pts], 0.018, 0.008, segs=8)
    for mb in (mb_fv, mb_sp, mb_led, mb_lens):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_front_visor', mb_fv, 'gloss', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, 'hyp_front_splitter', mb_sp, 'carbon', weld=True, smooth_angle=45.0))
    objs.append(create_mesh_obj(root, 'hyp_front_led', mb_led, 'light', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'hyp_front_lens', mb_lens, 'lens', weld=True, smooth_angle=80.0))

    # ── Zaga Hypercar: doble lámina OLED flotante, escapes centrales altos, alerón cuello de cisne ACTIVO, difusor Le Mans + luz F1 ──
    zr, hw_r = spec.z_rear, spec.half_w(spec.z_rear)
    def tail_z(x, z_off=0.0): return zr + spec.plan_z_shift(zr, x, hw_r) + z_off

    mb_rm, mb_rl_red, mb_rl_lens = MeshBuilder(), MeshBuilder(), MeshBuilder()
    # Parrilla trasera abierta oscura de evacuación térmica
    m_rows = []
    for iy in range(4):
        ty = iy / 3.0
        y = lerp(0.56, 0.75, ty)
        m_rows.append([(lerp(0.0, 0.80, ix / 10.0), y, tail_z(lerp(0.0, 0.80, ix / 10.0), -0.006)) for ix in range(11)])
    mb_rm.add_grid(m_rows)
    # Dobles láminas OLED rojas flotantes tipo Valhalla / F80 + luz central vertical F1
    for dy_bar in (0.715, 0.655):
        pts = [(lerp(0.32, 0.82, i / 10.0), dy_bar - 0.010 * (i / 10.0) ** 2, tail_z(lerp(0.32, 0.82, i / 10.0), -0.020)) for i in range(11)]
        sweep_tube(mb_rl_red, pts, 0.007, 0.008, segs=8)
        sweep_tube(mb_rl_lens, [(p[0], p[1], p[2] - 0.008) for p in pts], 0.015, 0.010, segs=8)
    mb_rl_red.add_box(0.0, 0.255, tail_z(0.0, 0.015), 0.028, 0.072, 0.016)
    for mb in (mb_rm, mb_rl_red, mb_rl_lens):
        mb.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_rear_mesh', mb_rm, 'dark', weld=True, smooth_angle=50.0))
    objs.append(create_mesh_obj(root, 'hyp_rear_lightbar', mb_rl_red, 'light_red', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'hyp_rear_lens', mb_rl_lens, 'lens', weld=True, smooth_angle=80.0))

    # Dobles salidas de escape centrales altas (estilo McLaren 750S / Pagani / F80)
    mb_ex, mb_ex_in = MeshBuilder(), MeshBuilder()
    for ex_x in (0.092,):
        ez = tail_z(ex_x, -0.032)
        ring_pts = [(ex_x + 0.056 * math.cos(2 * math.pi * k / 22), 0.675 + 0.042 * math.sin(2 * math.pi * k / 22), ez) for k in range(23)]
        sweep_tube(mb_ex, ring_pts, 0.009, 0.020, segs=10)
        mb_ex_in.add_box(ex_x, 0.675, ez + 0.014, 0.095, 0.068, 0.032)
    mb_ex.mirror_x()
    mb_ex_in.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_exhaust_tips', mb_ex, 'alu', weld=True, smooth_angle=60.0))
    objs.append(create_mesh_obj(root, 'hyp_exhaust_bores', mb_ex_in, 'dark', weld=True, smooth_angle=50.0))

    # Alerón GT activo cuello de cisne (swan-neck) en carbono — ¡sube espectacularmente con ducktail!
    mb_wg = MeshBuilder()
    wg_pts = [(lerp(0.0, 0.86, i / 14.0), 0.965 - 0.020 * (i / 14.0) ** 2, tail_z(lerp(0.0, 0.86, i / 14.0), -0.025)) for i in range(15)]
    sweep_tube(mb_wg, wg_pts, 0.014, 0.115, segs=8)
    # Endplates esculpidos + soportes cuello de cisne
    mb_wg.add_box(0.865, 0.940, tail_z(0.86, -0.025), 0.016, 0.145, 0.285, rot_x=0.08)
    sweep_tube(mb_wg, [(0.34, 0.805, tail_z(0.34, 0.10)), (0.34, 0.935, tail_z(0.34, 0.06)), (0.34, 0.985, tail_z(0.34, -0.02))], 0.014, 0.028, segs=8)
    mb_wg.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_active_wing', mb_wg, 'carbon', weld=True, smooth_angle=50.0))

    # Difusor Le Mans extremo en carbono con 6 canales profundos
    mb_df = MeshBuilder()
    df_rows = []
    for iy in range(4):
        t = iy / 3.0
        y = lerp(0.145, 0.420, t)
        df_rows.append([(lerp(0.0, 0.84, ix / 10.0), y, tail_z(lerp(0.0, 0.84, ix / 10.0), 0.115 * (1.0 - t) ** 1.2 + 0.010)) for ix in range(11)])
    mb_df.add_grid(df_rows)
    for fx in (0.14, 0.34, 0.56, 0.76):
        mb_df.add_box(fx, 0.255, tail_z(fx, 0.045), 0.014, 0.215, 0.245, rot_x=0.25)
    mb_df.mirror_x()
    objs.append(create_mesh_obj(root, 'hyp_rear_diffuser', mb_df, 'carbon', weld=True, smooth_angle=45.0))

    objs.extend(build_shared_plate(root, zr, 0.485, 'hyp'))
    objs.extend(build_shared_mirrors_and_handles(root, spec, 'hyp', 0.56, (-0.12,), mirror_role='carbon'))
    objs.extend(build_shared_cockpit(root, spec, 'hyp', 0.18, 0.52, (-0.08,), two_seat=True))
    apply_all_shape_keys(objs, spec, active_wing_names={'hyp_active_wing'})
    return objs


def main():
    reset_scene()
    all_objs = []
    for label, fn in (
        ('gt_fastback', build_gt_fastback),
        ('suv_coupe', build_suv_coupe),
        ('hypercar_aero', build_hypercar_aero),
    ):
        objs = fn()
        verts = sum(len(o.data.vertices) for o in objs)
        print(f'MODEL {label:14s}: objects={len(objs):2d} verts={verts:6d}')
        all_objs.extend(objs)

    # export_morph_normal=False ahorra ~50% de peso manteniendo intactas las normales suaves Clase-A de Basis
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format='GLB',
        export_apply=False,
        export_yup=True,
        export_morph=True,
        export_morph_normal=False,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_texcoords=True,
    )
    total_v = sum(len(o.data.vertices) for o in all_objs)
    print(f'MODERN_CARS total_objects={len(all_objs)} total_verts={total_v} size={os.path.getsize(OUT)} -> {OUT}')


main()
