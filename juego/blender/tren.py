"""El tren minero, el puente y la estación. Uso: python tren.py carpeta_texturas_pbr salida.glb
Locomotora de tres ejes acoplados y vía de 1,067 m, inspirada en la n.º 14 de Riotinto (Beyer Peacock, 1875)."""
from taller import *
gastada('negro_tren', (.085, .085, .09), .075, .40, 1.7, lado=1024, chorreo=.45); gastada('rojo_tren', (.50, .055, .035), .16, .5, 1.5, 'rusty_metal_05', acero=(.42, .36, .33)); gastada('coche', (.66, .73, .75), .055, .55, 2.6, polvo=.3); gastada('coche_viejo', (.44, .50, .50), .42, .75, 2.4, polvo=.5, chorreo=.6)
gastada('verde_puerta', (.12, .26, .18), .10, .6, 2.2); gastada('blanco_puente', (.74, .74, .71), .17, .65, 2.4, chorreo=.5); pintura('techo', (.44, .39, .33), .06, .85, 3.0, .4); pintura('cal', (.86, .83, .76), .02, .9, 4.0, .35)
gastada('brillo', (.46, .45, .44), .06, .30, .9, metal=.95, chorreo=.5, polvo=.35, acero=(.66, .65, .63)); gastada('oro', (.66, .46, .17), .05, .33, .8, 'rusty_metal_03', metal=.9, polvo=.5, chorreo=.5, acero=(.78, .60, .28)); gastada('canto', (.44, .42, .40), .30, .42, .5, metal=.8, polvo=.3)
CANTO.update({'negro_tren': 'canto', 'rojo_tren': 'canto', 'blanco_puente': 'oxido'})
mat('mineral', 'terrain_red_01', escala=1.5); mat('vagoneta', 'rusty_metal_sheet', (.85, .55, .45), .1, .8, escala=2.0); mat('piedra', 'quarry_wall', (.95, .84, .72), escala=3.0); mat('teja', 'terracotta_tiles_02', escala=2.2); mat('asiento', 'weathered_planks', (.85, .62, .42), escala=1.4); mat('traviesa', 'weathered_planks', (.5, .42, .36), escala=1.6); mat('carril', 'rust_coarse_01', (.62, .52, .48), .3, .6, escala=1.0)
mat('cristal', color=(.10, .14, .16), rug=.1); mat('letra', color=(.93, .90, .80)); mat('panel', color=(.10, .16, .30), rug=.6); mat('carbon', 'terrain_red_01', (.18, .18, .2), escala=.8); mat('luz_faro', color=(1, .86, .6), emite=3); mat('ladrillo_e', 'red_brick', escala=2.2)
M, R1 = 'negro_tren', 'rojo_tren'
# ---------- Locomotora, sin ruedas ni bielas: el frente mira a -Y y el carril está en z = 0 ----------
p = P('loco')
for s in (-1, 1):
    p.perfil([(-3.75, .62), (3.75, .62), (3.75, 1.12), (-3.75, 1.12)], s * .40, s * .45, R1, bis=.012)                                     # bastidor
    p.caja((s * .86, .15, 1.17), (.56, 7.5, .07), M, bis=.014); p.caja((s * 1.13, .15, 1.10), (.03, 7.5, .16), R1, bis=.007)
    for y in (-1.45, 0, 1.45):                                                                                                   # guardabarros
        def f(b, y=y):
            v = [[b.verts.new((s * x, y + math.cos(a) * r, .53 + math.sin(a) * r)) for x in (.60, .98)] for r in (.66,) for a in [math.radians(20 + i * 14) for i in range(11)]]
            for i in range(10): b.faces.new((v[i][0], v[i][1], v[i + 1][1], v[i + 1][0]))
            bmesh.ops.solidify(b, geom=b.faces[:], thickness=.025)
        p.haz(f, Matrix(), M, True)
    p.cil((s * .86, -3.05, .60), (s * .86, -2.25, .60), .245, M, 18); p.cil((s * .86, -3.12, .60), (s * .86, -3.05, .60), .20, 'brillo', 14); p.cil((s * .86, -2.25, .60), (s * .86, -2.18, .60), .20, 'brillo', 14); p.caja((s * .86, -2.65, .93), (.38, .62, .30), M, bis=.03)
    for z in (.70, .50): p.caja((s * .86, -1.78, z), (.07, .85, .045), 'brillo')                                                 # guías de la cruceta
    p.caja((s * .86, -1.35, .60), (.10, .06, .34), M)
    p.caja((s * .83, .62, 1.72), (.56, 2.5, 1.05), M, bis=.016)                                                                   # depósito lateral
    for q in (.52, -.52): p.caja((s * 1.115, .62, 1.72 + q * .88), (.012, 2.3, .022), 'oro')
    for y in (-.50, 1.74): p.caja((s * 1.115, y, 1.72), (.012, .022, .92), 'oro')
    p.cil((s * .80, -.35, 2.24), (s * .80, -.35, 2.31), .13, M, 12); p.cil((s * .66, -2.2, 1.21), (s * .66, -2.2, 1.70), .15, M, 12); p.bola((s * .66, -2.2, 1.70), (.15, .15, .08), 'oro', 12)
    for y in (-3.3, -2.4, -1.3, -.4): p.cil((s * .60, y, 2.12), (s * .69, y, 2.12), .018, 'oro', 6)
    p.cil((s * .69, -3.35, 2.12), (s * .69, 1.75, 2.12), .022, 'brillo', 8); p.cil((s * .50, -2.9, 1.5), (s * .74, -2.35, .95), .055, M, 8)
    for y, z0 in ((1.98, .30), (3.35, .30)): p.caja((s * 1.10, y + .2, .42), (.20, .34, .03), 'canto'); p.caja((s * 1.10, y + .2, .75), (.20, .34, .03), 'canto'); p.caja((s * 1.10, y + .03, .75), (.03, .03, .8), M); p.caja((s * 1.10, y + .37, .75), (.03, .03, .8), M)
    p.perfil([(1.9, 1.2), (3.85, 1.2), (3.85, 2.05), (3.45, 2.05), (3.32, 2.35), (3.30, 3.02), (3.05, 3.02), (3.05, 2.35), (2.92, 2.12), (2.32, 2.12), (2.18, 2.35), (2.18, 3.02), (1.9, 3.02)], s * 1.10, s * 1.14, M, bis=.009)  # cabina
    p.cil((s * 1.17, 2.20, 1.35), (s * 1.17, 2.20, 2.5), .016, 'oro', 6); p.cil((s * 1.17, 3.10, 1.35), (s * 1.17, 3.10, 2.5), .016, 'oro', 6)
    p.cil((s * .70, -3.86, .98), (s * .70, -4.12, .98), .09, M, 10); p.cil((s * .70, -4.12, .98), (s * .70, -4.17, .98), .19, 'brillo', 16); p.cil((s * .70, 3.86, .98), (s * .70, 4.12, .98), .09, M, 10); p.cil((s * .70, 4.12, .98), (s * .70, 4.17, .98), .19, 'brillo', 16)
    p.cil((s * .55, 1.86, 2.62), (s * .55, 1.90, 2.62), .19, 'oro', 16); p.cil((s * .55, 1.85, 2.62), (s * .55, 1.91, 2.62), .155, 'cristal', 16)
