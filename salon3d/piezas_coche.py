import bpy
import math

# COORD_MODE: Z_UP
# ==============================================================================
# PIEZAS DE COCHE HECHAS EN SALON-3D PARA "PARAMETRIC CAR 3D STUDIO"
# ==============================================================================
# Este script se ejecuta tal cual en salon-3d (Estudio Python -> Ejecutar y Ver en 3D) para ver
# las piezas, y también lo lee blender/salon3d_a_piezas.py, que convierte cada pieza en un
# 'part_<nombre>' de blender/car_parts.glb para que la página de coches la monte en el coche.
#
# Reglas para que la pieza llegue bien al coche:
#  - Cada objeto se llama  <pieza>__<trozo>  (dos guiones bajos). <pieza> es el nombre con el
#    que la busca la página (spoiler_s3d_gt, mirror_s3d_aero, hubcap_s3d_star, exhaust_s3d_oval).
#  - El nombre del material es su PAPEL en el coche (paint, chrome, carbon, gloss, rim, dark,
#    mirror, amber, alu...): la página lo cambia por su propio material (color de carrocería, cromo...).
#    Los colores de aquí solo sirven para la vista previa en salon-3d.
#  - Cada pieza se modela alrededor de su origen de montaje y se desplaza en X con la lista
#    PIEZAS para que en la vista previa salgan en fila. El conversor quita ese desplazamiento.
#
# Ejes (Z arriba, como Blender): X = derecha del coche, Y negativo = hacia DELANTE del coche
# (o hacia fuera de la cara donde se monta la pieza), Z = arriba. Medidas en metros.
#
# Orígenes de montaje (los mismos que usan las piezas de blender/car_parts.py):
#  - spoiler_s3d_gt:   borde trasero del maletero, centrado; ancho de diseño 1,90 m.
#  - mirror_s3d_aero:  pie del retrovisor en la puerta DERECHA; +X hacia fuera; el espejo mira a +Y.
#  - hubcap_s3d_star:  detrás del tapacubos, en el eje de la rueda; radio de diseño 0,20 m; la
#                      cara mira a -Y (hacia fuera de la rueda).
#  - exhaust_s3d_oval: en la chapa trasera; la boca sale hacia -Y; tamaño de diseño 0,13 x 0,065 m.
# ==============================================================================

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

bpy.ops.render.set_engine(engine='BLENDER_EEVEE_NEXT', env_intensity=0.7, bloom=0.04)
bpy.ops.render.set_lighting(intensity=1.3, angle=40)
bpy.ops.render.set_ssao(intensity=1.1)

