class_name Corta
extends Mundo
## Corta Atalaya, antes y después del Último Día: bancales, rampa, lago ácido y la galería romana.
## El relieve y la ruta salen de blender/corta_relieve.py; las piezas, de blender/corta.py.

const SOTANO := Vector3(0, -80, 0) ## la galería está aparte, bajo el mapa
var antes := true
var noche := false ## el campamento de Grinyolo, con su trono en la orilla
var trono := Transform3D()
var trono_malla: MeshInstance3D
var boca := Transform3D() ## entrada de la galería, mirando al lago (+Z)
var material: ShaderMaterial
var agua: ShaderMaterial
var dentro := false
var norias: Array[Node3D] = []
var _luz_fuera := {}


func _ready() -> void:
	_azar.seed = 1907
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://escenario/corta.json"))
	n = int(d.n)
	lado = d.lado
	paso = lado / (n - 1)
	for p in d.ruta:
		ruta.append(Vector3(p[0], p[1], p[2]))
	puente = [-9, -9]
	inicio = ruta[3]
	refugio = ruta[0]
	campo = Transform3D(Basis(Vector3.UP, atan2(d.frente[0], d.frente[1])), Vector3(d.plaza[0], d.plaza[1], d.plaza[2]))
	boca = Transform3D(Basis(Vector3.UP, d.boca[3]), Vector3(d.boca[0], d.boca[1], d.boca[2]))
	_solido = StaticBody3D.new()
	_solido.collision_layer = Juego.CAPA_MUNDO | Juego.CAPA_CAMARA
	add_child(_solido)
	_menudo = StaticBody3D.new()
	_menudo.collision_layer = Juego.CAPA_MUNDO
	add_child(_menudo)
	_cielo()
	_tinta()
	_relieve(int(d.columnas), int(d.filas))
	_lago(d.agua)
	_piezas()
	_pinos(int(d.columnas))
	_galeria()
	_vuelca_montones()


func _tinta() -> void:
	var gira := 212.0 if antes else 196.0
	if antes:
		cielo.set_shader_parameter("foto", load("res://texturas/cielo_dia.webp"))
		cielo.set_shader_parameter("vuelta", 0.595 - gira / 360.0)
		cielo.set_shader_parameter("contraste", 1.0)
		cielo.set_shader_parameter("fuerza", 1.55)
		cielo.set_shader_parameter("tierra", Vector3(0.30, 0.27, 0.24))
		entorno.ambient_light_color = Color(0.62, 0.70, 0.85)
		entorno.ambient_light_energy = 0.95
		entorno.fog_light_color = Color(0.66, 0.74, 0.84)
		entorno.fog_density = 0.0005
		entorno.adjustment_saturation = 1.08
		sol.light_color = Color(1.0, 0.95, 0.86)
		sol.light_energy = 1.35
		sol.rotation = Vector3(deg_to_rad(-47), deg_to_rad(gira), 0)
	else:
		cielo.set_shader_parameter("vuelta", 0.605 - gira / 360.0)
		entorno.fog_density = 0.0021
		sol.light_energy = 1.5
		sol.rotation = Vector3(deg_to_rad(-26), deg_to_rad(gira), 0)
	if noche:
		cielo.set_shader_parameter("fuerza", 0.34)
		sol.light_energy = 0.55
		sol.light_color = Color(0.62, 0.66, 0.92)
		sol.rotation = Vector3(deg_to_rad(-38), deg_to_rad(150), 0)
		entorno.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		entorno.ambient_light_color = Color(0.42, 0.40, 0.56)
		entorno.ambient_light_energy = 0.55
		entorno.fog_light_color = Color(0.20, 0.13, 0.15)
		entorno.fog_density = 0.0036


