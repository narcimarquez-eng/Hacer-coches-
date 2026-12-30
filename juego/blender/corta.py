"""Piezas de Corta Atalaya: volquete, barcaza, pinos, excavación romana y galería. Uso: python corta.py carpeta_texturas_pbr salida.glb pino.png
La rama de pino (Mundos 2.0) lleva transparencia: el juego la pone desde texturas/pino.webp."""
from taller import *
import numpy as np
PINO = sys.argv[3]
mat('amarillo', color=(.90, .62, .12), rug=.6); mat('blanco_chapa', 'cracked_concrete_wall', (1, .98, .94), escala=5); mat('caliza', 'limestone_rock', (.95, .86, .74), escala=2)
mat('rojo_caseta', 'rusty_painted_metal', (.85, .3, .22), escala=3); mat('barro', color=(.66, .34, .2), rug=.8); mat('barro_claro', color=(.76, .5, .34), rug=.85); mat('cuerda', color=(.9, .88, .8)); mat('negro_puro', color=(0, 0, 0), rug=1); mat('azul_lona', 'hessian_230', (.35, .55, .8), escala=1.2)
mat('letra', color=(.95, .93, .88)); mat('panel', color=(.17, .23, .26), rug=.7); mat('cristal', color=(.12, .17, .2), rug=.1); mat('pantalla', color=(.5, .75, .9), emite=1.2); mat('llama', color=(1, .62, .2), emite=6); mat('naranja', color=(.95, .38, .08)); mat('madera_vieja', 'weathered_planks', (.62, .5, .4), escala=1.6)
hoja = bpy.data.materials.new('pino_hoja'); hoja.use_nodes = True; t = hoja.node_tree; im = bpy.data.images.load(PINO); im.scale(64, 64); x = t.nodes.new('ShaderNodeTexImage'); x.image = im; b = t.nodes['Principled BSDF']; t.links.new(x.outputs[0], b.inputs['Base Color']); t.links.new(x.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = 1; MATS['pino_hoja'] = (hoja, 1)
mat('corteza', 'bark_brown_02', escala=1.2)


def torno(p, perfil, m, c=(0, 0, 0), n=16, rot=None):
    """Vasija de revolución: perfil = [(radio, altura)...]"""
    def f(b):
        v = [[b.verts.new((math.cos(i * math.tau / n) * r, math.sin(i * math.tau / n) * r, z)) for i in range(n)] for r, z in perfil]
        for k in range(len(perfil) - 1):
            for i in range(n): b.faces.new((v[k][i], v[k][(i + 1) % n], v[k + 1][(i + 1) % n], v[k + 1][i]))
    return p.haz(f, Matrix.Translation(c) @ (rot or Matrix()), m, True)


def letras(o, lineas, m='letra'):
    """Texto en relieve pegado a la cara -Y: [(texto, x, y, z, tamaño)]"""
    obs = []
    for tx, x, y, z, e in lineas:
        c = bpy.data.curves.new('t', 'FONT'); c.body = tx; c.size = e; c.align_x = 'CENTER'; c.resolution_u = 2; k = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(k)
        me = bpy.data.meshes.new_from_object(k.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(k); me.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); me.materials.clear(); me.materials.append(MATS[m][0]); q = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(q); obs.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for q in obs: q.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); return o


# ---------- Volquete minero (como los de la foto): 10 m de largo ----------
p = P('volquete')
for y in (-2.9, 2.3):
    for s in (-1, 1):
        for k in ((0,) if y < 0 else (0, .95)):
            xx = s * (2.15 - k); p.rueda((xx, y, 1.35), .93, .42, 'goma', (1, 0, 0), 20); p.cil((xx - .3, y, 1.35), (xx + .3, y, 1.35), .72, 'amarillo', 16); p.cil((xx + s * .3, y, 1.35), (xx + s * .36, y, 1.35), .3, 'acero', 10)
    p.cil((-2, y, 1.35), (2, y, 1.35), .28, 'negro', 10)