for y in (-3.80, 3.86): p.caja((0, y, .97), (2.25, .09, .42), R1, bis=.015); p.cil((0, y + math.copysign(.05, y), .78), (0, y + math.copysign(.32, y), .74), .035, 'brillo', 6)
for x in (-.95, -.5, .5, .95): p.cil((x, -3.85, 1.08), (x, -3.87, 1.08), .028, 'brillo', 6)
p.cil((0, -2.75, 1.88), (0, 1.9, 1.88), .56, M, 28); p.cil((0, -3.62, 1.88), (0, -2.75, 1.88), .60, M, 28); p.caja((0, -3.15, 1.35), (.86, .8, .5), M)
for y in (-2.72, -1.55, -.4, .7): p.cil((0, y, 1.88), (0, y + .05, 1.88), .572, 'oro' if y in (-2.72, .7) else M, 28)
p.cil((0, -3.66, 1.88), (0, -3.62, 1.88), .52, M, 24); p.cil((0, -3.72, 1.88), (0, -3.66, 1.88), .09, 'brillo', 10); p.cil((0, -3.74, 1.88), (.17, -3.74, 1.72), .02, 'brillo', 6); p.cil((0, -3.77, 1.88), (-.2, -3.77, 1.80), .02, 'brillo', 6)
for z in (1.66, 2.10): p.caja((.22, -3.69, z), (.62, .03, .05), 'brillo')
torno(p, [(.30, 2.36), (.21, 2.52), (.185, 2.72), (.20, 3.38), (.205, 3.42)], M, (0, -3.18, 0), 20); torno(p, [(.205, 3.40), (.27, 3.46), (.275, 3.55), (.235, 3.60), (.15, 3.60), (.13, 3.3)], 'oro', (0, -3.18, 0), 20)
torno(p, [(.34, 2.36), (.27, 2.46), (.26, 2.72), (.245, 2.83), (.17, 2.94), (.0001, 2.98)], 'oro', (0, -.95, 0), 20); torno(p, [(.26, 2.38), (.22, 2.46), (.21, 2.62), (.12, 2.70), (.0001, 2.72)], M, (0, -2.05, 0), 16)
for s in (-1, 1): p.cil((s * .09, .95, 2.40), (s * .09, .95, 2.88), .035, 'oro', 8)
p.cil((0, .95, 2.78), (0, .95, 2.82), .13, 'oro', 8); p.cil((.33, 1.5, 2.36), (.33, 1.5, 2.72), .05, 'oro', 10); p.cil((.33, 1.5, 2.72), (.33, 1.5, 2.78), .075, 'oro', 10)
p.cil((0, -3.55, 2.46), (0, -3.72, 2.50), .13, 'oro', 14); p.cil((0, -3.72, 2.50), (0, -3.735, 2.50), .11, 'luz_faro', 14)
p.perfil([(-1.10, 1.2), (1.10, 1.2), (1.10, 3.02), (-1.10, 3.02)], 1.88, 1.93, M, 'y'); p.perfil([(-1.10, 1.2), (1.10, 1.2), (1.10, 2.2), (-1.10, 2.2)], 3.05, 3.09, M, 'y')
p.perfil([(-1.10, 1.2), (1.10, 1.2), (1.10, 2.05), (-1.10, 2.05)], 3.80, 3.85, M, 'y'); p.caja((0, 3.45, 2.0), (2.1, .66, .10), 'carbon'); p.bola((.2, 3.45, 2.02), (.75, .3, .22), 'carbon', 10); p.caja((0, 2.5, 1.22), (2.1, 1.2, .05), 'asiento')
def techo(b, y0, y1, w, z0, alto, n=10, gr=.05):
    v = [[b.verts.new((-w + 2 * w * i / n, y, z0 + alto * (1 - (2 * i / n - 1) ** 2))) for i in range(n + 1)] for y in (y0, y1)]
    for i in range(n): b.faces.new((v[0][i], v[0][i + 1], v[1][i + 1], v[1][i]))
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=gr)
p.haz(lambda b: techo(b, 1.72, 3.55, 1.22, 3.02, .17), Matrix(), M, True)
for y in (-3.58, -2.80, -1.50, -.35):
    for i in range(22):
        t = math.radians(-35 + i * 250 / 21); r = .605 if y < -2.75 else .575; p.cil((math.cos(t) * r, y, 1.88 + math.sin(t) * r), (math.cos(t) * (r + .012), y, 1.88 + math.sin(t) * (r + .012)), .016, M, 5, .010)
