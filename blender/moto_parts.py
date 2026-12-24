"""Piezas 3D esculpidas en Blender para las 5 motocicletas (Superbike, Naked, Adventure, Rally, Cruiser).

Se importa desde blender/car_parts.py y se ejecuta dentro de Blender 4.0 con modificadores reales
(Subdivision Surface, Bevel, EdgeSplit, recalculo de normales en bmesh) para obtener volúmenes
orgánicos, cantos biselados reales y detalles mecánicos de alta precisión.

Sistema de coordenadas idéntico a car_parts.py / Three.js:
  +X derecha (en espejo para izquierda), +Y arriba, +Z delante.
"""
import bpy
import bmesh
import math


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def loft(Geo, rings, cap_start=True, cap_end=True):
    """Une una secuencia de anillos cerrados [(x,y,z), ...] del mismo tamaño."""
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
        c = tuple(sum(p[k] for p in rings[0]) / m for k in range(3))
        ci = len(v)
        v.append(c)
        for j in range(m):
            j2 = (j + 1) % m
            f.append([ci, j2, j])
    if cap_end:
        c = tuple(sum(p[k] for p in rings[-1]) / m for k in range(3))
        ci = len(v)
        v.append(c)
        base = (n - 1) * m
        for j in range(m):
            j2 = (j + 1) % m
            f.append([ci, base + j, base + j2])
    return Geo(v, f)


def torus(Geo, lathe, R, r, n_maj=32, n_min=12, c=(0.0, 0.0, 0.0)):
    prof = [
        (R + r * math.cos(2.0 * math.pi * k / n_min), r * math.sin(2.0 * math.pi * k / n_min))
        for k in range(n_min)
    ]
    return lathe(prof, n_maj, closed=True).move(*c)


def subsurf_mesh(mesh_fn, root, name, geo, role, levels=2, bevel=0.0, segments=2, smooth=55, uv=None):
    """Crea una malla en Blender con Subdivision Surface (Catmull-Clark) real + Bevel opcional."""
    ob = mesh_fn(root, name, geo, role, bevel=bevel, segments=segments, smooth=smooth, uv=uv)
    if levels > 0:
        sub = ob.modifiers.new('Subsurf', 'SUBSURF')
        sub.levels = levels
        sub.render_levels = levels
        # Mover Subsurf antes de EdgeSplit para suavizar antes de partir aristas vivas
        bpy.context.view_layer.objects.active = ob
        try:
            bpy.ops.object.modifier_move_to_index(modifier='Subsurf', index=1 if bevel else 0)
        except Exception:
            pass
    return ob


def planar_uv_xy(geo, r_max):
    inv = 0.5 / max(1e-6, r_max)
    return [(0.5 + x * inv, 0.5 - y * inv) for (x, y, _) in geo.v]


