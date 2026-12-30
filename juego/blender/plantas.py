"""Hornea plantas escaneadas de Poly Haven (CC0) en un atlas de vistas para el monte. Uso: python plantas.py carpeta_modelos salida.png
Celdas de 512 px, 4 x 2: pino por dos lados, árbol por dos lados, lentisco por dos lados, mata redonda (la copa del árbol) y mata espesa."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V
MOD, SAL = sys.argv[1:3]
# modelo, giro, parte de abajo que se corta, copias juntas
L = [('pine_sapling_small', 0, 0, 1), ('pine_sapling_small', 90, 0, 1), ('island_tree_02', 0, 0, 1), ('island_tree_02', 90, 0, 1), ('searsia_lucida', 0, 0, 1), ('searsia_lucida', 90, 0, 1), ('island_tree_02', 40, .52, 1), ('searsia_lucida', 0, .38, 4)]
N = 512; hoja = np.zeros((2 * N, 4 * N, 4), 'f4'); med = {}
for k, (q, giro, corte, copias) in enumerate(L):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=f'{MOD}/{q}/{q}.gltf'); ob = [o for o in bpy.data.objects if o.type == 'MESH']
    # algunos escaneos traen varias variantes una al lado de otra: se queda la mayor
    raiz = {}
    for o in ob:
        import re; raiz.setdefault(re.sub(r'(_LOD\d|\.\d+)$', '', o.name), []).append(o)
    if len(raiz) > 1 and len(ob) > 1:
        g = max(ob, key=lambda o: o.dimensions.x * o.dimensions.z + o.dimensions.z ** 2); c = g.matrix_world.translation
        for o in ob:
            if (o.matrix_world.translation - c).length > .05 and o is not g: o.hide_render = True
        ob = [o for o in ob if not o.hide_render]
    padre = bpy.data.objects.new('p', None); sc.collection.objects.link(padre)
    for o in ob: m = o.matrix_world.copy(); o.parent = padre; o.matrix_world = m
    padre.rotation_euler = (0, 0, math.radians(giro))
    for i in range(1, copias):
        q2 = bpy.data.objects.new('p', None); sc.collection.objects.link(q2); q2.rotation_euler = (0, 0, 2.4 * i); q2.location = ((-1) ** i * .32, (i % 3 - 1) * .3, 0); q2.scale = (.8 + .1 * i,) * 3
        for o in list(ob)[:len(padre.children)]: d = o.copy(); sc.collection.objects.link(d); d.parent = q2; ob.append(d)
    bpy.context.view_layer.update()
    P = np.array([o.matrix_world @ V(b) for o in ob for b in o.bound_box]); lo, hi = P.min(0), P.max(0); lo[2] += corte * (hi[2] - lo[2]); c = (lo + hi) / 2; t = max(hi[0] - lo[0], hi[2] - lo[2]) * (.66 if corte else 1.03)
    med[k] = [round(float(x), 2) for x in hi - lo]
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; cam.data.ortho_scale = t; cam.location = (c[0], lo[1] - 20, lo[2] + t / 2); cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.clip_end = 200; sc.camera = cam
    s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 3.4; s.data.angle = .4; s.rotation_euler = (.7, .35, 0); sc.collection.objects.link(s)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.35
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 4; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = N; sc.view_settings.view_transform = 'Standard'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
    f = f'{os.path.dirname(os.path.abspath(SAL))}/_{q}{k}.png'; sc.render.filepath = f; sc.render.image_settings.color_mode = 'RGBA'; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); a = np.array(im.pixels[:], 'f4').reshape(N, N, 4)
    # el color sangra hacia fuera del recorte: sin halos claros al reducir
    for _ in range(12):
        m = a[..., 3:] > .3; s4 = sum(np.roll(np.where(m, a[..., :3], 0), d, x) for d in (1, -1) for x in (0, 1)); n4 = sum(np.roll(m, d, x) for d in (1, -1) for x in (0, 1)); a[..., :3] = np.where(m, a[..., :3], np.where(n4 > 0, s4 / np.maximum(n4, 1), a[..., :3])); a[..., 3] = np.where((~m[..., 0]) & (n4[..., 0] > 0) & (a[..., 3] < .02), .301 * 0 + a[..., 3], a[..., 3])
    r = 1 - k // 4; hoja[r * N:(r + 1) * N, (k % 4) * N:(k % 4 + 1) * N] = a; os.remove(f); print(q, med[k], flush=True)
im = bpy.data.images.new('h', 4 * N, 2 * N, alpha=True); im.pixels = hoja.ravel(); im.filepath_raw = SAL; im.file_format = 'PNG'; im.save(); print('OK', med)
