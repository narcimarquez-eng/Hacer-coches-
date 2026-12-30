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
# Los cantiles escaneados solo tienen cara delantera (-Y): se cierran juntando varias copias de espaldas
def cierra(nombre, ident, n, giros, fondo):
    o = trae(ident); c = [v.co for v in o.data.vertices]; cx = (min(p.x for p in c) + max(p.x for p in c)) / 2; y1 = max(p.y for p in c)
    pieza(nombre, o, n, 1024, Matrix.Translation((-cx, fondo - y1, 0))); hechos.pop()
    l = [copia(o, R(g, 'Z')) for g in giros]; bpy.data.objects.remove(o); o = une(l); o.name = o.data.name = nombre; hechos.append(o)
cierra('cantil_a', 'namaqualand_cliff_01', 1700, (0, 120, 240), 1.2); cierra('cantil_b', 'namaqualand_cliff_02', 3000, (0, 180), 1.6)
pieza('roca_a', trae('namaqualand_boulder_02'), 1300, 512); pieza('roca_b', trae('namaqualand_boulder_03'), 800, 512); pieza('roca_c', trae('namaqualand_boulder_05'), 500, 512)
pieza('arbol_seco', trae('dead_quiver_trunk'), 700, 256, Matrix.Scale(1.6, 4)); pieza('tronco', trae('dead_tree_trunk'), 700, 256)
pieza('aloe', trae('quiver_tree_02'), 5200, 512, Matrix.Scale(2.1, 4), False)
for o in list(bpy.data.objects):
    if o not in hechos: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=84, export_yup=True, export_animations=False)
print('OK', len(hechos), sum(tris(o) for o in hechos))
