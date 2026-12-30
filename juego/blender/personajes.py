"""Prepara para Godot los personajes sacados de Armaduras-glb.
Uso: python personajes.py entrada.glb salida.glb tipo triangulos lado_textura
     python personajes.py anim UAL1.glb UAL2.glb personaje.glb salida.glb
- Un esqueleto común de 24 huesos (todos los personajes comparten animaciones).
- Cadera, columna y pecho separados: el estudio los exporta en un solo hueso.
- Texturas horneadas en un atlas, triángulos reducidos y equipo de kamikaze modelado encima."""
import bpy, sys, math, random
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import bmesh

HUESOS = [('Caderas', None), ('Columna', 'Caderas'), ('Pecho', 'Columna'), ('Cuello', 'Pecho'), ('Cabeza', 'Cuello')]
for l in 'LR':
    HUESOS += [('Hombro_' + l, 'Pecho'), ('Brazo_' + l, 'Hombro_' + l), ('Antebrazo_' + l, 'Brazo_' + l), ('Mano_' + l, 'Antebrazo_' + l),
               ('Dedos_' + l, 'Mano_' + l), ('Puntas_' + l, 'Dedos_' + l), ('Pulgar_' + l, 'Mano_' + l),
               ('Muslo_' + l, 'Caderas'), ('Pierna_' + l, 'Muslo_' + l), ('Pie_' + l, 'Pierna_' + l)]
ORIGEN = {'Cuello': 'Neck', 'Cabeza': 'Head'}
for l in 'LR':
    ORIGEN.update({'Brazo_' + l: 'UpperArm_' + l, 'Antebrazo_' + l: 'Forearm_' + l, 'Mano_' + l: 'Wrist_' + l, 'Dedos_' + l: f'Hand_{l}_Finger2', 'Puntas_' + l: f'Hand_{l}_Finger2_Mid',
                   'Pulgar_' + l: f'Hand_{l}_Thumb', 'Muslo_' + l: 'Thigh_' + l, 'Pierna_' + l: 'Shin_' + l, 'Pie_' + l: 'Ankle_' + l})


def hueso_de(n):
    """Hueso nuevo para un grupo de vértices del estudio."""
    for a, b in ORIGEN.items():
        if n == b: return a
    if n.startswith('Hand_'):
        l = n[5]
        return ('Pulgar_' if 'Thumb' in n else 'Puntas_' if ('Mid' in n or 'Distal' in n) else 'Dedos_') + l
    return {'Torso': 'TRONCO'}.get(n, 'TRONCO')


def esqueleto(pos):
    d = bpy.data.armatures.new('Esqueleto'); o = bpy.data.objects.new('Esqueleto', d); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
    for n, p in HUESOS:
        b = d.edit_bones.new(n); b.head = pos[n]; b.tail = pos[n] + V((0, 0, .06)); b.roll = 0
        if p: b.parent = d.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return o


def suave(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def material(nombre, color, metal=0, rug=.7, emite=0):
    m = bpy.data.materials.get(nombre)
    if not m:
        m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in color], 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rug
    return m


