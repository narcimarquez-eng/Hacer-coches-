"""Esculpe la calavera de Los Últimos: volumen por funciones de distancia -> malla fina -> malla ligera con relieve horneado.
Uso: python calavera.py salida.blend vista.png   (necesita bpy, numpy y scikit-image). Medidas en cm, cara hacia -Y."""
import bpy, sys, math, random, numpy as np
from skimage import measure
SAL, VISTA = sys.argv[1:3]; H = .16; random.seed(3)
ax = [np.arange(a, b, H, dtype=np.float32) for a, b in ((-9, 9), (-12.5, 12.5), (-16, 11.5))]
X, Y, Z = np.meshgrid(*ax, indexing='ij'); A = np.abs(X)
def elip(c, r, q=None):
    x, y, z = (A if q is None else q) - c[0], Y - c[1], Z - c[2]; k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2) + 1e-6
    return k0 * (k0 - 1) / k1
def caps(a, b, r, r2=None, x=None):
    a, b = np.array(a, float), np.array(b, float); d = b - a; q = A if x is None else x; r2 = r if r2 is None else r2
    t = np.clip(((q - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / (d @ d), 0, 1); return np.sqrt((q - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2 + (Z - a[2] - t * d[2]) ** 2) - (r + (r2 - r) * t)
def une(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def quita(a, b, k): return -une(-a, b, k)
def linea(p, r, k=1.0):
    d = caps(p[0], p[1], r)
    for i in range(1, len(p) - 1): d = une(d, caps(p[i], p[i + 1], r), k)
    return d
# Cráneo
s = elip((0, 1.6, 3.2), (7.1, 9, 6.7)); s = une(s, elip((0, -3.9, 3.4), (5.7, 4.3, 5.1)), 2); s = une(s, elip((0, 6.6, .6), (5.4, 4.3, 4.6)), 2); s = une(s, elip((0, 0, -3), (4.6, 5.5, 2.6)), 2)
s = quita(s, elip((9.3, -3.4, .4), (3.0, 4.6, 4.2)), 1.6)                                                    # sienes
s = une(s, linea([(1.0, -8.0, .75), (3.2, -8.1, 1.25), (5.5, -6.2, .4)], .85), .9)                            # cejas
s = une(s, linea([(5.5, -6.2, .4), (5.7, -5.7, -1.6), (5.2, -5.9, -3.6)], .72), .7)                           # borde de la órbita
s = une(s, linea([(5.2, -6.2, -3.5), (3.6, -7.4, -4.1), (2.3, -7.6, -3.6)], .95), .9); s = une(s, linea([(5.4, -5.6, -3.4), (6.7, -2.6, -2.9), (6.9, .8, -2.3)], .55), .6)  # pómulo y arco
s = une(s, elip((0, -5.2, -5.2), (3.3, 3.2, 3.3)), 1.1); s = une(s, caps((0, -8.0, .3), (0, -8.7, -2.0), .8, .5), .7)      # maxilar y nariz
s = quita(s, elip((3.05, -9.2, -1.45), (2.15, 4.6, 1.85)), .55); s = quita(s, elip((2.6, -6.6, -1.5), (1.4, 3.4, 1.2)), .4)  # órbitas
s = une(s, elip((0, -2.6, -1.6), (5.4, 3.5, 3.2)), .5); s = une(s, linea([(.3, -8.0, .6), (.75, -8.2, -1.2), (1.75, -7.5, -3.6)], .72), .6)  # fondo y paredes de la nariz
s = quita(s, elip((.62, -8.9, -4.6), (.78, 2.7, 1.25)), .3); s = quita(s, elip((0, -9.1, -3.6), (.72, 2.4, 1.2)), .3); s = une(s, caps((0, -7.4, -3.2), (0, -7.7, -5.8), .16), .15)     # fosa nasal
s = quita(s, elip((4.9, -5.6, -6.6), (1.7, 2.6, 2.2)), .9)
arco = lambda t, z, r=(3.15, 3.7): (math.sin(t) * r[0], -4.6 - math.cos(t) * r[1], z)
s = une(s, linea([arco(t, -7.35) for t in np.linspace(0, 1.75, 9)], .62, .3), .7)
# Mandíbula, algo abierta
m = linea([(0, -7.7, -13.6), (1.9, -7.5, -13.7), (3.7, -5.2, -13.1), (5.2, -1.6, -11.6), (5.9, 1.4, -9.4)], 1.05, .8); 
for y0, y1, z1, g in ((1.5, .5, -3.0, .8), (.6, -.4, -4.6, .72), (-.5, -1.3, -4.9, .72), (-1.6, -2.2, -4.2, .66)): m = une(m, caps((5.6, y0, -10.2), (6.0, y1, z1), g), 1.1)   # rama, como una placa
m = une(m, caps((0, -8.2, -13.9), (1.3, -8.0, -14), .95), .6); m = une(m, linea([arco(t, -12.0, (2.95, 3.35)) for t in np.linspace(0, 1.75, 9)], .62, .3), .8)
s = np.minimum(s, m)
# Dientes: raíz, corona y separación; faltan dos
for fila, z0, z1, r in ((0, -7.5, -9.35, (3.15, 3.7)), (1, -11.9, -10.15, (2.95, 3.35))):
    for lado in (-1, 1):
        t = .14
        for i in range(7):
            an = (.27, .235, .25, .245, .25, .26, .2)[i]
            if (fila, lado, i) not in ((0, 1, 1), (1, -1, 4)):
                a = arco(t, z0, r); b = arco(t * .985, z1 + random.uniform(-.12, .12) - (.0 if i != 2 else .2 * (1 if fila == 0 else -1)), r); w = an * 1.75 - .14
                n = (math.sin(t), -math.cos(t)); q = (X * lado - a[0]) * -n[1] + (Y - a[1]) * n[0]; p = (X * lado - a[0]) * n[0] + (Y - a[1]) * n[1]; zc = (a[2] + b[2]) / 2; hz = abs(a[2] - b[2]) / 2
                f = np.clip((Z - a[2]) / (b[2] - a[2]), 0, 1); d = np.sqrt(np.maximum(np.abs(q) - w * (.6 + .4 * f), 0) ** 2 + np.maximum(np.abs(p) - (.2 + .012 * i ** 2), 0) ** 2 + np.maximum(np.abs(Z - zc) - hz, 0) ** 2) - .12
                s = une(s, d, .05)
            t += (an + (.27, .235, .25, .245, .25, .26, .2)[min(i + 1, 6)]) / 2
# Desgaste: grietas, agujero de bala y poros
def grieta(p, r):
    global s
    for a, b in zip(p, p[1:]): s = quita(s, caps(a, b, r, r, X), .08)
def sup(x, z):  # punto de la frente en (x, z)
    i = int((x - ax[0][0]) / H); k = int((z - ax[2][0]) / H); c = s0[i, :, k]; return (x, float(ax[1][np.argmax(c < 0)]), z)
s0 = s.copy(); grieta([sup(*q) for q in ((-3.6, 2.0), (-3.0, 3.2), (-3.4, 4.3), (-2.3, 5.5), (-2.6, 6.6), (-1.4, 7.8))], .17); grieta([sup(*q) for q in ((-3.4, 4.3), (-4.4, 5.0), (-4.7, 6.0))], .13); grieta([sup(*q) for q in ((2.6, 5.4), (3.3, 6.3), (3.0, 7.3))], .12); grieta([sup(*q) for q in ((2.6, 5.4), (1.7, 4.8), (1.5, 3.9))], .11)
q = sup(2.6, 5.4); s = np.maximum(s, -(np.sqrt((X - q[0]) ** 2 + (Y - q[1]) ** 2 + (Z - q[2]) ** 2) - .75))
s += .05 * np.sin(X * 1.7 + 2 * np.sin(Z * .9)) * np.sin(Y * 1.9) * np.sin(Z * 1.6)
v, c, _, _ = measure.marching_cubes(s, 0, spacing=(H,) * 3); v += [a[0] for a in ax]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def malla(n, v, c): me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], c[:, ::-1].tolist()); me.validate(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
alta = malla('alta', v / 100, c); alta.data.polygons.foreach_set('use_smooth', [True] * len(alta.data.polygons)); bpy.context.view_layer.objects.active = alta; alta.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
x = alta.modifiers.new('s', 'SMOOTH'); x.factor = .5; x.iterations = 2; bpy.ops.object.modifier_apply(modifier='s')
baja = alta.copy(); baja.data = alta.data.copy(); baja.name = baja.data.name = 'calavera'; sc.collection.objects.link(baja)
bpy.ops.object.select_all(action='DESELECT'); baja.select_set(True); bpy.context.view_layer.objects.active = baja
x = baja.modifiers.new('d', 'DECIMATE'); x.ratio = 3600 / len(baja.data.polygons); bpy.ops.object.modifier_apply(modifier='d')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.012); bpy.ops.object.mode_set(mode='OBJECT')
# Hueso viejo: claro en lo que sobresale, mugre en los huecos y pintura roja de la secta cruzando los ojos
M = bpy.data.materials.new('hueso_alto'); M.use_nodes = True; t = M.node_tree; N = t.nodes.new; L = t.links.new
ao = N('ShaderNodeAmbientOcclusion'); ao.samples = 16; ao.inputs['Distance'].default_value = .03; ra = N('ShaderNodeValToRGB'); e = ra.color_ramp.elements; e[0].position = .3; e[0].color = (.018, .009, .005, 1); e[1].position = 1; e[1].color = (.60, .47, .30, 1); k = e.new(.72); k.color = (.24, .14, .07, 1)
L(ao.outputs['AO'], ra.inputs[0]); g = N('ShaderNodeNewGeometry'); no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 55; no.inputs['Detail'].default_value = 8; L(g.outputs['Position'], no.inputs['Vector'])
rr = N('ShaderNodeValToRGB'); rr.color_ramp.elements[0].position = .32; rr.color_ramp.elements[0].color = (.5, .4, .3, 1); rr.color_ramp.elements[1].position = .62; rr.color_ramp.elements[1].color = (1, 1, 1, 1); L(no.outputs[0], rr.inputs[0])
mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L(ra.outputs[0], mx.inputs[6]); L(rr.outputs[0], mx.inputs[7])
sp = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sp.inputs[0])
def op(o, a, b): n = N('ShaderNodeMath'); n.operation = o; [L(q, n.inputs[i]) if hasattr(q, 'links') else setattr(n.inputs[i], 'default_value', q) for i, q in enumerate((a, b))]; return n.outputs[0]
n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 130; L(g.outputs['Position'], n2.inputs['Vector'])
banda = op('SUBTRACT', .021, op('ABSOLUTE', op('ADD', sp.outputs[2], .012), 0)); banda = op('ADD', banda, op('MULTIPLY', op('SUBTRACT', n2.outputs[0], .5), .05)); banda = op('MULTIPLY', op('GREATER_THAN', banda, 0), op('LESS_THAN', sp.outputs[1], -.01))
mr = N('ShaderNodeMix'); mr.data_type = 'RGBA'; L(op('MULTIPLY', banda, .82), mr.inputs[0]); L(mx.outputs[2], mr.inputs[6]); mr.inputs[7].default_value = (.16, .012, .006, 1); em = N('ShaderNodeEmission'); L(mr.outputs[2], em.inputs[0]); L(em.outputs[0], t.nodes['Material Output'].inputs[0]); alta.data.materials.append(M)
B = bpy.data.materials.new('calavera'); B.use_nodes = True; b = B.node_tree; bs = b.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = .8; baja.data.materials.append(B); I = {}
for n in ('dif', 'nor'):
    I[n] = i = b.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.new('calavera_' + n, 1024, 1024)
    if n == 'nor': i.image.colorspace_settings.name = 'Non-Color'
sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = .006; sc.render.bake.margin = 6; alta.select_set(True); baja.select_set(True); bpy.context.view_layer.objects.active = baja
for n, tipo in (('dif', 'EMIT'), ('nor', 'NORMAL')): b.nodes.active = I[n]; bpy.ops.object.bake(type=tipo)
b.links.new(I['dif'].outputs[0], bs.inputs['Base Color']); nm = b.nodes.new('ShaderNodeNormalMap'); b.links.new(I['nor'].outputs[0], nm.inputs['Color']); b.links.new(nm.outputs[0], bs.inputs['Normal'])
for i in I.values(): i.image.scale(512, 512); i.image.pack()
bpy.data.objects.remove(alta); bpy.data.materials.remove(M); bpy.ops.wm.save_as_mainfile(filepath=SAL)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .42, .45, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
l = bpy.data.lights.new('l', 'SUN'); l.energy = 4; q = bpy.data.objects.new('l', l); q.rotation_euler = (.9, 0, -.7); sc.collection.objects.link(q)
for i, g in enumerate((.6, 1.45)): o = baja.copy(); o.location.x = .23 * (i + 1); o.rotation_euler.z = g; sc.collection.objects.link(o)
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = .72; q = bpy.data.objects.new('c', c); q.location = (.23, -2, -.02); q.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(q); sc.camera = q; sc.render.resolution_x = 1400; sc.render.resolution_y = 560; sc.cycles.samples = 16; sc.render.filepath = VISTA; bpy.ops.render.render(write_still=True); print('OK', len(baja.data.polygons))