for s in (-1, 1): p.caja((s * .75, -.4, 1.75), (.4, 7.6, .55), 'amarillo', bis=.05); p.cil((s * .75, -.6, 1.7), (s * .9, .6, 2.7), .14, 'acero', 10); p.caja((s * 2.15, -2.9, 2.82), (1.2, 2.5, .12), 'amarillo', bis=.03)
p.caja((0, -3.7, 2.2), (2.7, 1.6, 1.5), 'amarillo', bis=.08)
for i in range(9): p.caja((0, -4.53, 1.65 + i * .14), (2.0, .05, .05), 'negro')
p.caja((0, -4.6, 1.15), (4.4, .35, .5), 'amarillo', bis=.05); p.caja((0, -3.2, 2.98), (5.4, 2.7, .1), 'amarillo', bis=.02)
p.caja((-1.35, -3.1, 3.75), (1.7, 1.8, 1.5), 'amarillo', bis=.07); p.caja((-1.35, -4.01, 3.95), (1.45, .06, .75), 'cristal'); p.caja((-2.21, -3.1, 3.95), (.06, 1.3, .7), 'cristal'); p.caja((-.49, -3.1, 3.95), (.06, 1.3, .7), 'cristal')
for x in (-2.65, -1.3, 0, 1.3, 2.65): p.cil((x, -4.5, 3.0), (x, -4.5, 4.0), .03, 'amarillo', 6)
for z in (3.5, 4.0): p.cil((-2.65, -4.5, z), (2.65, -4.5, z), .03, 'amarillo', 6)
for s in (-1, 1): p.caja((s * 1.6, -4.79, 1.2), (.35, .05, .22), 'blanco'); p.cil((s * 1.2, -4.62, .5), (s * 2.5, -4.62, 2.95), .04, 'amarillo', 6); p.cil((s * 1.6, -4.62, .5), (s * 2.9, -4.62, 2.95), .04, 'amarillo', 6)
for i in range(6): p.cil((1.3 + i * .22, -4.62, .7 + i * .42), (1.75 + i * .22, -4.62, .7 + i * .42), .03, 'amarillo', 6)
def f(b):       # caja: cuña abierta por detrás, con visera sobre la cabina
    pts = [(-1.9, 4.35), (-1.7, 2.75), (3.6, 2.35), (4.9, 3.2), (4.9, 3.45), (3.5, 4.5), (-1.7, 4.75), (-4.6, 4.95), (-4.6, 4.8), (-2.0, 4.6)]
    w = 2.45; a = [b.verts.new((-w, y, z)) for y, z in pts[1:7]]; c = [b.verts.new((w, y, z)) for y, z in pts[1:7]]
    b.faces.new(a); b.faces.new(c[::-1])
    for i in range(2): b.faces.new((a[i], a[i + 1], c[i + 1], c[i]))
    b.faces.new((a[0], c[0], c[5], a[5])); bmesh.ops.solidify(b, geom=b.faces[:], thickness=.12)
p.haz(f, Matrix(), 'amarillo'); p.caja((0, -3.1, 4.86), (4.9, 3.0, .12), 'amarillo', (.05, 0, 0), .02)
for y in (-1, .2, 1.4, 2.6, 3.7):
    for s in (-1, 1): p.caja((s * 2.53, y, 3.55), (.14, .16, 1.9 - max(0, y - 2) * .45), 'amarillo')
o = p.fin(); letras(o, [('R-14', 1.35, -4.55, 2.45, .5)], 'negro')
# ---------- Barcaza de bombeo ----------
p = P('barcaza'); p.caja((0, 0, .1), (3.2, 15, .28), 'madera')
for s in (-1, 1):
    for y in (-6, -3, 0, 3, 6): p.cil((s * 1.1, y - 1.3, -.22), (s * 1.1, y + 1.3, -.22), .38, 'chapa_azul', 12)
    for i in range(9): p.cil((s * 1.52, -7.2 + i * 1.8, .2), (s * 1.52, -7.2 + i * 1.8, 1.25), .03, 'amarillo', 6)
    for z in (.75, 1.25): p.cil((s * 1.52, -7.2, z), (s * 1.52, 7.2, z), .025, 'amarillo', 6)