class Equipo:
    """Piezas rígidas: cada una va pegada a un hueso."""
    def __init__(s, bvh, tronco): s.bvh = bvh; s.tronco = tronco; s.obs = []
    def pieza(s, bm, mat, hueso):
        me = bpy.data.meshes.new('equipo'); bm.normal_update(); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        o = bpy.data.objects.new('Equipo', me); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name=hueso); g.add(range(len(me.vertices)), 1, 'REPLACE'); s.obs.append(o); return o
    def cil(s, a, b, r, mat, hueso, n=8, r2=None):
        a, b = V(a), V(b); bm = bmesh.new(); d = b - a
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
        bm.transform(Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return s.pieza(bm, mat, hueso)
    def caja(s, c, t, mat, hueso, rot=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.transform(Matrix.Translation(c) @ (rot or Matrix()).to_4x4() @ Matrix.Diagonal((*t, 1))); return s.pieza(bm, mat, hueso)
    def bola(s, c, t, mat, hueso, n=10, rot=None):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(5, n // 2 + 1), radius=1); bm.transform(Matrix.Translation(c) @ (rot or Matrix()).to_4x4() @ Matrix.Diagonal((*t, 1))); return s.pieza(bm, mat, hueso)
    def aro(s, c, R, r, mat, hueso, eje, n=14, k=6, esc=(1, 1, 1)):
        bm = bmesh.new(); vs = [[bm.verts.new((math.cos(i * math.tau / n) * (R + r * math.cos(j * math.tau / k)), math.sin(i * math.tau / n) * (R + r * math.cos(j * math.tau / k)), r * 1.5 * math.sin(j * math.tau / k))) for j in range(k)] for i in range(n)]
        for i in range(n):
            for j in range(k): bm.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % k], vs[i][(j + 1) % k]))
        bm.transform(Matrix.Translation(c) @ V(eje).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((*esc, 1))); return s.pieza(bm, mat, hueso)
    def toca(s, ang, z, centro):
        """Punto y normal de la ropa mirando hacia el eje del cuerpo desde el ángulo ang (0 = de frente)."""
        d = V((math.sin(ang), -math.cos(ang), 0)); p, n, _, _ = s.tronco.ray_cast(V((centro.x, centro.y, z)) + d * .6, -d, .7)
        return (p, d) if p else (V((centro.x, centro.y, z)) + d * .16, d)
    def cinta(s, puntos, ancho, grueso, mat, hueso, cerrada=False):
        n = len(puntos)
        for i in range(n if cerrada else n - 1):
            a, b = puntos[i], puntos[(i + 1) % n]; d = b[0] - a[0]
            if d.length < .004: continue
            nor = ((a[1] + b[1]) / 2).normalized(); z = d.normalized(); x = nor.cross(z).normalized(); y = z.cross(x)
            s.caja((a[0] + b[0]) / 2 + nor * grueso * .4, (ancho, grueso, d.length * 1.12), mat, hueso, Matrix((x, y, z)).transposed())