func _relieve(columnas: int, filas: int) -> void:
	var f := FileAccess.open("res://escenario/corta.bin", FileAccess.READ)
	var total := columnas * filas
	var v := f.get_buffer(total * 12).to_vector3_array()
	var nor := f.get_buffer(total * 12).to_vector3_array()
	var tono := f.get_buffer(total * 4)
	alturas = f.get_buffer(n * n * 4).to_float32_array()
	material = ShaderMaterial.new()
	material.shader = load("res://sombreadores/corta.gdshader")
	for t in ["suelo_n", "roca", "roca_n", "grava"]:
		material.set_shader_parameter(t, load("res://texturas/%s.jpg" % t))
	material.set_shader_parameter("ceniza", 0.0 if antes else 1.0)
	material.set_shader_parameter("brasas", 0.0 if antes else 1.0)
	var trozos := 10
	var q := (columnas - 1) / trozos
	for s in trozos:
		var vv := v.slice(s * q * filas, ((s + 1) * q + 1) * filas)
		var nn := nor.slice(s * q * filas, ((s + 1) * q + 1) * filas)
		var cc := PackedColorArray()
		cc.resize(vv.size())
		for i in vv.size():
			var k := (s * q * filas + i) * 4
			cc[i] = Color8(tono[k], tono[k + 1], tono[k + 2], tono[k + 3])
		var ind := PackedInt32Array()
		var caras := PackedVector3Array()
		for c in q:
			for r in filas - 1:
				var a := c * filas + r
				var b := a + filas
				for t: Array in [[a, b, a + 1], [a + 1, b, b + 1]]:
					if (vv[t[1]] - vv[t[0]]).cross(vv[t[2]] - vv[t[0]]).length_squared() > 0.000001:
						ind.append_array(t)
						caras.append_array([vv[t[0]], vv[t[1]], vv[t[2]]])
		var m := _malla_de(vv, nn, ind, PackedVector2Array(), cc)
		m.surface_set_material(0, material)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		add_child(mi)
		var forma := ConcavePolygonShape3D.new()
		forma.backface_collision = true
		forma.set_faces(caras)
		var c := CollisionShape3D.new()
		c.shape = forma
		_solido.add_child(c)
	# Cercado invisible por fuera y fondo del lago
	for i in 40:
		var a := TAU * i / 40
		var p := Vector3(sin(a) * 292.0, 130, cos(a) * 232.0)
		var c := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = Vector3(50, 70, 2)
		c.shape = b
		c.transform = Transform3D(Basis(Vector3.UP, atan2(sin(a) / 292.0, cos(a) / 232.0)), p)
		_menudo.add_child(c)
	caja(Transform3D(Basis(), Vector3(0, -3.5, 0)), Vector3(300, 1, 200))


func _lago(nivel: float) -> void:
	var mi := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(330, 220)
	mi.mesh = p
	mi.position.y = nivel
	agua = ShaderMaterial.new()
	agua.shader = load("res://sombreadores/lago.gdshader")
	agua.set_shader_parameter("ondas", load("res://texturas/suelo_n.jpg"))
	if not antes:
		agua.set_shader_parameter("hondo", Color(0.07, 0.01, 0.006))
		agua.set_shader_parameter("claro", Color(0.26, 0.05, 0.02))
	mi.material_override = agua
	add_child(mi)


