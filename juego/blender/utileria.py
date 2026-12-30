"""Armas, campamento, refugio y ruinas. Uso: python utileria.py carpeta_texturas_pbr salida.glb calavera.blend old_tyre.gltf
Cada pieza es un nodo raíz con su nombre; las texturas (Poly Haven CC0: las de Mundos-2.0 y otras bajadas con el mismo nombre) se comparten."""
import bpy, bmesh, sys, math, random
from mathutils import Vector as V, Matrix
TEX, SAL, CAL, RUEDA = sys.argv[1:5]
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


mat('oxido', 'rust_coarse_01', rug=.9); mat('chapa', 'rusty_metal_sheet', (.78, .74, .7), .1, .75, escala=2.4); mat('madera', 'weathered_planks', (1, .9, .8), escala=1.8); mat('hormigon', 'concrete_wall_007', (.86, .78, .7), escala=3)
mat('ladrillo', 'broken_brick_wall', (.9, .82, .76), escala=2.6); mat('chapa_roja', 'rusty_painted_metal', (.92, .8, .74), escala=2.4); mat('chapa_azul', 'blue_metal_plate', (1.0, .95, .9), escala=2.4); mat('chapa_crema', 'cracked_concrete_wall', (.86, .78, .66), escala=3)
mat('negro', 'metal_plate', (.2, .2, .21), .3, .5, escala=.35); mat('acero', 'metal_plate', (.6, .58, .55), .45, .45, escala=.35); mat('goma', color=(.09, .085, .08), rug=.95); mat('cuero', 'dark_wood', (.5, .4, .32), escala=.5); mat('cachas', 'dark_wood', (1, .72, .5), rug=.6, escala=.35)
mat('lona', 'hessian_230', (.92, .8, .62), escala=1.2); mat('trapo_rojo', 'hessian_230', (.75, .2, .13), escala=1.2); mat('blanco', color=(.85, .82, .75)); mat('dinamita', color=(.52, .11, .07)); mat('hueso', color=(.8, .74, .6)); mat('vidrio', color=(.2, .32, .2), rug=.15)
mat('luz', color=(1, .55, .2), emite=4); mat('luz_roja', color=(1, .12, .05), emite=5); mat('laton', color=(.8, .6, .25), metal=.8, rug=.35); mat('verde_militar', 'green_metal_rust', escala=.8); mat('hollin', color=(.12, .1, .09), rug=1)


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


# ---------- Piezas ajenas al taller de cajas: calavera esculpida (calavera.py) y neumático escaneado ----------
with bpy.data.libraries.load(CAL) as (de, a): a.objects = ['calavera']
CALAVERA = a.objects[0]
antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=RUEDA); NEUMA = next(o for o in bpy.data.objects if o not in antes and o.type == 'MESH')
for m in NEUMA.data.materials:
    for x in m.node_tree.nodes:
        if x.type == 'TEX_IMAGE' and x.image.size[0] > 256: x.image.scale(256, 256)
    b = m.node_tree.nodes['Principled BSDF']
    for k in ('Roughness', 'Metallic'):
        for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
    b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = .9


def junta(o, piezas):
    """Suma a la pieza o copias colocadas de otras mallas, cada una con sus texturas."""
    bpy.ops.object.select_all(action='DESELECT')
    for fuente, M, caras in piezas:
        c = fuente.copy(); c.data = fuente.data.copy(); bpy.context.scene.collection.objects.link(c); c.matrix_world = Matrix(); c.modifiers.clear(); c.select_set(True); bpy.context.view_layer.objects.active = c
        if len(c.data.polygons) > caras: d = c.modifiers.new('d', 'DECIMATE'); d.ratio = caras / len(c.data.polygons); bpy.ops.object.modifier_apply(modifier='d')
        c.data.transform(M)
        if len(c.data.uv_layers): c.data.uv_layers[0].name = 'UVMap'
    o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); return o


# ---------- ARMAS: empuñadura en el origen, cañón hacia -Y (delante), Z arriba ----------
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
p = P('totem'); p.cil((0, .05, -.4), (0, .05, 4.3), .075, 'oxido', 8); p.cil((-.62, .02, .1), (.5, .06, 2.75), .035, 'oxido', 6); p.cil((.62, .1, .1), (-.5, .06, 2.75), .035, 'oxido', 6)
for i in range(11):   # ferralla soldada detrás del neumático
    a = i * math.tau / 11 + .28; r = 1.0 + p.rnd.uniform(-.08, .2); c, z = math.cos(a), math.sin(a); p.cil((c * .3, .1, 3.35 + z * .3), (c * r, .06, 3.35 + z * r), .022, 'oxido', 6, .006)