def kamikaze(e, pos, tipo):
    rojo = material('eq_dinamita', (.46, .1, .07), rug=.8); cuero = material('eq_cuero', (.16, .11, .08), rug=.85); metal = material('eq_metal', (.42, .38, .34), .6, .55)
    oxido = material('eq_oxido', (.42, .22, .12), .3, .85); goma = material('eq_goma', (.075, .07, .068), rug=.9); cristal = material('eq_cristal', (.75, .42, .08), rug=.15); hueso = material('eq_hueso', (.78, .72, .58), rug=.8); cable = material('eq_cable', (.75, .62, .1), rug=.6)
    c, ch = pos['Columna'], pos['Pecho']; zc = pos['Caderas'].z; zp = ch.z; cab = pos['Cabeza']
    # Chaleco: cinturón de cartuchos con temporizador
    alto = zc + (zp - zc) * .62
    aro = [e.toca(i * math.tau / 20, alto, ch) for i in range(20)]
    e.cinta(aro, .055, .014, cuero, 'Columna', True)
    k = 5 if tipo != 'jefe' else 7
    for i in range(-k, k + 1):
        if i == 0: continue
        a = i * .24; p, d = e.toca(a, alto, ch); p = p + d * .026
        e.cil(p - V((0, 0, .075)), p + V((0, 0, .075)), .019, rojo, 'Columna', 8); e.cil(p + V((0, 0, .075)), p + V((0, 0, .083)), .008, cable, 'Columna', 5)
    p, d = e.toca(0, alto, ch); e.caja(p + d * .03, (.085, .04, .07), metal, 'Columna'); e.caja(p + d * .052, (.06, .006, .028), cristal, 'Columna')
    for s in (-1, 1):
        tir = []
        for f in range(7):
            q = f / 6; z = alto + q * (pos['Cuello'].z - .045 - alto); tir.append(e.toca(s * (.55 - .1 * q), z, ch))
        e.cinta(tir, .04, .012, cuero, 'Pecho')
    # Cabeza: medidas desde la malla
    ojos = pos['Ojos'].z if 'Ojos' in pos else cab.z + .125
    frente = e.bvh.ray_cast(V((cab.x, cab.y - .6, ojos - .012)), V((0, 1, 0)), .7)[0]
    fy = frente.y if frente else cab.y - .1; cx = cab.x
    nariz = min((h.y for h in (e.bvh.ray_cast(V((cx + dx, cab.y - .6, ojos - k * .004)), V((0, 1, 0)), .8)[0] for k in range(5, 20) for dx in (-.012, -.006, 0, .006, .012)) if h), default=fy); fm = nariz - .006; print('nariz', cab, pos.get('Ojos'), fy, nariz)
    if tipo in ('mecha1', 'jefe'):          # máscara antigás
        e.bola(V((cx, fm + .046, ojos - .052)), (.074, .066, .082), goma if tipo == 'mecha1' else oxido, 'Cabeza', 14)
        for s in (-1, 1):
            e.cil((cx + s * .034, fy - .006, ojos - .003), (cx + s * .037, fy - .03, ojos - .003), .027, metal, 'Cabeza', 12); e.cil((cx + s * .037, fy - .03, ojos - .003), (cx + s * .037, fy - .033, ojos - .003), .022, cristal, 'Cabeza', 12)
            if tipo == 'mecha1': e.cil((cx + s * .03, fm + .005, ojos - .085), (cx + s * .078, fm - .025, ojos - .102), .028, metal, 'Cabeza', 10)
        if tipo == 'jefe':                    # rejilla de colmillos
            for i in range(-3, 4): e.cil((cx + i * .014, fm - .02 + abs(i) * .004, ojos - .062), (cx + i * .013, fm - .018 + abs(i) * .004, ojos - .105), .007, hueso, 'Cabeza', 5, .002)
        else: e.cil((cx, fm - .005, ojos - .08), (cx, fm - .042, ojos - .095), .024, metal, 'Cabeza', 10)
    else:                                     # gafas de soldador (y pañuelo en la tercera)
        for s in (-1, 1):
            e.cil((cx + s * .034, fy + .012, ojos), (cx + s * .038, fy - .022, ojos), .028, cuero if tipo == 'mecha2' else metal, 'Cabeza', 12); e.cil((cx + s * .038, fy - .022, ojos), (cx + s * .038, fy - .025, ojos), .022, cristal, 'Cabeza', 12)
        if tipo == 'mecha3': e.bola(V((cx, fm + .062, ojos - .078)), (.078, .084, .06), material('eq_panuelo', (.24, .1, .08), rug=.95), 'Cabeza', 12)
    # Hombreras de neumático y pinchos
    for l, s in (('L', 1), ('R', -1)):
        if tipo == 'mecha3' and l == 'L': continue
        h = pos['Brazo_' + l]; eje = V((s * .75, 0, .66)); 
        if tipo in ('mecha2', 'mecha3', 'jefe'):
            q = h + V((s * .035, 0, .03)); e.aro(q, .075, .03, goma, 'Hombro_' + l, eje, 14, 6)
            for i in range(5 if tipo == 'jefe' else 3):
                a = (i - (2 if tipo == 'jefe' else 1)) * .55; d = (V((s * .55, math.sin(a) * .8, .75))).normalized(); e.cil(q + d * .03, q + d * (.17 if tipo == 'jefe' else .13), .015, metal if tipo != 'jefe' else hueso, 'Hombro_' + l, 6, .001)
        else: e.caja(h + V((s * .02, 0, .055)), (.13, .17, .02), oxido, 'Hombro_' + l, Matrix.Rotation(s * .5, 3, 'Y'))