## Coloca una pieza suelta (sin agrupar) y la devuelve
func una(nombre: String, t: Transform3D, quemada := false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = Juego.malla(nombre)
	if quemada:
		var q := StandardMaterial3D.new()
		q.albedo_texture = load("res://texturas/quemado.jpg")
		q.roughness = 1.0
		q.uv1_triplanar = true
		q.uv1_scale = Vector3.ONE * 0.4
		mi.material_override = q
	add_child(mi)
	mi.transform = t
	return mi


func _en_ruta(i: int, a: float, giro := 0.0) -> Transform3D:
	var r := rumbo(i)
	r.y = 0.0
	r = r.normalized()
	var p := ruta[i] + Vector3(-r.z, 0, r.x) * a
	return Transform3D(Basis(Vector3.UP, atan2(r.x, r.z) + giro), Vector3(p.x, ruta[i].y, p.z))


func _piezas() -> void:
	var z := "corta"
	var g := boca * Transform3D(Basis(), Vector3(0, -0.05, 2.0))
	pon("boca_galeria", g, z)
	solido("boca_galeria", g)
	var c := campo
	# En el borde
	for k in 4:
		var t := _en_ruta(6 + k * 3, -9.0, 0.0)
		t = Transform3D(t.basis * Basis(Vector3.UP, PI / 2), t.origin)
		if antes or k != 2:
			pon("mirador", t, z)
	var cart := _en_ruta(12, 12.0, PI / 2)
	cart.origin = suelo(cart.origin)
	pon("cartel_corta", Transform3D(cart.basis * Basis(Vector3.UP, PI), cart.origin), z)
	for q in [[5, 16.0, 0.4], [40, 0.0, 0.0]]:
		if q[0] == 40:
			continue
		var t := _en_ruta(q[0], q[1], q[2])
		t.origin = suelo(t.origin)
		una("volquete", t, not antes)
		solido("volquete", t, true)
	# En la explanada
	var caseta := _en(c, 26.5, -9.5, -0.35)
	pon("caseta", caseta, z)
	solido("caseta", caseta, true)
	var vol := _en(c, -17, 1, 2.6)
	una("volquete", vol, not antes)
	solido("volquete", vol, true)
	var cata := _en(c, -4, -10, 0.1, 0.02)
	pon("cata", cata, z)
	caja(cata * Transform3D(Basis(), Vector3(-3, 0.2, 0)), Vector3(0.5, 0.4, 4))
	caja(cata * Transform3D(Basis(), Vector3(0, 0.2, 2)), Vector3(6, 0.4, 0.5))
	var mesa := _en(c, 7, -10, 0.2)
	pon("mesa_hallazgos", mesa, z)
	caja(mesa * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(2.2, 0.8, 0.85))
	if antes:
		pon("carpa", mesa, z)
	var bar := c * Transform3D(Basis(Vector3.UP, 0.12), Vector3(8, 4.55 - c.origin.y, 33))
	bar = bar * Transform3D(Basis(Vector3.RIGHT if not antes else Vector3.UP, 0.0 if antes else 0.12), Vector3(0, 0.0 if antes else -0.4, 0))
	pon("barcaza", bar, z)
	caja(bar * Transform3D(Basis(), Vector3(0, 0.1, 0)), Vector3(3.2, 0.3, 15))
	caja(bar * Transform3D(Basis(Vector3.RIGHT, 0.08), Vector3(0, 0.3, -9.2)), Vector3(1.5, 0.15, 4.4))
	caja(bar * Transform3D(Basis(), Vector3(0, 1.3, 5.4)), Vector3(2.2, 2.4, 2.4))
	for q in [["anfora", -0.6, -12.5], ["anfora", -0.2, -12.9], ["caja_madera", 9.4, -11.5], ["caja_madera", 5.0, -12.6], ["generador", 9.8, -8.6], ["cono", 14, -6], ["cono", 17, -5.5], ["cono", 22, -8], ["cono", -9.5, -13]]:
		var t := _en(c, q[1], q[2], _azar.randf() * TAU)
		pon(q[0], t, z)
		if q[0] in ["caja_madera", "generador"]:
			caja(t * Transform3D(Basis(), Vector3(0, 0.3, 0)), Vector3(1.0, 0.6, 0.6))
	if antes:
		return
	# Lo que han montado Los Últimos
	for q in [["totem", -9, -9, 0.0], ["totem", 12.6, -11, 0.0], ["totem", 22.0, -12.5, -0.2], ["tienda", 25, 5, -1.8], ["tienda", 0, 6, 2.6], ["hoguera", 5, 1, 0.0], ["hoguera", 21, -4, 0.0], ["cajon_militar", -13, -12, 0.3], ["cajon_militar", 11, -14, 1.5], ["barrera", 0, -2, 0.2], ["barrera", 10, -3, -0.3], ["barrera", 16, 1, 0.8], ["barrera", -8, -1, 1.2], ["barrera", 18, -6, 0.2], ["neumaticos", -12, 3, 0.0], ["neumaticos", 22, 6, 0.0], ["sofa", 3.0, 3.6, 2.7], ["barril", 24, 3, 0.0], ["barril_azul", 12, 8, 0.0], ["contenedor_a", 30, -2, 1.3], ["basura", 6, 5, 0.0]]:
		var t := _en(c, q[1], q[2], q[3])
		pon(q[0], t, z)
		match q[0]:
			"hoguera":
				caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.55, 0.9, 0.55))
				_fuego(t.origin + Vector3.UP * 0.75)
			"contenedor_a": solido(q[0], t)
			"tienda": caja(t * Transform3D(Basis(), Vector3(0, 0.8, 0)), Vector3(1.8, 1.6, 3.6))
			"barrera": caja(t * Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(2.2, 0.85, 0.42))
			"basura": pass
			_: caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.9, 0.8, 0.8))
	for q in [[-6, -4], [13, -9], [21, -3], [24, -5], [3, -15]]:
		var b := Explosivo.new()
		add_child(b)
		b.global_transform = _en(c, q[0], q[1])
	if noche:
		_orilla()
	# La bajada, con restos del último atasco
	for q in [[60, 3.9, "barrera"], [62, 3.8, "barrera"], [96, -3.9, "neumaticos"], [116, 3.9, "barrera"], [150, -3.8, "barrera"], [152, -4.0, "barrera"], [186, 4.0, "neumaticos"], [214, 3.9, "barrera"]]:
		var t := _en_ruta(q[0], q[1], PI / 2 + 0.2)
		pon(q[2], t, z)
		caja(t * Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(2.2, 0.85, 0.6))
	var humo := {"una": false, "golpe": 0.0, "abre": 12.0, "gravedad": Vector3(0.4, 0.5, 0.1), "roce": 0.1, "hasta": Color(0.3, 0.16, 0.12), "crece": [[0.0, 0.3], [1.0, 1.6]]}
	for p in [Vector3(-150, 40, -90), Vector3(170, 60, -60), Vector3(120, 30, 70)]:
		Juego.particulas.call_deferred(p, 14, 8.0, Color(0.10, 0.06, 0.05, 0.5), 16.0, 6.0, humo)


