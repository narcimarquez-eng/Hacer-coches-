"""Lo que cayó del cielo el Último Día y lo que Grinyolo hizo con ello. Uso: python satelite.py carpeta_texturas_pbr salida.glb"""
from taller import *
mat('oro', 'mud_cracked_dry_03', (1.0, .72, .22), .75, .34, escala=1.1); mat('celda', color=(.05, .09, .27), metal=.35, rug=.22); mat('tostado', 'metal_plate', (.30, .24, .20), .35, .7, escala=.6)


def ala(p, M, n, roto=0, w=1.5):
    """Panel solar de n tramos que sale hacia +X"""
    for k in range(n):
        q = M @ Matrix.Translation((.9 + k * 1.28, 0, 0)) @ Matrix.Rotation((k + 1) * roto, 4, 'Y')
        def placa(b, q=q): bmesh.ops.create_cube(b, size=1); b.transform(q @ Matrix.Diagonal((1.22, w, .05, 1)))
        p.haz(placa, Matrix(), 'acero')
        for i in range(4):
            for j in range(5):
                if roto and p.rnd.random() < .16: continue
                for z in (-.03, .03):
                    def c(b, q=q, i=i, j=j, z=z): bmesh.ops.create_cube(b, size=1); b.transform(q @ Matrix.Translation(((i - 1.5) * .295, (j - 2) * w * .194, z)) @ Matrix.Diagonal((.272, w * .178, .014, 1)))
                    p.haz(c, Matrix(), 'celda')


def plato(p, c, R, hacia, m='tostado'):
    M = V(hacia).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    torno(p, [(R * a, R * .42 * a * a) for a in (.12, .35, .6, .82, 1.0)] + [(R * a, R * .42 * a * a + .03) for a in (1.0, .82, .6, .35, .12)], m, c, 20, M)
    o = V(c); d = V(hacia).normalized(); f = o + d * R * .75
    for a in range(3): e = o + M.to_3x3() @ V((math.cos(a * 2.1) * R * .85, math.sin(a * 2.1) * R * .85, R * .3)); p.cil(e, f, .018, 'acero', 5)
    p.cil(f - d * .08, f + d * .05, .07, m, 8)


# Cayendo: cuerpo dorado chamuscado, un ala entera y otra partida
p = P('satelite'); p.caja((0, 0, 0), (1.5, 1.5, 2.2), 'oro', bis=.08); p.caja((0, 0, 1.15), (1.3, 1.3, .16), 'tostado', bis=.03); p.caja((0, 0, -1.15), (1.35, 1.35, .14), 'tostado', bis=.03)
for s in (-1, 1):
    p.caja((s * .77, 0, -.3), (.04, 1.1, .9), 'tostado'); p.cil((0, s * .75, .3), (0, s * 1.05, .3), .16, 'acero', 10, .24)
p.cil((0, 0, -1.2), (0, 0, -1.65), .22, 'tostado', 12, .42); ala(p, Matrix(), 3, .05); ala(p, Matrix.Rotation(math.pi, 4, 'Z'), 2, .22); plato(p, (0, 0, 1.3), .85, (.2, -.3, 1)); p.cil((.5, .5, 1.2), (.7, .8, 2.7), .02, 'acero', 5); p.fin()

# El trono del lago: mismo satélite, once años después, de asiento. Mira a -Y; el asiento queda a .95
p = P('trono')
for i, (w, z) in enumerate(((4.6, .16), (3.7, .46))):
    for k in range(9 - i * 2): p.caja((-w / 2 + .26 + k * .51, .2 + i * .15, z), (.46, 3.4 - i * .8, .30), 'madera', (0, p.rnd.uniform(-.02, .02), p.rnd.uniform(-.03, .03)), .02)
p.caja((0, .95, 1.75), (1.5, .55, 2.3), 'oro', (-.10, 0, 0), .06); p.caja((0, .25, .80), (1.30, 1.05, .30), 'tostado', bis=.04); p.caja((0, .22, .97), (1.05, .85, .07), 'trapo_rojo', bis=.02)
for s in (-1, 1):
    p.caja((s * .72, .25, 1.15), (.18, 1.05, .5), 'oxido', bis=.03); p.bola((s * .72, -.28, 1.44), (.11, .13, .11), 'hueso', 10)
    M = Matrix.Translation((s * .55, 1.15, 2.2)) @ Matrix.Rotation(-s * .62, 4, 'Y') @ (Matrix() if s > 0 else Matrix.Rotation(math.pi, 4, 'Z')) @ Matrix.Rotation(math.pi / 2, 4, 'X'); ala(p, M, 3 if s > 0 else 2, .06, 1.2)
    for k in range(3): p.cil((s * (1.2 + k * .42), .1 + k * .2, .5), (s * (1.5 + k * .5), -.5 + k * .2, 1.7 - k * .2), .05, 'oxido', 6, .006)
plato(p, (0, 1.05, 3.35), 1.0, (0, -1, .22), 'oxido')
for i in range(9): a = (i - 4) * .33; p.cil((math.sin(a) * .95, .95, 3.35 + math.cos(a) * .95), (math.sin(a) * 1.55, .85, 3.35 + math.cos(a) * 1.55), .045, 'oxido', 6, .004)
for s in (-1, 1): p.cil((s * 2.0, -1.1, 0), (s * 2.0, -1.1, 1.5), .06, 'oxido', 7); p.cil((s * 2.0, -1.1, 1.5), (s * 2.0, -1.1, 1.75), .12, 'hollin', 9, .24)
p.fin()

# La bisagra de su rodillera
p = P('bisagra'); p.cil((0, 0, -.03), (0, 0, .03), .12, 'oxido', 16); p.cil((0, 0, .03), (0, 0, .05), .045, 'oro', 8); p.caja((0, .2, 0), (.05, .32, .03), 'acero', bis=.006); p.caja((.1, -.18, 0), (.05, .32, .03), 'acero', (0, 0, .5), .006); p.fin()
bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, export_yup=True, export_animations=False)
print('OK', {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})
