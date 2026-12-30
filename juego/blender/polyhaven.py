"""Aligera modelos escaneados de Poly Haven (CC0) para móvil.
Uso: python polyhaven.py carpeta_modelos salida.glb   (carpeta_modelos/<id>/<id>.gltf, versión 1k)"""
import bpy, sys, math
from mathutils import Vector as V, Matrix
DIR, SAL = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
R = lambda g, e: Matrix.Rotation(math.radians(g), 4, e)
hechos = []


def trae(ident, partes=None):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{DIR}/{ident}/{ident}.gltf'); bpy.context.view_layer.update()
    nu = [o for o in bpy.data.objects if o not in antes]; ms = [o for o in nu if o.type == 'MESH' and (partes is None or any(p in o.name for p in partes))]
    for o in ms:
        mw = o.matrix_world.copy(); o.data = o.data.copy()
        if o.data.shape_keys: o.shape_key_clear()
        o.parent = None; o.data.transform(mw); o.matrix_world = Matrix()
    for o in nu:
        if o not in ms: bpy.data.objects.remove(o)
    return une(ms)


def une(ms):
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    return ms[0]


def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)


def pieza(nombre, o, n, lado=512, M=None, suelda=True):
    """Reduce a n triángulos, texturas a `lado` y aplica la colocación M."""
    bpy.context.view_layer.objects.active = o
    if suelda: w = o.modifiers.new('w', 'WELD'); w.merge_threshold = .0002; bpy.ops.object.modifier_apply(modifier='w')
    if tris(o) > n: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = n / tris(o); bpy.ops.object.modifier_apply(modifier='d')
    if M: o.data.transform(M)
    for p in o.data.polygons: p.use_smooth = True
    for m in o.data.materials:
        t = m.node_tree; b = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED')
        for k in ('Roughness', 'Metallic'):          # el mapa de rugosidad no compensa su peso en el móvil
            for l in list(b.inputs[k].links): t.links.remove(l)
        b.inputs['Metallic'].default_value = 0
        b.inputs['Roughness'].default_value = .85
        for x in t.nodes:
            if x.type == 'TEX_IMAGE' and x.image and x.image.size[0] > lado and (x.outputs[0].is_linked): x.image.scale(lado, lado)
    o.name = nombre; o.data.name = nombre; hechos.append(o); print('##', nombre, tris(o)); return o


def copia(o, M): c = o.copy(); c.data = o.data.copy(); c.data.transform(M); bpy.context.scene.collection.objects.link(c); return c


