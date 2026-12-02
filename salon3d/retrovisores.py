import bpy
import math

# COORD_MODE: Z_UP
# ==============================================================================
# RETROVISORES PARA "PARAMETRIC CAR 3D STUDIO" (hecho en salon-3d)
# ==============================================================================
# Cinco retrovisores más: carbono anguloso, bala cromada, de camión, tipo ala y cuadrado clásico.
# Se ejecuta tal cual en salon-3d (Estudio Python -> Ejecutar y Ver en 3D) para ver las piezas,
# y blender/salon3d_a_piezas.py lo convierte en piezas 'part_<nombre>' de blender/car_parts.glb.
# Reglas (las mismas en todos los scripts de salon3d/):
#  - Cada objeto se llama  <pieza>__<trozo>.
#  - El nombre del material es su PAPEL en el coche (paint, chrome, gloss, dark, alu, rim,
#    light_red, light, amber, reflector, trim...): la página lo cambia por su propio material.
#  - PIEZAS da el desplazamiento en X de cada pieza en la vista previa (el conversor lo quita).
# Ejes (Z arriba, como Blender): X = derecha del coche, Y negativo = hacia fuera de la cara donde
# se monta la pieza (o hacia delante del coche), Z = arriba. Medidas en metros.
#
# Origen de montaje:
#  pie del retrovisor en la puerta DERECHA; +X hacia fuera; el espejo mira hacia atrás (+Y).
#  La página pone el izquierdo en espejo.
# ==============================================================================

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

bpy.ops.render.set_engine(engine='BLENDER_EEVEE_NEXT', env_intensity=0.7, bloom=0.06)
bpy.ops.render.set_lighting(intensity=1.3, angle=40)
bpy.ops.render.set_ssao(intensity=1.1)

PIEZAS = [
    ["mirror_s3d_carbon", 0.0],
    ["mirror_s3d_bullet", 0.65],
    ["mirror_s3d_truck", 1.3],
    ["mirror_s3d_wing", 1.95],
    ["mirror_s3d_square", 2.6],
]


def desplazamiento(pieza):
    for p in PIEZAS:
        if p[0] == pieza:
            return p[1]
    return 0.0


# ==========================================
# Funciones de ayuda
# ==========================================
def material(nombre, color, rugosidad=0.5, metalico=0.0, alfa=1.0, barniz=0.0, emision=0.0):
    mat = bpy.data.materials.new(name=nombre)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rugosidad
        bsdf.inputs["Metallic"].default_value = metalico
        if alfa < 1.0:
            bsdf.inputs["Alpha"].default_value = alfa
        if barniz > 0:
            bsdf.inputs["Coat Weight"].default_value = barniz
        if emision > 0:
            bsdf.inputs["Emission Color"].default_value = color
            bsdf.inputs["Emission Strength"].default_value = emision
    return mat


def asignar_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return obj


def en(pieza, x, y, z):
    # Punto (x, y, z) relativo al origen de montaje de la pieza, en la escena de la vista previa
    return (x + desplazamiento(pieza), y, z)


def caja(pieza, trozo, centro, tamano, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=en(pieza, centro[0], centro[1], centro[2]), rotation=rot)
    obj = bpy.context.active_object
    obj.name = pieza + "__" + trozo
    obj.scale = tamano
    return asignar_mat(obj, mat)


def cilindro(pieza, trozo, centro, radio, alto, mat, vertices=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radio, depth=alto, location=en(pieza, centro[0], centro[1], centro[2]), rotation=rot)
    obj = bpy.context.active_object
    obj.name = pieza + "__" + trozo
    return asignar_mat(obj, mat)


def esfera(pieza, trozo, centro, radio, mat, escala=(1.0, 1.0, 1.0), segmentos=16, anillos=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segmentos, ring_count=anillos, radius=radio, location=en(pieza, centro[0], centro[1], centro[2]))
    obj = bpy.context.active_object
    obj.name = pieza + "__" + trozo
    obj.scale = escala
    return asignar_mat(obj, mat)


def aro(pieza, trozo, centro, radio, grosor, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=radio, minor_radius=grosor, location=en(pieza, centro[0], centro[1], centro[2]), rotation=rot)
    obj = bpy.context.active_object
    obj.name = pieza + "__" + trozo
    return asignar_mat(obj, mat)


def viga(pieza, trozo, a, b, grosor, mat):
    # Barra recta de sección cuadrada desde a hasta b (coordenadas relativas a la pieza)
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    dz = b[2] - a[2]
    horiz = math.sqrt(dx * dx + dy * dy)
    largo = math.sqrt(horiz * horiz + dz * dz) + grosor * 0.6
    centro = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    return caja(pieza, trozo, centro, (largo, grosor, grosor), mat, rot=(0, -math.atan2(dz, horiz), math.atan2(dy, dx)))