def lider(e, pos):
    """Grinyolo once años después: lleva puesto el satélite que le cayó encima."""
    metal = material('eq_metal', (.42, .38, .34), .6, .55); oxido = material('eq_oxido', (.42, .22, .12), .3, .85); cuero = material('eq_cuero', (.16, .11, .08), rug=.85)
    celda = material('eq_celda', (.05, .09, .26), .3, .25); oro = material('eq_oro_foil', (.80, .56, .16), .7, .35); hueso = material('eq_hueso', (.78, .72, .58), rug=.8); rojo = material('eq_rojo', (.62, .10, .06), rug=.6)
    # La rodilla mala (derecha): bisagras, dos bandas y barras del satélite
    r, m, p = pos['Pierna_R'], pos['Muslo_R'], pos['Pie_R']
    ar, ab = r.lerp(m, .42), r.lerp(p, .42)
    for c, R, h in ((ar, .098, 'Muslo_R'), (r.lerp(m, .2), .088, 'Muslo_R'), (r.lerp(p, .2), .076, 'Pierna_R'), (ab, .072, 'Pierna_R')): e.aro(c, R, .015, metal, h, (m - p).normalized(), 16, 6, (1, 1.12, 1))
    for s in (-1, 1):
        q = r + V((s * .092, 0, 0)); e.cil(q - V((s * .012, 0, 0)), q + V((s * .022, 0, 0)), .046, oxido, 'Pierna_R', 14); e.cil(q + V((s * .02, 0, 0)), q + V((s * .032, 0, 0)), .018, oro, 'Pierna_R', 8)
        for dy in (-.018, .018):
            e.cil(q + V((s * .004, dy, 0)), V((ar.x + s * .108, ar.y + dy, ar.z)), .010, metal, 'Muslo_R', 6); e.cil(q + V((s * .004, dy, 0)), V((ab.x + s * .082, ab.y + dy, ab.z)), .010, metal, 'Pierna_R', 6)
    e.bola(r + V((0, -.074, .0)), (.062, .03, .07), rojo, 'Pierna_R', 12); e.cil(r + V((0, -.096, 0)), r + V((0, -.108, 0)), .024, oro, 'Pierna_R', 10)
    e.cil(r.lerp(m, .40) + V((-.10, .05, 0)), r.lerp(p, .38) + V((-.085, .05, 0)), .017, oro, 'Pierna_R', 8)      # amortiguador
    # Hombrera: trozo de panel solar con su bastidor
    h = pos['Brazo_L']; giro = Matrix.Rotation(.62, 3, 'Y') @ Matrix.Rotation(-.12, 3, 'X'); c = h + V((.055, 0, .075))
    e.caja(c, (.25, .30, .014), metal, 'Hombro_L', giro)
    for i in range(3):
        for j in range(4): e.caja(c + giro @ V(((i - 1) * .077, (j - 1.5) * .069, .009)), (.069, .061, .008), celda, 'Hombro_L', giro)
    for dy in (-.10, .02, .12): e.cil(c + giro @ V((.11, dy, 0)), c + giro @ V((.24 + abs(dy) * .3, dy * 1.2, .03)), .010, oxido, 'Hombro_L', 6, .002)
    # Manta dorada del satélite cruzada al pecho, y antena rota a la espalda
    ch = pos['Pecho']; tir = []
    for f in range(9):
        q = f / 8; tir.append(e.toca(.85 - 1.6 * q, pos['Cuello'].z - .06 - q * (pos['Cuello'].z - pos['Columna'].z - .02), ch))
    e.cinta(tir, .085, .012, oro, 'Pecho'); e.cinta([(a + b * .010, b) for a, b in tir], .022, .012, cuero, 'Pecho')
    pt, d = e.toca(math.pi, ch.z + .10, ch); a = pt + d * .03
    e.caja(a, (.20, .07, .24), metal, 'Pecho'); e.caja(a + d * .04, (.15, .012, .18), oro, 'Pecho')
    e.cil(a + V((.07, 0, .10)), a + V((.13, .03, .56)), .008, metal, 'Pecho', 6); e.cil(a + V((-.06, 0, .10)), a + V((-.07, .04, .36)), .008, metal, 'Pecho', 6)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=18, radius1=.13, radius2=.025, depth=.05)
    bm.transform(Matrix.Translation(a + V((-.07, .06, .38))) @ V((.3, -.9, -.4)).to_track_quat('Z', 'Y').to_matrix().to_4x4()); o = e.pieza(bm, metal, 'Pecho'); s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness = .006; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='g')
    for i in range(-3, 4):                    # collar de tornillos
        pt, d = e.toca(i * .16, pos['Cuello'].z - .07 - .012 * (9 - i * i) / 3, ch); e.cil(pt + d * .02, pt + d * .024 - V((0, 0, .045)), .007, hueso if i % 2 else metal, 'Pecho', 6, .003)


