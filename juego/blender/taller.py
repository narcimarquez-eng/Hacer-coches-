"""Herramientas comunes de modelado: materiales de Poly Haven y la clase P, que junta cajas, cilindros y chapas en una pieza."""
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


mat('oxido', 'rust_coarse_01', rug=.9); mat('chapa', 'rusty_metal_sheet', (.78, .74, .7), .1, .75, escala=2.4); mat('madera', 'weathered_planks', (1, .9, .8), escala=1.8); mat('hormigon', 'concrete_wall_007', (.86, .78, .7), escala=3)
mat('ladrillo', 'broken_brick_wall', (.9, .82, .76), escala=2.6); mat('chapa_roja', 'rusty_painted_metal', (.92, .8, .74), escala=2.4); mat('chapa_azul', 'blue_metal_plate', (1.0, .95, .9), escala=2.4); mat('chapa_crema', 'cracked_concrete_wall', (.86, .78, .66), escala=3)
mat('negro', 'metal_plate', (.2, .2, .21), .3, .5, escala=.35); mat('acero', 'metal_plate', (.6, .58, .55), .45, .45, escala=.35); mat('goma', color=(.09, .085, .08), rug=.95); mat('cuero', 'dark_wood', (.5, .4, .32), escala=.5); mat('cachas', 'dark_wood', (1, .72, .5), rug=.6, escala=.35)
mat('lona', 'hessian_230', (.92, .8, .62), escala=1.2); mat('trapo_rojo', 'hessian_230', (.75, .2, .13), escala=1.2); mat('blanco', color=(.85, .82, .75)); mat('dinamita', color=(.52, .11, .07)); mat('hueso', color=(.8, .74, .6)); mat('vidrio', color=(.2, .32, .2), rug=.15)
mat('luz', color=(1, .55, .2), emite=4); mat('luz_roja', color=(1, .12, .05), emite=5); mat('laton', color=(.8, .6, .25), metal=.8, rug=.35); mat('verde_militar', 'green_metal_rust', escala=.8); mat('hollin', color=(.12, .1, .09), rug=1)


def pintura(n, color, desgaste=.06, rug=.5, escala=3.0, polvo=.25, metal=0):
    """Chapa pintada: el tono es el pedido y las manchas, los desconchones y el óxido salen de fotos de Poly Haven"""
    import numpy as np
    def foto(t, l=512):
        im = bpy.data.images.load(f'{TEX}/{t}/diff.jpg'); im.scale(l, l); a = np.array(im.pixels[:], 'f4').reshape(l, l, 4)[..., :3]; bpy.data.images.remove(im); return a
    m = foto('plastered_wall').mean(-1); m = m / m.mean(); r = foto('rusty_painted_metal'); g = foto('concrete_wall_008').mean(-1); o = foto('rust_coarse_01'); q = foto('rusty_metal_02').mean(-1)
    c = np.array(color, 'f4') * np.clip(1 + (m - 1) * 1.1 + (g / g.mean() - 1) * .35, .5, 1.25)[..., None]
    c = c + (np.array([.60, .47, .34], 'f4') - c) * (np.clip((g - np.quantile(g, .45)) * 3, 0, 1) * polvo)[..., None]
    if desgaste: b = np.clip((q - np.quantile(q, 1 - desgaste)) * 14, 0, 1)[..., None]; c = c + (o - c) * b
    im = bpy.data.images.new('pint_' + n, 512, 512); im.pixels = np.concatenate([np.clip(c, 0, 1), np.ones((512, 512, 1), 'f4')], -1).ravel(); im.pack()
    x = bpy.data.materials.new(n); x.use_nodes = True; t = x.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = im; t.links.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal; MATS[n] = (x, escala)