def malla(pieza, trozo, verts, caras, mat):
    # Malla propia (from_pydata); verts relativos al origen de la pieza
    movidos = []
    for v in verts:
        movidos.append(en(pieza, v[0], v[1], v[2]))
    me = bpy.data.meshes.new(pieza + "__" + trozo)
    me.from_pydata(movidos, [], caras)
    obj = bpy.data.objects.new(pieza + "__" + trozo, me)
    bpy.context.collection.objects.link(obj)
    return asignar_mat(obj, mat)


def prisma_x(pieza, trozo, perfil, x0, x1, mat):
    # Extruye un perfil [y, z] (polígono convexo, en orden) de x0 a x1
    n = len(perfil)
    verts = []
    for p in perfil:
        verts.append((x0, p[0], p[1]))
    for p in perfil:
        verts.append((x1, p[0], p[1]))
    caras = []
    for i in range(n):
        j = (i + 1) % n
        caras.append([i, j, n + j, n + i])
    tapa0 = []
    tapa1 = []
    for i in range(n):
        tapa0.append(n - 1 - i)
        tapa1.append(n + i)
    caras.append(tapa0)
    caras.append(tapa1)
    return malla(pieza, trozo, verts, caras, mat)


def torno_y(pieza, trozo, perfil, centro, mat, n=48, ax=1.0, az=1.0):
    # Pieza de revolución alrededor de un eje paralelo a Y. perfil = [radio, y] en orden;
    # ax / az estiran la sección en X y en Z (óvalos). El perfil se cierra sobre sí mismo.
    m = len(perfil)
    verts = []
    for p in perfil:
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append((centro[0] + p[0] * ax * math.cos(a), centro[1] + p[1], centro[2] + p[0] * az * math.sin(a)))
    caras = []
    for i in range(m):
        i2 = (i + 1) % m
        for k in range(n):
            k2 = (k + 1) % n
            caras.append([i * n + k, i * n + k2, i2 * n + k2, i2 * n + k])
    return malla(pieza, trozo, verts, caras, mat)


def perfil_ala(cuerda, grosor, angulo, cy, cz, puntos=14):
    # Perfil de ala (NACA simétrico) con el borde de ataque hacia delante (-Y) y la cola
    # levantada 'angulo' radianes (ala de carga aerodinámica). Devuelve [y, z].
    arriba = []
    abajo = []
    for k in range(puntos):
        t = (1 - math.cos(math.pi * k / (puntos - 1))) / 2
        e = 5 * grosor * cuerda * (0.2969 * math.sqrt(t) - 0.126 * t - 0.3516 * t * t + 0.2843 * t * t * t - 0.1036 * t * t * t * t)
        y = -cuerda / 2 + t * cuerda
        arriba.append([y, e + 0.25 * e * (1 - t)])
        abajo.append([y, -e * 0.7])
    perfil = []
    for p in arriba:
        perfil.append(p)
    for i in range(puntos - 2):
        perfil.append(abajo[puntos - 2 - i])
    girado = []
    c = math.cos(angulo)
    s = math.sin(angulo)
    for p in perfil:
        girado.append([cy + p[0] * c - p[1] * s, cz + p[0] * s + p[1] * c])
    return girado


def prisma_y(pieza, trozo, perfil, y0, y1, mat):
    # Extruye un perfil [x, z] (polígono convexo, en orden) de y0 a y1 (placas que miran a -Y)
    n = len(perfil)
    verts = []
    for p in perfil:
        verts.append((p[0], y0, p[1]))
    for p in perfil:
        verts.append((p[0], y1, p[1]))
    caras = []
    for i in range(n):
        j = (i + 1) % n
        caras.append([i, j, n + j, n + i])
    tapa0 = []
    tapa1 = []
    for i in range(n):
        tapa0.append(n - 1 - i)
        tapa1.append(n + i)
    caras.append(tapa0)
    caras.append(tapa1)
    return malla(pieza, trozo, verts, caras, mat)


def barra(pieza, trozo, a, b, ancho, y0, y1, mat):
    # Tira de luz plana (en el plano XZ) de a=[x, z] a b=[x, z], con grosor 'ancho' y de y0 a y1
    dx = b[0] - a[0]
    dz = b[1] - a[1]
    largo = math.sqrt(dx * dx + dz * dz)
    nx = -dz / largo * ancho / 2
    nz = dx / largo * ancho / 2
    perfil = [[a[0] - nx, a[1] - nz], [b[0] - nx, b[1] - nz], [b[0] + nx, b[1] + nz], [a[0] + nx, a[1] + nz]]
    return prisma_y(pieza, trozo, perfil, y0, y1, mat)


