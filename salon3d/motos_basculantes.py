import bpy
import math

# COORD_MODE: Z_UP
# ==============================================================================
# BASCULANTES DE MOTO PARA "PARAMETRIC CAR 3D STUDIO" (hecho en salon-3d)
# ==============================================================================
# Tres basculantes: de caja con celosía (Superbike/Naked), de caja con rebajes (Rally/Trail) y de
# tubos (Cruiser).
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
#  eje del basculante, centrado. El eje de la rueda está a 0,58 m hacia atrás (+Y); los brazos a
#  X = ±0,14. La página lo gira y lo estira al largo y al ancho de cada moto.
# ==============================================================================

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

bpy.ops.render.set_engine(engine='BLENDER_EEVEE_NEXT', env_intensity=0.7, bloom=0.06)
bpy.ops.render.set_lighting(intensity=1.3, angle=40)
bpy.ops.render.set_ssao(intensity=1.1)

PIEZAS = [
    ["swingarm_s3d_gull", 0.0],
    ["swingarm_s3d_offroad", 0.55],
    ["swingarm_s3d_tube", 1.1],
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
m_plastic = material("plastic", (0.03, 0.03, 0.035, 1.0), 0.6)
m_rubber = material("rubber", (0.02, 0.02, 0.02, 1.0), 0.9)
m_red = material("red", (0.6, 0.02, 0.01, 1.0), 0.35, barniz=0.6)


def vista_suelo(x0, x1, z, fondo=1.0):
    # Suelo de la vista previa (no pasa al coche: no tiene '__' en el nombre)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=((x0 + x1) / 2, 0.0, z - 0.02))
    suelo = bpy.context.active_object
    suelo.name = "Vista_Suelo"
    suelo.scale = (x1 - x0, fondo, 0.04)
    asignar_mat(suelo, material("Vista_Suelo", (0.18, 0.18, 0.19, 1.0), 0.9))


def tubo_yz(pieza, trozo, x, a, b, radio, mat, n=12):
    # Tubo redondo en el plano YZ (a una X fija) de a=[y, z] a b=[y, z]
    dy = b[0] - a[0]
    dz = b[1] - a[1]
    largo = math.sqrt(dy * dy + dz * dz)
    centro = (x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return cilindro(pieza, trozo, centro, radio, largo + radio * 0.6, mat, n, (math.atan2(-dy, dz), 0, 0))


vista_suelo(-0.4, 1.6, -0.40, 1.6)
L0 = 0.58      # distancia de diseño del eje del basculante al eje de la rueda
X0 = 0.14      # media separación de diseño entre los dos brazos


def ejes(P, rueda):
    # Cubo del eje del basculante y eje de la rueda con sus tensores de cadena
    giro = (0, math.pi / 2, 0)
    cilindro(P, "pivote", (0.0, 0.0, 0.0), 0.024, 2 * X0 + 0.06, m_dark, 18, giro)
    cilindro(P, "eje", (0.0, L0, 0.0), 0.014, 2 * X0 + 0.08, m_steel, 8, giro)
    for lado in [-1, 1]:
        caja(P, "tensor_" + str(lado), (lado * (X0 + 0.024), L0 - 0.01, 0.0), (0.014, 0.06, 0.034), m_dark)
        cilindro(P, "tuerca_" + str(lado), (lado * (X0 + 0.034), L0, 0.0), 0.016, 0.012, m_chrome, 6, giro)
        cilindro(P, "casquillo_" + str(lado), (lado * X0, 0.0, 0.0), 0.034, 0.05, rueda, 20, giro)


def basculante_gaviota():
    # Superbike / Naked: brazos de caja de aluminio que se afinan hacia atrás, con un refuerzo
    # en celosía por debajo (tipo "gaviota") y travesaño curvo detrás del eje del basculante
    P = "swingarm_s3d_gull"
    perfil = [[-0.03, -0.055], [0.10, -0.06], [0.42, -0.035], [L0 + 0.03, -0.026], [L0 + 0.045, 0.0], [L0 + 0.03, 0.028], [0.40, 0.045], [0.10, 0.065], [-0.03, 0.055]]
    for lado in [-1, 1]:
        x = lado * X0
        prisma_x(P, "brazo_" + str(lado), perfil, x - 0.022, x + 0.022, m_alu)
        # Celosía bajo el brazo
        prisma_x(P, "cordon_" + str(lado), [[0.10, -0.06], [0.42, -0.035], [0.40, -0.05], [0.25, -0.115], [0.12, -0.075]], x - 0.012, x + 0.012, m_alu)
        prisma_x(P, "hueco_a_" + str(lado), [[0.16, -0.075], [0.24, -0.098], [0.24, -0.068]], x - 0.0135, x + 0.0135, m_dark)
        prisma_x(P, "hueco_b_" + str(lado), [[0.27, -0.095], [0.37, -0.056], [0.27, -0.060]], x - 0.0135, x + 0.0135, m_dark)
        # Soldaduras / nervio superior
        prisma_x(P, "nervio_" + str(lado), [[0.05, 0.062], [0.38, 0.045], [0.38, 0.050], [0.05, 0.068]], x - 0.024, x + 0.024, m_alu)
    # Travesaño curvo y soporte del amortiguador
    caja(P, "travesano", (0.0, 0.11, 0.01), (2 * X0, 0.05, 0.05), m_alu)
    caja(P, "soporte_amortiguador", (0.0, 0.15, -0.05), (0.05, 0.05, 0.06), m_alu)
    caja(P, "patin_cadena", (X0 + 0.004, 0.16, 0.066), (0.03, 0.22, 0.008), m_plastic)
    ejes(P, m_alu)


def basculante_campo():
    # Rally / Trail: brazos de caja que se estrechan, con aligeramientos, patín y guía de cadena
    P = "swingarm_s3d_offroad"
    perfil = [[-0.03, -0.045], [0.12, -0.05], [L0 + 0.03, -0.024], [L0 + 0.045, 0.0], [L0 + 0.03, 0.026], [0.12, 0.05], [-0.03, 0.045]]
    for lado in [-1, 1]:
        x = lado * X0
        prisma_x(P, "brazo_" + str(lado), perfil, x - 0.02, x + 0.02, m_alu)
        # Nervios en relieve arriba y abajo de la cara exterior (sección en I) y cartela junto al eje
        xf = x + lado * 0.021
        prisma_x(P, "nervio_alto_" + str(lado), [[0.03, 0.036], [L0 - 0.02, 0.016], [L0 - 0.02, 0.022], [0.03, 0.044]], xf - 0.004, xf + 0.004, m_alu)
        prisma_x(P, "nervio_bajo_" + str(lado), [[0.03, -0.044], [L0 - 0.02, -0.022], [L0 - 0.02, -0.016], [0.03, -0.036]], xf - 0.004, xf + 0.004, m_alu)
        prisma_x(P, "cartela_" + str(lado), [[0.02, -0.03], [0.12, -0.03], [0.02, 0.03]], xf - 0.003, xf + 0.003, m_alu)
    caja(P, "travesano", (0.0, 0.12, 0.0), (2 * X0, 0.06, 0.045), m_alu)
    caja(P, "soporte_bieleta", (0.0, 0.14, -0.06), (0.06, 0.06, 0.06), m_alu)
    # Patín de cadena encima del brazo izquierdo y guía por debajo (plástico negro)
    caja(P, "patin_cadena", (X0 + 0.004, 0.14, 0.052), (0.034, 0.26, 0.012), m_plastic)
    caja(P, "guia_cadena", (X0 + 0.008, 0.43, -0.045), (0.03, 0.12, 0.04), m_plastic)
    ejes(P, m_alu)


def basculante_tubos():
    # Cruiser: dos tubos redondos por lado que se juntan en el eje, con montantes en triángulo
    P = "swingarm_s3d_tube"
    for lado in [-1, 1]:
        x = lado * X0
        tubo_yz(P, "superior_" + str(lado), x, [0.0, 0.03], [L0, 0.012], 0.019, m_alu, 14)
        tubo_yz(P, "inferior_" + str(lado), x, [0.0, -0.03], [L0, -0.012], 0.019, m_alu, 14)
        tubo_yz(P, "montante_a_" + str(lado), x, [0.18, -0.024], [0.30, 0.022], 0.011, m_alu, 10)
        tubo_yz(P, "montante_b_" + str(lado), x, [0.30, 0.022], [0.42, -0.017], 0.011, m_alu, 10)
        caja(P, "placa_" + str(lado), (x, L0 - 0.01, 0.0), (0.03, 0.08, 0.05), m_alu)
        cilindro(P, "anclaje_" + str(lado), (lado * (X0 + 0.03), L0 - 0.06, 0.03), 0.012, 0.03, m_chrome, 12, (0, math.pi / 2, 0))
    cilindro(P, "travesano", (0.0, 0.10, 0.0), 0.02, 2 * X0, m_alu, 14, (0, math.pi / 2, 0))
    ejes(P, m_alu)


basculante_gaviota()
basculante_campo()
basculante_tubos()