p.caja((0, -5.4, 1.3), (2.2, 2.4, 2.1), 'rojo_caseta', bis=.03); p.caja((0, -5.4, 2.42), (2.6, 2.8, .1), 'oxido'); p.caja((0, -4.18, 1.15), (.8, .05, 1.7), 'negro')
p.cil((0, -3.4, .8), (0, -2.0, .8), .4, 'acero', 14); p.caja((0, -2.7, .4), (.9, 1.6, .3), 'negro')
for i in range(5): p.cil((.95, -2 + i * 2.2, .42 + max(0, i - 4) * .1), (.95, .2 + i * 2.2, .42 + max(0, i - 3) * .1), .16, 'negro', 10)
p.caja((0, 9.2, .35), (1.5, 4.2, .1), 'madera', (.08, 0, 0)); p.fin()
# ---------- Casetas, cartel y mirador ----------
p = P('caseta'); p.caja((0, 0, 1.35), (6, 2.4, 2.5), 'blanco_chapa', bis=.04); p.caja((0, 0, 2.68), (6.2, 2.6, .14), 'acero'); p.caja((-1.8, -1.21, 1.2), (.9, .05, 2.05), 'rojo_caseta'); p.caja((-1.5, -1.25, 1.2), (.05, .06, .15), 'acero')
for x in (.2, 1.9): p.caja((x, -1.21, 1.6), (1.1, .04, .9), 'cristal'); p.caja((x, -1.23, 1.6), (1.2, .03, .05), 'acero'); p.caja((x, -1.24, 1.12), (1.25, .08, .06), 'acero')
for x in (-2.6, 2.6): p.caja((x, 0, .06), (.4, 2.4, .14), 'hormigon')
p.caja((-1.8, -1.7, .1), (1.1, .9, .2), 'madera'); o = p.fin(); letras(o, [('EXCAVACIÓN ARQUEOLÓGICA', 0, -1.24, 2.25, .3)], 'panel')
p = P('cartel_corta')
for x in (-2.6, 2.6): p.caja((x, .1, 1.5), (.14, .14, 3.0), 'oxido')
p.caja((0, 0, 2.1), (5.8, .1, 1.9), 'panel', bis=.02); p.caja((0, -.055, 1.28), (5.8, .02, .1), 'naranja'); o = p.fin(); letras(o, [('CORTA ATALAYA', 0, -.06, 2.45, .62), ('Abierta en 1907', 0, -.06, 2.05, .3), ('1.200 m de largo · 900 de ancho · 350 de hondo', 0, -.06, 1.62, .23)])
p = P('mirador')
for i in range(5): p.cil((-4 + i * 2, 0, 0), (-4 + i * 2, 0, 1.1), .05, 'acero', 6)
for z in (.55, 1.1): p.cil((-4, 0, z), (4, 0, z), .04, 'acero', 6)
p.fin()
p = P('cono'); p.caja((0, 0, .02), (.4, .4, .04), 'naranja'); p.cil((0, 0, .04), (0, 0, .7), .14, 'naranja', 10, .03); p.cil((0, 0, .3), (0, 0, .45), .1, 'blanco', 10, .075); p.fin()
# ---------- Excavación ----------
p = P('carpa')
for x in (-2.6, 2.6):
    for y in (-2, 2): p.cil((x, y, 0), (x, y, 2.4), .045, 'acero', 6)
