import bpy
import math

# COORD_MODE: Z_UP
# ==============================================================================
# ZAGA MODERNA: PILOTOS TRASEROS Y PARAGOLPES TRASEROS DE DISEÑO
# para "Parametric Car 3D Studio" (hecho en salon-3d)
# ==============================================================================
# Se ejecuta tal cual en salon-3d (Estudio Python -> Ejecutar y Ver en 3D) para ver las piezas,
# y blender/salon3d_a_piezas.py lo convierte en piezas 'part_<nombre>' de blender/car_parts.glb.
# Mismas reglas que salon3d/piezas_coche.py:
#  - Cada objeto se llama  <pieza>__<trozo>.
#  - El nombre del material es su PAPEL en el coche: light_red (luz roja encendida), reflector
#    (rojo apagado), light (luz blanca de marcha atrás), amber (intermitente), gloss (negro
#    brillante), dark, darkchrome, chrome, alu, textured (plástico granulado)...
#  - PIEZAS da el desplazamiento en X de cada pieza en la vista previa (el conversor lo quita).
#
# Ejes (Z arriba): X = derecha, Y negativo = hacia FUERA de la zaga (la cara que se ve), Z = arriba.
#
# Orígenes de montaje:
#  - tail_s3d_*:   centro del piloto DERECHO, sobre la chapa; +X hacia fuera (la esquina del coche).
#                  La página pone el izquierdo en espejo. Unos 0,34 x 0,13 m.
#  - rapron_s3d_*: centro del borde INFERIOR del faldón trasero; ancho de diseño 1,90 m. La página
#                  lo estira al ancho del coche y lo curva para seguir la chapa.
# ==============================================================================

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

bpy.ops.render.set_engine(engine='BLENDER_EEVEE_NEXT', env_intensity=0.7, bloom=0.08)
bpy.ops.render.set_lighting(intensity=1.2, angle=40)
bpy.ops.render.set_ssao(intensity=1.1)