# Armas: empuñadura en el origen, cañón hacia -Y
o = trae('service_pistol', ['pistol_a', 'slide_a', 'trigger_a', 'hammer_a']); c = [v.co for v in o.data.vertices]; z0 = min(p.z for p in c); print('pistola', [(min(p[k] for p in c), max(p[k] for p in c)) for k in range(3)])
pieza('arma_pistola', o, 2400, 512, R(-90, 'Z') @ Matrix.Translation((.045, 0, -z0 - .062)))
# Campamento
pieza('barril_explosivo', trae('Barrel_01'), 700); pieza('barril_azul', trae('Barrel_02'), 600); pieza('barril', trae('barrel_03'), 600)
o = trae('barrel_stove'); pieza('hoguera', o, 1300)
o = trae('old_tyre'); pieza('n0', o, 420, 512, R(90, 'X') @ Matrix.Scale(1.12, 4)); hechos.pop()
l = [copia(o, Matrix.Translation(q) @ R(g, 'Z') @ R(i, 'X')) for q, g, i in (((0, 0, .09), 0, 0), ((.03, .02, .27), 40, 3), ((-.02, .04, .45), 80, -3), ((.7, .1, .09), 20, 0), ((.66, .14, .27), 130, 4), ((.32, -.62, .24), 60, 62))]
bpy.data.objects.remove(o); o = une(l); o.name = o.data.name = 'neumaticos'; hechos.append(o)
pieza('barrera', trae('concrete_road_barrier'), 900, 512, Matrix.Diagonal((1.4, 1, 1.08, 1)))
pieza('caja_madera', trae('wooden_crate_02'), 1100, 512, R(90, 'Z') @ Matrix.Scale(1.05, 4))
pieza('caja_municion', trae('ammo_box'), 900, 256, R(90, 'Z') @ Matrix.Scale(1.8, 4))
pieza('botiquin', trae('medical_box'), 800, 256); pieza('bidon', trae('metal_jerrycan_green'), 900, 256)
pieza('cajon_militar', trae('old_military_crate'), 1800); pieza('generador', trae('portable_generator'), 2200); pieza('bombona', trae('propane_tank'), 700, 256); pieza('sofa', trae('sofa_02'), 1100, 256); pieza('basura', trae('trashbag'), 600, 256)
o = trae('rusted_wheel_rim_01'); pieza('llanta', o, 700, 256, Matrix.Translation((0, 0, .08)) @ R(90, 'X'))
# Rocas y plantas
# Los cantiles escaneados son una cáscara abierta por detrás: se juntan varias copias, se envuelven
# en un bulto cerrado (el punto más lejano en cada dirección) y se hornea encima el color y el relieve del escaneo.
def cierra(nombre, ident, n, giros, fondo, lado=1024):
    import bmesh, numpy as np
    from mathutils.bvhtree import BVHTree
    o = trae(ident); c = [v.co for v in o.data.vertices]; cx = (min(p.x for p in c) + max(p.x for p in c)) / 2; y1 = max(p.y for p in c)
    pieza(nombre, o, 60000, 1024, Matrix.Translation((-cx, fondo - y1, 0)), False); hechos.pop()
    l = [copia(o, R(g, 'Z')) for g in giros]; bpy.data.objects.remove(o); o = une(l); o.name = 'fuente'
    b = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); alto = max(v.co.z for v in o.data.vertices); c0 = V((0, 0, alto * .3)); N, K = 112, 56; rad = np.full((K, N), np.nan)
    for k in range(K):
        el = math.radians(-62 + 151 * k / (K - 1))
        for i in range(N):
            a = i * math.tau / N; d = V((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); h = b.ray_cast(c0 + d * 60, -d, 60)
            if h[0]: rad[k, i] = (h[0] - c0).length
    med = np.nanmedian(rad, axis=1); med[np.isnan(med)] = np.nanmedian(rad)
    for _ in range(40):                                                # donde no hay roca, se continúa la de al lado
        hu = np.isnan(rad)
        if not hu.any(): break
        v = np.stack([np.roll(rad, 1, 1), np.roll(rad, -1, 1), np.vstack([rad[:1], rad[:-1]]), np.vstack([rad[1:], rad[-1:]])]); ok = ~np.isnan(v); m = np.where(ok, v, 0).sum(0) / np.maximum(ok.sum(0), 1); rad = np.where(hu & (ok.sum(0) > 0), m, rad)
    p = np.stack([np.roll(rad, s, 1) for s in (-1, 0, 1)] + [np.vstack([rad[:1], rad[:-1]]), np.vstack([rad[1:], rad[-1:]])]); rad = np.where(np.abs(rad - np.median(p, 0)) > .5, np.median(p, 0), rad)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); vs = []
    for k in range(K):
        el = math.radians(-62 + 151 * k / (K - 1)); vs.append([bm.verts.new(c0 + V((math.cos(i * math.tau / N) * math.cos(el), math.sin(i * math.tau / N) * math.cos(el), math.sin(el))) * rad[k, i]) for i in range(N)])
    for k in range(K - 1):
        for i in range(N):
            f = bm.faces.new((vs[k][i], vs[k][(i + 1) % N], vs[k + 1][(i + 1) % N], vs[k + 1][i])); f.smooth = True
            for l_, (u, w) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): l_[uv].uv = (u / N, .01 + .98 * w / (K - 1))
    for k, gira in ((0, -1), (K - 1, 1)): f = bm.faces.new(vs[k][::gira]); [setattr(l_[uv], 'uv', (.5, .003 if k == 0 else .997)) for l_ in f.loops]
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); q = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(q)
    bpy.context.view_layer.objects.active = q; d = q.modifiers.new('d', 'DECIMATE'); d.ratio = n / tris(q); bpy.ops.object.modifier_apply(modifier='d')
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; bs = t.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = .9; me.materials.append(m); e = bpy.context.scene; e.render.engine = 'CYCLES'; e.cycles.samples = 1; e.render.bake.use_selected_to_active = True; e.render.bake.cage_extrusion = .5; e.render.bake.max_ray_distance = 1.6; e.render.bake.use_pass_direct = e.render.bake.use_pass_indirect = False
    ims = []
    for tipo in ('DIFFUSE', 'NORMAL'):
        im = bpy.data.images.new(f'{nombre}_{tipo[:3].lower()}', lado, lado // 2); im.generated_color = (.3, .17, .1, 1) if tipo == 'DIFFUSE' else (.5, .5, 1, 1)
        if tipo == 'NORMAL': im.colorspace_settings.name = 'Non-Color'
        x = t.nodes.new('ShaderNodeTexImage'); x.image = im; t.nodes.active = x; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); q.select_set(True); bpy.context.view_layer.objects.active = q
        e.render.bake.use_clear = False; bpy.ops.object.bake(type=tipo, margin=8); im.pack(); ims.append(x)
    t.links.new(ims[0].outputs[0], bs.inputs['Base Color']); nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(ims[1].outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], bs.inputs['Normal'])
    bpy.data.objects.remove(o); hechos.append(q); print('##', nombre, tris(q), 'cerrado')
cierra('cantil_a', 'namaqualand_cliff_01', 3000, (0, 120, 240), 1.2); cierra('cantil_b', 'namaqualand_cliff_02', 3600, (0, 180), 1.6)
pieza('roca_a', trae('namaqualand_boulder_02'), 1300, 512); pieza('roca_b', trae('namaqualand_boulder_03'), 800, 512); pieza('roca_c', trae('namaqualand_boulder_05'), 500, 512)
pieza('arbol_seco', trae('dead_quiver_trunk'), 700, 256, Matrix.Scale(1.6, 4)); pieza('tronco', trae('dead_tree_trunk'), 700, 256)
pieza('aloe', trae('quiver_tree_02'), 5200, 512, Matrix.Scale(2.1, 4), False)
def tapa(o):
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); b.to_mesh(o.data); b.free()
tapa(next(o for o in hechos if o.name == 'roca_a'))
for o in list(bpy.data.objects):
    if o not in hechos: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=84, export_yup=True, export_animations=False)
print('OK', len(hechos), sum(tris(o) for o in hechos))