def quema(m):
    """Piel comida por el lago ácido: manchas rojas en media cara."""
    t = m.node_tree; pr = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not pr: return
    b = pr.inputs['Base Color']; co = t.nodes.new('ShaderNodeNewGeometry'); ru = t.nodes.new('ShaderNodeTexNoise'); ru.inputs['Scale'].default_value = 26; ru.inputs['Detail'].default_value = 6; t.links.new(co.outputs['Position'], ru.inputs['Vector'])
    se = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(co.outputs['Position'], se.inputs[0]); s = t.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = -4.5; t.links.new(se.outputs['X'], s.inputs[0]); t.links.new(ru.outputs['Fac'], s.inputs[2])
    ra = t.nodes.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].position = .50; ra.color_ramp.elements[1].position = .66; t.links.new(s.outputs[0], ra.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; t.links.new(ra.outputs[0], mx.inputs[0]); mx.inputs[7].default_value = (.74, .32, .25, 1) if 'Rostro' in m.name else (.84, .46, .38, 1)
    if b.is_linked: t.links.new(b.links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = b.default_value
    t.links.new(mx.outputs[2], b)


def prepara(ent, sal, tipo, tris, lado):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=ent); sc = bpy.context.scene
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    if arm.animation_data: arm.animation_data_clear()
    for b in arm.pose.bones: b.matrix_basis.identity()
    pos = {n: arm.matrix_world @ arm.data.bones[o].head_local for n, o in ORIGEN.items()}
    pos['Caderas'] = (pos['Muslo_L'] + pos['Muslo_R']) / 2 + V((0, 0, .03)); cu = pos['Cuello']; ca = pos['Caderas']
    pos['Columna'] = ca.lerp(cu, .28); pos['Pecho'] = ca.lerp(cu, .55)
    for l, s in (('L', 1), ('R', -1)): pos['Hombro_' + l] = V((pos['Brazo_' + l].x * .25, cu.y, pos['Brazo_' + l].z + .01))
    ms = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    fuera = [o for o in bpy.data.objects if o.type == 'MESH' and o not in ms]
    for o in ms:
        mw = o.matrix_world.copy(); o.modifiers.clear(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
        nom = [g.name for g in o.vertex_groups]; W = [[(nom[g.group], g.weight) for g in v.groups] for v in o.data.vertices]; o.vertex_groups.clear(); acum = {}
        for v, w in zip(o.data.vertices, W):
            for n, p in w:
                if p <= .001: continue
                h = hueso_de(n)
                if h == 'TRONCO':            # el tronco se reparte por altura en cadera, columna y pecho
                    a = suave((v.co.z - ca.z - .01) / (pos['Columna'].z - ca.z + .02)); b = suave((v.co.z - pos['Columna'].z) / (pos['Pecho'].z - pos['Columna'].z + .02)); rep = (('Caderas', 1 - a), ('Columna', a * (1 - b)), ('Pecho', a * b))
                    lad = 'L' if v.co.x > 0 else 'R'; x = abs(v.co.x) / max(.05, abs(pos['Brazo_L'].x)); hom = suave((x - .5) / .5) * suave((v.co.z - pos['Pecho'].z) / .12) * .6
                    rep = [(k, q * (1 - hom)) for k, q in rep] + [('Hombro_' + lad, hom)]
                else: rep = ((h, 1),)
                for k, q in rep:
                    if q > .001: acum.setdefault(k, {}); acum[k][v.index] = acum[k].get(v.index, 0) + p * q
        for k, d in acum.items():
            g = o.vertex_groups.new(name=k)
            for i, p in d.items(): g.add([i], p, 'REPLACE')
    for o in fuera: bpy.data.objects.remove(o)
    pelo = [o for o in ms if any(k in o.data.materials[0].name for k in ('Cabello', 'Pestanas', 'Barba'))]; cuerpo = [o for o in ms if o not in pelo]
    # La córnea es un velo transparente: al hornear taparía el iris. Las cuentas de la melena, lejos, parecen ruido
    for o in list(cuerpo):
        n = o.data.materials[0].name; pr = next((x for x in o.data.materials[0].node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if pr and not pr.inputs['Alpha'].is_linked and pr.inputs['Alpha'].default_value < .5 or tipo == 'narciso' and 'Oro' in n: cuerpo.remove(o); bpy.data.objects.remove(o)
    iris = [v.co for o in cuerpo if o.data.materials[0].name.startswith('Material_') and 100 < len(o.data.polygons) < 200 for v in o.data.vertices]
    if iris: pos['Ojos'] = sum(iris, V((0, 0, 0))) / len(iris)
    # El torso bajo la ropa no se ve
    for o in list(cuerpo):
        if any(k in o.data.materials[0].name for k in ('Piel_torso', 'Calzas_')): cuerpo.remove(o); bpy.data.objects.remove(o)
    bm = bmesh.new()
    for o in cuerpo: bm.from_mesh(o.data)
    bvh = BVHTree.FromBMesh(bm); bm.free(); bm = bmesh.new()
    for o in cuerpo:
        if 'Camisa' in o.data.materials[0].name: bm.from_mesh(o.data)
    eq = Equipo(bvh, BVHTree.FromBMesh(bm)); bm.free()
    if tipo.startswith('mecha') or tipo == 'jefe': kamikaze(eq, pos, tipo)
    if tipo == 'lider':
        lider(eq, pos)
        for o in cuerpo:                      # la gabardina, hecha jirones por encima de la rodilla
            if 'Falda' in o.data.materials[0].name:
                bm = bmesh.new(); bm.from_mesh(o.data); zr = pos['Pierna_R'].z
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < zr + .15 + .06 * math.sin(f.calc_center_median().x * 47) + .05 * math.sin(f.calc_center_median().y * 61 + 1)], context='FACES'); bm.to_mesh(o.data); bm.free()
        for m in {o.data.materials[0] for o in cuerpo}:
            if any(k in m.name for k in ('Rostro', 'Piel', 'Manos', 'Cuello')): quema(m)
    print('materiales', sorted({o.data.materials[0].name for o in cuerpo}))
    n_eq = sum(len(p.vertices) - 2 for o in eq.obs for p in o.data.polygons)
    def cuenta(l): return sum(len(p.vertices) - 2 for o in l for p in o.data.polygons)
    def reduce(o, r):
        if r >= .98: return
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = r; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    peso = {'Rostro': 2.2, 'Manos': 1.3, 'Bota': .6, 'Oro': .5}
    tot = sum(cuenta([o]) * next((v for k, v in peso.items() if k in o.data.materials[0].name), 1) for o in cuerpo); r = (tris - n_eq) * .8 / tot
    for o in cuerpo: reduce(o, r * next((v for k, v in peso.items() if k in o.data.materials[0].name), 1))
    rp = tris * .2 / max(1, cuenta(pelo))
    for o in pelo: reduce(o, rp)
    def une(l, n):
        bpy.ops.object.select_all(action='DESELECT')
        for o in l: o.select_set(True)
        bpy.context.view_layer.objects.active = l[0]; bpy.ops.object.join(); l[0].name = n; l[0].data.name = n; return l[0]
    # todas las piezas usan la misma capa de UV antes de unirse
    for o in cuerpo + eq.obs + pelo:
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers[0].name = 'UVMap'
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
    c = une(cuerpo + eq.obs, 'Cuerpo'); p = une(pelo, 'Pelo') if pelo else None
    hornea(c, tipo, lado)
    if p:
        for m in p.data.materials:
            for nd in m.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image and max(nd.image.size) > 256: nd.image.scale(min(256, nd.image.size[0]), min(256, nd.image.size[1]))
    bpy.data.objects.remove(arm); esq = esqueleto(pos)
    for o in [c] + ([p] if p else []):
        o.parent = esq; m = o.modifiers.new('Esqueleto', 'ARMATURE'); m.object = esq; bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
        if o is c:
            for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
    exporta(sal); print('OK', tipo, cuenta([c]), cuenta([p]) if p else 0)


def hornea(o, nombre, lado):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'; sc.render.bake.margin = 6; sc.render.bake.use_clear = True
    uv = o.data.uv_layers.new(name='atlas'); o.data.uv_layers.active = uv
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004, scale_to_bounds=False)
    # la cara ocupa más sitio en el atlas
    bpy.ops.object.mode_set(mode='OBJECT'); cara = [i for i, m in enumerate(o.data.materials) if m and 'Rostro' in m.name]
    capa = o.data.uv_layers['atlas'].data
    for pl in o.data.polygons:
        if pl.material_index in cara:
            for li in pl.loop_indices: capa[li].uv *= 2.1
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.004, rotate=True, scale=True); bpy.ops.object.mode_set(mode='OBJECT')
    im = {k: bpy.data.images.new(f'{nombre}_{k}', lado, lado, alpha=False) for k in ('color', 'normal')}; im['normal'].colorspace_settings.name = 'Non-Color'
    for m in {m for m in o.data.materials if m}:
        t = m.node_tree; pr = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        for uvn in [n for n in t.nodes if n.type == 'UVMAP']: uvn.uv_map = 'UVMap'
        for tx in [n for n in t.nodes if n.type == 'TEX_IMAGE']:
            if not tx.inputs['Vector'].is_linked: u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; t.links.new(u.outputs[0], tx.inputs['Vector'])
        for nm in [n for n in t.nodes if n.type == 'NORMAL_MAP']: nm.uv_map = 'UVMap'
        em = t.nodes.new('ShaderNodeEmission'); em.name = 'H_em'
        if pr:
            b = pr.inputs['Base Color']
            if b.is_linked: t.links.new(b.links[0].from_socket, em.inputs[0])
            else: em.inputs[0].default_value = b.default_value
        tg = t.nodes.new('ShaderNodeTexImage'); tg.name = 'H_dst'; t.nodes.active = tg
    for k, tipo in (('normal', 'NORMAL'), ('color', 'EMIT')):
        for m in {m for m in o.data.materials if m}:
            t = m.node_tree; t.nodes['H_dst'].image = im[k]; t.nodes.active = t.nodes['H_dst']
            if tipo == 'EMIT': t.links.new(t.nodes['H_em'].outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output).inputs[0])
        sc.cycles.samples = 4 if k == 'color' else 1; bpy.ops.object.bake(type=tipo)
    for i in im.values(): i.pack()
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .82
    a = t.nodes.new('ShaderNodeTexImage'); a.image = im['color']; t.links.new(a.outputs[0], b.inputs['Base Color'])
    a = t.nodes.new('ShaderNodeTexImage'); a.image = im['normal']; n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(a.outputs[0], n.inputs['Color']); t.links.new(n.outputs[0], b.inputs['Normal'])
    o.data.materials.clear(); o.data.materials.append(m)
    for pl in o.data.polygons: pl.material_index = 0
    o.data.uv_layers.remove(o.data.uv_layers['UVMap'])