def gastada(n, color, desgaste=.1, rug=.45, escala=2.0, foto='rusty_metal_04', lado=512, metal=0, chorreo=.35, acero=(.50, .48, .46), polvo=.15):
    """Metal trabajado: la forma del óxido, su color y su relieve salen de una foto de chapa desconchada.
    Alrededor de cada desconchón queda acero desnudo, y por debajo, chorretones. Lleva mapa de brillo y de metal."""
    import numpy as np
    def lee(t, k='diff'):
        im = bpy.data.images.load(f'{TEX}/{t}/{k}.jpg'); im.colorspace_settings.name = 'Non-Color'; im.scale(lado, lado); a = np.array(im.pixels[:], 'f4').reshape(lado, lado, 4)[..., :3]; bpy.data.images.remove(im); return a
    def pon(k, a):
        im = bpy.data.images.new(f'pint_{n}{k}', lado, lado); im.colorspace_settings.name = 'sRGB' if not k else 'Non-Color'; im.pixels = np.concatenate([np.clip(a, 0, 1), np.ones((lado, lado, 1), 'f4')], -1).astype('f4').ravel(); im.pack(); return im
    f = lee(foto); r = lee('rust_coarse_01'); g = lee('metal_plate_02').mean(-1); y = lee('plastered_wall').mean(-1); g /= g.mean(); y /= y.mean()
    t = (f[..., 0] - f[..., 2]) / (f.sum(-1) + .05) - f.mean(-1) * .35; t = np.argsort(np.argsort(t.ravel())).reshape(t.shape) / t.size      # 0 pintura sana, 1 óxido
    s = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)); u = 1 - desgaste
    ox = s(u, min(u + .06, 1), t); pela = s(u - .035, u, t) * (1 - ox); baja = np.zeros_like(ox); a = np.zeros(lado, 'f4')
    for v in range(2 * lado):                                                                     # las filas van de abajo arriba: chorrea hacia la 0
        i = (lado - 1 - v) % lado; a = np.maximum(a * .975, ox[i]); baja[i] = a
    baja = np.clip(baja - ox, 0, 1) * np.clip((y - .85) * 3, .2, 1) * chorreo
    c = np.array(color, 'f4') * (1 + (g - 1) * .55 + (y - 1) * .8)[..., None]; c += (np.array([.45, .35, .26], 'f4') - c) * (np.clip((g - .95) * 1.6, 0, 1) * polvo)[..., None]
    c += (np.array([.34, .17, .08], 'f4') - c) * baja[..., None]; c += (np.array(acero, 'f4') * g[..., None] - c) * pela[..., None]; c += ((f * .55 + r * .5) * .95 - c) * ox[..., None]
    ru = np.clip(rug * (1 + (g - 1) * .8 + (1 - y) * .8) + baja * .3, .12, 1); ru = ru + (.34 - ru) * pela; ru = ru + (.92 - ru) * ox; me = metal * (1 - baja) ; me = me + (.9 - me) * pela; me = me * (1 - ox)
    x = bpy.data.materials.new(n); x.use_nodes = True; e = x.node_tree; b = e.nodes['Principled BSDF']
    def nodo(im): i = e.nodes.new('ShaderNodeTexImage'); i.image = im; return i
    e.links.new(nodo(pon('', c)).outputs[0], b.inputs['Base Color']); q = e.nodes.new('ShaderNodeSeparateColor'); e.links.new(nodo(pon('_orm', np.stack([np.ones_like(ru), ru, me], -1))).outputs[0], q.inputs[0]); e.links.new(q.outputs[1], b.inputs['Roughness']); e.links.new(q.outputs[2], b.inputs['Metallic'])
    h = -(ox * 1.0 + pela * .5) + (g - 1) * .25 + ox * (f.mean(-1) - f.mean()) * 1.6; dx = np.roll(h, 1, 1) - np.roll(h, -1, 1); dy = np.roll(h, 1, 0) - np.roll(h, -1, 0); nn = np.stack([dx * .9, dy * .9, np.ones_like(h)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    k = e.nodes.new('ShaderNodeNormalMap'); e.links.new(nodo(pon('_nor', nn * .5 + .5)).outputs[0], k.inputs['Color']); e.links.new(k.outputs[0], b.inputs['Normal']); MATS[n] = (x, escala)


CANTO = {}  # material -> el de sus aristas, donde el roce se lleva la pintura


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
        k = len(s.bm.faces); s.haz(f, Matrix.Translation(c) @ R, m)
        if bis and m in CANTO: s._cantea(k, m, R)
        return s
    def _cantea(s, k, m, R=Matrix()):
        c = CANTO[m]; s.m += [c] if c not in s.m else []; R = R.to_3x3().inverted(); s.bm.faces.ensure_lookup_table(); s.bm.normal_update()
        for f in s.bm.faces[k:]:
            if max(abs(x) for x in R @ f.normal) < .985 and f.calc_area() < .25: f.material_index = s.m.index(c)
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
    def perfil(s, pts, a, b, m, eje='x', suave=False, bis=0):
        """Silueta plana [(y, z)...] con grosor de a hasta b en x (o [(x, z)...] en y)"""
        def f(k):
            v = [[k.verts.new((e, p, z) if eje == 'x' else (p, e, z)) for p, z in pts] for e in (a, b)]; n = len(pts)
            k.faces.new(v[0]); k.faces.new(v[1][::-1])
            for i in range(n): k.faces.new((v[0][i], v[1][i], v[1][(i + 1) % n], v[0][(i + 1) % n]))
            bmesh.ops.recalc_face_normals(k, faces=k.faces[:])
            if bis: bmesh.ops.bevel(k, geom=[e for e in k.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .5], offset=bis, segments=1, affect='EDGES')
        k0 = len(s.bm.faces); s.haz(f, Matrix(), m, suave)
        if bis and m in CANTO: s._cantea(k0, m)
        return s
    def fin(s, uvm=None, mugre=None):
        s.bm.normal_update()
        if mugre:                                                                                # suciedad por zonas, en el color de los vértices
            q = s.bm.loops.layers.color.new('Color')
            for f in s.bm.faces:
                for l in f.loops: k = s.rnd.uniform(.94, 1); l[q] = (*[max(0, min(1, x * k)) for x in mugre(l.vert.co, f.normal)], 1)
        for f in s.bm.faces:
            e = MATS[s.m[f.material_index]][1]; n = f.normal; a = max(range(3), key=lambda i: abs(n[i])); u, v = ((1, 2), (0, 2), (0, 1))[a]
            for l in f.loops: l[s.uv].uv = (l.vert.co[u] / e, l.vert.co[v] / e)
        me = bpy.data.meshes.new(s.n); s.bm.to_mesh(me); s.bm.free()
        for m in s.m: me.materials.append(MATS[m][0])
        o = bpy.data.objects.new(s.n, me); bpy.context.scene.collection.objects.link(o); return o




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