# Desplazamiento en X de cada pieza en la vista previa (el conversor lo quita)
PIEZAS = [
    ["spoiler_s3d_gt", 0.0],
    ["mirror_s3d_aero", 1.35],
    ["hubcap_s3d_star", 2.10],
    ["exhaust_s3d_oval", 2.75],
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


# ==========================================
# Materiales = papeles del coche (pocos y compartidos)
# ==========================================
m_paint = material("paint", (0.55, 0.04, 0.03, 1.0), 0.25, 0.3, barniz=1.0)
m_carbon = material("carbon", (0.025, 0.025, 0.028, 1.0), 0.3, 0.2, barniz=0.8)
m_carbon.texture = "carbon_weave"
m_gloss = material("gloss", (0.01, 0.01, 0.012, 1.0), 0.15, 0.0, barniz=1.0)
m_alu = material("alu", (0.55, 0.56, 0.6, 1.0), 0.3, 1.0)
m_chrome = material("chrome", (0.85, 0.86, 0.9, 1.0), 0.08, 1.0)
m_rim = material("rim", (0.62, 0.64, 0.68, 1.0), 0.25, 1.0)
m_dark = material("dark", (0.015, 0.015, 0.017, 1.0), 0.6)
m_mirror = material("mirror", (0.75, 0.8, 0.85, 1.0), 0.03, 1.0)
m_amber = material("amber", (1.0, 0.45, 0.04, 1.0), 0.3, emision=2.5)

# Suelo de la vista previa (no pasa al coche: no tiene '__' en el nombre)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.35, 0.0, -0.24))
suelo = bpy.context.active_object
suelo.name = "Vista_Suelo"
suelo.scale = (4.4, 1.6, 0.04)
asignar_mat(suelo, material("Vista_Suelo", (0.18, 0.18, 0.19, 1.0), 0.9))


# ==========================================
# 1. Alerón GT de doble plano con soportes cuello de cisne
# ==========================================
def aleron_gt():
    P = "spoiler_s3d_gt"
    semi = 0.78
    # Plano principal y flap superior (perfiles de ala extruidos a lo ancho)
    prisma_x(P, "plano", perfil_ala(0.30, 0.13, 0.10, -0.02, 0.36), -semi, semi, m_gloss)
    prisma_x(P, "flap", perfil_ala(0.13, 0.11, 0.42, 0.17, 0.42, 10), -semi, semi, m_gloss)
    # Labio Gurney en la cola del flap
    caja(P, "gurney", (0.0, 0.225, 0.463), (2 * semi, 0.006, 0.018), m_alu, rot=(0.42, 0, 0))
    # Placas laterales con borde recortado
    placa = [[-0.18, 0.32], [0.10, 0.30], [0.245, 0.37], [0.245, 0.485], [0.08, 0.50], [-0.15, 0.44]]
    for lado in [-1, 1]:
        x = lado * (semi + 0.006)
        prisma_x(P, "placa_" + str(lado), placa, x - 0.006, x + 0.006, m_gloss)
    # Soportes cuello de cisne: suben por delante del ala y se cuelgan de su cara superior
    camino = [[-0.05, 0.0], [-0.20, 0.17], [-0.23, 0.33], [-0.21, 0.45], [-0.13, 0.475], [-0.05, 0.43]]
    for lado in [-1, 1]:
        x = lado * 0.42
        for i in range(len(camino) - 1):
            a = camino[i]
            b = camino[i + 1]
            viga(P, "cuello_" + str(lado) + "_" + str(i), (x, a[0], a[1]), (x, b[0], b[1]), 0.022, m_alu)
        caja(P, "pie_" + str(lado), (x, -0.05, 0.006), (0.06, 0.15, 0.012), m_dark)
        caja(P, "anclaje_" + str(lado), (x, -0.05, 0.408), (0.05, 0.09, 0.014), m_alu)


# ==========================================
# 2. Retrovisor aerodinámico (lado derecho)
# ==========================================
def retrovisor_aero():
    P = "mirror_s3d_aero"
    cx = 0.20
    cy = 0.045      # plano del espejo (detrás)
    cz = 0.035
    ax = 0.105      # medio ancho (X)
    az = 0.058      # medio alto (Z)
    fondo = 0.10    # cuánto sale la carcasa hacia delante (-Y)
    n = 28
    anillos = 7
    verts = [(cx, cy, cz)]           # centro de la tapa trasera
    for i in range(anillos):
        t = (math.pi / 2) * i / anillos
        r = math.cos(t)
        d = math.sin(t) * fondo
        for k in range(n):
            a = 2 * math.pi * k / n
            # Gota: el lado de fuera (+X) se estira un poco hacia atrás
            ex = 1.0
            if math.cos(a) > 0:
                ex = 1.0 + 0.12 * math.cos(a)
            verts.append((cx + ax * ex * r * math.cos(a), cy - d, cz + az * r * math.sin(a)))
    verts.append((cx, cy - fondo, cz))   # punta delantera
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
    malla(P, "carcasa", verts, caras, m_paint)
    # Espejo: óvalo fino en la cara trasera
    torno_y(P, "espejo", [[0.0, 0.0015], [0.93, 0.0015], [0.93, 0.0065], [0.0, 0.0065]], (cx, cy, cz), m_mirror, n, ax * 0.98, az)
    # Marco negro alrededor del espejo
    torno_y(P, "marco", [[0.93, 0.0], [1.02, 0.0], [1.02, 0.007], [0.93, 0.007]], (cx, cy, cz), m_dark, n, ax, az)
    # Intermitente en el borde de fuera
    esfera(P, "intermitente", (cx + ax * 0.98, cy - 0.035, cz - 0.004), 1.0, m_amber, (0.016, 0.045, 0.009), 12, 8)
    # Brazo y pie en la puerta
    caja(P, "pie", (0.015, 0.0, 0.0), (0.03, 0.10, 0.055), m_carbon)
    viga(P, "brazo", (0.02, 0.005, -0.005), (cx - 0.04, 0.0, cz - 0.02), 0.026, m_carbon)


# ==========================================
# 3. Tapacubos de cinco radios dobles
# ==========================================
def tapacubos_estrella():
    P = "hubcap_s3d_star"
    giro = (math.pi / 2, 0, 0)    # cilindros y aros con el eje en Y
    # Disco de fondo, ligeramente abombado
    torno_y(P, "disco", [[0.0, 0.0], [0.20, 0.0], [0.20, -0.007], [0.185, -0.014], [0.10, -0.019], [0.0, -0.021]], (0, 0, 0), m_dark, 48)
    # Radios dobles
    for k in range(5):
        base = 2 * math.pi * k / 5
        for lado in [-1, 1]:
            a = base + lado * 0.075
            r = 0.115
            caja(P, "radio_" + str(k) + "_" + str(lado), (r * math.cos(a), -0.027, r * math.sin(a)), (0.13, 0.018, 0.022), m_rim, rot=(0, -a, 0))
    # Aro exterior y buje central
    aro(P, "aro", (0, -0.016, 0), 0.188, 0.012, m_chrome, rot=giro)
    cilindro(P, "buje", (0, -0.032, 0), 0.05, 0.014, m_chrome, 32, giro)
    cilindro(P, "logo", (0, -0.040, 0), 0.032, 0.004, m_dark, 32, giro)
    # Tuercas entre los radios
    for k in range(5):
        a = 2 * math.pi * (k + 0.5) / 5
        cilindro(P, "tuerca_" + str(k), (0.072 * math.cos(a), -0.033, 0.072 * math.sin(a)), 0.009, 0.014, m_chrome, 6, giro)


# ==========================================
# 4. Escape ovalado de doble cámara
# ==========================================
def escape_oval():
    P = "exhaust_s3d_oval"
    ax = 1.0
    az = 0.5
    # Perfil [radio, y]: tubo que entra en la chapa, labio hacia fuera y borde interior
    perfil = [[0.060, 0.10], [0.060, 0.0], [0.066, -0.012], [0.066, -0.034], [0.060, -0.042], [0.052, -0.036], [0.051, 0.10]]
    torno_y(P, "boca", perfil, (0, 0, 0), m_chrome, 40, ax, az)
    torno_y(P, "fondo", [[0.0, -0.006], [0.052, -0.006], [0.052, 0.0], [0.0, 0.0]], (0, 0, 0), m_dark, 40, ax, az)
    # Dos salidas redondas dentro del óvalo
    for lado in [-1, 1]:
        torno_y(P, "tubo_" + str(lado), [[0.021, 0.0], [0.021, -0.028], [0.017, -0.028], [0.017, 0.0]], (lado * 0.026, 0, 0), m_alu, 24)


aleron_gt()
retrovisor_aero()
tapacubos_estrella()
escape_oval()