def f(b):
    n = 8; v = [[b.verts.new((-2.8 + 5.6 * i / n, -2.2 + 4.4 * j / n, 3.2 - abs(j - n / 2) / (n / 2) * .8 - .1 * math.sin(i / n * math.pi) * math.sin(j / n * math.tau) ** 2)) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n): b.faces.new((v[i][j], v[i + 1][j], v[i + 1][j + 1], v[i][j + 1]))
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=.03)
p.haz(f, Matrix(), 'blanco_chapa', True); p.fin()


def lucerna(p, c, enc=False, e=1.0):
    """Lucerna de volutas: disco, pico y asa."""
    x, y, z = c; torno(p, [(.001, 0), (.045 * e, 0), (.058 * e, .014 * e), (.056 * e, .03 * e), (.044 * e, .036 * e), (.036 * e, .028 * e), (.012 * e, .027 * e), (.001, .02 * e)], 'barro', c, 14)
    p.cil((x, y - .045 * e, z + .016 * e), (x, y - .105 * e, z + .019 * e), .024 * e, 'barro', 10, .019 * e)
    for s in (-1, 1): p.bola((x + s * .026 * e, y - .058 * e, z + .027 * e), .011 * e, 'barro_claro', 6)
    p.rueda((x, y + .068 * e, z + .02 * e), .018 * e, .006 * e, 'barro', (1, 0, 0), 8)
    if enc: p.bola((x, y - .105 * e, z + .055 * e), (.012 * e, .012 * e, .036 * e), 'llama', 6)


p = P('lucerna'); lucerna(p, (0, 0, 0), True, 2.2); p.fin()
def teja(p, M, m='barro'):
    def f(b):
        n = 9; v = [[b.verts.new((math.cos(math.pi * i / n) * (.1 + .025 * j), -.26 + .52 * j, math.sin(math.pi * i / n) * (.09 + .02 * j))) for i in range(n + 1)] for j in range(2)]
        for i in range(n): b.faces.new((v[0][i], v[0][i + 1], v[1][i + 1], v[1][i]))
        bmesh.ops.solidify(b, geom=b.faces[:], thickness=.018)
    p.haz(f, M, m, True)
p = P('imbrice'); teja(p, Matrix.Rotation(-.35, 4, 'X') @ Matrix.Scale(1.6, 4)); o = p.fin(); 
p = P('anfora'); torno(p, [(.02, 0), (.05, .1), (.13, .3), (.17, .52), (.165, .7), (.11, .84), (.055, .9), (.05, 1.03), (.075, 1.06), (.07, 1.09), (.045, 1.08), (.04, .95)], 'barro_claro', n=14)
for s in (-1, 1): p.cil((s * .055, 0, 1.0), (s * .16, 0, .99), .018, 'barro_claro', 6); p.cil((s * .16, 0, .99), (s * .15, 0, .74), .018, 'barro_claro', 6)
p.fin()
p = P('mesa_hallazgos'); p.caja((0, 0, .76), (2.2, .85, .05), 'madera')
for x in (-.95, .95): p.cil((x, -.35, 0), (x, .35, .74), .025, 'acero', 6); p.cil((x, .35, 0), (x, -.35, .74), .025, 'acero', 6)
for i, x in enumerate((-.85, -.6, -.35)): lucerna(p, (x, -.15 + .1 * (i % 2), .785), False, 1.3)
teja(p, Matrix.Translation((.15, .1, .79)) @ Matrix.Rotation(.5, 4, 'Z')); p.caja((.72, .1, .8), (.36, .26, .02), 'negro'); p.caja((.72, .24, .92), (.36, .02, .24), 'negro', (-.2, 0, 0)); p.caja((.72, .226, .92), (.33, .01, .2), 'pantalla', (-.2, 0, 0)); p.caja((.1, -.28, .79), (.3, .21, .01), 'blanco')
for i in range(9): p.caja((-.1 + p.rnd.random() * .5, -.1 + p.rnd.random() * .2, .79), (.05, .04, .012), 'barro', (0, 0, p.rnd.random() * 3))
p.fin()
p = P('cata')    # cimientos romanos a medio excavar, con la cuadrícula de cuerdas
for a, b, w in (((-3, -2), (-3, 2), .5), ((-3, 2), (3, 2), .5), ((3, 2), (3, .4), .5), ((-.4, 2), (-.4, -.2), .45), ((-3, -2), (-1.1, -2), .5)):
    L_ = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(L_ / .42))
    for k in range(n):
        for z in range(p.rnd.choice((1, 2, 2, 3))):
            for s in (-1, 1):
                q = (k + .5 + .25 * (z % 2)) / n; d = V((b[0] - a[0], b[1] - a[1], 0)) / L_; c = V((a[0], a[1], 0)) + d * L_ * q + V((-d.y, d.x, 0)) * s * w * .25; p.caja((c.x, c.y, .1 + z * .19), (.4, w * .47, .18), 'caliza', (p.rnd.uniform(-.04, .04), p.rnd.uniform(-.04, .04), math.atan2(d.y, d.x) + p.rnd.uniform(-.07, .07)), .03)
