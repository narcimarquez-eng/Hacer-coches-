"""Ruedas modeladas en Blender: nueve llantas mecanizadas, discos y pinzas de freno.

Uso (sin interfaz):
    blender -b --factory-startup --python blender/wheel_parts.py
    node blender/pack_parts.js wheel_parts && python3 blender/embed_parts.py

Cada llanta es un disco torneado al que se le restan las ventanas y se le biselan los cantos, como en
una llanta forjada de verdad. Radio de diseño 0.25 m, cara hacia +z. El canal va aparte (rim_barrel).
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import car_parts as cp  # noqa: E402
from car_parts import Geo, box, cyl, lathe, mesh, part, prism  # noqa: E402
from detail_parts import cut as subtract, hard, smooth  # noqa: E402

OUT = os.path.join(HERE, 'wheel_parts.glb')
TAU = 2 * math.pi


def cut(ob, *cutters):
    """Resta y deja una sola pintura: las paredes de cada ventana son del color de la llanta."""
    mat = ob.data.materials[0]
    subtract(ob, *cutters)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = 0
    return ob


def polar(r, a, z=0.0):
    return (r * math.cos(a), r * math.sin(a), z)


def window(r0, r1, left, right, rad=0.008, z0=-0.09, z1=0.09, n=7):
    """Ventana entre dos cantos dados como ángulo(radio), con las esquinas redondeadas."""
    ends = [rad * (1 - math.cos(math.pi / 2 * k / 4)) for k in range(5)]
    rs = [r0 + e for e in ends] + [r0 + rad + (r1 - r0 - 2 * rad) * k / n for k in range(1, n)] + [r1 - e for e in reversed(ends)]
    lo, hi = [], []
    for r in rs:
        e = min(r - r0, r1 - r)
        inset = rad - math.sqrt(max(0.0, rad * rad - (rad - e) ** 2)) if e < rad else 0.0
        a, b = left(r), right(r)
        inset = min(inset / r, max(0.0, (b - a) / 2 - 0.0008 / r))
        lo.append(polar(r, a + inset)[:2])
        hi.append(polar(r, b - inset)[:2])
    return prism(hi + lo[::-1], z1 - z0, 'xy', (0, 0, (z0 + z1) / 2))


def disc(front, thick):
    """Perfil cerrado del disco: cara vista [(r, z)] y grosor en el centro y en el borde."""
    n = len(front) - 1
    back = [(r, z - (thick[0] + (thick[1] - thick[0]) * i / n)) for i, (r, z) in enumerate(front)]
    return lathe(front + back[::-1], 80)


def dished(z_hub, z_rim, power=1.3, r_hub=0.062, r_out=0.238, steps=6):
    pts = [(0.0, z_hub), (r_hub * 0.8, z_hub)]
    for k in range(steps + 1):
        t = k / steps
        pts.append((r_hub + (r_out - r_hub) * t, z_hub + (z_rim - z_hub) * t ** power))
    return pts


def hub(r, body, z, lock=False):
    """Taladros y tornillos (o monotuerca) y tapa central, según la altura z del buje."""
    if lock:
        hard(r, 'lock', cyl(0.034, 0.022, 'z', (0, 0, z + 0.008), 6), 'red', 0.003, 2)
        hard(r, 'lock_ring', lathe([(0.036, z - 0.002), (0.046, z - 0.002), (0.046, z + 0.005), (0.036, z + 0.007)], 40), 'chrome', 0.001)
        hard(r, 'lock_core', cyl(0.019, 0.008, 'z', (0, 0, z + 0.020), 24), 'darkchrome', 0.001)
        return
    at = [polar(0.044, TAU * (k + 0.5) / 5) for k in range(5)]
    cut(body, *[mesh(r, f'h{k}', cyl(0.0088, 0.030, 'z', (x, y, z + 0.004), 20), 'dark') for k, (x, y, _) in enumerate(at)])
    hard(r, 'lugs', Geo().merge(*[cyl(0.0062, 0.013, 'z', (x, y, z - 0.006), 6) for x, y, _ in at]), 'steel', 0.0008, 1)
    hard(r, 'cap', cyl(0.027, 0.008, 'z', (0, 0, z + 0.002), 36), 'gloss', 0.0016)
    hard(r, 'cap_ring', lathe([(0.0215, z + 0.0055), (0.0245, z + 0.0055), (0.0245, z + 0.0072), (0.0215, z + 0.0072)], 36), 'chrome', 0)


def rim(name, front, thick, cutters, role='rim', lock=False, bevel=0.0018):
    """cutters: lista de Geo que se restan. Devuelve la raíz de la pieza."""
    r = part(name)
    body = mesh(r, 'face', disc(front, thick), role)
    if cutters:
        # Las ventanas de una misma llanta no se tocan: una sola resta es más limpia que una por ventana
        cut(body, mesh(r, 'cut', Geo().merge(*cutters), 'dark'))
    hub(r, body, front[0][1], lock)
    return r, body, bevel


def done(r_body_bevel):
    r, body, bevel = r_body_bevel
    smooth(body, 0, bevel, 2 if bevel > 0.002 else 1, 32)
    return r


def rims():
    # Canal y pestaña comunes, con el escalón para montar el neumático
    r = part('rim_barrel')
    hard(r, 'barrel', lathe([(0.243, 0.030), (0.236, 0.024), (0.233, 0.010), (0.227, -0.012), (0.222, -0.060), (0.226, -0.120), (0.238, -0.172),
                             (0.246, -0.176), (0.246, -0.168), (0.236, -0.118), (0.232, -0.060), (0.238, 0.0), (0.243, 0.016)], 64), 'barrel', 0)
    hard(r, 'lip', lathe([(0.234, 0.012), (0.2365, 0.021), (0.241, 0.029), (0.246, 0.0335), (0.2505, 0.0335), (0.252, 0.030), (0.251, 0.020), (0.246, 0.010)], 80), 'rim', 0)
    hard(r, 'valve', cyl(0.0032, 0.024, 'y', (0, 0.219, 0.010), 10), 'dark', 0)

    # 1. Doble radio en Y, diamantada: cara pulida fina sobre un cuerpo oscuro
    def y_windows(hw):
        c = lambda q: 0.075 + 0.215 * max(0.0, (q - 0.085) / 0.15) ** 0.9
        out = []
        for i in range(5):
            b = TAU * i / 5
            out.append(window(0.082, 0.229, lambda q, b=b: b + c(q) + hw / q, lambda q, b=b: b + TAU / 5 - c(q) - hw / q, 0.011))
            out.append(window(0.118, 0.229, lambda q, b=b: b - c(q) + hw / q, lambda q, b=b: b + c(q) - hw / q, 0.007))
        return out
    root, body, bv = rim('rim_forged_y5', dished(-0.018, 0.020), (0.020, 0.018), y_windows(0.0088), 'rim_dark')
    top = mesh(root, 'cut_face', disc([(q, z + 0.0014) for q, z in dished(-0.018, 0.020)][2:], (0.0032, 0.0032)), 'rim')
    cut(top, mesh(root, 'cut2', Geo().merge(*y_windows(0.0074)), 'dark'))
    smooth(top, 0, 0.0007, 1, 32)
    done((root, body, bv))

    # 2. Multirradio: quince radios finos muy hundidos
    n = 15
    done(rim('rim_multispoke', dished(-0.026, 0.022, 1.15), (0.018, 0.016), [
        window(0.080, 0.230, lambda q, b=TAU * i / n: b + 0.0062 / q, lambda q, b=TAU * (i + 1) / n: b - 0.0062 / q, 0.0065) for i in range(n)]))

    # 3. Estrella de cinco radios macizos, con ranura fresada en cada uno
    star = []
    for i in range(5):
        b = TAU * i / 5
        star.append(window(0.088, 0.231, lambda q, b=b: b + (0.034 - 0.055 * (q - 0.088)) / q, lambda q, b=b: b + TAU / 5 - (0.034 - 0.055 * (q - 0.088)) / q, 0.016))
        star.append(window(0.128, 0.224, lambda q, b=b: b - (0.0015 + 0.10 * (q - 0.128)) / q, lambda q, b=b: b + (0.0015 + 0.10 * (q - 0.128)) / q, 0.0045))
    done(rim('rim_star5_concave', dished(-0.034, 0.018, 1.5), (0.022, 0.020), star, bevel=0.0024))

    # 4. Malla de competición: radios cruzados y monotuerca
    d, r0, r1, hw = TAU / 10, 0.074, 0.231, 0.0048
    t = lambda q: 0.10 + 0.80 * (q - r0) / (r1 - r0)
    A = lambda i: (lambda q: i * d + d * t(q))
    B = lambda i: (lambda q: (i + 1) * d - d * t(q))
    mid = (r0 + r1) / 2
    net = []
    for i in range(10):
        a, b, a1, b1 = A(i), B(i), A(i - 1), B(i - 1)
        net.append(window(r0, mid - 0.013, lambda q, a=a: a(q) + hw / q, lambda q, b=b: b(q) - hw / q, 0.004))
        net.append(window(mid + 0.012, r1, lambda q, b=b: b(q) + hw / q, lambda q, a=a: a(q) - hw / q, 0.005))
        net.append(window(r0 + 0.012, r1 - 0.010, lambda q, u=a1, v=b1: max(u(q), v(q)) + hw / q, lambda q, u=a, v=b: min(u(q), v(q)) - hw / q, 0.004, n=10))
    done(rim('rim_motorsport_mesh', dished(-0.030, 0.021, 1.2), (0.018, 0.015), net, lock=True, bevel=0.0013))

    # 5. Turbina direccional de diez álabes
    sw = lambda q: 0.55 * ((q - 0.08) / 0.15) ** 1.2 if q > 0.08 else 0.0
    done(rim('rim_aero_turbine', dished(-0.022, 0.022, 1.2), (0.020, 0.018), [
        window(0.084, 0.230, lambda q, b=TAU * i / 10: b + sw(q) + (0.0085 + 0.085 * (q - 0.084)) / q, lambda q, b=TAU * (i + 1) / 10: b + sw(q) - 0.0055 / q, 0.007) for i in range(10)]))

    # 6. Aspas anchas: cinco palas casi cerradas
    sb = lambda q: 0.62 * ((q - 0.07) / 0.16) ** 1.1 if q > 0.07 else 0.0
    done(rim('rim_blade', dished(-0.020, 0.020, 1.4), (0.020, 0.018), [
        window(0.092, 0.230, lambda q, b=TAU * i / 5: b + sb(q), lambda q, b=TAU * i / 5: b + sb(q) + 0.16 + 1.9 * (q - 0.092), 0.012) for i in range(5)], bevel=0.0026))

    # 7. Pétalos retro: cinco hojas pulidas sobre fondo oscuro
    petals = lambda k: [window(0.128, 0.226, lambda q, b=TAU * i / 5: b - 0.10 - k * (q - 0.128), lambda q, b=TAU * i / 5: b + 0.10 + k * (q - 0.128), 0.016) for i in range(5)]
    root, body, bv = rim('rim_petal', dished(0.004, 0.014, 1.0), (0.022, 0.018), petals(1.6), 'rim_dark')
    leaf = [window(0.070, 0.222, lambda q, b=TAU * (i + 0.5) / 5: b - 0.36 * math.sin(math.pi * min(1, (q - 0.045) / 0.22)) ** 0.8, lambda q, b=TAU * (i + 0.5) / 5: b + 0.36 * math.sin(math.pi * min(1, (q - 0.045) / 0.22)) ** 0.8, 0.018, -0.02, 0.05) for i in range(5)]
    # Las hojas son abombadas: se recortan de un disco convexo
    dome = mesh(root, 'leaves', disc([(0.040 + 0.021 * k, 0.010 + 0.0115 * math.sin(math.pi * (k + 0.6) / 10)) for k in range(10)], (0.006, 0.006)), 'rim')
    keep = mesh(root, 'keep', Geo().merge(*leaf), 'rim')
    m = dome.modifiers.new('Keep', 'BOOLEAN')
    m.operation, m.solver, m.object = 'INTERSECT', 'EXACT', keep
    dome.modifiers.move(len(dome.modifiers) - 1, 0)
    cut(dome)
    bpy.data.objects.remove(keep)
    smooth(dome, 0, 0.0016, 2, 32)
    done((root, body, bv))

    # 8. Todoterreno con aro de retención (beadlock) atornillado
    off = rim('rim_beadlock', dished(-0.016, 0.014, 1.6), (0.022, 0.020), [
        window(0.104, 0.196, lambda q, b=TAU * i / 8: b + 0.0165 / q, lambda q, b=TAU * (i + 1) / 8: b - 0.0165 / q, 0.014) for i in range(8)], bevel=0.0024)
    hard(off[0], 'ring', lathe([(0.212, 0.012), (0.212, 0.026), (0.218, 0.032), (0.244, 0.036), (0.2525, 0.031), (0.2525, 0.016)], 80), 'chrome', 0)
    hard(off[0], 'bolts', Geo().merge(*[cyl(0.0052, 0.010, 'z', (*polar(0.231, TAU * k / 20)[:2], 0.0365), 6) for k in range(20)]), 'dark', 0.0008, 1)
    done(off)

    # 9. Disco aerodinámico de eléctrico: casi liso, con diez rendijas
    bulge = [(0.0, -0.002), (0.050, -0.002), (0.060, 0.002)] + [(0.070 + 0.0168 * k, 0.006 + 0.020 * math.sin(math.pi * (0.10 + 0.72 * k / 10))) for k in range(11)]
    done(rim('rim_aero_disc', bulge, (0.016, 0.014), [
        window(0.112, 0.226, lambda q, b=TAU * i / 10: b + 0.9 * (q - 0.112), lambda q, b=TAU * i / 10: b + 0.9 * (q - 0.112) + (0.004 + 0.15 * (q - 0.112)) / q, 0.0035) for i in range(10)], bevel=0.0016))


def brakes():
    for kind in ('plain', 'drilled', 'slotted'):
        r = part('brake_disc_' + kind)
        for side in (-1, 1):
            z0, z1 = (0.005, 0.014) if side > 0 else (-0.014, -0.005)
            hard(r, f'plate{side}', lathe([(0.118, z0), (0.200, z0), (0.200, z1), (0.118, z1)], 72), 'brake', 0.0009, 1)
        vanes = Geo()
        for k in range(30):     # canales de ventilación curvados, visibles por el canto
            vanes.merge(box(0.070, 0.004, 0.0105).rot('z', 0.5).move(0.156, 0, 0).rot('z', TAU * k / 30))
        mesh(r, 'vanes', vanes, 'dark')
        bell = mesh(r, 'bell', lathe([(0.0, 0.030), (0.074, 0.030), (0.084, 0.022), (0.092, 0.010), (0.113, 0.008), (0.113, -0.006), (0.0, -0.006)], 48), 'darkchrome')
        smooth(bell, 0, 0.0012, 2, 30)
        hard(r, 'pins', Geo().merge(*[cyl(0.0055, 0.022, 'z', (*polar(0.1135, TAU * k / 10)[:2], 0.004), 12) for k in range(10)]), 'chrome', 0.0008, 1)
        marks = Geo()
        if kind == 'drilled':
            for k in range(12):
                for j in range(4):
                    marks.merge(cyl(0.0038, 0.0286, 'z', polar(0.130 + 0.018 * j, TAU * k / 12 + 0.11 * j), 10))
        elif kind == 'slotted':
            for k in range(8):
                marks.merge(box(0.072, 0.0036, 0.0286).rot('z', 0.6).move(0.159, 0, 0).rot('z', TAU * k / 8))
        if marks.v:
            mesh(r, 'marks', marks, 'dark')

    def arc(r0, r1, a, z0, z1, n=14):
        ring = [(q * math.sin(b), q * math.cos(b)) for q, sg in ((r1, 1), (r0, -1)) for b in [sg * (-a + 2 * a * k / n) for k in range(n + 1)]]
        return prism(ring, z1 - z0, 'xy', (0, 0, (z0 + z1) / 2))

    # Pinza monobloque de seis pistones: ventana superior para las pastillas y rebajes fresados
    r = part('caliper_sport')
    body = mesh(r, 'body', arc(0.136, 0.223, 0.60, -0.043, 0.044), 'red')
    cut(body, mesh(r, 'k0', arc(0.10, 0.2035, 0.80, -0.0165, 0.0165), 'dark'),
        mesh(r, 'k1', arc(0.15, 0.26, 0.17, -0.024, 0.024), 'dark'),
        mesh(r, 'k2', Geo().merge(*[arc(0.120, 0.1475, 0.055, 0.02, 0.08).rot('z', b) for b in (-0.20, 0.20)]), 'dark'))
    smooth(body, 0, 0.0045, 3, 32)
    hard(r, 'rib', Geo().merge(arc(0.1525, 0.2045, 0.47, 0.043, 0.0462)), 'red', 0.0014)
    hard(r, 'pistons', Geo().merge(*[cyl(s, 0.004, 'z', (0.178 * math.sin(b), 0.178 * math.cos(b), 0.0472), 24) for b, s in ((-0.38, 0.0155), (0.0, 0.0175), (0.38, 0.0135))]), 'red', 0.0014)
    hard(r, 'pads', Geo().merge(arc(0.150, 0.214, 0.155, 0.0150, 0.0225), arc(0.150, 0.214, 0.155, -0.0225, -0.0150)), 'steel', 0.001, 1)
    hard(r, 'pins', Geo().merge(*[cyl(0.0032, 0.062, 'z', (x, 0.209, 0), 12) for x in (-0.018, 0.018)]), 'chrome', 0)
    hard(r, 'bolts', Geo().merge(*[cyl(0.0058, 0.007, 'z', (q * math.sin(b), q * math.cos(b), 0.0455), 6) for q in (0.150, 0.208) for b in (-0.54, 0.54)]), 'steel', 0.0008, 1)

    r = part('caliper_classic')
    body = mesh(r, 'body', arc(0.140, 0.221, 0.36, -0.036, 0.038), 'red')
    cut(body, mesh(r, 'k0', arc(0.10, 0.2035, 0.60, -0.0165, 0.0165), 'dark'), mesh(r, 'k1', arc(0.16, 0.26, 0.10, -0.02, 0.02), 'dark'))
    smooth(body, 0, 0.005, 3, 32)
    hard(r, 'piston', cyl(0.021, 0.006, 'z', (0, 0.176, 0.040), 28), 'red', 0.002)


def main():
    cp.MATS = cp.reset_scene()
    rims()
    brakes()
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