## El trono de Grinyolo y su patio, entre la excavación y el lago
func _orilla() -> void:
	var z := "corta"
	var c := campo
	trono = _en(c, 15, 27, PI)
	trono_malla = una("trono", trono)
	caja(trono * Transform3D(Basis(), Vector3(0, 0.3, -0.35)), Vector3(3.7, 0.6, 2.7))
	caja(trono * Transform3D(Basis(), Vector3(0, 1.7, -0.95)), Vector3(1.6, 2.4, 0.7))
	for q in [["totem", 9, 24, PI], ["totem", 21, 24, PI], ["totem", 8, 6, 0.0], ["totem", 22, 6, 0.0], ["hoguera", 6, 17, 0.0], ["hoguera", 24, 17, 0.0], ["hoguera", 13, 31, 0.0], ["barrera", 10, 14, 0.3], ["barrera", 20, 13, -0.4], ["barrera", 15, 8.5, 0.0], ["barrera", 5, 11, 1.1], ["barrera", 25, 10, 1.8], ["neumaticos", 12, 20, 0.0], ["neumaticos", 19, 19, 0.0], ["cajon_militar", 2, 18, 0.7], ["cajon_militar", 28, 14, 0.2], ["contenedor_a", -3, 22, 1.2], ["contenedor_a", 32, 21, 1.8], ["sofa", 26, 24, 2.4]]:
		var t := _en(c, q[1], q[2], q[3])
		pon(q[0], t, z)
		match q[0]:
			"hoguera":
				caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.55, 0.9, 0.55))
				_fuego(t.origin + Vector3.UP * 0.75)
			"contenedor_a": solido(q[0], t)
			"barrera": caja(t * Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(2.2, 0.85, 0.42))
			_: caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.9, 0.8, 0.8))
	for s in [-1, 1]:
		_fuego(trono * Vector3(s * 2.0, 1.8, 1.1))
	for q in [[15, 25, 3.4, 13.0, 3.2], [15, 12, 3.0, 17.0, 2.4]]:
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.56, 0.26)
		l.light_energy = q[4]
		l.omni_range = q[3]
		add_child(l)
		l.position = suelo(c * Vector3(q[0], 0, q[1])) + Vector3.UP * q[2]
	# La galería se hundió con la dinamita
	var g := boca * Transform3D(Basis(), Vector3(0, 0, 2.4))
	for i in 9:
		pon("roca_%s" % ["a", "b", "c"][i % 3], g * Transform3D(Basis(Vector3.UP, i * 1.7).scaled(Vector3.ONE * _azar.randf_range(0.5, 0.95)), Vector3((i % 3 - 1) * 1.3, 0.2 + (i / 3) * 0.9, (i / 3) * -0.5 + _azar.randf() * 0.5)), z)
	caja(g * Transform3D(Basis(), Vector3(0, 1.4, 0)), Vector3(4.6, 3.0, 2.4))