for x in (-4, -2, 0, 2, 4):
    for y in (-3, 3): p.cil((x, y, 0), (x, y, .6), .02, 'madera', 5)
    p.cil((x, -3, .5), (x, 3, .5), .006, 'cuerda', 4)
for y in (-3, -1, 1, 3):
    p.cil((-4, y, .5), (4, y, .5), .006, 'cuerda', 4)
    for s in (-4, 4): p.cil((s, y, 0), (s, y, .6), .02, 'madera', 5)
p.fin()
# ---------- Noria romana de cangilones, como las halladas por parejas en Riotinto ----------
p = P('noria'); Rn = 2.15
for s in (-1, 1):
    for i in range(24): a, b = i * math.tau / 24, (i + 1) * math.tau / 24; p.cil((s * .2, math.cos(a) * Rn, math.sin(a) * Rn), (s * .2, math.cos(b) * Rn, math.sin(b) * Rn), .055, 'madera_vieja', 5)
for i in range(12): a = i * math.tau / 12; [p.cil((s * .1, math.cos(a) * .15, math.sin(a) * .15), (s * .2, math.cos(a) * Rn, math.sin(a) * Rn), .035, 'madera_vieja', 5) for s in (-1, 1)]
for i in range(24): a = (i + .5) * math.tau / 24; p.caja((0, math.cos(a) * (Rn + .02), math.sin(a) * (Rn + .02)), (.42, .34, .24), 'madera_vieja', (a, 0, 0), .02)
p.cil((-.55, 0, 0), (.55, 0, 0), .13, 'madera_vieja', 10); p.fin()
p = P('noria_base')
for s in (-1, 1): p.cil((s * .5, -1.2, 0), (s * .48, 0, 2.2), .09, 'madera_vieja', 7); p.cil((s * .5, 1.2, 0), (s * .48, 0, 2.2), .09, 'madera_vieja', 7); p.caja((s * .5, 0, .7), (.12, 1.7, .14), 'madera_vieja')
p.caja((.75, -.3, 3.95), (.45, 3.6, .1), 'madera_vieja'); p.caja((.95, -.3, 4.06), (.06, 3.6, .2), 'madera_vieja'); p.cil((.8, 1.2, 0), (.8, 1.2, 3.9), .07, 'madera_vieja', 6); p.fin()
# ---------- Boca de la galería: entibado de madera, sillares y fondo negro ----------
p = P('boca_galeria')
for s in (-1, 1):
    for y in (-1.6, -.3): p.cil((s * 1.45, y, 0), (s * 1.3, y, 2.75), .15, 'madera_vieja', 9)
    for k in range(7):
        for q in range(3): p.caja((s * (1.95 + q * .62 + .3 * (k % 2) - .15), -.55 + .25 * q, .24 + k * .45), (.62, 1.5, .44), 'caliza', (0, p.rnd.uniform(-.02, .02), p.rnd.uniform(-.05, .05)), .04)
    p.caja((s * 1.42, .3, 1.4), (.16, 3.2, 2.8), 'caliza')