def cono(pieza, trozo, centro, r1, r2, alto, mat, vertices=24, rot=(0, 0, 0)):
    # r1 = radio abajo (-Z local), r2 = radio arriba
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=alto, location=en(pieza, centro[0], centro[1], centro[2]), rotation=rot)
    obj = bpy.context.active_object
    obj.name = pieza + "__" + trozo
    return asignar_mat(obj, mat)


def disco_y(pieza, trozo, centro, radio, y0, y1, mat, n=24, ax=1.0, az=1.0):
    # Disco (o polígono regular si n es pequeño) con la cara hacia -Y, de y0 a y1 (relativos a centro)
    return torno_y(pieza, trozo, [[0.0, y0], [radio, y0], [radio, y1], [0.0, y1]], centro, mat, n, ax, az)


# ==========================================
# Materiales = papeles del coche (los colores solo sirven para la vista previa)
# ==========================================
m_paint = material("paint", (0.55, 0.04, 0.03, 1.0), 0.25, 0.3, barniz=1.0)
m_carbon = material("carbon", (0.025, 0.025, 0.028, 1.0), 0.3, 0.2, barniz=0.8)
m_gloss = material("gloss", (0.01, 0.01, 0.012, 1.0), 0.15, barniz=1.0)
m_dark = material("dark", (0.015, 0.015, 0.017, 1.0), 0.6)
m_text = material("textured", (0.035, 0.035, 0.038, 1.0), 0.8)
m_alu = material("alu", (0.55, 0.56, 0.6, 1.0), 0.3, 1.0)
m_chrome = material("chrome", (0.85, 0.86, 0.9, 1.0), 0.08, 1.0)
m_trim = material("trim", (0.85, 0.86, 0.9, 1.0), 0.08, 1.0)
m_dchrome = material("darkchrome", (0.12, 0.12, 0.14, 1.0), 0.15, 1.0)
m_rim = material("rim", (0.62, 0.64, 0.68, 1.0), 0.25, 1.0)
m_steel = material("steel", (0.1, 0.1, 0.11, 1.0), 0.4, 1.0)
m_mirror = material("mirror", (0.75, 0.8, 0.85, 1.0), 0.03, 1.0)
m_luz = material("light_red", (1.0, 0.02, 0.01, 1.0), 0.3, emision=4.0)
m_rojo = material("reflector", (0.25, 0.005, 0.005, 1.0), 0.15, barniz=1.0)
m_blanca = material("light", (1.0, 0.97, 0.92, 1.0), 0.3, emision=2.0)
m_amber = material("amber", (1.0, 0.45, 0.04, 1.0), 0.3, emision=2.5)
m_red = material("red", (0.6, 0.02, 0.01, 1.0), 0.35, barniz=0.6)


def vista_suelo(x0, x1, z, fondo=1.0):
    # Suelo de la vista previa (no pasa al coche: no tiene '__' en el nombre)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=((x0 + x1) / 2, 0.0, z - 0.02))
    suelo = bpy.context.active_object
    suelo.name = "Vista_Suelo"
    suelo.scale = (x1 - x0, fondo, 0.04)
    asignar_mat(suelo, material("Vista_Suelo", (0.18, 0.18, 0.19, 1.0), 0.9))


vista_suelo(-0.2, 3.3, -0.12, 0.6)


def carcasa_gota(P, trozo, cx, cy, cz, ax, az, fondo, gota, mat, n=28, anillos=7):
    # Media gota cerrada: tapa plana detrás (y = cy, donde va el espejo) y punta hacia delante (-Y)
    verts = [(cx, cy, cz)]
    for i in range(anillos):
        t = (math.pi / 2) * i / anillos
        r = math.cos(t)
        d = math.sin(t) * fondo
        for k in range(n):
            a = 2 * math.pi * k / n
            ex = 1.0
            if math.cos(a) > 0:
                ex = 1.0 + gota * math.cos(a)
            verts.append((cx + ax * ex * r * math.cos(a), cy - d, cz + az * r * math.sin(a)))
    verts.append((cx, cy - fondo, cz))
    punta = len(verts) - 1
    caras = []
    for k in range(n):
        caras.append([0, 1 + (k + 1) % n, 1 + k])
    for i in range(anillos - 1):
        for k in range(n):
            k2 = (k + 1) % n
            caras.append([1 + i * n + k, 1 + i * n + k2, 1 + (i + 1) * n + k2, 1 + (i + 1) * n + k])
    ultimo = 1 + (anillos - 1) * n
    for k in range(n):
        caras.append([ultimo + k, ultimo + (k + 1) % n, punta])
    return malla(P, trozo, verts, caras, mat)