PIEZAS = [
    ["tail_s3d_arrow", 0.0],
    ["tail_s3d_pixel", 0.45],
    ["tail_s3d_lshape", 0.90],
    ["rapron_s3d_diffuser", 2.30],
    ["rapron_s3d_quad", 4.35],
    ["rapron_s3d_led", 6.40],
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


# ==========================================
# Materiales = papeles del coche
# ==========================================
m_luz = material("light_red", (1.0, 0.02, 0.01, 1.0), 0.3, emision=4.0)
m_rojo = material("reflector", (0.25, 0.005, 0.005, 1.0), 0.15, barniz=1.0)
m_blanca = material("light", (1.0, 0.97, 0.92, 1.0), 0.3, emision=2.0)
m_amber = material("amber", (1.0, 0.45, 0.04, 1.0), 0.3, emision=2.5)
m_gloss = material("gloss", (0.01, 0.01, 0.012, 1.0), 0.15, barniz=1.0)
m_dark = material("dark", (0.015, 0.015, 0.017, 1.0), 0.6)
m_dchrome = material("darkchrome", (0.12, 0.12, 0.14, 1.0), 0.15, 1.0)
m_chrome = material("chrome", (0.85, 0.86, 0.9, 1.0), 0.08, 1.0)
m_alu = material("alu", (0.55, 0.56, 0.6, 1.0), 0.3, 1.0)
m_text = material("textured", (0.035, 0.035, 0.038, 1.0), 0.8)

# Pared de la vista previa (hace de chapa trasera; no pasa al coche)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.3, 0.06, 0.0))
pared = bpy.context.active_object
pared.name = "Vista_Chapa"
pared.scale = (8.4, 0.1, 0.5)
asignar_mat(pared, material("Vista_Chapa", (0.35, 0.36, 0.38, 1.0), 0.35, 0.4, barniz=1.0))


# ==========================================
# PILOTOS (lado derecho; la cara mira a -Y)
# ==========================================
def piloto_flecha():
    # Flecha 3D: carcasa negra que se afila hacia el centro del coche y dos chevrones de LED
    P = "tail_s3d_arrow"
    casco = [[0.16, 0.055], [-0.09, 0.038], [-0.17, 0.0], [-0.09, -0.034], [0.16, -0.062]]
    prisma_y(P, "carcasa", casco, 0.012, -0.010, m_gloss)
    prisma_y(P, "marco", [[0.16, 0.062], [-0.09, 0.045], [-0.09, 0.038], [0.16, 0.055]], 0.010, -0.013, m_dchrome)
    # Chevrón exterior y chevrón interior (más corto), la punta hacia dentro
    barra(P, "chevron_a1", [-0.145, 0.0], [0.14, 0.040], 0.010, -0.009, -0.017, m_luz)
    barra(P, "chevron_a2", [-0.145, 0.0], [0.14, -0.046], 0.010, -0.009, -0.017, m_luz)
    barra(P, "chevron_b1", [-0.07, 0.0], [0.10, 0.022], 0.008, -0.009, -0.016, m_luz)
    barra(P, "chevron_b2", [-0.07, 0.0], [0.10, -0.028], 0.008, -0.009, -0.016, m_luz)
    # Fondo rojo apagado entre los chevrones y el intermitente en la esquina
    prisma_y(P, "fondo", [[0.135, 0.024], [-0.03, 0.006], [-0.03, -0.008], [0.135, -0.030]], -0.009, -0.012, m_rojo)
    barra(P, "intermitente", [0.06, -0.052], [0.15, -0.057], 0.006, -0.009, -0.015, m_amber)


def piloto_pixel():
    # Píxeles paramétricos: rejilla de cuadraditos de luz en escalera sobre fondo negro
    P = "tail_s3d_pixel"
    prisma_y(P, "carcasa", [[-0.165, -0.06], [0.165, -0.06], [0.165, 0.06], [-0.165, 0.06]], 0.012, -0.010, m_gloss)
    # Marco gris oscuro
    for lado in [-1, 1]:
        caja(P, "marco_h" + str(lado), (0.0, -0.011, lado * 0.0625), (0.335, 0.006, 0.006), m_dchrome)
        caja(P, "marco_v" + str(lado), (lado * 0.1675, -0.011, 0.0), (0.006, 0.006, 0.131), m_dchrome)
    paso = 0.036
    for col in range(8):
        for fila in range(3):
            x = -0.126 + col * paso
            z = -0.036 + fila * paso
            # Escalera: hacia el centro del coche (columnas bajas) solo quedan los píxeles de arriba
            umbral = 0
            if col < 2:
                umbral = 2
            elif col < 4:
                umbral = 1
            if fila >= umbral:
                mat = m_luz
                if col == 7 and fila == 0:
                    mat = m_blanca     # marcha atrás en la esquina de abajo
                if col == 6 and fila == 0:
                    mat = m_amber      # intermitente
                caja(P, "px_" + str(col) + "_" + str(fila), (x, -0.013, z), (0.026, 0.008, 0.026), mat)
            else:
                caja(P, "px_" + str(col) + "_" + str(fila), (x, -0.0105, z), (0.026, 0.004, 0.026), m_rojo)


def piloto_l():
    # Firma en L: tira de arriba (que la página une con la del otro lado) y bajada por la esquina
    P = "tail_s3d_lshape"
    prisma_y(P, "carcasa", [[-0.17, 0.045], [0.17, 0.045], [0.17, -0.085], [0.04, -0.085], [-0.17, -0.02]], 0.012, -0.010, m_gloss)
    barra(P, "tira_arriba", [-0.17, 0.030], [0.155, 0.030], 0.012, -0.009, -0.018, m_luz)
    barra(P, "tira_esquina", [0.155, 0.036], [0.155, -0.075], 0.012, -0.009, -0.018, m_luz)
    # Lamas rojas apagadas en diagonal y luz de marcha atrás
    for i in range(4):
        x = -0.08 + i * 0.052
        barra(P, "lama_" + str(i), [x, 0.012], [x + 0.03, -0.055], 0.010, -0.009, -0.013, m_rojo)
    barra(P, "marcha_atras", [0.06, -0.072], [0.135, -0.072], 0.012, -0.009, -0.015, m_blanca)
    barra(P, "intermitente", [-0.15, -0.006], [-0.09, -0.006], 0.008, -0.009, -0.014, m_amber)


# ==========================================
# FALDONES TRASEROS (ancho 1,90; el borde de abajo en z = 0; la cara mira a -Y)
# ==========================================
def faldon_difusor():
    # Difusor de competición: banda negra brillante, boca oscura con seis aletas, luz antiniebla
    # central tipo F1, filo cromado y catadióptricos verticales en las puntas
    P = "rapron_s3d_diffuser"
    prisma_y(P, "banda", [[-0.93, 0.0], [0.93, 0.0], [0.95, 0.12], [-0.95, 0.12]], 0.0, -0.022, m_gloss)
    prisma_y(P, "boca", [[-0.56, 0.0], [0.56, 0.0], [0.50, 0.085], [-0.50, 0.085]], -0.022, -0.026, m_dark)
    for i in range(6):
        x = -0.45 + i * 0.18
        prisma_x(P, "aleta_" + str(i), [[-0.022, 0.0], [-0.072, 0.0], [-0.024, 0.085]], x - 0.006, x + 0.006, m_gloss)
    caja(P, "antiniebla", (0.0, -0.034, 0.045), (0.06, 0.012, 0.05), m_luz)
    caja(P, "antiniebla_marco", (0.0, -0.028, 0.045), (0.075, 0.006, 0.065), m_dchrome)
    caja(P, "filo", (0.0, -0.024, 0.117), (1.55, 0.008, 0.007), m_chrome)
    for lado in [-1, 1]:
        caja(P, "catadioptrico_" + str(lado), (lado * 0.86, -0.025, 0.06), (0.026, 0.008, 0.08), m_rojo)


def faldon_cuadruple():
    # Faldón deportivo con cuatro salidas redondas integradas en dos marcos de carbono y un
    # labio de aluminio de lado a lado
    P = "rapron_s3d_quad"
    prisma_y(P, "banda", [[-0.92, 0.0], [0.92, 0.0], [0.95, 0.135], [-0.95, 0.135]], 0.0, -0.022, m_text)
    for lado in [-1, 1]:
        xc = lado * 0.60
        prisma_y(P, "marco_" + str(lado), [[xc - 0.19, 0.022], [xc + 0.19, 0.022], [xc + 0.17, 0.115], [xc - 0.17, 0.115]], -0.022, -0.030, m_gloss)
        for k in [-1, 1]:
            x = xc + k * 0.085
            torno_y(P, "boca_" + str(lado) + "_" + str(k), [[0.040, 0.0], [0.040, -0.040], [0.046, -0.046], [0.046, -0.052], [0.040, -0.056], [0.033, -0.050], [0.033, 0.0]], (x, 0.0, 0.068), m_chrome, 28)
            torno_y(P, "tubo_" + str(lado) + "_" + str(k), [[0.0, -0.030], [0.034, -0.030], [0.034, -0.026], [0.0, -0.026]], (x, 0.0, 0.068), m_dark, 28)
    prisma_y(P, "labio", [[-0.90, -0.006], [0.90, -0.006], [0.90, 0.010], [-0.90, 0.010]], -0.022, -0.050, m_alu)
    for lado in [-1, 1]:
        caja(P, "catadioptrico_" + str(lado), (lado * 0.88, -0.025, 0.085), (0.024, 0.008, 0.07), m_rojo)


def faldon_led():
    # Faldón elegante de eléctrico: banda negra brillante con una línea de luz roja de lado a
    # lado, placa central de aluminio con lamas y catadióptricos verticales
    P = "rapron_s3d_led"
    prisma_y(P, "banda", [[-0.93, 0.0], [0.93, 0.0], [0.95, 0.10], [-0.95, 0.10]], 0.0, -0.022, m_gloss)
    caja(P, "linea_luz", (0.0, -0.026, 0.086), (1.70, 0.008, 0.008), m_luz)
    caja(P, "linea_marco", (0.0, -0.024, 0.086), (1.74, 0.006, 0.016), m_dchrome)
    prisma_y(P, "placa", [[-0.42, 0.0], [0.42, 0.0], [0.36, 0.058], [-0.36, 0.058]], -0.022, -0.032, m_alu)
    for i in range(7):
        x = -0.27 + i * 0.09
        caja(P, "lama_" + str(i), (x, -0.034, 0.03), (0.012, 0.006, 0.036), m_dark)
    for lado in [-1, 1]:
        caja(P, "catadioptrico_" + str(lado), (lado * 0.80, -0.025, 0.04), (0.028, 0.008, 0.06), m_rojo)


piloto_flecha()
piloto_pixel()
piloto_l()
faldon_difusor()
faldon_cuadruple()
faldon_led()