for y in (-1.6, -.3): p.cil((-1.75, y, 2.86), (1.75, y, 2.86), .16, 'madera_vieja', 9)
for k in range(8): p.caja((-1.5 + k * .43, -.6, 3.06), (.4, 2.6, .07), 'madera_vieja', (0, 0, p.rnd.uniform(-.04, .04)))
for q in range(6): p.caja((-1.75 + q * .7, -.4, 3.35), (.68, 1.6, .5), 'caliza', (0, 0, p.rnd.uniform(-.04, .04)), .04)
p.caja((0, 1.7, 1.4), (2.8, .1, 2.8), 'negro_puro'); p.fin()
p = P('puerta_refugio'); p.caja((0, 0, 1.35), (2.7, .1, 2.7), 'chapa_roja', bis=.02)
for z in (.5, 1.35, 2.2): p.caja((0, -.08, z), (2.6, .08, .14), 'acero')
p.cil((-.9, -.12, 1.35), (.9, -.12, 1.35), .04, 'negro', 6); p.fin()
p = P('entibado')
for s in (-1, 1): p.cil((s * 1.22, 0, 0), (s * 1.08, 0, 2.42), .1, 'madera_vieja', 8)
p.cil((-1.45, 0, 2.48), (1.45, 0, 2.48), .11, 'madera_vieja', 8)
for k in range(3): p.caja((-.7 + k * .7, .35, 2.62), (.3, 1.5, .05), 'madera_vieja', (0, p.rnd.uniform(-.03, .03), p.rnd.uniform(-.08, .08)))
p.fin()
p = P('litera')
for x in (-.95, .95):
    for y in (-.4, .4): p.cil((x, y, 0), (x, y, 1.7), .035, 'acero', 6)
for z in (.4, 1.35): p.caja((0, 0, z), (1.9, .8, .06), 'acero'); p.caja((0, 0, z + .1), (1.85, .76, .14), 'lona', bis=.04); p.caja((-.7, 0, z + .2), (.35, .6, .1), 'blanco', bis=.04); p.caja((.35, 0, z + .17), (1.1, .8, .05), 'azul_lona' if z < 1 else 'trapo_rojo', bis=.02)
p.fin()