for s in (-1, 1):
    for i in range(14): p.cil((s * 1.110, -.56 + i * .182, 1.25), (s * 1.122, -.56 + i * .182, 1.25), .014, M, 5, .009)
    for i in range(16): p.cil((s * 1.143, -3.6 + i * .48, 1.12), (s * 1.155, -3.6 + i * .48, 1.12), .016, 'canto', 5, .010)
def mugre_loco(v, n):                                                                            # polvo rojo abajo, hollín en la chimenea y el techo, grasa en los cilindros
    c = V((1, 1, 1)); c = c.lerp(V((.86, .66, .50)), max(0, min(1, (1.15 - v.z) / .8)) * .8)
    if v.y < -2.6 and v.z > 2.35 or v.z > 2.98: c *= .62
    if v.z < .95 and v.y < -2.0: c *= .72
    return c
o = p.fin(mugre=mugre_loco)
for s in (-1, 1):                                                                                                                # el 14, en los dos costados
    q = P('n'); q.caja((0, 0, 0), (.01, .01, .01), 'oro'); k = q.fin(); k = letras(k, [('14', 0, 0, 0, .62)], 'letra'); k.data.transform(Matrix.Translation((s * 1.146, 3.47 if s > 0 else 3.47, 1.36)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Z')); bpy.ops.object.select_all(action='DESELECT'); k.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
# ---------- Eje acoplado (radio .53), bielas y ejes menores ----------
p = P('eje_motriz'); p.cil((-.62, 0, 0), (.62, 0, 0), .075, M, 10)
for s in (-1, 1):
    x = s * .60; p.rueda((x, 0, 0), .475, .055, 'brillo', (1, 0, 0), 28); p.rueda((x, 0, 0), .43, .045, R1, (1, 0, 0), 24); p.rueda((x - s * .05, 0, 0), .515, .03, 'brillo', (1, 0, 0), 28); p.cil((x - .06, 0, 0), (x + .06, 0, 0), .11, R1, 14)
    for i in range(12): a = i * math.tau / 12; p.cil((x, 0, 0), (x, math.cos(a) * .43, math.sin(a) * .43), .024, R1, 6, .018)
    p.perfil([(math.cos(a) * r, math.sin(a) * r) for r, a in [(.43, math.radians(200 + i * 14)) for i in range(11)] + [(.27, math.radians(335)), (.27, math.radians(205))]], x + s * .0, x + s * .045, R1)
    p.cil((x, 0, .24), (x + s * .20, 0, .24), .05, 'brillo', 10)
p.fin()
p = P('biela'); p.caja((0, 0, 0), (.045, 2.9, .085), 'brillo', bis=.01)
for y in (-1.45, 0, 1.45): p.cil((-.04, y, 0), (.04, y, 0), .10, 'brillo', 14)
p.fin()
p = P('biela_motriz'); p.caja((0, -.85, 0), (.05, 1.7, .09), 'brillo', bis=.01); p.cil((-.045, 0, 0), (.045, 0, 0), .11, 'brillo', 14); p.cil((-.045, -1.7, 0), (.045, -1.7, 0), .075, 'brillo', 12); p.fin()
p = P('cruceta'); p.caja((0, 0, 0), (.11, .24, .17), 'brillo', bis=.02); p.cil((0, -.1, 0), (0, -1.05, 0), .032, 'brillo', 10); p.fin()
p = P('eje_menor'); p.cil((-.56, 0, 0), (.56, 0, 0), .05, 'oxido', 8)
for s in (-1, 1): p.cil((s * .50, 0, 0), (s * .60, 0, 0), .36, 'oxido', 20); p.cil((s * .47, 0, 0), (s * .50, 0, 0), .40, 'brillo', 20); p.cil((s * .60, 0, 0), (s * .66, 0, 0), .10, M, 10)
p.fin()
# ---------- Coche de viajeros abierto, 8,6 m ----------
for nombre, C, viejo in (('coche', 'coche', False), ('coche_viejo', 'coche_viejo', True)):
    p = P(nombre); L = 4.0
    p.caja((0, 0, .92), (2.2, 8.6, .14), 'negro_tren', bis=.01); p.caja((0, 0, 1.02), (2.2, 8.6, .06), 'asiento')
    for s in (-1, 1):
        p.caja((s * .95, 0, .80), (.10, 8.6, .20), M); p.caja((s * 1.08, 0, 1.40), (.05, 2 * L, .74), C); p.caja((s * 1.10, 0, 1.79), (.10, 2 * L, .06), C, bis=.01); p.caja((s * 1.10, 0, 1.10), (.06, 2 * L, .05), M); p.caja((s * 1.08, 0, 2.66), (.06, 2 * L, .26), C)
        for i in range(33): p.caja((s * 1.112, -L + .125 + i * .2425, 1.43), (.012, .016, .62), 'negro_tren')                         # juntas de las tablas
        for i in range(12): p.caja((s * 1.08, -L + .03 + i * (2 * L - .06) / 11, 2.20), (.07, .075, .80), C)
        for i in range(11): p.caja((s * 1.08, -L + .03 + (i + .5) * (2 * L - .06) / 11, 2.50), (.05, .64, .07), C, bis=.01)
        for y in (-1, 1):
            p.cil((s * 1.02, y * 4.24, 1.0), (s * 1.02, y * 4.24, 2.78), .025, M, 6)
            for z in (1.45, 1.9): p.cil((s * 1.02, y * 4.02, z), (s * 1.02, y * 4.24, z), .018, M, 6); p.cil((s * 1.02, y * 4.24, z), (s * .35, y * 4.24, z), .018, M, 6)
            p.cil((s * .62, y * 4.30, .84), (s * .62, y * 4.46, .84), .15, 'brillo', 14); p.caja((s * 1.0, y * 4.15, .55), (.24, .30, .03), M); p.caja((s * 1.0, y * 4.15, .74), (.03, .3, .36), M)
            for yy in (-.62, .62): p.caja((s * .68, y * 2.75 + yy, .46), (.09, .30, .34), M, bis=.02)
            p.caja((s * .68, y * 2.75, .60), (.07, 1.9, .09), M)
    for y in (-L, L):
        for s in (-1, 1): p.caja((s * .72, y, 1.85), (.72, .05, 1.66), C); p.caja((s * .72, y + math.copysign(.028, y), 2.2), (.42, .012, .55), 'cristal')
        p.caja((0, y, 2.62), (2.2, .05, .34), C)
    for i in range(8):
        y = -3.4 + i * .97
        if viejo and i in (2, 5): continue
        for s in (-1, 1): p.caja((s * .66, y, 1.47), (.76, .40, .05), 'asiento', bis=.01); p.caja((s * .66, y + .21, 1.78), (.76, .04, .60), 'asiento', (.12, 0, 0), .01); p.caja((s * .32, y, 1.24), (.05, .34, .44), M)
    p.haz(lambda b: techo(b, -4.4, 4.4, 1.24, 2.77, .30, 12), Matrix(), 'techo', True)
    for y in (-2.4, 0, 2.4): p.caja((0, y, 2.78), (2.1, .06, .08), C); p.cil((0, y, 3.05), (0, y, 3.20), .09, M, 10); p.cil((0, y, 3.20), (0, y, 3.24), .14, M, 10)
    p.fin(mugre=lambda v, n: V((1, 1, 1)).lerp(V((.80, .64, .50)), max(0, min(1, (1.6 - v.z) / .8)) * (.75 if viejo else .5)) * (.72 if v.z > 2.95 else 1))
# ---------- Vagoneta de mineral, vacía y cargada ----------
for n in ('vagoneta', 'vagoneta_llena'):
    p = P(n); H = [(-.52, .72), (.52, .72), (1.02, 1.55), (.96, 1.55), (.48, .80), (-.48, .80), (-.96, 1.55), (-1.02, 1.55)]
    p.perfil(H, -1.45, 1.45, 'vagoneta', 'y')
    for y in (-1.45, 1.41): p.perfil([(-.52, .72), (.52, .72), (1.02, 1.55), (-1.02, 1.55)], y, y + .04, 'vagoneta', 'y')
    for s in (-1, 1):
        p.caja((s * 1.01, 0, 1.56), (.09, 2.96, .08), 'oxido'); p.caja((s * .42, 0, .60), (.10, 3.3, .20), 'oxido')
        for y in (-1.0, 0, 1.0): p.caja((s * .80, y, 1.13), (.06, .08, .98), 'oxido', (0, s * .54, 0))
        for y in (-1, 1): p.caja((s * .66, y * .85, .44), (.10, .30, .36), 'oxido', bis=.02); p.cil((s * .42, y * 1.65, .62), (s * .42, y * 1.85, .62), .12, 'oxido', 10)
    for y in (-1.45, 1.45): p.caja((0, y, 1.56), (2.04, .08, .08), 'oxido'); p.caja((0, y * 1.1, .60), (1.1, .12, .22), 'oxido')
    if 'llena' in n: p.bola((0, 0, 1.38), (.90, 1.38, .42), 'mineral', 14)
    p.fin()
# ---------- Puente de celosía de 48 m (la vía pasa por dentro) ----------
p = P('puente'); m = 'blanco_puente'; NP = 12; dy = 48 / NP; ZA, ZB, W = -.55, 3.95, 2.05; Y = lambda i: -24 + i * dy
def barra(a, b, g, h=None):
    a, b = V(a), V(b); d = b - a; h = h or g
    p.haz(lambda k: (bmesh.ops.create_cube(k, size=1), bmesh.ops.transform(k, matrix=Matrix.Diagonal((g, h, d.length, 1)), verts=k.verts)), Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), m)
for s in (-1, 1):
    x = s * W; barra((x, -24, ZA), (x, 24, ZA), .22, .30); barra((x, Y(1) - .6, ZB), (x, Y(NP - 1) + .6, ZB), .22, .26); barra((x, -24, ZA), (x, Y(1) - .5, ZB), .22, .26); barra((x, 24, ZA), (x, Y(NP - 1) + .5, ZB), .22, .26)
    for i in range(1, NP): barra((x, Y(i), ZA), (x, Y(i), ZB), .12, .16); p.caja((x + s * .02, Y(i), ZB - .1), (.03, .55, .5), m); p.caja((x + s * .02, Y(i), ZA + .1), (.03, .55, .5), m)
    for i in range(1, NP - 1): barra((x, Y(i), ZA), (x, Y(i + 1), ZB), .07, .12); barra((x, Y(i), ZB), (x, Y(i + 1), ZA), .07, .12)
    barra((x, Y(0) + .2, ZA), (x, Y(1), ZA + 1.7), .07, .1); barra((x, Y(NP) - .2, ZA), (x, Y(NP - 1), ZA + 1.7), .07, .1)
    p.caja((s * .53, 0, -.42), (.18, 48, .36), m); p.caja((s * 1.55, 0, -.12), (.72, 48, .05), 'traviesa')
    for z in (.45, .95): barra((s * 1.86, -24, z), (s * 1.86, 24, z), .035)
for i in range(NP + 1): p.caja((0, Y(i), -.60), (4.1, .16, .34), m)
for i in range(1, NP): barra((-W, Y(i), ZB), (W, Y(i), ZB), .12, .14)
for i in range(1, NP - 1): barra((-W, Y(i), ZB), (W, Y(i + 1), ZB), .07); barra((W, Y(i), ZB), (-W, Y(i + 1), ZB), .07)
for s in (-1, 1):
    y = s * (24 - dy + .5); barra((-W, y, ZB - .55), (W, y, ZB - .55), .10)
    for i in range(5): a = -W + i * 2 * W / 5; barra((a, y, ZB - .55), (a + W * .4, y, ZB), .05); barra((a + W * .4, y, ZB - .55), (a, y, ZB), .05)
for i in range(80): p.caja((0, -23.8 + i * .6025, -.14), (2.1, .22, .16), 'traviesa')
p.fin()
p = P('pila'); p.perfil([(-2.9, -11), (2.9, -11), (2.55, -.95), (-2.55, -.95)], -1.5, 1.5, 'piedra', 'y'); p.caja((0, 0, -.88), (5.5, 3.3, .26), 'hormigon', bis=.05); p.fin()
# ---------- Vía suelta, estación y andén ----------
p = P('traviesa'); p.caja((0, 0, -.12), (2.05, .23, .16), 'traviesa')
for s in (-1, 1): p.caja((s * .555, 0, -.03), (.20, .16, .025), 'carril')
p.fin()
p = P('estacion'); p.caja((0, 0, 1.9), (5.2, 11, 3.8), 'cal'); p.caja((0, 0, .35), (5.32, 11.12, .7), 'piedra')
for s in (-1, 1):
    for y in (-5.5, 5.5): p.caja((s * 2.6, y, 1.95), (.42, .42, 3.9), 'ladrillo_e')
    p.haz(lambda b, s=s: (bmesh.ops.create_cube(b, size=1), bmesh.ops.transform(b, matrix=Matrix.Diagonal((3.45, 12.2, .14, 1)), verts=b.verts)), Matrix.Translation((s * 1.5, 0, 4.55)) @ Matrix.Rotation(s * .50, 4, 'Y'), 'teja')
    p.perfil([(-2.6, 3.8), (2.6, 3.8), (0, 5.2)], s * 5.5 - .1, s * 5.5 + .1, 'cal', 'y')
for y in (-3.6, 0, 3.6):
    p.caja((2.62, y, 1.65 if y == 0 else 2.0), (.10, 1.2, 2.5 if y == 0 else 1.5), 'verde_puerta', bis=.02); p.caja((2.64, y, 3.0), (.14, 1.6, .26), 'ladrillo_e')
    if y:
        for q in (-.29, .29): p.caja((2.68, y + q, 2.05), (.02, .46, 1.25), 'cristal')
p.caja((3.9, 0, 3.25), (2.7, 10, .09), 'techo', (0, .12, 0))
for y in (-4.6, -1.6, 1.6, 4.6): p.cil((5.0, y, 0), (5.0, y, 3.1), .06, 'verde_puerta', 8); p.caja((4.4, y, 2.9), (1.2, .06, .08), 'verde_puerta')
p.cil((2.75, -5.0, 3.35), (2.9, -5.0, 3.35), .34, 'negro_tren', 20); p.cil((2.9, -5.0, 3.35), (2.91, -5.0, 3.35), .29, 'letra', 20); p.caja((2.92, -5.0, 3.44), (.01, .03, .2), 'negro_tren'); p.caja((2.92, -4.93, 3.35), (.01, .16, .03), 'negro_tren'); p.fin()
p = P('anden'); p.caja((0, 0, .1), (3.0, 34, .9), 'piedra'); p.caja((0, 0, .58), (3.1, 34.1, .08), 'hormigon', bis=.02); p.fin()
p = P('rampa'); p.perfil([(-2.2, -.6), (2.2, -.6), (2.2, .62), (-2.2, -.12)], -1.5, 1.5, 'piedra'); p.fin()
p = P('banco'); p.caja((0, 0, .45), (.42, 1.6, .05), 'asiento'); p.caja((-.2, 0, .78), (.05, 1.6, .3), 'asiento')
for y in (-.65, .65): p.caja((0, y, .22), (.4, .06, .44), M)
p.fin()
p = P('cartel_estacion')
for x in (-1.5, 1.5): p.cil((x, 0, 0), (x, 0, 2.5), .05, M, 8)
p.caja((0, 0, 2.15), (3.4, .06, .7), 'panel', bis=.02); o = p.fin(); letras(o, [('TALLERES MINA', 0, -.04, 2.03, .38)], 'letra')
p = P('poste_hilo'); p.cil((0, 0, -.5), (0, 0, 6.2), .11, 'traviesa', 8, .08)
for z in (5.4, 5.9): p.caja((0, 0, z), (1.5, .08, .1), 'traviesa')
for z in (5.4, 5.9):
    for x in (-.65, -.25, .25, .65): p.cil((x, 0, z + .05), (x, 0, z + .17), .035, 'letra', 6)
p.fin()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, export_yup=True, export_animations=False, export_vertex_color='ACTIVE')
print('OK', {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})