def exporta(sal, anim=False):
    bpy.ops.export_scene.gltf(filepath=sal, export_format='GLB', export_animations=anim, export_image_format='JPEG', export_jpeg_quality=88, export_tangents=False, export_vertex_color='ACTIVE', export_yup=True, export_skins=True,
                              export_def_bones=False, export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True, export_rest_position_armature=True)


CLIPS = [(0, n) for n in ('Idle_Loop Walk_Loop Jog_Fwd_Loop Sprint_Loop Crouch_Idle_Loop Crouch_Fwd_Loop Pistol_Idle_Loop Pistol_Aim_Neutral Pistol_Shoot Pistol_Reload Hit_Chest Death01 Roll Driving_Loop Interact '
         'Idle_Talking_Loop Sitting_Idle_Loop Punch_Cross Fixing_Kneeling Dance_Loop Idle_Torch_Loop').split()] + [(1, n) for n in 'Idle_FoldArms_Loop OverhandThrow Sword_Regular_A Hit_Knockback Yes Idle_Rail_Call'.split()]
FUENTE = {'Caderas': 'hips', 'Columna': 'spine.002', 'Pecho': 'spine.003', 'Cuello': 'neck', 'Cabeza': 'head'}
DOS = {'hips': 'pelvis', 'neck': 'neck_01', 'head': 'Head', 'spine.002': 'spine_02', 'spine.003': 'spine_03'}
for l in 'LR':
    FUENTE.update({'Hombro_' + l: 'shoulder.' + l, 'Brazo_' + l: 'upper_arm.' + l, 'Antebrazo_' + l: 'forearm.' + l, 'Mano_' + l: 'hand.' + l, 'Dedos_' + l: 'f_middle.01.' + l, 'Puntas_' + l: 'f_middle.02.' + l, 'Pulgar_' + l: 'thumb.01.' + l,
                   'Muslo_' + l: 'thigh.' + l, 'Pierna_' + l: 'shin.' + l, 'Pie_' + l: 'foot.' + l})
    DOS.update({a + '.' + l: b + '_' + l.lower() for a, b in (('shoulder', 'clavicle'), ('upper_arm', 'upperarm'), ('forearm', 'lowerarm'), ('hand', 'hand'), ('thigh', 'thigh'), ('shin', 'calf'), ('foot', 'foot'), ('f_middle.01', 'middle_01'), ('f_middle.02', 'middle_02'), ('thumb.01', 'thumb_01'))})
