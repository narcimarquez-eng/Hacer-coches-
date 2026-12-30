"""Todoterreno minero en dos vidas (de servicio y convertido por Los Últimos) y la rueda de tacos de todos los rivales.
Uso: python coches.py carpeta_texturas_pbr carpeta_salida/"""
from taller import *
pintura('crema', (.80, .76, .62), .025, .42, 2.6, .30); pintura('verde_coche', (.20, .30, .22), .03, .45, 2.6, .30); pintura('quemado', (.16, .13, .12), .38, .85, 2.0, .35); pintura('chapa_ruina', (.40, .13, .09), .32, .8, 2.0, .35); pintura('llanta', (.72, .70, .62), .05, .5, 1.2, .35); pintura('negro_mate', (.07, .07, .07), .02, .75, 2.0, .25)
mat('letra', color=(.93, .91, .84)); mat('goma_real', 'terrain_red_01', (.17, .165, .16), rug=.95, escala=.5); mat('cristal_o', color=(.05, .07, .08), rug=.06, metal=.2); mat('faro', color=(.92, .92, .86), rug=.1, metal=.3); mat('ambar', color=(1, .48, .06), rug=.3); mat('piloto', color=(.75, .05, .03), rug=.3); mat('matricula', color=(.92, .92, .9)); mat('tinta', color=(.05, .05, .06)); mat('tapiz', 'hessian_230', (.42, .38, .32), escala=.6); mat('caja', 'weathered_planks', (.95, .78, .56), escala=.8); mat('bidon', 'green_metal_rust', escala=.7)
AX = (-1.524, 1.496); RR = .50; HX = .90