def retro_carbono():
    # Anguloso de carbono, con aleta en el brazo y espejo hexagonal
    P = "mirror_s3d_carbon"
    casco = [[0.08, -0.040], [0.29, -0.032], [0.315, 0.025], [0.27, 0.060], [0.08, 0.048]]
    prisma_y(P, "carcasa", casco, 0.045, -0.035, m_carbon)
    prisma_y(P, "frente", [[0.10, -0.030], [0.27, -0.024], [0.29, 0.020], [0.25, 0.046], [0.10, 0.038]], -0.035, -0.070, m_carbon)
    prisma_y(P, "espejo", [[0.09, -0.032], [0.285, -0.025], [0.305, 0.022], [0.265, 0.052], [0.09, 0.041]], 0.045, 0.050, m_mirror)
    prisma_x(P, "aleta", [[-0.03, -0.02], [0.05, -0.02], [0.03, 0.010], [-0.03, 0.005]], 0.0, 0.10, m_carbon)
    caja(P, "pie", (0.015, 0.0, -0.01), (0.03, 0.09, 0.05), m_carbon)
    caja(P, "intermitente", (0.20, -0.052, -0.036), (0.14, 0.006, 0.006), m_amber)


def retro_bala():
    # Bala cromada clásica: cono hacia delante, espejo redondo detrás y varilla cromada
    P = "mirror_s3d_bullet"
    giro = (math.pi / 2, 0, 0)
    cilindro(P, "cuerpo", (0.20, 0.025, 0.07), 0.055, 0.04, m_paint, 28, giro)
    cono(P, "bala", (0.20, -0.035, 0.07), 0.055, 0.004, 0.08, m_paint, 28, giro)
    aro(P, "aro", (0.20, 0.044, 0.07), 0.055, 0.005, m_chrome, giro)
    disco_y(P, "espejo", (0.20, 0.0, 0.07), 0.05, 0.044, 0.049, m_mirror, 28)
    viga(P, "varilla", (0.01, 0.0, -0.01), (0.17, 0.01, 0.055), 0.012, m_chrome)
    caja(P, "pie", (0.012, 0.0, -0.012), (0.024, 0.06, 0.04), m_chrome)


def retro_camion():
    # De camión o furgoneta: espejo alto rectangular con un espejo convexo debajo
    P = "mirror_s3d_truck"
    caja(P, "carcasa", (0.27, 0.0, 0.05), (0.11, 0.05, 0.25), m_dark)
    caja(P, "espejo", (0.27, 0.027, 0.08), (0.095, 0.006, 0.17), m_mirror)
    esfera(P, "convexo", (0.27, 0.02, -0.04), 1.0, m_mirror, (0.045, 0.012, 0.03), 16, 8)
    for z in [-0.05, 0.15]:
        viga(P, "brazo_" + str(z), (0.0, 0.0, z * 0.4), (0.22, 0.0, z), 0.016, m_dark)
    caja(P, "pie", (0.015, 0.0, 0.02), (0.03, 0.08, 0.10), m_dark)


def retro_ala():
    # Tipo competición: cápsula pequeña sobre un brazo plano en forma de ala
    P = "mirror_s3d_wing"
    prisma_x(P, "ala", perfil_ala(0.07, 0.14, 0.0, 0.0, 0.0, 8), 0.0, 0.17, m_gloss)
    carcasa_gota(P, "capsula", 0.22, 0.035, 0.0, 0.07, 0.035, 0.07, 0.15, m_paint, 24, 6)
    disco_y(P, "espejo", (0.22, 0.0, 0.0), 0.95, 0.036, 0.041, m_mirror, 24, 0.068, 0.034)
    caja(P, "pie", (0.012, 0.0, 0.0), (0.024, 0.08, 0.035), m_gloss)


def retro_cuadrado():
    # Clásico cuadrado del color de la carrocería con marco cromado
    P = "mirror_s3d_square"
    caja(P, "carcasa", (0.19, 0.0, 0.03), (0.20, 0.08, 0.12), m_paint)
    caja(P, "espejo", (0.19, 0.041, 0.03), (0.18, 0.004, 0.10), m_mirror)
    caja(P, "marco_a", (0.19, 0.042, 0.087), (0.20, 0.006, 0.008), m_chrome)
    caja(P, "marco_b", (0.19, 0.042, -0.027), (0.20, 0.006, 0.008), m_chrome)
    caja(P, "brazo", (0.05, 0.0, 0.0), (0.10, 0.04, 0.035), m_paint)


retro_carbono()
retro_bala()
retro_camion()
retro_ala()
retro_cuadrado()