func _pinos(columnas: int) -> void:
	var rama := StandardMaterial3D.new()
	rama.albedo_texture = load("res://texturas/pino.webp")
	rama.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	rama.alpha_scissor_threshold = 0.35
	rama.cull_mode = BaseMaterial3D.CULL_DISABLED
	rama.albedo_color = Color(0.62, 0.70, 0.50)
	rama.roughness = 1.0
	for q in [["pino_joven", 170 if antes else 0, 0.45, 1.15, false], ["pino_grande", 130 if antes else 0, 0.8, 1.35, true], ["arbol_seco", 0 if antes else 90, 0.7, 1.5, false]]:
		var malla: Mesh = Juego.malla(q[0])
		if q[0] != "arbol_seco":
			malla = malla.duplicate()
			for i in malla.get_surface_count():
				if str(malla.surface_get_material(i).resource_name).begins_with("pino"):
					malla.surface_set_material(i, rama)
		var trozos := {}
		var puestos := 0
		var intentos := 0
		while puestos < q[1] and intentos < 9000:
			intentos += 1
			var a := _azar.randf() * TAU
			var e := _azar.randf_range(1.02, 1.24) if q[4] else _azar.randf_range(0.55, 1.12)
			var p := Vector3(cos(a) * 250.0 * e, 0, sin(a) * 190.0 * e)
			p.y = altura(p.x, p.z)
			if p.y < 8.0 or absf(altura(p.x + 1.3, p.z) - p.y) + absf(altura(p.x, p.z + 1.3) - p.y) > 0.9:
				continue
			var libre := true
			for i in range(0, ruta.size(), 2):
				if Vector2(ruta[i].x - p.x, ruta[i].z - p.z).length() < (6.8 if not q[4] else 9.0) and absf(ruta[i].y - p.y) < 6.0:
					libre = false
					break
			if not libre or p.distance_to(suelo(ruta[5])) < 24.0:
				continue
			puestos += 1
			var clave := int(a / TAU * 6)
			if not trozos.has(clave):
				trozos[clave] = [] as Array[Transform3D]
			trozos[clave].append(Transform3D(Basis(Vector3.UP, _azar.randf() * TAU).scaled(Vector3.ONE * _azar.randf_range(q[2], q[3])), p - Vector3.UP * 0.1))
		for clave in trozos:
			_muchos(malla, trozos[clave], 700.0, q[4])