# ---------- Pinos ----------
def ramas(p, capas, hoja_w, rnd):
    def f(b):
        uv = b.loops.layers.uv.new('UVMap')
        for z, r, n, cae in capas:
            g = rnd.random() * 6
            for i in range(n):
                a = g + i * math.tau / n + rnd.uniform(-.2, .2); d = V((math.cos(a), math.sin(a), 0)); l_ = V((-d.y, d.x, 0)); L_ = r * rnd.uniform(.85, 1.12); w = L_ * hoja_w; pu = V((0, 0, z)); fi = pu + d * L_ + V((0, 0, -cae * L_))
                for q in (0, 1):
                    k = l_ if q == 0 else V((0, 0, 1)) * .8; v = [b.verts.new(c) for c in (pu - k * w, pu + k * w, fi + k * w, fi - k * w)]; fa = b.faces.new(v)
                    for lo, c in zip(fa.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lo[uv].uv = c
    p.haz(f, Matrix(), 'pino_hoja', True)


def pino(n, alto, copa):
    p = P(n); r = p.rnd
    if copa: p.cil((0, 0, -.3), (.15, .1, alto * .62), .22, 'corteza', 7, .13); [p.cil((.15, .1, alto * .55), (math.cos(a) * alto * .2, math.sin(a) * alto * .2, alto * .8), .09, 'corteza', 5, .03) for a in (0, 1.6, 3.1, 4.6)]; ramas(p, [(alto * .66, alto * .36, 8, -.18), (alto * .76, alto * .38, 8, -.06), (alto * .85, alto * .33, 7, -.02), (alto * .93, alto * .22, 6, .1)], .52, r)
    else: p.cil((0, 0, -.3), (0, 0, alto * .95), .13, 'corteza', 6, .02); k = 9; ramas(p, [(alto * (.1 + .86 * i / k), alto * .27 * (1 - i / k) ** .8 + .2, 6 if i < 6 else 4, -.12) for i in range(k)], .42, r)
    uvs = [[tuple(l[p.uv].uv) for l in f.loops] for f in p.bm.faces]; idx = p.m.index('pino_hoja'); o = p.fin(); uv = o.data.uv_layers[0].data
    for f, q in zip(o.data.polygons, uvs):
        if f.material_index == idx:
            for li, c in zip(f.loop_indices, q): uv[li].uv = c
    # luz pareja: las normales salen del centro de la copa
    nor = []; c = V((0, 0, alto * (.62 if copa else .35)))
    for f in o.data.polygons:
        for li in f.loop_indices: v = o.data.vertices[o.data.loops[li].vertex_index].co; nor.append(tuple((v - c).normalized()) if f.material_index == idx else tuple(f.normal))
    o.data.normals_split_custom_set(nor)


pino('pino_joven', 5.5, False); pino('pino_grande', 10, True)
# ---------- Galería romana: roca vaciada con campos de distancia ----------
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
h = .2; gx, gy, gz = np.arange(-9, 15, h), np.arange(-2.5, 33, h), np.arange(-1.2, 8, h); X, Y, Z = np.meshgrid(gx, gy, gz, indexing='ij')
def tubo(a, b, w, hh):
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1); q = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]); return np.maximum(q - w, 0) ** 1 + np.minimum(np.maximum(q - w, np.hypot(q * 1.0, np.maximum(Z - (hh - w), 0)) - w), 0) + np.maximum(np.hypot(q, np.maximum(Z - (hh - w), 0)) - w, 0) * (q <= w)
def sala(c, r): return (np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + (np.maximum(Z, 0) / r[2]) ** 2) - 1) * min(r)
D = np.minimum.reduce([tubo((0, -.4), (.9, 8), 1.5, 2.8), tubo((.9, 8), (0, 17), 1.5, 2.8), sala((0, 22, 0), (6.6, 6.2, 5.6)), tubo((5, 23), (9, 23), 1.35, 2.6), sala((10.5, 23, 0), (3.6, 3.4, 3.1)), tubo((-5, 24), (-7.4, 27), .8, 1.9)])
r = np.random.default_rng(3); ru = sum(gaussian_filter(r.standard_normal(X.shape), s) * s ** 1.5 * k for s, k in ((1.2, .55), (3, .5), (6, .6)))
D = np.maximum(D + ru * .30, -(Z + .02 + .03 * gaussian_filter(r.standard_normal(X.shape), 2.5) * 8)); D[:, 0, :] = D[:, -1, :] = D[0] = D[-1] = 1; D[:, :, 0] = D[:, :, -1] = 1
v, f, _, _ = marching_cubes(D, 0, spacing=(h,) * 3); v += (gx[0], gy[0], gz[0])
me = bpy.data.meshes.new('galeria'); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('galeria', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 11000 / len(f); bpy.ops.object.modifier_apply(modifier='d')
b = bmesh.new(); b.from_mesh(me); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); b.normal_update(); q = min(b.faces, key=lambda f: (f.calc_center_median() - V((0, 22, 0))).length)
if q.normal.z < 0: bmesh.ops.reverse_faces(b, faces=b.faces[:])
b.to_mesh(me); b.free(); me.materials.append(MATS['caliza'][0])
for q in me.polygons: q.use_smooth = True
bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, export_yup=True, export_animations=False)
print('OK', len(bpy.data.objects), {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})