p.cil((-.72, -.02, 2.52), (.72, -.02, 2.5), .03, 'oxido', 6)
def f(b):   # estandarte con pliegues y bajo rasgado
    R = random.Random(8); n, h = 15, 9; g = []
    for i in range(n):
        x = (i / (n - 1) - .5) * 1.06; largo = 1.5 + (R.uniform(-.42, .1) if i % 2 else R.uniform(-.1, .18)); g.append([b.verts.new((x + math.sin(q * 5) * .02 * q, -.05 + math.sin(i * 1.15) * .045 * (.35 + q) + .03 * q, 2.5 - largo * q)) for q in [k / h for k in range(h + 1)]])
    for i in range(n - 1):
        for k in range(h):
            if (i, k) not in ((4, 5), (10, 3), (10, 4)): b.faces.new((g[i][k], g[i][k + 1], g[i + 1][k + 1], g[i + 1][k]))
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=.012)
p.haz(f, Matrix(), 'trapo_rojo', True)
for s in (-1, 1):   # cadenas
    for i in range(7): p.rueda((s * (.46 + .02 * math.sin(i)), -.06, 2.98 - i * .085), .028, .008, 'acero', (1, 0, 0) if i % 2 else (0, 1, 0), 8)
o = p.fin(); junta(o, [(NEUMA, Matrix.Translation((0, 0, 3.35)) @ Matrix.Scale(2.05, 4), 1300), (CALAVERA, Matrix.Translation((0, -.1, 3.42)) @ Matrix.Rotation(.1, 4, 'X') @ Matrix.Scale(2.9, 4), 3600)])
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
# Casa: 9 x 5.4 m, muros enteros que bajan bajo tierra; puerta y escaparate son huecos de verdad con su marco
def muro(x0, y0, x1, y1, z0, z1, m='ladrillo', g=.28): p.caja(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0) or g, abs(y1 - y0) or g, z1 - z0), m)
F, D, S = 8.9, 14.3, -.7
muro(-4.5, D, 4.5, D, S, 3.3); muro(-4.36, F, -4.36, D, S, 3.3); muro(4.36, F, 4.36, D, S, 3.3)
c = 'chapa_crema'; muro(-4.5, F, -2.9, F, S, 3.3, c); muro(-2.9, F, 1.3, F, S, .85, c); muro(-2.9, F, 1.3, F, 2.35, 3.3, c); muro(1.3, F, 2.5, F, S, 3.3, c); muro(2.5, F, 3.6, F, 2.2, 3.3, c); muro(3.6, F, 4.5, F, S, 3.3, c)
p.caja((0, (F + D) / 2, -.28), (8.6, D - F, .6), 'hormigon'); p.caja((3.05, F - .45, -.2), (1.5, .8, .5), 'hormigon', bis=.03)          # suelo y escalón
p.caja((0, (F + D) / 2, 3.38), (9.5, D - F + .8, .2), 'hormigon', bis=.03)                                                          # forjado que tapa todos los muros
for x, y, t in ((0, F - .3, (9.5, .16, .5)), (0, D + .3, (9.5, .16, .5)), (-4.67, (F + D) / 2, (.16, D - F + .5, .5)), (4.67, (F + D) / 2, (.16, D - F + .5, .5))): p.caja((x, y, 3.68), t, c)
p.caja((0, F - .42, 3.62), (9.3, .1, .62), 'chapa_roja', bis=.02); p.ondulada((-.8, F - .62, 2.72), 4.7, .1, 'oxido', 0, 14); p.caja((-.8, F - .7, 2.62), (4.8, 1.1, .04), 'oxido', (.16, 0, 0))                    # rótulo y marquesina
for x in (-2.9, 1.3, -.8): p.caja((x, F, 1.6), (.08, .34, 1.56), 'oxido')
for z in (.86, 2.35): p.caja((-.8, F, z), (4.28, .36, .08), 'oxido')
for x in (2.5, 3.6): p.caja((x, F, 1.1), (.09, .34, 2.24), 'oxido')
p.caja((3.05, F, 2.22), (1.18, .34, .09), 'oxido'); p.caja((2.62, F + .56, 1.08), (.05, 1.02, 2.1), 'chapa_azul', (0, 0, -.12))              # puerta entornada hacia dentro
for x, z, a, w in ((-2.0, 1.55, .5, 1.9), (-1.75, 1.6, -.42, 2.0), (.35, 1.95, .05, 1.8), (.3, 1.2, -.1, 1.85)): p.caja((x, F - .19, z), (w, .035, .17), 'madera', (0, a, 0))         # tablas clavadas
def f(b):   # cristal roto
    for q in (((-2.85, .9), (-2.0, .9), (-2.4, 1.3), (-2.85, 1.75)), ((-.75, .9), (.2, .9), (-.1, 1.15), (-.5, 1.6), (-.75, 1.7)), ((1.25, 2.3), (.5, 2.3), (.9, 1.95), (1.25, 1.5))): b.faces.new([b.verts.new((x, F, z)) for x, z in q])
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=.01)
p.haz(f, Matrix(), 'vidrio'); p.caja((-1.2, 11, .5), (3.2, .6, 1), 'madera', bis=.02); p.caja((-1.2, 11, 1.03), (3.4, .75, .06), 'chapa')      # mostrador
for z in (.35, .95, 1.55, 2.15): p.caja((-1.5, 13.9, z), (4.6, .45, .04), 'oxido')
for x in (-3.75, -1.5, .75): p.caja((x, 13.9, 1.1), (.05, .45, 2.2), 'oxido')
for i in range(9): R = p.rnd; p.caja((R.uniform(-3.5, .5), 13.85, (.37, .97, 1.57)[i % 3] + .1), (R.uniform(.15, .35), .25, .2), ('chapa_roja', 'madera', 'lona')[i % 3])
p.caja((2.9, 13.6, .9), (.9, .8, 1.8), 'chapa_roja', bis=.05); p.cil((-3.3, 10.2, 3.4), (-3.3, 10.2, 4.3), .1, 'oxido', 8); p.caja((1.8, 12.2, 3.75), (1, .8, .55), 'chapa', bis=.03)      # nevera, chimenea y aire
p.fin()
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
for x in (-5, 5): p.caja((x, 0, 2.2), (.3, 9.3, 6), 'ladrillo')
p.caja((0, 4.5, 2.2), (10.3, .3, 6), 'ladrillo'); p.caja((0, 0, 5.3), (11, 10.2, .22), 'oxido'); p.caja((0, -4.6, 4.75), (10.3, .24, 1), 'chapa_azul'); p.caja((0, -.1, -.35), (9.8, 9, .8), 'hormigon')
for x in (-4.9, 0, 4.9): p.caja((x, -4.55, 2.2), (.26, .26, 5.8), 'oxido')
p.caja((-3.4, 3.4, .5), (2.8, 1, 1), 'madera'); p.caja((3.6, 3.6, 1), (1.4, .8, 2), 'chapa_roja', bis=.03); p.bola((0, 0, 4.4), .18, 'luz', 8); p.cil((0, 0, 4.5), (0, 0, 5.1), .015, 'negro', 4); p.fin()
# ---------- Equipo de coche kamikaze (morro en -Y, centrado en el eje delantero) ----------
p = P('kit_morro'); p.caja((0, 0, .45), (1.75, .12, .2), 'oxido', bis=.02); p.caja((0, .02, .2), (1.6, .08, .12), 'oxido')
for i in range(7): x = -.78 + i * .26; p.cil((x, 0, .45), (x * 1.08, -.42, .4 + .05 * (i % 2)), .05, 'acero', 6, .004)
for s in (-1, 1): p.cil((s * .6, .02, .2), (s * .6, .02, .8), .04, 'oxido', 6)
o = p.fin(); junta(o, [(CALAVERA, Matrix.Translation((0, -.1, .76)) @ Matrix.Rotation(-.08, 4, 'X') @ Matrix.Scale(1.75, 4), 1900)])
p = P('kit_carga')
for x in (-.42, 0, .42): p.cil((x, -.42, .2), (x, .42, .2), .19, 'chapa_roja', 12); p.cil((x, -.3, .2), (x, -.24, .2), .2, 'negro', 12); p.cil((x, .24, .2), (x, .3, .2), .2, 'negro', 12)
for i in range(6): p.cil((-.5 + i * .2, .1, .43), (-.5 + i * .2, .38, .43), .035, 'dinamita', 7)
p.caja((0, -.12, .44), (.3, .2, .12), 'negro', bis=.01); p.bola((.08, -.12, .53), .04, 'luz_roja', 8); p.caja((0, 0, .02), (1.3, .95, .05), 'oxido'); p.cil((.55, .4, .1), (.55, .5, 1.7), .015, 'negro', 5); p.caja((.55, .72, 1.45), (.02, .5, .36), 'trapo_rojo', (.1, 0, 0)); p.fin()
p = P('metralla'); p.caja((0, 0, 0), (.5, .3, .04), 'oxido', (.3, .2, 0)); p.fin()

for o in (NEUMA, CALAVERA): bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, export_yup=True, export_animations=False, export_apply=True)
print('OK', len(bpy.data.objects), sum(len(q.vertices) - 2 for o in bpy.data.objects for q in o.data.polygons))