func _galeria() -> void:
	var s := Transform3D(Basis(), SOTANO)
	var roca := StandardMaterial3D.new()
	roca.albedo_texture = load("res://texturas/roca.jpg")
	roca.normal_enabled = true
	roca.normal_texture = load("res://texturas/roca_n.jpg")
	roca.uv1_triplanar = true
	roca.uv1_world_triplanar = true
	roca.uv1_scale = Vector3.ONE * 0.22
	roca.albedo_color = Color(0.86, 0.88, 0.92)
	roca.roughness = 1.0
	roca.cull_mode = BaseMaterial3D.CULL_DISABLED
	var cueva := una("galeria", s)
	cueva.material_override = roca
	cueva.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var forma := Juego.malla("galeria").create_trimesh_shape()
	forma.backface_collision = true
	var c := CollisionShape3D.new()
	c.shape = forma
	c.transform = s
	_solido.add_child(c)
	caja(s * Transform3D(Basis(), Vector3(3, -0.52, -15)), Vector3(30, 1.0, 40))
	pon("puerta_refugio", s * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, 1.35)), "corta")
	caja(s * Transform3D(Basis(), Vector3(0, 1.4, 1.35)), Vector3(3, 2.8, 0.3))
	for q in [[0.25, -2.5], [0.62, -6.0], [0.75, -9.5], [0.35, -13.0], [0.05, -16.0]]:
		pon("entibado", s * Transform3D(Basis(), Vector3(q[0], 0, q[1])), "corta")
	# La pareja de norias: una sube el agua hasta donde la recoge la otra
	for q in [[-2.6, -24.6, 0.35], [1.2, -26.0, -0.1]]:
		var t := s * Transform3D(Basis(Vector3.UP, q[2]), Vector3(q[0], 0, q[1]))
		pon("noria_base", t, "corta")
		norias.append(una("noria", t * Transform3D(Basis(), Vector3(0, 2.2, 0))))
		caja(t * Transform3D(Basis(), Vector3(0, 1.5, 0)), Vector3(1.3, 3.0, 2.8))
	for q in [["mesa_hallazgos", 3.6, -19.2, -0.7], ["anfora", 4.6, -20.2, 0.0], ["anfora", 4.9, -20.7, 1.0], ["anfora", 4.4, -21.0, 2.0], ["cajon_militar", -4.2, -19.8, 0.9], ["litera", 10.6, -25.4, 0.0], ["litera", 12.6, -22.6, PI / 2], ["caja_madera", 8.8, -20.9, 0.3], ["caja_madera", 9.9, -20.6, -0.2], ["generador", -5.0, -21.5, 0.5], ["bidon", 8.2, -21.6, 0.0]]:
		var t := s * Transform3D(Basis(Vector3.UP, q[3]), Vector3(q[1], 0, q[2]))
		pon(q[0], t, "corta")
		if not q[0] in ["anfora", "bidon"]:
			caja(t * Transform3D(Basis(), Vector3(0, 0.45, 0)), Vector3(1.8, 0.9, 0.8))
	for q in [[1.25, -2.5, 1.5], [-0.38, -6.0, 1.5], [1.75, -9.5, 1.5], [-0.65, -13.0, 1.5], [3.3, -18.8, 0.79], [-4.2, -19.8, 0.36], [8.8, -20.9, 0.47]]:
		var p := SOTANO + Vector3(q[0], q[2], q[1])
		una("lucerna", Transform3D(Basis(Vector3.UP, _azar.randf() * TAU).scaled(Vector3.ONE * 1.25), p))
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.76, 0.5)
		l.light_energy = 2.6 if q[2] > 1.0 else 4.2
		l.omni_range = 7.0 if q[2] > 1.0 else 11.0
		l.position = p + Vector3(0, 0.35, 0)
		l.light_specular = 0.2
		add_child(l)


## Entrar o salir de la galería: cambia la luz de fuera por la de dentro
func entra(si: bool) -> void:
	dentro = si
	if si:
		_luz_fuera = {"f": entorno.ambient_light_source, "c": entorno.ambient_light_color, "e": entorno.ambient_light_energy}
		entorno.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		entorno.ambient_light_color = Color(0.42, 0.38, 0.36)
		entorno.ambient_light_energy = 0.55
	elif _luz_fuera:
		entorno.ambient_light_source = _luz_fuera.f
		entorno.ambient_light_color = _luz_fuera.c
		entorno.ambient_light_energy = _luz_fuera.e
	entorno.fog_enabled = not si
	sol.visible = not si


func _process(delta: float) -> void:
	if dentro:
		for i in norias.size():
			norias[i].rotate_object_local(Vector3.RIGHT, delta * (0.12 if antes else 0.0))


## El cielo del Último Día, de 0 a 1
func arde(q: float) -> void:
	cielo.set_shader_parameter("arde", q)
	if dentro:
		return
	entorno.fog_light_color = Color(0.66, 0.74, 0.84).lerp(Color(0.72, 0.36, 0.22), q)
	entorno.fog_density = lerpf(0.0005, 0.0032, q)
	entorno.ambient_light_color = Color(0.62, 0.70, 0.85).lerp(Color(0.72, 0.46, 0.38), q)
	sol.light_color = Color(1.0, 0.95, 0.86).lerp(Color(1.0, 0.56, 0.32), q)
	agua.set_shader_parameter("hondo", Color(0.02, 0.05, 0.12).lerp(Color(0.25, 0.03, 0.01), q))
	material.set_shader_parameter("ceniza", q * 0.5)


func abre_puerta(_abrir: bool) -> void:
	pass