def build_moto_parts(ctx):
    """Construye todas las piezas Blender de motocicletas y las añade a la escena activa."""
    Geo = ctx['Geo']
    box = ctx['box']
    cyl = ctx['cyl']
    sphere = ctx['sphere']
    lathe = ctx['lathe']
    prism = ctx['prism']
    sweep = ctx['sweep']
    tube = ctx['tube']
    rrect = ctx['rrect']
    rounded_poly = ctx['rounded_poly']
    ring_of = ctx['ring_of']
    naca = ctx['naca']
    part = ctx['part']
    mesh = ctx['mesh']

    # =========================================================================
    # 1. PINZA RADIAL BREMBO STYLEMA 4 PISTONES (eje X = rueda, +Y = radial, +Z = tangencial)
    # =========================================================================
    r = part('moto_caliper_brembo')
    # Cuerpo monobloque con perfil curvado y canal interior para el disco
    outer_l = prism([(-0.056, -0.022), (0.056, -0.022), (0.048, 0.024), (0.018, 0.030), (-0.018, 0.030), (-0.048, 0.024)], 0.020, 'zy', (-0.017, 0.004, 0.0))
    outer_r = prism([(-0.056, -0.022), (0.056, -0.022), (0.048, 0.024), (0.018, 0.030), (-0.018, 0.030), (-0.048, 0.024)], 0.020, 'zy', (0.017, 0.004, 0.0))
    # Puentes superiores nervados (3 puentes estilo Stylema dejando ventanas de refrigeración)
    bridges = Geo()
    for z in (-0.032, 0.0, 0.032):
        bridges.merge(box(0.052, 0.014, 0.014, (0, 0.025, z)))
    # Carcasas cilíndricas de los 4 pistones (2 por lado)
    pistons = Geo()
    for sx in (-1, 1):
        for sz in (-0.024, 0.024):
            pistons.merge(cyl(0.017, 0.010, 'x', (sx * 0.026, -0.002, sz), 20))
    # Orejetas de anclaje radial arriba
    ears = Geo()
    for sz in (-0.046, 0.046):
        ears.merge(cyl(0.013, 0.024, 'y', (0, 0.026, sz), 16))
    mesh(r, 'body', outer_l.merge(outer_r, bridges, pistons, ears), 'red', 0.004, 2, 42)
    # Pastillas de freno visibles dentro de las ventanas
    pads = box(0.012, 0.032, 0.072, (0, -0.004, 0))
    mesh(r, 'pads', pads, 'steel', 0.002)
    # Tornillos radiales titanio, pasador de pastillas y purgador
    bolts = Geo()
    for sz in (-0.046, 0.046):
        bolts.merge(cyl(0.0065, 0.022, 'y', (0, 0.042, sz), 6))
    bolts.merge(cyl(0.004, 0.060, 'x', (0, 0.012, 0.0), 10))
    bolts.merge(cyl(0.006, 0.016, 'y', (-0.015, 0.036, 0.015), 6))
    mesh(r, 'bolts', bolts, 'chrome', 0.001)
    # Racor banjo de latón y capuchón de goma del purgador
    mesh(r, 'banjo', cyl(0.009, 0.016, 'x', (-0.030, 0.016, -0.028), 12), 'rally_brass', 0.001)
    mesh(r, 'bleed_cap', cyl(0.0045, 0.012, 'y', (-0.015, 0.046, 0.015), 10), 'rubber')

    # =========================================================================
    # 2. FARO SUPERBIKE RR (estilo Panigale / S1000RR: doble óptica rasgada + Ram-Air)
    # =========================================================================
    r = part('moto_headlight_sport')
    # Cavidad óptica oscura barrida hacia atrás en V agresiva
    cowl_back = Geo()
    for sx in (-1, 1):
        pocket = prism([
            (sx * 0.028, -0.016), (sx * 0.125, 0.014), (sx * 0.132, 0.044),
            (sx * 0.042, 0.020), (sx * 0.022, -0.002)
        ], 0.065, 'xy', (0, 0, -0.032)).rot('y', -sx * 0.36, (sx * 0.03, 0, 0))
        cowl_back.merge(pocket)
    mesh(r, 'housing', cowl_back, 'dark', 0.004, 2)
    # Cejas LED DRL afiladas en doble V luminosa
    drls = Geo()
    for sx in (-1, 1):
        p_brow = rounded_poly([
            (sx * 0.030, -0.008, 0.006),
            (sx * 0.072, 0.006, -0.006),
            (sx * 0.128, 0.036, -0.038),
        ], 0.016, 4)
        drls.merge(sweep(p_brow, rrect(0.008, 0.007, 0.003), up=(0, 1, 0)))
        p_low = rounded_poly([
            (sx * 0.034, -0.014, 0.004),
            (sx * 0.088, 0.002, -0.014),
            (sx * 0.122, 0.020, -0.036),
        ], 0.014, 4)
        drls.merge(sweep(p_low, rrect(0.006, 0.005, 0.002), up=(0, 1, 0)))
    mesh(r, 'drl', drls, 'light', 0.0, 2, 50)
    # Doble proyector Bi-LED interno (1 por lado, mirando +Z)
    shrouds, cores, lenses = Geo(), Geo(), Geo()
    for sx in (-1, 1):
        cx, cy, cz = sx * 0.076, 0.006, -0.014
        shrouds.merge(lathe([(0.020, 0.002), (0.015, -0.016), (0.012, -0.016), (0.018, 0.002)], 28).move(cx, cy, cz))
        cores.merge(cyl(0.012, 0.005, 'z', (cx, cy, cz - 0.012), 24))
        lenses.merge(sphere(0.014, (cx, cy, cz - 0.006), 18).scale(1, 1, 0.55).move(0, 0, (cz - 0.006) * 0.45))
    mesh(r, 'shrouds', shrouds, 'chrome', 0.0, 2, 45)
    mesh(r, 'cores', cores, 'light')
    mesh(r, 'proj_lenses', lenses, 'lens', 0.0, 2, 65)
    # Toma central Ram-Air de carbono con rejilla nido de abeja
    ram_outer = prism([(-0.032, -0.020), (0.032, -0.020), (0.024, 0.016), (-0.024, 0.016)], 0.055, 'xy', (0, -0.010, -0.018))
    mesh(r, 'ram_lip', ram_outer, 'rally_carbon', 0.005, 2)
    mesh(r, 'ram_mesh', box(0.050, 0.024, 0.006, (0, -0.010, -0.008)), 'rally_mesh')
    mesh(r, 'ram_back', box(0.052, 0.026, 0.030, (0, -0.010, -0.028)), 'dark')

    # =========================================================================
    # 3. MÁSCARA FARO NAKED STREETFIGHTER (esculpida con Subsurf + V-DRL + doble proyector)
    # =========================================================================
    r = part('moto_headlight_naked')
    # Carcasa exterior agresiva esculpida (loft con aristas marcadas + subsurf suave)
    def mask_ring(z, hw, yt, yb, crest=0.0):
        return [
            (0.0, yt + crest, z),
            (hw * 0.65, yt * 0.85, z - 0.006),
            (hw, (yt + yb) * 0.5 + 0.01, z - 0.012),
            (hw * 0.72, yb * 0.78, z - 0.006),
            (0.0, yb, z),
            (-hw * 0.72, yb * 0.78, z - 0.006),
            (-hw, (yt + yb) * 0.5 + 0.01, z - 0.012),
            (-hw * 0.65, yt * 0.85, z - 0.006),
        ]
    cowl_rings = [
        mask_ring(-0.085, 0.075, 0.075, -0.068, 0.010),
        mask_ring(-0.035, 0.112, 0.095, -0.088, 0.016),
        mask_ring(0.025, 0.104, 0.080, -0.082, 0.012),
        mask_ring(0.062, 0.078, 0.048, -0.064, 0.006),
    ]
    subsurf_mesh(mesh, r, 'shell', loft(Geo, cowl_rings), 'paint', levels=1, smooth=50)
    # Visera central superior de carbono y carcasa óptica hundida
    visor = prism([(-0.048, 0.045), (0.048, 0.045), (0.068, 0.105), (0.0, 0.125), (-0.068, 0.105)], 0.020, 'xy', (0, 0, 0.025)).rot('x', -0.45, (0, 0.05, 0.025))
    mesh(r, 'visor', visor, 'rally_carbon', 0.004, 2)
    mesh(r, 'cavity', prism([(-0.068, -0.052), (0.068, -0.052), (0.084, 0.012), (0.058, 0.044), (-0.058, 0.044), (-0.084, 0.012)], 0.032, 'xy', (0, -0.005, 0.046)), 'dark', 0.003)
    # Cejas V-DRL agresivas estilo Streetfighter
    vdrl = Geo()
    for sx in (-1, 1):
        pts = rounded_poly([
            (sx * 0.008, -0.052, 0.068),
            (sx * 0.052, -0.018, 0.064),
            (sx * 0.082, 0.032, 0.046),
        ], 0.016, 4)
        vdrl.merge(sweep(pts, rrect(0.009, 0.008, 0.003), up=(0, 0, 1)))
    mesh(r, 'v_drl', vdrl, 'light', 0.0, 2, 50)
    # Doble proyector Bi-LED (arriba/abajo o gemelos)
    sh, co, ln = Geo(), Geo(), Geo()
    for sx in (-0.036, 0.036):
        sh.merge(lathe([(0.022, 0.0), (0.016, -0.016), (0.014, -0.016), (0.020, 0.0)], 24).move(sx, 0.005, 0.062))
        co.merge(cyl(0.013, 0.005, 'z', (sx, 0.005, 0.050), 20))
        ln.merge(cyl(0.016, 0.006, 'z', (sx, 0.005, 0.061), 24))
    mesh(r, 'proj_cups', sh, 'chrome')
    mesh(r, 'proj_cores', co, 'light')
    mesh(r, 'proj_lens', ln, 'lens')
    # Lente frontal protectora contorneada
    lens_geo = prism([(-0.066, -0.050), (0.066, -0.050), (0.080, 0.010), (0.054, 0.042), (-0.054, 0.042), (-0.080, 0.010)], 0.008, 'xy', (0, -0.005, 0.068))
    mesh(r, 'outer_lens', lens_geo, 'lens', 0.003, 2, 60)

    # =========================================================================
    # 4. FARO TRAIL / ADVENTURE 1200 (doble óptica LED con firma X/U DRL + bisel oscuro)
    # =========================================================================
    r = part('moto_headlight_adv')
    # Marco envolvente angular de plástico técnico texturizado
    bezel = prism([
        (-0.118, -0.046), (0.118, -0.046), (0.132, 0.010), (0.098, 0.056),
        (0.0, 0.048), (-0.098, 0.056), (-0.132, 0.010)
    ], 0.072, 'xy', (0, 0, -0.030))
    mesh(r, 'bezel', bezel, 'moto_matte', 0.008, 3)
    # Fondo interno cromo oscuro + puente divisor central
    inner = prism([
        (-0.106, -0.036), (0.106, -0.036), (0.118, 0.008), (0.088, 0.044),
        (-0.088, 0.044), (-0.118, 0.008)
    ], 0.030, 'xy', (0, 0, -0.014))
    mesh(r, 'cavity', inner, 'dark', 0.004)
    mesh(r, 'bridge', box(0.016, 0.080, 0.022, (0, 0.004, 0.002)), 'darkchrome', 0.003)
    # Doble reflector cromado + proyectores LED + firma luminosa DRL en U/alas
    refl, proj, drl = Geo(), Geo(), Geo()
    for sx in (-1, 1):
        cx = sx * 0.058
        refl.merge(lathe([(0.034, 0.002), (0.022, -0.022), (0.019, -0.022), (0.031, 0.002)], 32).move(cx, 0.004, 0.004))
        proj.merge(cyl(0.019, 0.006, 'z', (cx, 0.004, -0.010), 24))
        u_pts = rounded_poly([
            (sx * 0.014, 0.032, 0.008),
            (sx * 0.092, 0.038, 0.004),
            (sx * 0.110, 0.006, 0.002),
            (sx * 0.095, -0.030, 0.006),
            (sx * 0.020, -0.030, 0.008),
        ], 0.012, 4)
        drl.merge(sweep(u_pts, rrect(0.007, 0.007, 0.003), up=(0, 0, 1)))
    mesh(r, 'reflectors', refl, 'rally_reflector', 0.0, 2, 50)
    mesh(r, 'projectors', proj, 'light')
    mesh(r, 'drl_u', drl, 'light')
    # Lente exterior convexa clara
    adv_lens = prism([
        (-0.108, -0.038), (0.108, -0.038), (0.120, 0.008), (0.090, 0.046),
        (-0.090, 0.046), (-0.120, 0.008)
    ], 0.010, 'xy', (0, 0, 0.011))
    mesh(r, 'lens', adv_lens, 'lens', 0.004, 2, 65)

    # =========================================================================
    # 5. FARO CRUISER BALA CROMADO (reflector parabólico real + visera + lente óptica)
    # =========================================================================
    r = part('moto_headlight_cruiser')
    # Carcasa bala profunda cromada
    bullet = lathe([
        (0.0, -0.155), (0.028, -0.150), (0.062, -0.128), (0.088, -0.086),
        (0.102, -0.035), (0.106, 0.015), (0.106, 0.035), (0.096, 0.038),
        (0.094, 0.015), (0.088, -0.040), (0.055, -0.110), (0.0, -0.130)
    ], 44, closed=False)
    mesh(r, 'bucket', bullet, 'chrome', 0.0, 2, 60)
    # Aro biselado delantero con ligera visera superior
    mesh(r, 'bezel', torus(Geo, lathe, 0.101, 0.009, 44, 14, (0, 0, 0.035)), 'chrome', 0.0, 2, 65)
    # Parábola reflectora interna + bombilla H4 + capuchón + anillo halo LED
    outer_p = [(0.094 * t, -0.062 * (1 - t * t) + 0.025) for t in [k / 10 for k in range(11)]]
    inner_p = [(rr, zz - 0.003) for rr, zz in reversed(outer_p)]
    mesh(r, 'reflector', lathe(outer_p[1:] + inner_p[:-1], 44), 'rally_reflector', 0.0, 2, 55)
    mesh(r, 'collar', cyl(0.016, 0.016, 'z', (0, 0, -0.032), 20), 'rally_brass')
    mesh(r, 'bulb', sphere(0.015, (0, 0, -0.012), 20), 'light')
    mesh(r, 'shield', lathe([(0.0, 0.014), (0.012, 0.012), (0.018, 0.004), (0.016, 0.004), (0.0, 0.011)], 24, closed=False), 'chrome')
    mesh(r, 'halo', torus(Geo, lathe, 0.086, 0.004, 40, 10, (0, 0, 0.026)), 'light')
    # Lente de cristal abombada con UV planas para estrías Fresnel
    c_lens = lathe([
        (0.0, 0.050), (0.035, 0.048), (0.068, 0.042), (0.093, 0.035),
        (0.093, 0.031), (0.060, 0.038), (0.0, 0.045)
    ], 44, closed=False)
    mesh(r, 'lens', c_lens, 'lens', 0.0, 2, 65, uv=planar_uv_xy(c_lens, 0.095))

    # =========================================================================
    # 6. FARO TORRE RALLY DAKAR (doble proyector LED vertical en carbono)
    # =========================================================================
    r = part('moto_headlight_rally')
    mesh(r, 'plate', prism(rrect(0.135, 0.215, 0.024, 4), 0.036, 'xy', (0, 0, -0.016)), 'rally_carbon', 0.005, 2)
    cups, cores, rings, bolts = Geo(), Geo(), Geo(), Geo()
    for cy in (-0.048, 0.048):
        cups.merge(lathe([(0.042, 0.004), (0.028, -0.022), (0.024, -0.022), (0.038, 0.004)], 32).move(0, cy, 0.004))
        cores.merge(cyl(0.026, 0.006, 'z', (0, cy, -0.012), 28))
        rings.merge(torus(Geo, lathe, 0.043, 0.0045, 32, 10, (0, cy, 0.006)))
    for sx in (-0.052, 0.052):
        for sy in (-0.088, 0.088):
            bolts.merge(cyl(0.004, 0.008, 'z', (sx, sy, 0.006), 6))
    mesh(r, 'cups', cups, 'rally_reflector')
    mesh(r, 'cores', cores, 'light')
    mesh(r, 'rings', rings, 'alu')
    mesh(r, 'bolts', bolts, 'chrome')
    mesh(r, 'shield_lens', prism(rrect(0.125, 0.205, 0.022, 4), 0.006, 'xy', (0, 0, 0.014)), 'lens', 0.002)

    # =========================================================================
    # 7. SILENCIOSO RACING TITANIO + CARBONO (estilo Akrapovič hexagonal)
    #    Origen en la boca de entrada (z=0), cuerpo hacia -Z (largo 0.36 m)
    # =========================================================================
    def hex_section(w, h):
        return [
            (0.0, h), (w * 0.88, h * 0.52), (w, -h * 0.28),
            (w * 0.62, -h), (-w * 0.62, -h), (-w, -h * 0.28), (-w * 0.88, h * 0.52)
        ]

    r = part('moto_silencer_gp')
    # Cono de entrada soldado + anillos de soldadura
    inlet = lathe([(0.023, 0.01), (0.025, 0.0), (0.040, -0.042), (0.045, -0.062), (0.042, -0.062), (0.020, 0.01)], 28)
    mesh(r, 'inlet', inlet, 'moto_header', 0.0, 2, 45)
    # Cuerpo hexagonal cónico en titanio cepillado
    sec0 = hex_section(0.046, 0.058)
    sec1 = hex_section(0.052, 0.066)
    body_rings = [
        [(x, y, -0.055) for (x, y) in sec0],
        [(x * 1.04, y * 1.04, -0.175) for (x, y) in sec0],
        [(x, y, -0.310) for (x, y) in sec1],
    ]
    mesh(r, 'can', loft(Geo, body_rings), 'moto_titanium', 0.005, 2, 42)
    # Tapa trasera esculpida de carbono con corte en bisel
    cap_rings = [
        [(x * 1.01, y * 1.01, -0.305) for (x, y) in sec1],
        [(x * 0.90, y * 0.90, -0.345 + y * 0.18) for (x, y) in sec1],
        [(x * 0.62, y * 0.62, -0.375 + y * 0.25) for (x, y) in sec1],
    ]
    mesh(r, 'carbon_cap', loft(Geo, cap_rings), 'rally_carbon', 0.004, 2, 45)
    # Doble salida de escape interna con interior negro profundo
    outlets = Geo()
    bores = Geo()
    for dy in (-0.017, 0.017):
        outlets.merge(lathe([(0.013, -0.340), (0.016, -0.340), (0.016, -0.382), (0.013, -0.382)], 20).move(0, dy, 0))
        bores.merge(cyl(0.013, 0.020, 'z', (0, dy, -0.365), 18))
    mesh(r, 'outlets', outlets, 'moto_header')
    mesh(r, 'bores', bores, 'dark')
    # Abrazadera de carbono con tirante CNC y protector térmico delantero
    clamp_rings = [
        [(x * 1.08, y * 1.08, -0.165) for (x, y) in sec0],
        [(x * 1.08, y * 1.08, -0.195) for (x, y) in sec0],
    ]
    mesh(r, 'clamp', loft(Geo, clamp_rings, cap_start=False, cap_end=False), 'rally_carbon', 0.002)
    mesh(r, 'hanger', box(0.010, 0.055, 0.022, (0.010, 0.075, -0.180)), 'alu', 0.003)
    # Protector de calor de carbono en la entrada
    hshield = prism([(-0.042, -0.025), (0.042, -0.025), (0.036, 0.035), (-0.036, 0.035)], 0.008, 'zy', (-0.045, 0.005, -0.035)).rot('y', -0.15, (-0.045, 0.005, -0.035))
    mesh(r, 'heat_shield', hshield, 'rally_carbon', 0.003)
    # Remaches inoxidables en las bandas
    rivs = Geo()
    for z in (-0.064, -0.302):
        for ang in [2 * math.pi * k / 6 for k in range(6)]:
            rivs.merge(sphere(0.003, (0.048 * math.cos(ang), 0.058 * math.sin(ang), z), 8))
    mesh(r, 'rivets', rivs, 'chrome')

    # =========================================================================
    # 8. SILENCIOSO ADVENTURE / TRAIL (perfil delgado pentagonal para librar maletas)
    # =========================================================================
    r = part('moto_silencer_adv')
    inlet_a = lathe([(0.023, 0.01), (0.025, 0.0), (0.036, -0.048), (0.038, -0.065), (0.035, -0.065), (0.020, 0.01)], 24)
    mesh(r, 'inlet', inlet_a, 'moto_header')
    asec0 = hex_section(0.038, 0.056)
    asec1 = hex_section(0.041, 0.062)
    mesh(r, 'can', loft(Geo, [
        [(x, y, -0.060) for (x, y) in asec0],
        [(x * 1.03, y * 1.04, -0.220) for (x, y) in asec0],
        [(x, y, -0.380) for (x, y) in asec1],
    ]), 'moto_titanium', 0.005, 2, 42)
    mesh(r, 'carbon_cap', loft(Geo, [
        [(x * 1.01, y * 1.01, -0.375) for (x, y) in asec1],
        [(x * 0.82, y * 0.84, -0.425 + y * 0.22) for (x, y) in asec1],
        [(x * 0.54, y * 0.56, -0.448 + y * 0.28) for (x, y) in asec1],
    ]), 'rally_carbon', 0.004, 2, 45)
    out_a, bor_a = Geo(), Geo()
    for dy in (-0.016, 0.016):
        out_a.merge(lathe([(0.012, -0.405), (0.015, -0.405), (0.015, -0.452), (0.012, -0.452)], 18).move(0, dy, 0))
        bor_a.merge(cyl(0.012, 0.018, 'z', (0, dy, -0.435), 16))
    mesh(r, 'outlets', out_a, 'chrome')
    mesh(r, 'bores', bor_a, 'dark')
    mesh(r, 'guard', prism([(-0.075, -0.025), (0.055, -0.025), (0.040, 0.032), (-0.060, 0.032)], 0.007, 'zy', (-0.042, -0.005, -0.055)), 'alu', 0.003)

    # =========================================================================
    # 9. SILENCIOSO UNDERTAIL COMPACTO (carbono + anillo titanio)
    # =========================================================================
    r = part('moto_silencer_undertail')
    usec = hex_section(0.030, 0.032)
    mesh(r, 'can', loft(Geo, [
        [(x * 0.90, y * 0.90, 0.0) for (x, y) in usec],
        [(x, y, -0.220) for (x, y) in usec],
    ]), 'rally_carbon', 0.004, 2, 45)
    mesh(r, 'tip', loft(Geo, [
        [(x * 1.02, y * 1.02, -0.215) for (x, y) in usec],
        [(x * 0.78, y * 0.78, -0.260) for (x, y) in usec],
    ]), 'moto_titanium', 0.003, 2, 45)
    mesh(r, 'bore', cyl(0.016, 0.030, 'z', (0, 0, -0.252), 20), 'dark')

    # =========================================================================
    # 10. TAPA DE EMBRAGUE MOTOR CON TORNILLERÍA Y MIRILLA DE ACEITE (+Z hacia fuera)
    # =========================================================================
    r = part('moto_clutch_cover')
    prof = [
        (0.0, 0.034), (0.042, 0.034), (0.056, 0.030), (0.072, 0.022),
        (0.088, 0.014), (0.095, 0.006), (0.095, -0.004), (0.0, -0.004)
    ]
    mesh(r, 'cover', lathe(prof, 40, closed=False), 'moto_case_grey', 0.0, 2, 42)
    # Nervios radiales estructurales + placa central
    ribs = Geo()
    for k in range(5):
        a = k * math.pi / 5.0 + 0.2
        ribs.merge(box(0.068, 0.005, 0.005, (0, 0, 0.033)).rot('z', a))
    mesh(r, 'ribs', ribs, 'moto_case_grey', 0.001)
    mesh(r, 'center_cap', cyl(0.036, 0.006, 'z', (0, 0, 0.036), 28), 'moto_satin', 0.002)
    # 9 tornillos Allen perimetrales + tapón de aceite moleteado
    bolts = ring_of(lambda: cyl(0.0045, 0.008, 'z', (0, 0, 0.016), 6), 9, 0.084)
    mesh(r, 'bolts', bolts, 'chrome')
    mesh(r, 'oil_cap', cyl(0.014, 0.012, 'z', (0.042, 0.042, 0.026), 12), 'alu', 0.002)
    # Mirilla de nivel de aceite con aro cromado y cristal
    mesh(r, 'sight_ring', torus(Geo, lathe, 0.013, 0.0025, 24, 8, (-0.040, -0.042, 0.024)), 'chrome')
    mesh(r, 'sight_oil', cyl(0.011, 0.003, 'z', (-0.040, -0.042, 0.023), 20), 'amber')
    mesh(r, 'sight_glass', cyl(0.012, 0.002, 'z', (-0.040, -0.042, 0.0255), 20), 'lens')

    # =========================================================================
    # 11. TAPA DE ALTERNADOR MOTOR (+Z hacia fuera)
    # =========================================================================
    r = part('moto_alt_cover')
    mesh(r, 'cover', lathe([
        (0.0, 0.028), (0.042, 0.027), (0.062, 0.020), (0.074, 0.010),
        (0.075, -0.004), (0.0, -0.004)
    ], 36, closed=False), 'moto_case_grey', 0.0, 2, 42)
    mesh(r, 'plug', cyl(0.015, 0.006, 'z', (0, 0, 0.029), 6), 'alu', 0.0015)
    mesh(r, 'bolts', ring_of(lambda: cyl(0.0042, 0.007, 'z', (0, 0, 0.014), 6), 7, 0.065), 'chrome')

    # =========================================================================
    # 12. TAPÓN DE GASOLINA CNC RACING (cara hacia +Y)
    # =========================================================================
    r = part('moto_fuel_cap')
    mesh(r, 'ring', lathe([(0.032, 0.0), (0.052, 0.0), (0.052, 0.007), (0.048, 0.010), (0.034, 0.010), (0.032, 0.004)], 36).rot('x', -math.pi / 2), 'alu', 0.0, 2, 35)
    mesh(r, 'center', cyl(0.032, 0.009, 'y', (0, 0.006, 0), 32), 'moto_satin', 0.002)
    mesh(r, 'latch', box(0.016, 0.006, 0.036, (0, 0.012, 0.004)), 'alu', 0.002)
    mesh(r, 'keyhole', box(0.005, 0.003, 0.014, (0, 0.015, -0.006)), 'dark')
    bolts = ring_of(lambda: cyl(0.0032, 0.005, 'z', (0, 0, 0), 6), 6, 0.043).rot('x', -math.pi / 2).move(0, 0.010, 0)
    mesh(r, 'bolts', bolts, 'chrome')

    # =========================================================================
    # 13. AMORTIGUADOR TRASERO ÖHLINS PIGGYBACK (eje Y de 0 a 0.30 m)
    # =========================================================================
    r = part('moto_rear_shock')
    # Horquillas CNC superior e inferior
    clevis = Geo()
    clevis.merge(cyl(0.014, 0.026, 'x', (0, 0.0, 0), 18), box(0.024, 0.026, 0.022, (0, 0.018, 0)))
    clevis.merge(cyl(0.015, 0.028, 'x', (0, 0.30, 0), 18), box(0.028, 0.030, 0.028, (0, 0.282, 0)))
    mesh(r, 'clevis', clevis, 'alu', 0.002)
    # Vástago cromado + tope de goma + cuerpo principal
    mesh(r, 'shaft', cyl(0.009, 0.16, 'y', (0, 0.10, 0), 20), 'chrome')
    mesh(r, 'bumpstop', cyl(0.016, 0.026, 'y', (0, 0.065, 0), 18, r2=0.013), 'rubber')
    mesh(r, 'body', cyl(0.022, 0.15, 'y', (0, 0.215, 0), 24), 'moto_satin', 0.002)
    # Anillos roscados de precarga
    collars = cyl(0.028, 0.009, 'y', (0, 0.238, 0), 24).merge(cyl(0.028, 0.009, 'y', (0, 0.250, 0), 24))
    mesh(r, 'collars', collars, 'alu', 0.0015)
    # Botella piggyback dorada anodizada + dial de compresión rojo
    mesh(r, 'bridge', box(0.022, 0.028, 0.048, (0, 0.272, 0.028)), 'alu', 0.003)
    mesh(r, 'piggyback', cyl(0.021, 0.115, 'y', (0, 0.228, 0.056), 24), 'moto_fork', 0.003)
    mesh(r, 'adjuster', cyl(0.010, 0.012, 'y', (0, 0.292, 0.056), 12), 'red', 0.0015)

    # =========================================================================
    # 14. RETROVISOR AERODINÁMICO SUPERBIKE (lado derecho, origen en base, +X hacia fuera)
    # =========================================================================
    r = part('moto_mirror_sport')
    mesh(r, 'mount', prism(rrect(0.028, 0.055, 0.008, 3), 0.010, 'xz', (0, 0, 0)), 'moto_satin', 0.002)
    stalk_pts = rounded_poly([(0.0, 0.0, 0.0), (0.045, 0.032, -0.008), (0.105, 0.062, -0.016)], 0.025, 5)
    mesh(r, 'stalk', sweep(stalk_pts, rrect(0.011, 0.024, 0.004), up=(0, 1, 0)), 'moto_satin', 0.0, 2, 45)
    # Carcasa lágrima aerodinámica con Subsurf real
    m_rings = [
        [(0.095, 0.066 + 0.015 * math.sin(a), -0.016 + 0.014 * math.cos(a)) for a in [2 * math.pi * k / 12 for k in range(12)]],
        [(0.145, 0.072 + 0.025 * math.sin(a), -0.012 + 0.020 * math.cos(a)) for a in [2 * math.pi * k / 12 for k in range(12)]],
        [(0.195, 0.076 + 0.021 * math.sin(a), -0.020 + 0.016 * math.cos(a)) for a in [2 * math.pi * k / 12 for k in range(12)]],
        [(0.222, 0.078 + 0.008 * math.sin(a), -0.028 + 0.007 * math.cos(a)) for a in [2 * math.pi * k / 12 for k in range(12)]],
    ]
    subsurf_mesh(mesh, r, 'head', loft(Geo, m_rings), 'paint', levels=1, smooth=55)
    mesh(r, 'glass', prism([(-0.048, -0.017), (0.052, -0.014), (0.044, 0.018), (-0.044, 0.016)], 0.004, 'xy', (0.155, 0.072, -0.034)).rot('y', 0.14, (0.155, 0.072, -0.034)), 'mirror')
    # Intermitente LED integrado en el borde delantero del retrovisor
    ind_pts = [(0.115, 0.070, 0.006), (0.165, 0.073, 0.009), (0.205, 0.076, -0.004)]
    mesh(r, 'indicator', sweep(ind_pts, rrect(0.005, 0.006, 0.002), up=(0, 1, 0)), 'amber')

    # =========================================================================
    # 15. RETROVISOR CNC DE MANILLAR (lado derecho, origen en base, +X hacia fuera)
    # =========================================================================
    r = part('moto_mirror_bar')
    mesh(r, 'boss', cyl(0.010, 0.022, 'y', (0, 0.011, 0), 12), 'moto_satin', 0.002)
    b_stalk = rounded_poly([(0, 0.020, 0), (0.045, 0.095, 0.008), (0.115, 0.145, -0.006)], 0.025, 5)
    mesh(r, 'stalk', sweep(b_stalk, rrect(0.008, 0.013, 0.003), up=(0, 0, 1)), 'moto_satin', 0.0, 2, 45)
    head_outline = [(-0.058, -0.022), (0.045, -0.028), (0.068, 0.004), (0.048, 0.030), (-0.048, 0.024)]
    mesh(r, 'head', prism(head_outline, 0.020, 'xy', (0.145, 0.155, -0.006)), 'moto_satin', 0.005, 2)
    mesh(r, 'glass', prism([(x * 0.86, y * 0.84) for (x, y) in head_outline], 0.004, 'xy', (0.145, 0.155, -0.017)), 'mirror')

    # =========================================================================
    # 16. INTERMITENTE MINI-LED SECUENCIAL (origen en anclaje, extiende hacia +X)
    # =========================================================================
    r = part('moto_indicator')
    mesh(r, 'stalk', cyl(0.0055, 0.022, 'x', (0.011, 0, 0), 10), 'rubber')
    body_pts = [(-0.002, -0.007), (0.048, -0.005), (0.056, 0.001), (0.046, 0.008), (-0.002, 0.009)]
    mesh(r, 'housing', prism(body_pts, 0.014, 'xy', (0.020, 0, 0)), 'moto_matte', 0.003, 2)
    mesh(r, 'led', box(0.044, 0.007, 0.006, (0.046, 0.001, 0.007)), 'amber', 0.0015)
    mesh(r, 'lens', box(0.048, 0.010, 0.003, (0.046, 0.001, 0.010)), 'lens', 0.001)

    # =========================================================================
    # 17. PILOTO TRASERO LED ESCULPIDO (origen centro, cara hacia -Z)
    # =========================================================================
    r = part('moto_tail_light')
    t_outline = [(-0.068, 0.018), (0.068, 0.018), (0.052, -0.022), (0.0, -0.028), (-0.052, -0.022)]
    mesh(r, 'housing', prism(t_outline, 0.036, 'xy', (0, 0, 0.014)), 'dark', 0.005, 2)
    # Firma LED V/alas rojas brillantes
    t_led = Geo()
    for sx in (-1, 1):
        pts = rounded_poly([(sx * 0.006, -0.018, -0.004), (sx * 0.042, -0.010, -0.001), (sx * 0.060, 0.012, 0.006)], 0.012, 4)
        t_led.merge(sweep(pts, rrect(0.008, 0.007, 0.003), up=(0, 1, 0)))
    mesh(r, 'led', t_led, 'light_red')
    mesh(r, 'lens', prism([(x * 0.94, y * 0.92) for (x, y) in t_outline], 0.008, 'xy', (0, 0, -0.006)), 'moto_tail_lens', 0.003, 2)

    # =========================================================================
    # 18. ALERÓN MOTOGP BIPLANO EN CARBONO (lado derecho, origen en carenado, +X hacia fuera)
    # =========================================================================
    r = part('moto_winglet_gp')
    foil_main = naca(0.115, 0.14, 14)
    foil_up = naca(0.085, 0.12, 12)
    # Plano inferior barrido hacia fuera y atrás
    w_main = prism(foil_main, 0.092, 'zy', (0.046, 0.0, 0.0)).rot('x', 0.18).rot('y', -0.22)
    w_up = prism(foil_up, 0.078, 'zy', (0.040, 0.038, -0.018)).rot('x', 0.24).rot('y', -0.22)
    # Placa lateral aerodinámica (endplate)
    endp = prism([(-0.070, -0.018), (0.055, -0.014), (0.042, 0.062), (-0.068, 0.056)], 0.006, 'zy', (0.092, 0.018, -0.016))
    flange = prism([(-0.068, -0.016), (0.060, -0.016), (0.050, 0.056), (-0.064, 0.052)], 0.008, 'zy', (0.002, 0.018, -0.006))
    mesh(r, 'carbon', w_main.merge(w_up, endp, flange), 'rally_carbon', 0.002, 2, 42)
    mesh(r, 'bolts', cyl(0.003, 0.010, 'x', (0.004, 0.040, 0.025), 6).merge(cyl(0.003, 0.010, 'x', (0.004, -0.004, -0.040), 6)), 'chrome')

    # =========================================================================
    # 19. MALETA LATERAL Y TOP CASE ALUMINIO ADVENTURE (estilo Touratech / BMW GS)
    # =========================================================================
    def build_alu_case(name, w, h, l):
        cr = part(name)
        # Caja principal de aluminio con biseles y refuerzos verticales
        body_g = box(w, h - 0.045, l, (0, -0.022, 0))
        ribs_g = Geo()
        for dz in (-l * 0.26, 0.0, l * 0.26):
            for sx in (-1, 1):
                ribs_g.merge(box(0.006, h - 0.11, 0.014, (sx * (w / 2 + 0.001), -0.022, dz)))
        mesh(cr, 'body', body_g.merge(ribs_g), 'moto_alu', 0.010, 2, 38)
        # Tapa superior de aluminio + junta de goma
        mesh(cr, 'seal', box(w + 0.006, 0.010, l + 0.006, (0, h / 2 - 0.044, 0)), 'rubber')
        mesh(cr, 'lid', box(w + 0.008, 0.042, l + 0.008, (0, h / 2 - 0.020, 0)), 'moto_alu', 0.008, 2, 38)
        # 8 cantoneras reforzadas de polímero negro mate
        corners = Geo()
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    corners.merge(box(0.044, 0.048, 0.048, (sx * (w / 2 - 0.014), sy * (h / 2 - 0.020), sz * (l / 2 - 0.016))))
        mesh(cr, 'corners', corners, 'moto_matte', 0.007, 2)
        # 4 anillas de amarre en la tapa + 2 cierres inoxidables
        loops = Geo()
        for sx in (-1, 1):
            for sz in (-1, 1):
                cx, cz = sx * (w / 2 - 0.036), sz * (l / 2 - 0.065)
                loops.merge(tube([(cx, h / 2 + 0.002, cz - 0.016), (cx, h / 2 + 0.014, cz - 0.012), (cx, h / 2 + 0.014, cz + 0.012), (cx, h / 2 + 0.002, cz + 0.016)], 0.0032, 8))
        for sz in (-l * 0.25, l * 0.25):
            loops.merge(box(0.014, 0.056, 0.024, (w / 2 + 0.006, h / 2 - 0.045, sz)))
            loops.merge(box(0.014, 0.056, 0.024, (-w / 2 - 0.006, h / 2 - 0.045, sz)))
        mesh(cr, 'hardware', loops, 'chrome', 0.0015)

    build_alu_case('moto_pannier', 0.20, 0.35, 0.44)
    build_alu_case('moto_topcase', 0.39, 0.30, 0.36)

    # =========================================================================
    # 20. FILTRO DE AIRE CROMADO LÁGRIMA CRUISER V-TWIN (+Z hacia fuera)
    # =========================================================================
    r = part('moto_air_cleaner')
    # Tapa exterior lágrima cromada (perfil suave estilo S&S / Harley)
    td = [
        (0.115, 0.0), (0.092, 0.055), (0.035, 0.082), (-0.042, 0.080),
        (-0.095, 0.048), (-0.105, 0.0), (-0.095, -0.048), (-0.042, -0.080),
        (0.035, -0.082), (0.092, -0.055),
    ]
    mesh(r, 'cover', prism(td, 0.046, 'xy', (0, 0, 0.022)), 'chrome', 0.016, 3, 55)
    # Elemento filtrante con malla visible por el perímetro trasero
    mesh(r, 'filter', prism([(x * 0.88, y * 0.88) for (x, y) in td], 0.026, 'xy', (0, 0, 0.006)), 'rally_mesh')
    # Medallón central negro con tornillo cromado y 3 tornillos periféricos
    mesh(r, 'badge', cyl(0.036, 0.008, 'z', (-0.010, 0, 0.047), 28), 'moto_satin', 0.002)
    mesh(r, 'center_bolt', cyl(0.011, 0.010, 'z', (-0.010, 0, 0.051), 6), 'chrome', 0.0015)
    mesh(r, 'bolts', ring_of(lambda: cyl(0.004, 0.006, 'z', (0, 0, 0.047), 6), 5, 0.058, 0.0).move(-0.010, 0, 0), 'chrome')

    # =========================================================================
    # 21. TIJA SUPERIOR CNC MECANIZADA (origen entre barras, +Y eje dirección, +Z delante)
    # =========================================================================
    r = part('moto_triple_clamp')
    # Placa principal en ala de gaviota con aligeramientos CNC
    tc_pts = [
        (-0.132, 0.028), (-0.068, 0.036), (0.0, 0.022), (0.068, 0.036), (0.132, 0.028),
        (0.138, -0.012), (0.108, -0.038), (0.038, -0.052), (0.0, -0.058),
        (-0.038, -0.052), (-0.108, -0.038), (-0.138, -0.012),
    ]
    plate = prism(tc_pts, 0.022, 'xz', (0, 0, 0))
    clamps = Geo()
    for sx in (-1, 1):
        clamps.merge(cyl(0.035, 0.026, 'y', (sx * 0.104, 0.0, 0.0), 28))
    mesh(r, 'plate', plate.merge(clamps), 'moto_alu', 0.004, 2, 42)
    # Bolsillos oscuros de aligeramiento CNC + bombín de contacto
    pockets = Geo()
    for sx in (-1, 1):
        pockets.merge(prism([(sx * 0.036, 0.012), (sx * 0.066, 0.014), (sx * 0.058, -0.020), (sx * 0.030, -0.024)], 0.005, 'xz', (0, 0.010, 0)))
    pockets.merge(cyl(0.018, 0.030, 'y', (0, 0.016, 0.016), 20))
    mesh(r, 'pockets', pockets, 'moto_satin', 0.0015)
    # Tuerca central de dirección, pernos de apriete y reguladores anodizados de horquilla
    hw = Geo()
    hw.merge(cyl(0.020, 0.016, 'y', (0, 0.016, -0.028), 6))
    hw.merge(cyl(0.008, 0.004, 'y', (0, 0.032, 0.016), 16))
    for sx in (-1, 1):
        hw.merge(cyl(0.005, 0.018, 'z', (sx * 0.132, 0.0, -0.012), 6))
        hw.merge(cyl(0.024, 0.014, 'y', (sx * 0.104, 0.020, 0.0), 6))
    mesh(r, 'hardware', hw, 'chrome', 0.001)
    adj = Geo()
    for sx in (-1, 1):
        adj.merge(cyl(0.010, 0.012, 'y', (sx * 0.104, 0.031, 0.0), 12))
    mesh(r, 'adjusters', adj, 'red', 0.0015)

    # =========================================================================
    # 22. CUADRO DE INSTRUMENTOS TFT RACING (origen en base, pantalla hacia -Z)
    # =========================================================================
    r = part('moto_tft_dash')
    # Carcasa biselada con visera superior antireflejos
    housing = prism(rrect(0.148, 0.092, 0.014), 0.022, 'xy', (0, 0.048, 0.004))
    visor = prism([(-0.074, 0.00), (0.074, 0.00), (0.068, 0.014), (-0.068, 0.014)], 0.032, 'xy', (0, 0.088, -0.006))
    brk = box(0.064, 0.024, 0.014, (0, 0.004, 0.012))
    mesh(r, 'housing', housing.merge(visor, brk), 'moto_matte', 0.004, 2, 42)
    # Pantalla TFT a color (mapea a screenCluster) + cristal antirreflejo
    mesh(r, 'screen', prism(rrect(0.128, 0.074, 0.008), 0.004, 'xy', (0, 0.047, -0.0075)), 'screen_cluster')
    mesh(r, 'glass', prism(rrect(0.132, 0.078, 0.009), 0.002, 'xy', (0, 0.047, -0.010)), 'lens')
    # Testigos LED superiores de cambio (shift lights) y marco aluminio
    mesh(r, 'bezel', box(0.126, 0.004, 0.005, (0, 0.087, -0.008)), 'moto_alu')

    # =========================================================================
    # 23. BOMBA RADIAL BREMBO + MANETA CNC + PIÑA MANDOS (lado derecho -X, +X hacia fuera)
    # =========================================================================
    r = part('moto_lever_master')
    # Piña de mandos ergonómica con pulsadores rojo/ámbar
    mesh(r, 'switch', prism(rrect(0.044, 0.052, 0.014), 0.044, 'yz', (-0.010, 0.0, 0.004)), 'moto_matte', 0.004, 2, 45)
    mesh(r, 'kill', box(0.016, 0.014, 0.014, (-0.008, 0.018, -0.018)), 'red', 0.002)
    mesh(r, 'start', cyl(0.006, 0.010, 'z', (-0.006, -0.012, -0.018), 12), 'amber')
    # Cuerpo bomba radial + abrazadera + tornillo banjo
    mc = box(0.032, 0.028, 0.054, (0.022, 0.002, 0.022)).merge(cyl(0.015, 0.026, 'x', (0.022, 0.0, 0.0), 16))
    mesh(r, 'master', mc, 'moto_satin', 0.003, 2, 45)
    mesh(r, 'banjo', cyl(0.006, 0.016, 'y', (0.024, -0.014, 0.044), 6).merge(cyl(0.005, 0.024, 'y', (0.032, 0.002, 0.034), 10)), 'chrome')
    # Maneta CNC ergonómica curvada hacia fuera y atrás + dial regulador rojo
    lev_path = rounded_poly([(0.028, 0.0, 0.034), (0.068, -0.003, 0.062), (0.125, -0.006, 0.064), (0.165, -0.009, 0.046)], 0.022, 5)
    lev = sweep(lev_path, rrect(0.008, 0.014, 0.0035), up=(0, 1, 0))
    lev.merge(sphere(0.0085, (0.166, -0.009, 0.045), 12))
    mesh(r, 'lever', lev, 'moto_alu', 0.001, 1, 50)
    mesh(r, 'dial', cyl(0.008, 0.007, 'y', (0.046, 0.008, 0.045), 12), 'red')
    # Vaso de líquido de frenos Brembo ahumado sobre varilla + tapón negro estriado
    res_stay = tube([(0.022, 0.014, 0.018), (0.012, 0.042, 0.012), (0.004, 0.048, 0.008)], 0.003, 8)
    mesh(r, 'res_stay', res_stay, 'moto_satin')
    mesh(r, 'res_cup', cyl(0.018, 0.032, 'y', (0.002, 0.062, 0.008), 20, r2=0.019), 'lens', smooth=55)
    mesh(r, 'res_fluid', cyl(0.0145, 0.018, 'y', (0.002, 0.056, 0.008), 16), 'amber')
    mesh(r, 'res_cap', cyl(0.0205, 0.009, 'y', (0.002, 0.080, 0.008), 20), 'moto_matte', 0.002)

    # =========================================================================
    # 24. PROTECTOR DE MANETA MOTOGP CARBONO/CNC (origen extremo manillar, +X fuera)
    # =========================================================================
    r = part('moto_lever_guard')
    mesh(r, 'collar', cyl(0.017, 0.026, 'x', (0.012, 0, 0), 20), 'moto_satin', 0.002)
    guard_path = rounded_poly([(0.018, 0.0, 0.0), (0.036, 0.0, 0.024), (0.032, -0.004, 0.072), (-0.018, -0.006, 0.082)], 0.016, 4)
    mesh(r, 'arm', sweep(guard_path, rrect(0.008, 0.014, 0.003), up=(0, 1, 0)), 'rally_carbon', 0.001, 1, 45)
    mesh(r, 'bolt', cyl(0.005, 0.006, 'x', (0.026, 0, 0), 6), 'chrome')

    # =========================================================================
    # 25. ESTRIBERA RETRASADA CNC RACING (lado izquierdo +X fuera, origen en estribo)
    # =========================================================================
    r = part('moto_rearset')
    # Pletina triangular mecanizada + taladros de aligeramiento
    rs_pts = [(-0.048, -0.024), (0.052, -0.022), (0.078, 0.055), (0.024, 0.088), (-0.042, 0.046)]
    mesh(r, 'plate', prism(rs_pts, 0.012, 'zy', (-0.006, 0.0, 0.0)), 'moto_alu', 0.003, 2, 40)
    # Talonera esculpida en fibra de carbono
    hg_pts = [(-0.034, 0.010), (0.034, 0.022), (0.048, 0.095), (-0.012, 0.082)]
    mesh(r, 'heel_guard', prism(hg_pts, 0.005, 'zy', (0.005, 0.0, 0.0)), 'rally_carbon', 0.002, 2, 42)
    # Estribo cilíndrico moleteado + tope biselado + palanca de cambio/freno con puntera de goma
    mesh(r, 'peg', cyl(0.0115, 0.082, 'x', (0.042, 0.0, 0.0), 18), 'moto_satin', 0.002)
    mesh(r, 'peg_cap', cyl(0.010, 0.008, 'x', (0.084, 0.0, 0.0), 16), 'chrome', 0.002)
    lev_g = sweep([(0.012, 0.0, 0.0), (0.016, -0.008, 0.068), (0.018, -0.014, 0.145)], rrect(0.008, 0.016, 0.003), up=(0, 1, 0))
    mesh(r, 'pedal', lev_g, 'moto_alu', 0.001, 1, 45)
    mesh(r, 'toe_peg', cyl(0.009, 0.038, 'x', (0.036, -0.014, 0.145), 14), 'rubber', 0.002)
    bolts = Geo()
    for (bz, by) in ((0.060, 0.052), (0.020, 0.072), (-0.028, 0.038), (0.0, 0.0)):
        bolts.merge(cyl(0.0045, 0.010, 'x', (0.004, by, bz), 6))
    mesh(r, 'bolts', bolts, 'chrome')

    # =========================================================================
    # 26. RADIADOR CURVO DOBLE NÚCLEO + ENFRIADOR DE ACEITE (+Z delante, centrado)
    # =========================================================================
    r = part('moto_radiator_pro')
    # Núcleo principal curvado con panal metálico oscuro + depósitos laterales de aluminio
    rad_pts = [(-0.155, 0.0, 0.014), (-0.082, 0.0, 0.0), (0.0, 0.0, -0.006), (0.082, 0.0, 0.0), (0.155, 0.0, 0.014)]
    core_main = sweep(rad_pts, rrect(0.026, 0.195, 0.004), up=(0, 1, 0))
    core_oil = sweep([(-0.115, -0.142, 0.008), (0.0, -0.142, -0.004), (0.115, -0.142, 0.008)], rrect(0.024, 0.064, 0.004), up=(0, 1, 0))
    mesh(r, 'cores', core_main.merge(core_oil), 'rally_mesh', 0.001, 1, 35)
    # Depósitos laterales de aluminio cepillado + marcos superior/inferior + tapón de presión
    tanks = Geo()
    for sx in (-1, 1):
        tanks.merge(box(0.026, 0.210, 0.042, (sx * 0.162, 0.0, 0.016)).rot('y', -sx * 0.16, (sx * 0.162, 0.0, 0.016)))
        tanks.merge(box(0.020, 0.072, 0.034, (sx * 0.122, -0.142, 0.010)))
    tanks.merge(box(0.320, 0.014, 0.032, (0, 0.100, 0.002)), box(0.320, 0.012, 0.030, (0, -0.100, 0.002)))
    mesh(r, 'tanks', tanks, 'moto_alu', 0.003, 2, 40)
    mesh(r, 'cap', cyl(0.018, 0.014, 'y', (0.156, 0.114, 0.016), 16), 'chrome', 0.002)

    # =========================================================================
    # 27. PIE DE HORQUILLA RADIAL CNC (origen en eje rueda, +Y barra arriba, +Z delante)
    # =========================================================================
    r = part('moto_fork_foot')
    foot = cyl(0.029, 0.110, 'y', (0, 0.048, 0), 22)
    axle_boss = cyl(0.026, 0.048, 'x', (0, 0.0, 0.0), 22)
    pinch_tab = box(0.042, 0.036, 0.040, (0, -0.022, 0.016))
    cal_ear_lo = box(0.028, 0.026, 0.068, (0, 0.008, -0.042))
    cal_ear_hi = box(0.026, 0.024, 0.064, (0, 0.072, -0.040))
    mesh(r, 'body', foot.merge(axle_boss, pinch_tab, cal_ear_lo, cal_ear_hi), 'moto_satin', 0.004, 2, 42)
    hw = Geo()
    hw.merge(cyl(0.015, 0.056, 'x', (0, 0, 0), 6))
    for dy in (-0.016, -0.030):
        hw.merge(cyl(0.0045, 0.016, 'z', (-0.010, dy, 0.036), 6), cyl(0.0045, 0.016, 'z', (0.010, dy, 0.036), 6))
    mesh(r, 'bolts', hw, 'chrome', 0.001)