def coche(n, vivo):
    A, B, N, C = ('crema', 'verde_coche', 'negro_mate', 'cristal_o') if vivo else ('chapa_ruina', 'quemado', 'quemado', 'cristal_o')
    p = P(n); arc = lambda y0, r: [(y0 + math.cos(a) * r, RR + .02 + math.sin(a) * r) for a in [math.radians(172 - i * 16.4) for i in range(11)]]
    lat = [(-2.10, .66)] + arc(AX[0], .60) + arc(AX[1], .60) + [(2.05, .66), (2.05, 1.30), (-2.10, 1.27)]
    for s in (-1, 1):
        p.perfil(lat, s * (HX - .05), s * HX, B); p.caja((s * (HX + .008), -.0, 1.285), (.03, 4.1, .035), N)
        for y0 in AX:                                                                               # aletines y pasos de rueda
            for r0, r1, x0, x1, m in ((.60, .645, HX - .02, HX + .14, N), (.60, .615, .52, HX - .02, N)):
                a = [math.radians(-2 + i * 18.4) for i in range(11)]; p.perfil([(y0 + math.cos(t) * r1, RR + .02 + math.sin(t) * r1) for t in a] + [(y0 + math.cos(t) * r0, RR + .02 + math.sin(t) * r0) for t in a[::-1]], s * x0, s * x1, m)
        for y in (-.86, .14, .20, 1.02 if vivo else .9): p.caja((s * (HX + .002), y, .97 if y < 1 else 1.13), (.010, .014, .60 if y < 1 else .3), 'tinta')   # juntas de puertas
        p.caja((s * (HX + .002), -.36, .66), (.010, 1.0, .014), 'tinta')
        for y in (.02, 1.0)[:2 if vivo else 1]: p.caja((s * (HX + .03), y - .06, 1.14), (.05, .14, .035), N, bis=.01)
        for y in (-.80, -.80 + .0): p.caja((s * (HX + .015), y, 1.12), (.03, .07, .09), N)
        p.caja((s * (HX - .10), -.02, .60), (.16, 1.75, .06), N, bis=.01)                          # estribo
        # montantes y ventanas: cabina recta, un pelín metida hacia arriba
        for y0, y1, g in ((-.80, -.62, .07), (.16, .17, .07), (1.00, 1.0, .07), (2.0, 1.97, .09)):
            a, b = V((s * (HX - .03), y0, 1.28)), V((s * (HX - .11), y1, 1.97)); d = b - a
            p.haz(lambda k, g=g, d=d: (bmesh.ops.create_cube(k, size=1), bmesh.ops.transform(k, matrix=Matrix.Diagonal((.055, g, d.length + .04, 1)), verts=k.verts)), Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), A)
        def luna(b, ys):
            v = [b.verts.new((s * (HX - .045 - (.08 if k in (2, 3) else 0)), y, z)) for k, (y, z) in enumerate(ys)]; b.faces.new(v if s > 0 else v[::-1])
        for k, ys in enumerate(([(-.78, 1.30), (.15, 1.30), (.15, 1.95), (-.62, 1.95)], [(.18, 1.30), (.98, 1.30), (.98, 1.95), (.18, 1.95)], [(1.02, 1.30), (1.97, 1.30), (1.95, 1.95), (1.02, 1.95)])):
            if vivo: p.haz(lambda b, ys=ys: luna(b, ys), Matrix(), C)
            elif k: p.caja((s * (HX - .07), sum(y for y, z in ys) / 4, 1.62), (.03, .86, .60), 'chapa' if k == 1 else 'oxido', (.0, -s * .11, .0)); [p.caja((s * (HX - .02), sum(y for y, z in ys) / 4 + q, 1.62), (.03, .06, .74), 'oxido', (.5 * (-1) ** i, 0, 0)) for i, q in enumerate((-.2, .22))]
            else: [p.cil((s * (HX - .06), -.60 + i * .19, 1.30), (s * (HX - .11), -.55 + i * .19, 1.96), .016, 'oxido', 6) for i in range(4)]
        # espejo, intermitentes y faldillas
        if vivo or s > 0: p.caja((s * (HX + .13), -.86, 1.42), (.18, .05, .20), N, bis=.02); p.cil((s * (HX - .02), -.80, 1.30), (s * (HX + .10), -.85, 1.38), .014, N, 6)
        p.cil((s * .74, -2.105, 1.10), (s * .74, -2.15, 1.10), .055, 'ambar', 12)
        for y, m, z in ((2.055, 'piloto', 1.02), (2.055, 'ambar', 1.16)): p.cil((s * .80, y, z), (s * .80, y + .035, z), .05, m, 12)
        for y in AX: p.caja((s * .92, y + .66, .52), (.24, .02, .34), N)
    p.caja((0, 0, .62), (1.0, 4.1, .16), N); p.caja((0, .55, .74), (1.76, 2.9, .06), 'tapiz')
    p.perfil([(-HX, .70), (HX, .70), (HX, 1.27), (-HX, 1.27)], -2.12, -2.07, B, 'y'); p.perfil([(-HX, .66), (HX, .66), (HX, 1.30), (-HX, 1.30)], 2.0, 2.06, B, 'y')
    p.perfil([(-2.10, 1.24), (-2.10, 1.28), (-1.98, 1.325), (-.86, 1.355), (-.80, 1.30), (-.80, 1.24)], -HX + .02, HX - .02, B); p.caja((0, -1.42, 1.355), (.86, 1.05, .035), B, (-.03, 0, 0), .015)   # capó con realce
    p.caja((0, -2.125, .99), (.92, .02, .42), N); [p.caja((0, -2.14, .82 + i * .058), (.90, .02, .02), 'acero') for i in range(7)]; [p.caja((-.45 + i * .15, -2.145, .99), (.014, .012, .40), 'acero') for i in range(7)]
    for s in (-1, 1): p.cil((s * .60, -2.10, .98), (s * .60, -2.155, .98), .125, N, 20); p.bola((s * .60, -2.15, .98), (.105, .035, .105), 'faro', 16) if vivo or s < 0 else p.cil((s * .6, -2.15, .98), (s * .6, -2.16, .98), .1, 'tinta', 12)
    p.caja((0, -2.24, .70), (1.86, .13, .15), 'acero' if vivo else 'oxido', bis=.02); p.caja((0, 2.14, .66), (1.80, .12, .14), 'acero' if vivo else 'oxido', bis=.02); [p.caja((s * .5, -2.17, .70), (.09, .16, .10), N) for s in (-1, 1)]
    # parabrisas de dos lunas, techo y trasera
    def marco(b):
        v = [b.verts.new(q) for q in ((-HX + .06, -.79, 1.31), (HX - .06, -.79, 1.31), (HX - .13, -.63, 1.95), (-HX + .13, -.63, 1.95))]; b.faces.new(v)
    if vivo: p.haz(marco, Matrix(), C); p.cil((-.3, -.80, 1.33), (.12, -.75, 1.58), .008, 'tinta', 5); p.cil((.35, -.80, 1.33), (.72, -.75, 1.55), .008, 'tinta', 5)
    else: [p.cil((-.72 + i * .18, -.79, 1.31), (-.68 + i * .17, -.63, 1.95), .018, 'oxido', 6) for i in range(9)]
    for a, b, g in (((0, -.79, 1.31), (0, -.63, 1.95), .045),): p.cil(a, b, g / 2, A, 6)
    p.caja((0, -.80, 1.305), (1.72, .07, .05), A); p.caja((0, -.625, 1.965), (1.60, .08, .06), A)
    p.caja((0, .67, 2.005), (1.62, 2.72, .075), A, bis=.03); [p.caja((x, .75, 2.05), (.05, 2.3, .02), A) for x in (-.5, -.17, .17, .5)]
    if vivo: p.caja((0, 2.0, 1.62), (1.45, .02, .56), C, (.02, 0, 0))
    p.caja((0, 2.0, 1.31), (1.7, .06, .06), A); p.caja((0, 1.98, 1.93), (1.58, .06, .07), A); [p.caja((x, 2.0, 1.62), (.07, .05, .62), A) for x in (-.76, 0, .76)]; p.caja((.02, 2.07, .99), (.012, .012, .62), 'tinta')
    # interior a la vista: asientos, salpicadero y volante a la izquierda (en España)
    p.caja((0, -.62, 1.16), (1.66, .28, .24), N, bis=.03); p.cil((.42, -.42, 1.30), (.42, -.36, 1.34), .02, N, 6); p.rueda((.42, -.38, 1.33), .18, .016, N, (0, .8, .6), 16)
    for x in (-.42, .42): p.caja((x, .02, 1.02), (.52, .50, .16), 'tapiz', bis=.04); p.caja((x, .30, 1.36), (.50, .13, .62), 'tapiz', (-.16, 0, 0), .04)
    if vivo:
        p.caja((0, .95, 1.02), (1.3, .45, .16), 'tapiz', bis=.04); p.caja((0, 1.2, 1.32), (1.3, .12, .5), 'tapiz', (-.14, 0, 0), .04)
        for z, q in ((2.12, .012), (2.22, .012)): [p.cil((s * .74, -.45, z), (s * .74, 1.85, z), q, N, 6) for s in (-1, 1)]; [p.cil((-.74, y, z), (.74, y, z), q, N, 6) for y in (-.45, 1.85)]
        for y in [-.45 + i * .383 for i in range(7)]: p.cil((-.74, y, 2.12), (.74, y, 2.12), .010, N, 5); [p.cil((s * .74, y, 2.04), (s * .74, y, 2.22), .010, N, 5) for s in (-1, 1)]
        for x, y, t, r in ((-.30, .05, (.78, .55, .34), .06), (.38, .02, (.52, .50, .30), -.1), (.0, .75, (1.1, .60, .28), .02)):
            p.caja((x, y, 2.135 + t[2] / 2), t, 'caja', (0, 0, r), .012); [p.caja((x + q * t[0] * .36, y, 2.137 + t[2] / 2), (.05, t[1] + .02, t[2] + .012), 'caja', (0, 0, r)) for q in (-1, 1)]
        p.caja((.42, 1.42, 2.36), (.17, .34, .46), 'bidon', bis=.03); p.caja((.20, 1.42, 2.36), (.17, .34, .46), 'bidon', bis=.03); p.caja((-.35, 1.45, 2.22), (.62, .55, .20), 'lona', bis=.06)
        p.rueda((0, -1.42, 1.46), .27, .12, 'goma_real', (0, 0, 1), 20); p.cil((0, -1.42, 1.40), (0, -1.42, 1.49), .20, 'llanta', 16); p.cil((0, -1.42, 1.49), (0, -1.42, 1.52), .05, N, 8)
        p.cil((-HX - .02, -.70, 1.1), (-HX - .02, -.70, 2.06), .035, N, 8); p.caja((-HX - .02, -.72, 2.10), (.10, .16, .12), N, bis=.02)
        p.caja((0, -2.315, .70), (.50, .012, .11), 'matricula'); p.caja((0, 2.07, .82), (.50, .012, .11), 'matricula'); p.cil((0, 2.2, .66), (0, 2.32, .70), .03, 'acero', 8)
        o = p.fin(); letras(o, [('H 1907 RT', 0, -2.325, .66, .10)], 'tinta')
        for s in (-1, 1):
            q = P('n'); q.caja((0, 0, 0), (.01, .01, .01), 'tinta'); k = letras(q.fin(), [('EXCAVACIÓN RIOTINTO', 0, 0, 0, .105), ('ARQUEOLOGÍA', 0, 0, -.13, .075)], 'letra'); k.data.transform(Matrix.Translation((s * (HX + .008), .02, 1.0)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Z')); bpy.ops.object.select_all(action='DESELECT'); k.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    else:
        # pinchos, ariete, chapa soldada y la dinamita en la baca
        for i in range(9): p.cil((-.8 + i * .2, -2.28, .72), (-.86 + i * .215, -2.66, .74), .035, 'acero', 6, .003)
        for s in (-1, 1): p.cil((s * .78, -2.22, .75), (s * .70, -2.18, 1.42), .035, 'oxido', 8); p.cil((s * .62, 1.7, 1.0), (s * .70, 1.75, 2.5), .06, 'oxido', 10); [p.cil((s * .93, y, .60), (s * 1.20, y, .60), .03, 'acero', 6, .003) for y in (-.5, -.1, .3)]
        p.cil((-.70, -2.18, 1.42), (.70, -2.18, 1.42), .035, 'oxido', 8); p.caja((.1, -1.45, 1.40), (.9, .8, .03), 'oxido', (.02, .04, .3)); p.caja((-.25, .6, 2.06), (.9, 1.1, .03), 'chapa', (0, 0, .2))
        for i in range(7): p.cil((-.42 + i * .14, .3, 2.13), (-.42 + i * .14, .95, 2.13), .062, 'dinamita', 8)
        p.caja((0, .5, 2.13), (1.0, .05, .15), 'negro'); p.caja((0, .78, 2.13), (1.0, .05, .15), 'negro'); o = p.fin()
    return o


def rueda():
    p = P('rueda'); W = .125; perfil = [(.27, -W * .86), (.31, -W), (.40, -W * 1.05), (.455, -W * .95), (.475, -W * .72), (.475, W * .72), (.455, W * .95), (.40, W * 1.05), (.31, W), (.27, W * .86)]
    R = Matrix.Rotation(math.pi / 2, 4, 'Y'); torno(p, perfil, 'goma_real', n=28, rot=R)
    for i in range(26):
        for s in (-1, 1):
            a = (i + (.5 if s > 0 else 0)) * math.tau / 26; p.caja((s * .066, -math.sin(a) * .482, math.cos(a) * .482), (.105, .066, .046), 'goma_real', (a, 0, s * .22)); 
            if i % 2: p.caja((s * .128, -math.sin(a) * .445, math.cos(a) * .445), (.022, .05, .07), 'goma_real', (a, 0, 0))
    torno(p, [(.275, -.10), (.285, .085), (.262, .098), (.250, .080), (.245, .030), (.150, .022), (.120, .055), (.055, .060), (.0001, .062)], 'llanta', n=24, rot=R)
    for i in range(8): a = i * math.tau / 8; p.cil((.026, math.cos(a) * .198, math.sin(a) * .198), (.034, math.cos(a) * .198, math.sin(a) * .198), .026, 'tinta', 8)
    for i in range(5): a = i * math.tau / 5; p.cil((.05, math.cos(a) * .088, math.sin(a) * .088), (.075, math.cos(a) * .088, math.sin(a) * .088), .014, 'acero', 6)
    p.cil((.055, 0, 0), (.095, 0, 0), .045, 'negro_mate', 12); return p.fin()


for f, hacer in (('minero/carroceria.glb', lambda: coche('carroceria', True)), ('todoterreno/rival_carroceria.glb', lambda: coche('carroceria_ruina', False)), ('rueda_tacos.glb', rueda)):
    o = hacer(); import os; os.makedirs(os.path.dirname(SAL + f), exist_ok=True); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=SAL + f, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=82, export_yup=True, export_animations=False); print('OK', f, sum(len(q.vertices) - 2 for q in o.data.polygons), os.path.getsize(SAL + f) // 1024, 'KB')