SIGUE = {}
for l in 'LR': SIGUE.update({'Brazo_' + l: 'Antebrazo_' + l, 'Antebrazo_' + l: 'Mano_' + l, 'Mano_' + l: 'Dedos_' + l, 'Muslo_' + l: 'Pierna_' + l, 'Pierna_' + l: 'Pie_' + l})


def animaciones(u1, u2, per, sal):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=per); d = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); d.name = 'Esqueleto'
    for o in [o for o in bpy.data.objects if o is not d]: bpy.data.objects.remove(o)
    sc = bpy.context.scene; sc.render.fps = 30; f = []
    for u in (u1, u2):
        a = set(bpy.data.objects); ac = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=u); nu = set(bpy.data.objects) - a; arm = next(o for o in nu if o.type == 'ARMATURE')
        f.append((arm, set(bpy.data.actions) - ac, nu)); 
        for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
    P0 = {n: d.matrix_world @ d.data.bones[n].head_local for n, _ in HUESOS}; R = {n: (d.matrix_world @ d.data.bones[n].matrix_local).to_quaternion() for n, _ in HUESOS}; salidas = []
    for cual, clip in CLIPS:
        arm, acs, _ = f[cual]; ac = next(a for a in acs if a.name == clip or a.name.startswith(clip + '_') and 'RM' not in a.name or a.name == clip + '.001')
        arm.animation_data.action = ac
        if not arm.animation_data.action_slot: arm.animation_data.action_slot = ac.slots[0]
        b = arm.data.bones; nom = {n: ('DEF-' + s if 'DEF-' + s in b else DOS[s]) for n, s in FUENTE.items()}; mw = arm.matrix_world
        S0 = {n: (mw @ b[s].matrix_local) for n, s in nom.items()}; q0 = {n: m.to_quaternion() for n, m in S0.items()}
        A = {n: Quaternion() for n, _ in HUESOS}
        for n, h in SIGUE.items(): A[n] = (P0[h] - P0[n]).normalized().rotation_difference((S0[h].translation - S0[n].translation).normalized())
        for l in 'LR':
            for n in ('Dedos_', 'Puntas_', 'Pulgar_'): A[n + l] = A['Mano_' + l]
        largo = lambda P: (P['Muslo_L'] - P['Pierna_L']).length + (P['Pierna_L'] - P['Pie_L']).length
        k = largo(P0) / largo({n: m.translation for n, m in S0.items()}); cad0 = (S0['Muslo_L'].translation + S0['Muslo_R'].translation) / 2
        if not d.animation_data: d.animation_data_create()
        na = bpy.data.actions.new('J_' + clip); d.animation_data.action = na; i0, i1 = (int(round(x)) for x in ac.frame_range); prev = {}
        for fr in range(i0, i1 + 1):
            sc.frame_set(fr); pb = arm.pose.bones; M = {n: mw @ pb[s].matrix for n, s in nom.items()}; D = {n: M[n].to_quaternion() @ q0[n].inverted() @ A[n] for n in nom}
            for n, pa in HUESOS:
                q = R[n].inverted() @ ((D[pa].inverted() if pa else Quaternion()) @ D[n]) @ R[n]; q.normalize()
                if n in prev and prev[n].dot(q) < 0: q.negate()
                prev[n] = q; x = d.pose.bones[n]; x.rotation_mode = 'QUATERNION'; x.rotation_quaternion = q; x.keyframe_insert('rotation_quaternion', frame=fr - i0)
            cad = (M['Muslo_L'].translation + M['Muslo_R'].translation) / 2; mv = (cad - cad0) * k
            # la cadera del personaje está un poco más arriba que las ingles: se corrige al inclinarse
            sub = P0['Caderas'] - (P0['Muslo_L'] + P0['Muslo_R']) / 2; mv += D['Caderas'] @ sub - sub
            if clip == 'Roll': mv.y = mv.y * .3
            x = d.pose.bones['Caderas']; x.location = R['Caderas'].inverted() @ mv; x.keyframe_insert('location', frame=fr - i0)
        salidas.append((clip, na))
    for arm, acs, nu in f:
        for o in nu: bpy.data.objects.remove(o)
        for a in acs: bpy.data.actions.remove(a)
    for c, a in salidas: a.name = c; a.use_fake_user = True
    exporta(sal, True); print('OK anim', len(salidas))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'anim': animaciones(*a[1:])
    else: prepara(a[0], a[1], a[2], int(a[3]), int(a[4]))
