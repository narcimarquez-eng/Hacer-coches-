"""Armas, campamento, refugio y ruinas. Uso: python utileria.py carpeta_texturas_pbr salida.glb
Cada pieza es un nodo raíz con su nombre; las texturas (Poly Haven CC0, de Mundos-2.0) se comparten."""
import bpy, bmesh, sys, math, random
from mathutils import Vector as V, Matrix
TEX, SAL = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}


def mat(n, tex=None, color=(1, 1, 1), metal=0, rug=.85, emite=0, escala=2.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; c = (*[x ** 2.2 for x in color], 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rug; b.inputs['Base Color'].default_value = c
    if tex:
        for k, s in (('diff', 'Base Color'), ('nor', 'Normal')):
            im = bpy.data.images.load(f'{TEX}/{tex}/{k}.jpg', check_existing=True); 
            if im.size[0] > 512: im.scale(512, 512)
            i = t.nodes.new('ShaderNodeTexImage'); i.image = im
            if k == 'nor': im.colorspace_settings.name = 'Non-Color'; nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(i.outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], b.inputs['Normal'])
            elif color == (1, 1, 1): t.links.new(i.outputs[0], b.inputs[s])
            else:
                x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; t.links.new(i.outputs[0], x.inputs[6]); x.inputs[7].default_value = c; t.links.new(x.outputs[2], b.inputs[s])
    if emite: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emite
    MATS[n] = (m, escala)


mat('oxido', 'rust_coarse_01', rug=.9); mat('chapa', 'metal_plate', (.8, .74, .68), .2, .75); mat('madera', 'weathered_brown_planks', escala=1.6); mat('hormigon', 'concrete_wall_008', (.9, .84, .78), escala=3)
mat('ladrillo', 'red_brick', (.85, .76, .7), escala=2.4); mat('chapa_roja', 'rust_coarse_01', (1, .45, .32)); mat('chapa_azul', 'rust_coarse_01', (.62, .78, .95)); mat('chapa_crema', 'plastered_wall', (.86, .78, .62))
mat('negro', color=(.1, .1, .105), metal=.5, rug=.5); mat('acero', color=(.45, .44, .43), metal=.7, rug=.45); mat('goma', color=(.09, .085, .08), rug=.95); mat('cuero', color=(.27, .17, .1)); mat('cachas', color=(.33, .19, .1), rug=.6)
mat('lona', color=(.52, .42, .29)); mat('trapo_rojo', color=(.5, .1, .07)); mat('blanco', color=(.85, .82, .75)); mat('dinamita', color=(.52, .11, .07)); mat('hueso', color=(.8, .74, .6)); mat('vidrio', color=(.2, .32, .2), rug=.15)
mat('luz', color=(1, .55, .2), emite=4); mat('luz_roja', color=(1, .12, .05), emite=5); mat('laton', color=(.8, .6, .25), metal=.8, rug=.35); mat('verde_militar', color=(.27, .3, .18)); mat('hollin', color=(.12, .1, .09), rug=1)


class P:
    def __init__(s, n): s.n = n; s.bm = bmesh.new(); s.m = []; s.uv = s.bm.loops.layers.uv.new('UVMap'); s.rnd = random.Random(n)
    def _pon(s, antes, m, suave=False):
        if m not in s.m: s.m.append(m)
        for f in s.bm.faces:
            if f not in antes: f.material_index = s.m.index(m); f.smooth = suave
    def haz(s, fn, M, m, suave=False):
        t = bmesh.new(); fn(t); t.transform(M); me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); k = len(s.bm.faces); s.bm.from_mesh(me); bpy.data.meshes.remove(me); s.bm.faces.ensure_lookup_table()
        if m not in s.m: s.m.append(m)
        for f in s.bm.faces[k:]: f.material_index = s.m.index(m); f.smooth = suave
        return s
    def caja(s, c, t, m, rot=(0, 0, 0), bis=0):
        R = Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
        def f(b):
            bmesh.ops.create_cube(b, size=1); bmesh.ops.transform(b, matrix=Matrix.Diagonal((*t, 1)), verts=b.verts)
            if bis: bmesh.ops.bevel(b, geom=b.edges[:], offset=bis, segments=1, affect='EDGES')
        return s.haz(f, Matrix.Translation(c) @ R, m)
    def cil(s, a, b, r, m, n=10, r2=None, suave=True, tapas=True):
        a, b = V(a), V(b); d = b - a
        return s.haz(lambda k: bmesh.ops.create_cone(k, cap_ends=tapas, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length), Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), m, suave)
    def bola(s, c, t, m, n=8, rot=(0, 0, 0)):
        t = (t,) * 3 if isinstance(t, (int, float)) else t
        return s.haz(lambda k: bmesh.ops.create_uvsphere(k, u_segments=n, v_segments=max(4, n // 2 + 1), radius=1), Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*t, 1)), m, True)
    def rueda(s, c, R, r, m='goma', eje=(0, 0, 1), n=14):
        def f(b):
            vs = [[b.verts.new((math.cos(i * math.tau / n) * (R + r * math.cos(j * math.tau / 6)), math.sin(i * math.tau / n) * (R + r * math.cos(j * math.tau / 6)), r * 1.1 * math.sin(j * math.tau / 6))) for j in range(6)] for i in range(n)]
            for i in range(n):
                for j in range(6): b.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % 6], vs[i][(j + 1) % 6]))
        return s.haz(f, Matrix.Translation(c) @ V(eje).to_track_quat('Z', 'Y').to_matrix().to_4x4(), m, True)
    def ondulada(s, c, w, h, m, rot=0, ondas=10, roto=0):
        """Chapa ondulada de w x h; roto = borde superior mordido."""
        R = s.rnd
        def f(b):
            k = ondas * 4; arr, aba = [], []
            for i in range(k + 1):
                x = (i / k - .5) * w; y = math.sin(i / 4 * math.tau) * .03; aba.append(b.verts.new((x, y, 0))); arr.append(b.verts.new((x, y, h - (R.random() * roto if i % 3 == 0 else roto * .3))))
            for i in range(k): b.faces.new((aba[i], aba[i + 1], arr[i + 1], arr[i]))
            bmesh.ops.solidify(b, geom=b.faces[:], thickness=.02)
        return s.haz(f, Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Z'), m)
    def fin(s, uvm=None):
        s.bm.normal_update()
        for f in s.bm.faces:
            e = MATS[s.m[f.material_index]][1]; n = f.normal; a = max(range(3), key=lambda i: abs(n[i])); u, v = ((1, 2), (0, 2), (0, 1))[a]
            for l in f.loops: l[s.uv].uv = (l.vert.co[u] / e, l.vert.co[v] / e)
        me = bpy.data.meshes.new(s.n); s.bm.to_mesh(me); s.bm.free()
        for m in s.m: me.materials.append(MATS[m][0])
        o = bpy.data.objects.new(s.n, me); bpy.context.scene.collection.objects.link(o); return o


# ---------- ARMAS: empuñadura en el origen, cañón hacia -Y (delante), Z arriba ----------
p = P('arma_pistola'); p.caja((0, -.075, .055), (.028, .2, .036), 'acero', bis=.004); p.caja((0, -.06, .028), (.026, .16, .022), 'negro', bis=.003); p.caja((0, .012, -.03), (.028, .046, .1), 'cachas', (-.22, 0, 0), .005)
p.cil((0, -.17, .057), (0, -.19, .057), .009, 'negro'); p.caja((0, -.165, .077), (.005, .012, .01), 'negro'); p.caja((0, .016, .077), (.018, .01, .01), 'negro'); p.rueda((0, -.035, .003), .02, .003, 'negro', (1, 0, 0), 8)
for i in range(5): p.caja((0, .004 - i * .008, .06), (.0295, .003, .024), 'negro')
p.fin()
p = P('arma_subfusil'); p.caja((0, -.09, .06), (.042, .27, .06), 'negro', bis=.005); p.caja((0, .0, -.03), (.03, .045, .11), 'negro', (-.12, 0, 0), .004); p.caja((0, -.005, -.14), (.024, .036, .16), 'acero', (-.06, 0, 0), .003)
p.cil((0, -.22, .06), (0, -.34, .06), .013, 'acero'); p.cil((0, -.34, .06), (0, -.44, .06), .024, 'oxido', 10); p.caja((0, -.17, .1), (.012, .06, .018), 'acero'); p.cil((-.012, .04, .06), (-.012, .23, .05), .006, 'acero', 6); p.cil((.012, .04, .06), (.012, .23, .05), .006, 'acero', 6); p.caja((0, .235, .03), (.04, .012, .09), 'acero')
p.caja((0, -.16, .015), (.03, .05, .05), 'cachas', bis=.006); p.caja((.0, -.09, .06), (.046, .05, .02), 'trapo_rojo'); p.fin()
p = P('arma_escopeta')
for s in (-1, 1): p.cil((s * .017, -.06, .06), (s * .017, -.46, .064), .016, 'acero', 10); p.cil((s * .017, -.455, .064), (s * .017, -.462, .064), .012, 'hollin', 8)
p.caja((0, -.02, .05), (.058, .11, .055), 'acero', bis=.008); p.caja((0, -.21, .035), (.054, .19, .036), 'cachas', bis=.01); p.caja((0, .06, .012), (.036, .13, .05), 'cachas', (-.6, 0, 0), .01); p.rueda((0, -.03, .008), .024, .0035, 'negro', (1, 0, 0), 8)
for y in (-.13, -.29): p.caja((0, y, .045), (.06, .018, .05), 'cuero')
p.fin()
p = P('arma_molotov'); p.cil((0, 0, -.07), (0, 0, .06), .034, 'vidrio', 10); p.cil((0, 0, .06), (0, 0, .1), .034, 'vidrio', 10, .013); p.cil((0, 0, .1), (0, 0, .15), .013, 'vidrio', 8); p.cil((0, 0, .15), (.01, .01, .21), .014, 'trapo_rojo', 6, .02); p.fin()
p = P('fogonazo')
for i in range(6): a = i * math.tau / 6; p.cil((0, 0, 0), (math.cos(a) * .09, -.07, math.sin(a) * .09), .02, 'luz', 4, .001)
p.cil((0, 0, 0), (0, -.24, 0), .035, 'luz', 6, .001); p.fin()

# ---------- OBJETOS ----------
def barril(n, m, extra=False):
    p = P(n); p.cil((0, 0, 0), (0, 0, .9), .29, m, 16)
    for z in (.02, .3, .6, .88): p.cil((0, 0, z - .014), (0, 0, z + .014), .303, m, 16)
    p.cil((.14, 0, .9), (.14, 0, .925), .035, 'negro', 8)
    if extra: p.caja((0, -.297, .45), (.2, .012, .2), 'blanco', (0, .785, 0)); p.caja((0, -.304, .47), (.03, .01, .11), 'hollin'); p.caja((0, -.304, .39), (.03, .01, .03), 'hollin')
    p.fin()
barril('barril', 'oxido'); barril('barril_azul', 'chapa_azul'); barril('barril_explosivo', 'chapa_roja', True)
p = P('hoguera'); p.cil((0, 0, 0), (0, 0, .8), .29, 'hollin', 14, tapas=False); p.cil((0, 0, .6), (0, 0, .66), .27, 'luz', 12)
for i in range(6): a = i * 1.1; p.cil((math.cos(a) * .1, math.sin(a) * .1, .5), (math.cos(a) * .2, math.sin(a) * .22, 1.0 + .1 * (i % 3)), .025, 'madera', 5)
p.fin()
p = P('neumaticos')
for i, (x, y, z) in enumerate(((0, 0, .11), (.03, .02, .33), (-.02, .04, .55), (.64, .1, .11), (.6, .14, .33), (.3, -.55, .11))): p.rueda((x, y, z), .25, .105, n=14)
p.fin()
p = P('barrera'); prof = ((-.3, 0), (-.3, .08), (-.17, .3), (-.1, .85), (.1, .85), (.17, .3), (.3, .08), (.3, 0))
def f(b):
    A = [b.verts.new((-1.1, y, z)) for y, z in prof]; B = [b.verts.new((1.1, y, z)) for y, z in prof]
    for i in range(8): b.faces.new((A[i], B[i], B[(i + 1) % 8], A[(i + 1) % 8]))
    b.faces.new(A); b.faces.new(B[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
p.haz(f, Matrix(), 'hormigon'); p.caja((0, -.13, .62), (1.6, .02, .13), 'trapo_rojo', (.13, 0, 0)); p.fin()
def valla(n, m1, m2, roto):
    p = P(n); p.ondulada((-.98, 0, 0), 1.0, 2.6, m1, .03, 6, roto); p.ondulada((-.02, .04, 0), 1.02, 2.4, m2, -.03, 6, roto * 1.4); p.ondulada((.96, 0, 0), 1.0, 2.7, m1, .02, 6, roto)
    for x in (-1.4, 0, 1.4): p.cil((x, .1, 0), (x, .1, 2.8), .045, 'oxido', 6)
    for z in (.5, 1.9): p.caja((0, .07, z), (3, .05, .1), 'madera', (0, .02, 0))
    for i in range(5): x = -1.3 + i * .62; p.cil((x, 0, 2.3), (x + p.rnd.uniform(-.15, .15), -.25, 3.05), .03, 'acero', 5, .003)
    p.fin()
valla('valla_a', 'oxido', 'chapa_azul', .35); valla('valla_b', 'chapa_roja', 'oxido', .5)
p = P('torre')
for x in (-1.1, 1.1):
    for y in (-1.1, 1.1): p.cil((x * 1.25, y * 1.25, 0), (x, y, 5.6), .09, 'madera', 6)
    for y in (-1, 1): p.cil((x * 1.2, -1.25 * y, .5), (x, 1.15 * y, 3.6), .04, 'oxido', 5); p.cil((-1.25 * y, x * 1.2, .5), (1.15 * y, x, 3.6), .04, 'oxido', 5)
p.caja((0, 0, 3.75), (2.7, 2.7, .12), 'madera'); 
for a in range(4): p.haz(lambda b: None, Matrix(), 'oxido'); p.ondulada((math.sin(a * math.pi / 2) * 1.3, -math.cos(a * math.pi / 2) * 1.3, 3.8), 2.5 if a != 2 else 1.4, .95, 'oxido' if a % 2 else 'chapa_azul', a * math.pi / 2, 8, .15)
p.caja((0, 0, 5.7), (3.1, 3.1, .07), 'chapa', (.08, 0, 0))
for i in range(12): p.caja((-.2 + 1.5, .9, .3 + i * .3), (.06, .5, .05), 'madera')
for y in (.65, 1.15): p.cil((1.5, y, 0), (1.3, y, 3.9), .035, 'madera', 5)
p.fin()
p = P('tienda')
def f(b):
    q = [b.verts.new(c) for c in ((-1.6, -1.9, 0), (-1.6, 1.9, 0), (1.6, -1.9, 0), (1.6, 1.9, 0), (0, -1.9, 2), (0, 0, 1.86), (0, 1.9, 2.02))]
    for c in ((0, 1, 5), (0, 5, 4), (1, 6, 5), (2, 4, 5), (2, 5, 3), (3, 5, 6), (1, 3, 6)): b.faces.new([q[i] for i in c])
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=.03)
p.haz(f, Matrix(), 'lona'); p.cil((0, -1.9, 0), (0, -1.9, 2.2), .04, 'madera', 6); p.cil((0, 1.9, 0), (0, 1.9, 2.2), .04, 'madera', 6); p.caja((.4, .5, .12), (.7, 1.8, .16), 'trapo_rojo'); p.fin()
p = P('totem'); p.cil((0, 0, 0), (0, 0, 4.2), .07, 'oxido', 6); p.rueda((0, 0, 3.4), .55, .1, 'goma', (0, 1, 0), 16)
for i in range(9): a = i * math.tau / 9; p.cil((math.cos(a) * .6, 0, 3.4 + math.sin(a) * .6), (math.cos(a) * 1.05, 0, 3.4 + math.sin(a) * 1.05), .035, 'acero', 5, .003)
p.bola((0, -.05, 3.45), (.2, .22, .23), 'hueso', 12); p.caja((0, -.16, 3.24), (.2, .18, .12), 'hueso', bis=.02)
for s in (-1, 1): p.bola((s * .08, -.23, 3.47), .055, 'luz_roja', 8)
p.bola((0, -.26, 3.37), (.022, .02, .03), 'hollin', 6)
for i in range(-2, 3): p.caja((i * .034, -.255, 3.24), (.006, .01, .08), 'hollin')
p.caja((0, .03, 2.1), (.9, .02, 1.5), 'trapo_rojo', (0, .04, 0)); p.fin()
p = P('caja_municion'); p.caja((0, 0, .16), (.62, .36, .3), 'verde_militar', bis=.015); p.caja((0, 0, .32), (.65, .39, .05), 'verde_militar', bis=.01); p.caja((0, -.187, .18), (.22, .01, .1), 'laton')
for s in (-1, 1): p.caja((s * .22, -.19, .28), (.04, .02, .09), 'acero')
p.fin()
p = P('botiquin'); p.caja((0, 0, .13), (.42, .2, .26), 'blanco', bis=.02); p.caja((0, -.103, .13), (.16, .01, .05), 'trapo_rojo'); p.caja((0, -.103, .13), (.05, .01, .16), 'trapo_rojo'); p.rueda((0, 0, .27), .06, .01, 'negro', (0, 1, 0), 10); p.fin()
p = P('bidon'); p.caja((0, 0, .22), (.32, .16, .42), 'chapa_roja', bis=.03); p.cil((.1, 0, .42), (.17, 0, .52), .025, 'negro', 8); p.caja((-.04, 0, .47), (.18, .03, .03), 'chapa_roja'); p.caja((0, -.083, .22), (.2, .01, .05), 'blanco', (0, .9, 0)); p.caja((0, -.083, .22), (.2, .01, .05), 'blanco', (0, -.9, 0)); p.fin()
p = P('caja_madera'); p.caja((0, 0, .45), (.86, .86, .86), 'madera')
for x in (-.41, .41):
    for y in (-.41, .41): p.caja((x, y, .45), (.1, .1, .92), 'madera')
p.fin()
def contenedor(n, m):
    p = P(n)
    for s in (-1, 1): p.ondulada((0, s * 1.2, .12), 6, 2.4, m, 0, 26, 0)
    p.ondulada((-2.98, 0, .12), 2.4, 2.4, m, math.pi / 2, 10); p.caja((2.98, 0, 1.32), (.06, 2.4, 2.4), m); p.caja((0, 0, 2.55), (6.05, 2.45, .08), m); p.caja((0, 0, .08), (6.05, 2.45, .16), 'negro')
    for x in (-3, 3):
        for y in (-1.2, 1.2): p.caja((x, y, 1.3), (.14, .14, 2.6), m)
    for y in (-.7, -.4, .4, .7): p.cil((3.03, y, .2), (3.03, y, 2.45), .025, 'acero', 6)
    p.fin()
contenedor('contenedor_a', 'chapa_roja'); contenedor('contenedor_b', 'chapa_azul'); contenedor('contenedor_c', 'oxido')

# ---------- EDIFICIOS ----------
p = P('gasolinera')
for x in (-4.2, 4.2):
    for y in (-2.6, 2.6): p.caja((x, y, 2.35), (.34, .34, 4.7), 'chapa')
p.caja((0, 0, 4.95), (11.6, 8, .5), 'chapa_crema', (0, .035, 0)); p.caja((0, 0, 4.67), (11.2, 7.6, .08), 'oxido', (0, .035, 0)); p.caja((0, -4.03, 4.95), (11.6, .05, .34), 'chapa_roja', (0, .035, 0)); p.caja((3.4, 2.2, 4.3), (4, 3, .08), 'chapa', (.25, .3, 0))
for x in (-4.2, 4.2):
    p.caja((x, 0, .1), (1.3, 5.6, .2), 'hormigon', bis=.04)
    for y in (-1, 1): p.caja((x, y, .95), (.6, .42, 1.5), 'chapa_roja', bis=.05); p.caja((x, y, 1.82), (.7, .5, .26), 'chapa_crema', bis=.04); p.caja((x - .31, y, 1.35), (.02, .3, .3), 'hollin'); p.cil((x + .33, y, 1.4), (x + .42, y - .1, .5), .025, 'goma', 6)
for x, y, t in ((0, 9, (9, .25, 3.2)), (-4.4, 11.4, (.25, 5, 3.2)), (4.4, 12, (.25, 3.6, 2.4)), (0, 14, (9, .25, 2.7))): p.caja((x, y, t[2] / 2), t, 'ladrillo' if y != 9 else 'chapa_crema')
p.caja((-.3, 8.86, 1.5), (4.6, .06, 1.7), 'hollin'); p.caja((3, 8.86, 1.1), (1.2, .06, 2.2), 'hollin'); p.caja((-1, 11.4, 3.25), (7, 5.4, .16), 'oxido', (.04, .05, 0)); p.caja((0, 8.7, 3.3), (9.2, .5, .5), 'chapa_roja', bis=.03); p.fin()
p = P('cartel'); p.cil((-.9, 0, 0), (-.9, 0, 7), .12, 'oxido', 8); p.cil((.9, 0, 0), (.9, 0, 6.7), .12, 'oxido', 8); p.caja((0, 0, 6.2), (3.2, .3, 2.2), 'chapa_crema', (0, .1, 0)); p.caja((0, -.17, 6.5), (2.7, .02, .6), 'chapa_roja', (0, .1, 0)); p.caja((0, 0, 4.4), (2.4, .24, .9), 'hollin', (0, -.06, 0)); p.fin()
def ruina(n, w, d, h, sem):
    p = P(n); R = random.Random(sem)
    def pared(ax, ay, bx, by):
        L = math.hypot(bx - ax, by - ay); k = max(3, int(L / 1.5)); a = math.atan2(by - ay, bx - ax); alt = h * R.uniform(.5, 1)
        for i in range(k):
            t = (i + .5) / k; alt = min(h, max(.7, alt + R.uniform(-1.3, 1.1))); c = (ax + (bx - ax) * t, ay + (by - ay) * t)
            if i % 2 == 1 and alt > 2.3: p.caja((*c, .5), (L / k, .3, 1), 'ladrillo', (0, 0, a)); p.caja((*c, (2.3 + alt) / 2), (L / k, .3, alt - 2.2), 'ladrillo', (0, 0, a))
            else: p.caja((*c, alt / 2), (L / k + .01, .3, alt), 'ladrillo' if R.random() < .7 else 'chapa_crema', (0, 0, a))
    pared(-w / 2, -d / 2, w / 2, -d / 2); pared(w / 2, -d / 2, w / 2, d / 2); pared(w / 2, d / 2, -w / 2, d / 2); pared(-w / 2, d / 2, -w / 2, -d / 2)
    for i in range(3): p.cil((R.uniform(-w / 2, w / 2), -d / 2, h * .8), (R.uniform(-w / 3, w / 3), d / 2.2, R.uniform(.3, h * .7)), .1, 'madera', 5)
    for i in range(14): x, y = R.uniform(-w / 2 - 1.5, w / 2 + 1.5), R.uniform(-d / 2 - 1.5, d / 2 + 1.5); t = R.uniform(.25, .8); p.caja((x, y, t * .25), (t, t * .8, t * .6), 'ladrillo' if i % 3 else 'hormigon', (R.random(), R.random(), R.random() * 3))
    p.fin()
ruina('ruina_a', 9, 7, 5, 4); ruina('ruina_b', 7, 11, 6.5, 9); ruina('ruina_c', 6, 5, 3.4, 13)
# Castillete minero
p = P('castillete')
for s in (-1, 1):
    for y, y2 in ((-2.4, -1.2), (2.4, 1.2)): p.caja(((s * 2.4 + s * 1.2) / 2, (y + y2) / 2, 8), (.3, .3, 16.2), 'oxido', (math.atan2(y - y2, 16) * 1, -s * math.atan2(1.2, 16), 0))
    p.caja((s * 1.2, 7, 7.6), (.3, .34, 18.6), 'oxido', (.62, 0, 0))
for i in range(5):
    z = 2 + i * 3; q = 2.4 - 1.2 * z / 16
    for s in (-1, 1): p.caja((s * q, 0, z), (.16, q * 2, .16), 'oxido'); p.caja((0, s * q, z), (q * 2, .16, .16), 'oxido'); p.cil((-s * q, q * s, z - 2), (s * q, q * s, z), .05, 'oxido', 5); p.cil((s * q, -q, z - 2), (s * q, q, z), .05, 'oxido', 5)
p.caja((0, 0, 16.1), (3.4, 3.4, .16), 'chapa')
for s in (-1, 1):
    p.rueda((s * .7, 0, 17.6), 1.35, .08, 'oxido', (1, 0, 0), 24)
    for i in range(6): a = i * math.pi / 6; p.cil((s * .7, math.cos(a) * 1.35, 17.6 + math.sin(a) * 1.35), (s * .7, -math.cos(a) * 1.35, 17.6 - math.sin(a) * 1.35), .035, 'oxido', 4)
    p.caja((s * 1.1, 0, 16.9), (.14, .3, 1.6), 'oxido')
p.cil((-1.2, 0, 17.6), (1.2, 0, 17.6), .09, 'acero', 8); p.fin()
p = P('poste'); p.cil((0, 0, 0), (0, 0, 8), .13, 'madera', 7, .09); p.caja((0, 0, 7.4), (2.2, .1, .12), 'madera', (0, .12, 0)); p.caja((0, 0, 6.7), (1.6, .1, .12), 'madera', (0, -.05, 0))
for x in (-.95, -.5, .5, .95): p.cil((x, 0, 7.45), (x, 0, 7.62), .035, 'vidrio', 6)
p.fin()
p = P('guardarrail'); p.caja((0, 0, .62), (4, .05, .16), 'chapa'); p.caja((0, -.03, .56), (4, .04, .05), 'chapa'); p.caja((0, -.03, .68), (4, .04, .05), 'chapa')
for x in (-1.6, 1.6): p.caja((x, .07, .35), (.09, .1, .75), 'oxido')
p.fin()
p = P('puente_tramo'); p.caja((0, 0, -.2), (12.4, 8.02, .4), 'madera')
for s in (-1, 1):
    p.caja((s * 6.1, 0, .55), (.16, 8, .2), 'oxido'); p.caja((s * 6.1, 0, 2.6), (.24, 8, .24), 'oxido'); p.caja((s * 6, 0, -.7), (.4, 8, .7), 'oxido'); p.cil((s * 6.1, -4, 0), (s * 6.1, 0, 2.6), .1, 'oxido', 5); p.cil((s * 6.1, 4, 0), (s * 6.1, 0, 2.6), .1, 'oxido', 5); p.caja((s * 6.1, -4, 1.3), (.22, .22, 2.7), 'oxido')
    p.cil((s * 5.2, -4, -.8), (s * 6.4, -4, -16), .3, 'hormigon', 8); p.cil((-s * 5.2, -4, -1), (s * 6, -4, -8), .08, 'oxido', 5)
p.caja((0, -4, -1), (12.4, .5, .5), 'oxido'); p.fin()
# ---------- REFUGIO: vano de 9 m ----------
p = P('refugio_marco')
for s in (-1, 1):
    p.caja((s * 5.6, 0, 3.4), (2.2, 2.4, 6.8), 'hormigon', bis=.08); p.caja((s * 5.6, -1.25, 3.2), (1.7, .1, 5), 'oxido'); p.caja((s * 5.6, 0, 7.3), (2.7, 2.9, .2), 'chapa'); p.ondulada((s * 5.6, -1.3, 7.35), 2.6, 1, 'oxido', 0, 8, .2); p.bola((s * 4.7, -1.5, 6.4), .16, 'luz', 8)
    for i in range(5): p.cil((s * 5.6 + (i - 2) * .4, -1.3, 1 + i), (s * 5.6 + (i - 2) * .55, -2, 1.3 + i), .05, 'acero', 5, .004)
p.caja((0, 0, 7), (9.4, .9, .6), 'oxido'); p.caja((0, -.5, 7.75), (7, .12, 1.2), 'chapa', bis=.02); p.fin()
p = P('refugio_hoja'); p.caja((2.2, 0, 3.2), (4.4, .16, 6.2), 'chapa')
for z in (.5, 2.3, 4.1, 5.9): p.caja((2.2, -.13, z), (4.4, .12, .24), 'oxido')
p.caja((2.2, -.14, 3.2), (.24, .12, 6.9), 'oxido', (0, .62, 0)); p.caja((1.1, -.12, 1.4), (1.6, .05, 1.4), 'chapa_azul'); p.caja((3.2, -.12, 4.9), (1.5, .05, 1), 'chapa_roja', (0, .06, 0)); p.fin()
p = P('taller')
for x, t, m in ((-5, (.3, 9, 5), 'ladrillo'), (5, (.3, 9, 5), 'ladrillo')): p.caja((x, 0, 2.5), t, m)
p.caja((0, 4.4, 2.5), (10, .3, 5), 'ladrillo'); p.caja((0, 0, 5.2), (11, 10, .2), 'oxido', (.06, 0, 0)); p.caja((0, -4.6, 4.6), (10.3, .2, 1), 'chapa_azul'); p.caja((-3.4, 3.4, .5), (2.8, 1, 1), 'madera'); p.caja((3.6, 3.6, 1), (1.4, .8, 2), 'chapa_roja', bis=.03); p.bola((0, 0, 4.4), .18, 'luz', 8); p.cil((0, 0, 4.5), (0, 0, 5.1), .015, 'negro', 4); p.fin()
# ---------- Equipo de coche kamikaze (morro en -Y, centrado en el eje delantero) ----------
p = P('kit_morro'); p.caja((0, 0, .45), (1.75, .12, .2), 'oxido', bis=.02); p.caja((0, .02, .2), (1.6, .08, .12), 'oxido')
for i in range(7): x = -.78 + i * .26; p.cil((x, 0, .45), (x * 1.08, -.42, .4 + .05 * (i % 2)), .05, 'acero', 6, .004)
for s in (-1, 1): p.cil((s * .6, .02, .2), (s * .6, .02, .8), .04, 'oxido', 6)
p.bola((0, -.1, .72), (.17, .18, .2), 'hueso', 10); p.caja((0, -.2, .56), (.17, .14, .1), 'hueso', bis=.02)
for s in (-1, 1): p.bola((s * .07, -.25, .74), .045, 'luz_roja', 6)
p.fin()
p = P('kit_carga')
for x in (-.42, 0, .42): p.cil((x, -.42, .2), (x, .42, .2), .19, 'chapa_roja', 12); p.cil((x, -.3, .2), (x, -.24, .2), .2, 'negro', 12); p.cil((x, .24, .2), (x, .3, .2), .2, 'negro', 12)
for i in range(6): p.cil((-.5 + i * .2, .1, .43), (-.5 + i * .2, .38, .43), .035, 'dinamita', 7)
p.caja((0, -.12, .44), (.3, .2, .12), 'negro', bis=.01); p.bola((.08, -.12, .53), .04, 'luz_roja', 8); p.caja((0, 0, .02), (1.3, .95, .05), 'oxido'); p.cil((.55, .4, .1), (.55, .5, 1.7), .015, 'negro', 5); p.caja((.55, .72, 1.45), (.02, .5, .36), 'trapo_rojo', (.1, 0, 0)); p.fin()
p = P('metralla'); p.caja((0, 0, 0), (.5, .3, .04), 'oxido', (.3, .2, 0)); p.fin()

bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, export_yup=True, export_animations=False, export_apply=True)
print('OK', len(bpy.data.objects), sum(len(q.vertices) - 2 for o in bpy.data.objects for q in o.data.polygons))
