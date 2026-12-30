class_name Mundo
extends Node3D
## La Mina Quemada: relieve de Mundos 2.0, carretera, río rojo, campamento de Los Últimos y refugio.

const TROZOS := 8
var n := 257
var nivel_acido := 1.2 ## por debajo, el agua quema
var lado := 1024.0
var paso := 4.0
var alturas: PackedFloat32Array
var ruta: PackedVector3Array
var puente := [0, 0]
var campo := Transform3D()
var refugio := Vector3()
var inicio := Vector3()
var puerta := Transform3D() ## hueco de la muralla, mirando hacia fuera (+Z)
var sol: DirectionalLight3D
var entorno: Environment
var cielo: ShaderMaterial
var _hojas: Array[Node3D] = []
var _montones := {}
var _solido: StaticBody3D
var _menudo: StaticBody3D ## cajas, bidones y postes: paran al cuerpo, no a la cámara
var _azar := RandomNumberGenerator.new()


func _ready() -> void:
	_azar.seed = 20
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://escenario/ruta.json"))
	n = int(d.n)
	lado = d.lado
	paso = lado / (n - 1)
	for p in d.ruta:
		ruta.append(Vector3(p[0], p[1], p[2]))
	puente = [int(d.puente[0]), int(d.puente[1])]
	refugio = Vector3(d.refugio[0], d.refugio[1], d.refugio[2])
	inicio = Vector3(d.inicio[0], d.inicio[1], d.inicio[2])
	campo = Transform3D(Basis(Vector3.UP, atan2(28, 26)), Vector3(d.campo[0], d.campo[1], d.campo[2]))
	_solido = StaticBody3D.new()
	_solido.collision_layer = Juego.CAPA_MUNDO | Juego.CAPA_CAMARA
	add_child(_solido)
	_menudo = StaticBody3D.new()
	_menudo.collision_layer = Juego.CAPA_MUNDO
	add_child(_menudo)
	_cielo()
	_terreno()
	_carretera()
	_campamento()
	_refugio()
	_camino()
	_naturaleza()
	_vuelca_montones()


func altura(x: float, z: float) -> float:
	var u := clampf((x + lado / 2) / paso, 0.0, n - 1.001)
	var v := clampf((z + lado / 2) / paso, 0.0, n - 1.001)
	var i := int(u)
	var j := int(v)
	var a := u - i
	var b := v - j
	var k := j * n + i
	return lerpf(lerpf(alturas[k], alturas[k + 1], a), lerpf(alturas[k + n], alturas[k + n + 1], a), b)


func suelo(p: Vector3) -> Vector3:
	return Vector3(p.x, altura(p.x, p.z), p.z)


## Índice de la ruta más cercano a un punto
func en_ruta(p: Vector3) -> int:
	var mejor := 0
	var d := INF
	for i in ruta.size():
		var q := Vector2(ruta[i].x - p.x, ruta[i].z - p.z).length_squared()
		if q < d:
			d = q
			mejor = i
	return mejor


func rumbo(i: int) -> Vector3:
	var a := ruta[clampi(i - 1, 0, ruta.size() - 1)]
	var b := ruta[clampi(i + 1, 0, ruta.size() - 1)]
	return (b - a).normalized()


func _cielo() -> void:
	var e := Environment.new()
	entorno = e
	cielo = ShaderMaterial.new()
	cielo.shader = load("res://sombreadores/cielo.gdshader")
	cielo.set_shader_parameter("foto", load("res://texturas/cielo.webp"))
	var s := Sky.new()
	s.sky_material = cielo
	s.radiance_size = Sky.RADIANCE_SIZE_128
	e.background_mode = Environment.BG_SKY
	e.sky = s
	s.process_mode = Sky.PROCESS_MODE_QUALITY
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_sky_contribution = 0.45
	e.ambient_light_color = Color(0.6, 0.58, 0.68)
	e.ambient_light_energy = 1.0
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = 1.05
	e.fog_enabled = true
	e.fog_light_color = Color(0.72, 0.42, 0.29)
	e.fog_density = 0.0019
	e.fog_sky_affect = 0.1
	e.fog_sun_scatter = 0.25
	e.adjustment_enabled = true
	e.adjustment_contrast = 1.03
	e.adjustment_saturation = 0.92
	var we := WorldEnvironment.new()
	we.environment = e
	add_child(we)
	sol = DirectionalLight3D.new()
	sol.light_color = Color(1.0, 0.82, 0.64)
	sol.light_energy = 1.35
	sol.rotation = Vector3(deg_to_rad(-21), deg_to_rad(138), 0)
	sol.shadow_enabled = true
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if Juego.tactil else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sol.directional_shadow_max_distance = 45.0 if Juego.tactil else 90.0
	sol.shadow_bias = 0.06
	sol.shadow_normal_bias = 1.6
	add_child(sol)


func _terreno() -> void:
	var f := FileAccess.open("res://escenario/terreno.bin", FileAccess.READ)
	alturas = f.get_buffer(n * n * 4).to_float32_array()
	var tonos := f.get_buffer(n * n * 4)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/terreno.gdshader")
	for t in ["suelo", "suelo_n", "roca", "roca_n", "grava"]:
		mat.set_shader_parameter(t, load("res://texturas/%s.jpg" % t))
	var q := (n - 1) / TROZOS
	for cj in TROZOS:
		for ci in TROZOS:
			var v := PackedVector3Array()
			var nor := PackedVector3Array()
			var col := PackedColorArray()
			for j in q + 1:
				for i in q + 1:
					var x: int = ci * q + i
					var z: int = cj * q + j
					var k := z * n + x
					v.append(Vector3(x * paso - lado / 2, alturas[k], z * paso - lado / 2))
					var dx := alturas[k - (1 if x > 0 else 0)] - alturas[k + (1 if x < n - 1 else 0)]
					var dz := alturas[k - (n if z > 0 else 0)] - alturas[k + (n if z < n - 1 else 0)]
					nor.append(Vector3(dx, 2.0 * paso, dz).normalized())
					col.append(Color8(tonos[k * 4], tonos[k * 4 + 1], tonos[k * 4 + 2], tonos[k * 4 + 3]))
			# La diagonal de cada cuadro va por donde el relieve cambia menos: sin dientes de sierra en los taludes
			var indices := PackedInt32Array()
			for j in q:
				for i in q:
					var a := j * (q + 1) + i
					if absf(v[a].y - v[a + q + 2].y) < absf(v[a + 1].y - v[a + q + 1].y):
						indices.append_array([a, a + 1, a + q + 2, a, a + q + 2, a + q + 1])
					else:
						indices.append_array([a, a + 1, a + q + 1, a + 1, a + q + 2, a + q + 1])
			var m := _malla_de(v, nor, indices, PackedVector2Array(), col)
			m.surface_set_material(0, mat)
			var mi := MeshInstance3D.new()
			mi.mesh = m
			add_child(mi)
	var forma := HeightMapShape3D.new()
	forma.map_width = n
	forma.map_depth = n
	var h := alturas.duplicate()
	for i in h.size():
		h[i] /= paso
	forma.map_data = h
	var c := CollisionShape3D.new()
	c.shape = forma
	c.scale = Vector3.ONE * paso
	_solido.add_child(c)
	var agua := MeshInstance3D.new()
	var plano := PlaneMesh.new()
	plano.size = Vector2(190, 330)
	agua.mesh = plano
	agua.position = Vector3(50, 2.0, -350)
	var ma := ShaderMaterial.new()
	ma.shader = load("res://sombreadores/rio.gdshader")
	ma.set_shader_parameter("ondas", load("res://texturas/suelo_n.jpg"))
	agua.material_override = ma
	add_child(agua)


## El punto más bajo del suelo bajo una roca, para que ninguna enseñe la panza en una cuesta
func _apoyo(x: float, z: float, radio: float) -> float:
	var h := altura(x, z)
	for k in 8:
		h = minf(h, altura(x + sin(k * PI / 4) * radio, z + cos(k * PI / 4) * radio))
	return h


func _malla_de(v: PackedVector3Array, nor: PackedVector3Array, ind: PackedInt32Array, uv := PackedVector2Array(), col := PackedColorArray()) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = nor
	a[Mesh.ARRAY_INDEX] = ind
	if uv.size() > 0:
		a[Mesh.ARRAY_TEX_UV] = uv
	if col.size() > 0:
		a[Mesh.ARRAY_COLOR] = col
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


func _carretera() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/carretera.gdshader")
	mat.set_shader_parameter("asfalto", load("res://texturas/asfalto.jpg"))
	mat.set_shader_parameter("asfalto_n", load("res://texturas/asfalto_n.jpg"))
	mat.set_shader_parameter("suelo", load("res://texturas/suelo.jpg"))
	for tramo in [[0, puente[0] / 2], [puente[0] / 2, puente[0]], [puente[1], ruta.size() - 1]]:
		var v := PackedVector3Array()
		var uv := PackedVector2Array()
		var nor := PackedVector3Array()
		var ind := PackedInt32Array()
		for i in range(tramo[0], tramo[1] + 1):
			var r := rumbo(i)
			var l := Vector3(-r.z, 0, r.x).normalized()
			for k in 5:
				var x := (k / 4.0 - 0.5) * 12.5
				var p := ruta[i] + l * x
				# Los bordes bajan hasta la tierra: sin escalón
				p.y = maxf(ruta[i].y, altura(p.x, p.z)) + 0.05 if k % 4 else altura(p.x, p.z) - 0.02
				v.append(p)
				uv.append(Vector2(k / 4.0, i * 4.0))
				nor.append(Vector3.UP)
			if i > tramo[0]:
				var b := v.size() - 10
				for k in 4:
					ind.append_array([b + k, b + k + 5, b + k + 1, b + k + 1, b + k + 5, b + k + 6])
		var m := _malla_de(v, nor, ind, uv)
		m.surface_set_material(0, mat)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		# Se rueda sobre el mismo asfalto que se ve
		var c := CollisionShape3D.new()
		c.shape = m.create_trimesh_shape()
		c.shape.backface_collision = true
		_solido.add_child(c)
	# Puente
	for i in range(puente[0], puente[1], 2):
		var a := ruta[i]
		var b := ruta[mini(i + 2, puente[1])]
		var d := b - a
		var t := Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), (a + b) / 2 + Vector3.UP * 0.02)
		pon("puente_tramo", t, "puente")
		caja(t * Transform3D(Basis(), Vector3(0, -0.3, 0)), Vector3(12.4, 0.6, 8.6))
		for s in [-1, 1]:
			caja(t * Transform3D(Basis(), Vector3(s * 6.15, 1.2, 0)), Vector3(0.3, 2.8, 8.6))


## Añade una pieza de la utilería; se pintan todas juntas al final
func pon(nombre: String, t: Transform3D, zona: String) -> void:
	var clave := zona + "/" + nombre
	if not _montones.has(clave):
		_montones[clave] = []
	_montones[clave].append(t)


func _vuelca_montones() -> void:
	for clave: String in _montones:
		var l: Array = _montones[clave]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Juego.malla(clave.get_slice("/", 1))
		mm.instance_count = l.size()
		for i in l.size():
			mm.set_instance_transform(i, l[i])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		if clave.ends_with("/traviesa"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if clave.begins_with("ruta"):
			mi.visibility_range_end = 420.0
		add_child(mi)
	_montones.clear()


func caja(t: Transform3D, tam: Vector3) -> void:
	var c := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = tam
	c.shape = b
	c.transform = t
	(_menudo if tam.y < 1.8 or maxf(tam.x, tam.z) < 0.6 else _solido).add_child(c)


var _formas := {}
func solido(nombre: String, t: Transform3D, convexa := false) -> void:
	if not _formas.has(nombre):
		_formas[nombre] = Juego.malla(nombre).create_convex_shape(true, true) if convexa else Juego.malla(nombre).create_trimesh_shape()
	var c := CollisionShape3D.new()
	c.shape = _formas[nombre]
	c.transform = t
	_solido.add_child(c)


func _en(base: Transform3D, x: float, z: float, giro := 0.0, sube := 0.0) -> Transform3D:
	var p := base * Vector3(x, 0, z)
	p.y = altura(p.x, p.z) + sube
	return Transform3D(base.basis * Basis(Vector3.UP, giro), p)


func _campamento() -> void:
	var z := "campo"
	var c := campo
	var g := _en(c, 0, -4)
	pon("gasolinera", g, z)
	solido("gasolinera", g)
	# Empalizada con la entrada hacia la carretera y un boquete detrás
	var piezas := 62
	for i in piezas:
		var a := TAU * i / piezas
		if absf(wrapf(a, -PI, PI)) < 0.2 or absf(wrapf(a - 2.45, -PI, PI)) < 0.1:
			continue
		var t := _en(c, sin(a) * 30.0, cos(a) * 30.0, a, -0.1)
		pon("valla_a" if _azar.randf() < 0.55 else "valla_b", t, z)
		caja(t * Transform3D(Basis(), Vector3(0, 1.4, 0)), Vector3(3.1, 2.9, 0.3))
	for q in [["torre", 14, 21, 3.4], ["torre", -19, -15, 0.8], ["tienda", -17, 8, 1.2], ["tienda", -20, 0, 1.6], ["tienda", 19, -2, -1.4], ["contenedor_a", 18, -14, 0.5], ["contenedor_c", -9, 20, 1.75], ["contenedor_b", 14, -19, 2.0]]:
		var t := _en(c, q[1], q[2], q[3])
		pon(q[0], t, z)
		if q[0] == "tienda":
			caja(t * Transform3D(Basis(), Vector3(0, 0.8, 0)), Vector3(1.8, 1.6, 3.6))
		else:
			solido(q[0], t)
	for q in [["hoguera", -10, 6], ["hoguera", 11, 7], ["totem", -6.5, 31], ["totem", 6.5, 31], ["totem", 0, -9.5], ["neumaticos", 8, 14], ["neumaticos", -22, 12], ["neumaticos", 22, 5], ["caja_madera", -7, 12], ["caja_madera", -6.1, 12.4], ["caja_madera", -6.6, 13.2], ["caja_madera", 9, 2], ["caja_madera", 15, 9], ["caja_madera", -13, -4], ["barril", -14, 3], ["barril_azul", -14.8, 3.4], ["barril", 12, -8], ["barril_azul", 21, 10], ["barrera", 5, 17], ["barrera", -4, 23], ["barrera", 12, 13], ["barrera", -12, 14], ["cartel", 12, 36], ["cajon_militar", 12.5, 4], ["cajon_militar", -15, 6], ["generador", 3.2, 6.5], ["generador", -19, 3], ["bombona", 4.4, 6.9], ["bombona", -7.8, 11.2], ["sofa", -8.6, 7.6], ["sofa", 12.8, 8.6], ["basura", -5.2, 6], ["basura", -5.8, 6.7], ["basura", 17, -11], ["basura", 9.5, 15], ["llanta", 8.9, 13], ["llanta", -20.6, 12.9], ["llanta", 6, 9.5]]:
		var t := _en(c, q[1], q[2], _azar.randf() * TAU if not q[0] in ["totem", "cartel", "barrera"] else (_azar.randf_range(-0.4, 0.4)))
		pon(q[0], t, z)
		match q[0]:
			"hoguera":
				caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.55, 0.9, 0.55))
				_fuego(t.origin + Vector3.UP * 0.75)
			"barril", "barril_azul": caja(t * Transform3D(Basis(), Vector3(0, 0.45, 0)), Vector3(0.52, 0.9, 0.52))
			"caja_madera":
				# De dos en dos, una encima de otra
				pon(q[0], t * Transform3D(Basis(Vector3.UP, _azar.randf_range(-0.35, 0.35)), Vector3(0.05, 0.47, 0.02)), z)
				caja(t * Transform3D(Basis(), Vector3(0, 0.47, 0)), Vector3(1.2, 0.94, 0.56))
			"cajon_militar": caja(t * Transform3D(Basis(), Vector3(0, 0.15, -0.15)), Vector3(1.8, 0.3, 0.6))
			"generador": caja(t * Transform3D(Basis(), Vector3(0, 0.3, 0)), Vector3(0.8, 0.6, 0.55))
			"sofa": caja(t * Transform3D(Basis(), Vector3(0, 0.35, 0)), Vector3(1.8, 0.7, 0.75))
			"bombona", "basura", "llanta": pass
			"barrera": caja(t * Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(2.2, 0.85, 0.42))
			"neumaticos": caja(t * Transform3D(Basis(), Vector3(0.2, 0.3, -0.1)), Vector3(1.1, 0.7, 1.0))
			_: caja(t * Transform3D(Basis(), Vector3(0, 1.5, 0)), Vector3(0.3, 3, 0.3))
	for q in [[7.5, 13], [-8.5, 10], [13.5, 3], [-15, -8], [16, -8], [-3.4, 19.5], [20, 14]]:
		var b := Explosivo.new()
		add_child(b)
		b.global_transform = _en(c, q[0], q[1])


func _fuego(p: Vector3) -> void:
	Juego.particulas.call_deferred(p, 12, 0.8, Color(1, 0.7, 0.25, 0.8), 0.65, 2.0, {"una": false, "golpe": 0.0, "brilla": true, "gravedad": Vector3(0, 2.5, 0), "abre": 22.0, "hasta": Color(0.8, 0.1, 0.0)})
	if Juego.tactil:
		return
	var l := OmniLight3D.new()
	l.light_color = Color(1, 0.5, 0.18)
	l.light_energy = 2.2
	l.omni_range = 9.0
	l.position = p + Vector3.UP * 0.5
	add_child(l)


func _refugio() -> void:
	var z := "refugio"
	var radio := 43.0
	var i := ruta.size() - 1
	while i > 0 and Vector2(ruta[i].x - refugio.x, ruta[i].z - refugio.z).length() < radio:
		i -= 1
	var fuera := -rumbo(i)
	puerta = Transform3D(Basis(Vector3.UP, atan2(fuera.x, fuera.z)), ruta[i])
	pon("refugio_marco", puerta, z)
	solido("refugio_marco", puerta)
	for s in [-1, 1]:
		var hoja := AnimatableBody3D.new()
		var mi := MeshInstance3D.new()
		mi.mesh = Juego.malla("refugio_hoja")
		hoja.add_child(mi)
		var c := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = Vector3(4.4, 6.4, 0.25)
		c.shape = b
		c.position = Vector3(2.2, 3.2, 0)
		hoja.add_child(c)
		add_child(hoja)
		hoja.global_transform = puerta * Transform3D(Basis(Vector3.UP, 0.0 if s < 0 else PI), Vector3(s * 4.45, 0, 0))
		hoja.set_meta("lado", s)
		_hojas.append(hoja)
	var a0 := atan2(puerta.origin.x - refugio.x, puerta.origin.z - refugio.z)
	var piezas := 43
	for k in piezas:
		var a := a0 + TAU * (k + 0.5) / piezas
		if absf(wrapf(a - a0, -PI, PI)) * radio < 9.0:
			continue
		for piso in 2:
			var t := Transform3D(Basis(Vector3.UP, a + _azar.randf_range(-0.03, 0.03)), refugio + Vector3(sin(a), 0, cos(a)) * (radio + _azar.randf_range(-0.2, 0.2)) + Vector3.UP * (piso * 2.6))
			t.origin.y = altura(t.origin.x, t.origin.z) - 0.15 + piso * 2.6
			pon(["contenedor_a", "contenedor_b", "contenedor_c"][_azar.randi() % 3], t, z)
			if piso == 0:
				caja(t * Transform3D(Basis(), Vector3(0, 2.6, 0)), Vector3(6.4, 5.3, 2.45))
	for s in [-1, 1]:
		caja(puerta * Transform3D(Basis(), Vector3(s * 8.2, 2.6, 0)), Vector3(4, 5.4, 2))
		pon("contenedor_c", puerta * Transform3D(Basis(), Vector3(s * 9.6, -0.1, -0.4)), z)
		pon("contenedor_a", puerta * Transform3D(Basis(), Vector3(s * 9.6, 2.5, -0.4)), z)
	var dentro := Transform3D(puerta.basis, refugio)
	for q in [["taller", 0, -16, 0.0], ["taller", -20, 0, 1.4], ["torre", 13, 27, 0.0], ["torre", -14, 26, 0.0], ["tienda", 18, 8, -1.2], ["tienda", 22, 0, -1.5], ["tienda", 20, -9, -1.9], ["hoguera", 9, 2, 0.0], ["castillete", 14, -27, 0.6], ["caja_madera", 7, -11, 0.2], ["caja_madera", 7.9, -11.6, 0.9], ["generador", -6, -11.5, 0.3], ["sofa", 11.2, 3, -1.6], ["sofa", 8.6, 4.8, 2.9], ["cajon_militar", 16, 11, 0.4], ["bombona", 5, -11, 0.0], ["llanta", -9.6, -10.2, 0.0], ["basura", 15, -7, 1.0], ["barril", 6, -20, 0.0], ["neumaticos", -8, -11, 0.4], ["barrera", 12, 14, 0.7]]:
		var t := _en(dentro, q[1], q[2], q[3])
		pon(q[0], t, z)
		if q[0] in ["taller", "torre", "castillete"]:
			solido(q[0], t)
		elif q[0] == "hoguera":
			_fuego(t.origin + Vector3.UP * 0.75)
		elif not q[0] in ["bombona", "llanta", "basura"]:
			caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(1.2, 0.8, 1.0))


func abre_puerta(abrir: bool) -> void:
	Juego.suena("porton", puerta.origin + Vector3.UP * 2, 6.0)
	var t := create_tween().set_parallel()
	for h in _hojas:
		var s: int = h.get_meta("lado")
		var fin := (0.0 if s < 0 else PI) + (s * -1.75 if abrir else 0.0)
		t.tween_property(h, "global_basis", puerta.basis * Basis(Vector3.UP, fin), 2.2).set_trans(Tween.TRANS_SINE)


func _camino() -> void:
	var z := "ruta"
	var quemado := StandardMaterial3D.new()
	quemado.albedo_texture = load("res://texturas/quemado.jpg")
	quemado.roughness = 1.0
	quemado.uv1_triplanar = true
	quemado.uv1_scale = Vector3.ONE * 0.5
	var restos := [load("res://coches/todoterreno/rival_carroceria.glb"), load("res://coches/buggy/rival_carroceria.glb"), load("res://coches/camion/rival_carroceria.glb")]
	var i := 14
	while i < ruta.size() - 22:
		i += _azar.randi_range(5, 9)
		if i > puente[0] - 6 and i < puente[1] + 6:
			continue
		var r := rumbo(i)
		var l := Vector3(-r.z, 0, r.x).normalized() * (1.0 if _azar.randf() < 0.5 else -1.0)
		var p := ruta[i]
		if Vector2(p.x - campo.origin.x, p.z - campo.origin.z).length() < 44.0:
			continue
		var gira := atan2(r.x, r.z)
		var q := _azar.randf()
		if q < 0.42:
			var t := Transform3D(Basis(Vector3.UP, gira) * Basis(Vector3.BACK, _azar.randf_range(-0.12, 0.12)), suelo(p + l * 10.0))
			pon("poste", t, z)
			caja(t * Transform3D(Basis(), Vector3(0, 2, 0)), Vector3(0.25, 4, 0.25))
		elif q < 0.6:
			var m: Node3D = restos[_azar.randi() % 3].instantiate()
			for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
				mi.material_override = quemado
				mi.visibility_range_end = 260.0
			add_child(m)
			var t := Transform3D(Basis(Vector3.UP, _azar.randf() * TAU) * Basis(Vector3.BACK, _azar.randf_range(-0.15, 0.15)), suelo(p + l * _azar.randf_range(8.5, 13)) - Vector3.UP * 0.35)
			m.global_transform = t
			caja(t * Transform3D(Basis(), Vector3(0, 0.75, 0)), Vector3(1.8, 1.5, 4.4))
		elif q < 0.72:
			var t := Transform3D(Basis(Vector3.UP, gira + _azar.randf_range(-0.5, 0.5)), suelo(p + l * 7.4))
			pon("barrera", t, z)
			caja(t * Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(2.2, 0.85, 0.42))
		elif q < 0.86:
			var e := Explosivo.new()
			add_child(e)
			e.global_transform = Transform3D(Basis(), suelo(p + l * 7.2))
		else:
			var t := Transform3D(Basis(Vector3.UP, gira + PI), suelo(p + l * 12))
			pon("cartel" if _azar.randf() < 0.4 else "totem", t, z)
	for q in [["ruina_a", -300, 250, 0.7], ["ruina_b", -345, 285, 2.2], ["ruina_c", -240, 318, 1.0], ["ruina_a", 126, 149, 2.9], ["ruina_c", 185, -75, 0.3], ["ruina_b", -115, -205, 1.8], ["ruina_a", 190, -275, 0.2], ["castillete", -70, -80, 0.4], ["castillete", 105, -262, 2.4], ["castillete", 215, 25, 1.1]]:
		var t := Transform3D(Basis(Vector3.UP, q[3]), Vector3(q[1], altura(q[1], q[2]) - 0.15, q[2]))
		pon(q[0], t, z)
		solido(q[0], t)
	# Muelle de carga del mineral, de Mundos 2.0, a la orilla del río
	var muelle: Node3D = load("res://escenario/muelle.glb").instantiate()
	add_child(muelle)
	muelle.global_transform = Transform3D(Basis(Vector3.UP, PI / 2).scaled(Vector3.ONE * 1.9), Vector3(46, 1.2, -274))


func _naturaleza() -> void:
	# Rocas de GeoloJS (Mundos 2.0) teñidas de mineral
	for q in [["torre_3", 26, 0.35, 0.9], ["columnas_3", 14, 0.6, 1.5], ["farallon_3", 12, 0.7, 1.6], ["mesa_3", 12, 0.8, 1.8], ["columnas_8", 10, 0.5, 1.4]]:
		var malla: Mesh = Juego.malla(q[0]).duplicate()
		var mat := StandardMaterial3D.new()
		mat.albedo_texture = load("res://texturas/roca.jpg")
		mat.uv1_triplanar = true
		mat.uv1_world_triplanar = true
		mat.uv1_scale = Vector3.ONE * 0.1
		mat.normal_enabled = true
		mat.normal_texture = load("res://texturas/roca_n.jpg")
		mat.albedo_color = Color(0.92, 0.74, 0.66)
		mat.roughness = 1.0
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED # las columnas tienen rendijas entre piezas
		malla.surface_set_material(0, mat)
		var radio := maxf(malla.get_aabb().size.x, malla.get_aabb().size.z) * 0.45
		var l: Array[Transform3D] = []
		var intentos := 0
		while l.size() < q[1] and intentos < 900:
			intentos += 1
			var x := _azar.randf_range(-470, 470)
			var y := _azar.randf_range(-470, 470)
			var e := _azar.randf_range(q[2], q[3])
			var h := altura(x, y)
			if h < 4.0 or _lejos_de_todo(x, y) < 13.0 + 7.0 * e or absf(altura(x + 5, y) - h) + absf(altura(x, y + 5) - h) > 3.0:
				continue
			var t := Transform3D(Basis(Vector3.UP, _azar.randf() * TAU).scaled(Vector3.ONE * e), Vector3(x, minf(h - 0.4 * e, _apoyo(x, y, radio * e) + 0.35 * e), y))
			l.append(t)
			solido(q[0], t, true)
		_muchos(malla, l, 520.0)
	_escaneadas()
	# Matorral seco y pitas
	var atlas := StandardMaterial3D.new()
	atlas.albedo_texture = load("res://texturas/plantas.webp")
	atlas.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	atlas.alpha_scissor_threshold = 0.45
	atlas.cull_mode = BaseMaterial3D.CULL_DISABLED
	atlas.albedo_color = Color(0.95, 0.78, 0.6)
	atlas.roughness = 1.0
	for q in [[1.1, 1.385, Rect2(0.57764, 0.49414, 0.08789, 0.13965), 420], [0.7, 1.091, Rect2(0.66064, 0.32031, 0.05859, 0.0752), 420], [0.45, 0.713, Rect2(0.7251, 0.3252, 0.05566, 0.07031), 520], [0.85, 0.912, Rect2(0.81055, 0.51367, 0.06445, 0.12012), 170]]:
		var v := PackedVector3Array()
		var nor := PackedVector3Array()
		var uv := PackedVector2Array()
		var ind := PackedInt32Array()
		var u: Rect2 = q[2]
		for k in 2:
			var a := k * PI / 2
			var d: Vector3 = Vector3(cos(a), 0, sin(a)) * q[1] / 2.0
			var b := v.size()
			v.append_array([-d, d, d + Vector3.UP * q[0], -d + Vector3.UP * q[0]])
			for w in 4:
				nor.append(Vector3.UP)
			# en el atlas la v crece hacia arriba
			uv.append_array([Vector2(u.position.x, 1.0 - u.position.y), Vector2(u.end.x, 1.0 - u.position.y), Vector2(u.end.x, 1.0 - u.end.y), Vector2(u.position.x, 1.0 - u.end.y)])
			ind.append_array([b, b + 1, b + 2, b, b + 2, b + 3])
		var m := _malla_de(v, nor, ind, uv)
		m.surface_set_material(0, atlas)
		var trozos := {}
		var puestos := 0
		var intentos := 0
		while puestos < q[3] and intentos < 5000:
			intentos += 1
			var x := _azar.randf_range(-460, 460)
			var y := _azar.randf_range(-460, 460)
			var h := altura(x, y)
			if h < 3.6 or _lejos_de_todo(x, y) < 7.5 or absf(altura(x + 3, y) - h) + absf(altura(x, y + 3) - h) > 2.2:
				continue
			puestos += 1
			var clave := Vector2i(floori(x / 240.0), floori(y / 240.0))
			if not trozos.has(clave):
				trozos[clave] = [] as Array[Transform3D]
			trozos[clave].append(Transform3D(Basis(Vector3.UP, _azar.randf() * TAU).scaled(Vector3.ONE * _azar.randf_range(0.8, 1.9)), Vector3(x, h - 0.05, y)))
		for clave in trozos:
			_muchos(m, trozos[clave], 170.0, false)


## Cantiles, peñas y árboles escaneados de Poly Haven
func _escaneadas() -> void:
	# nombre, cuántos, tamaño mínimo y máximo, distancia a la carretera, desnivel máximo, hundido, sólido
	for q in [["cantil_b", 14, 1.0, 1.9, 24.0, 4.5, 0.9, true], ["cantil_a", 18, 0.8, 1.7, 17.0, 4.0, 0.8, true], ["roca_a", 60, 0.9, 2.6, 8.6, 5.0, 0.12, true], ["roca_b", 46, 0.8, 2.2, 8.8, 5.0, 0.2, true], ["roca_c", 150, 0.7, 2.4, 7.2, 4.0, 0.08, false], ["aloe", 34, 0.8, 1.5, 9.0, 2.6, 0.05, false], ["arbol_seco", 26, 0.8, 1.4, 9.0, 2.6, 0.1, false], ["tronco", 24, 0.7, 1.3, 8.0, 2.0, 0.05, false]]:
		var malla: Mesh = Juego.malla(q[0])
		if q[0].begins_with("cantil") or q[0].begins_with("roca"):
			# El mismo mineral rojo del terreno
			(malla.surface_get_material(0) as BaseMaterial3D).albedo_color = Color(1.0, 0.7, 0.54)
		var radio := maxf(malla.get_aabb().size.x, malla.get_aabb().size.z) * 0.42
		var trozos := {}
		var puestos := 0
		var intentos := 0
		while puestos < q[1] and intentos < 2500:
			intentos += 1
			# La mitad, a la vista desde la carretera
			var x := _azar.randf_range(-470, 470)
			var y := _azar.randf_range(-470, 470)
			if puestos % 3 > 0:
				var i := _azar.randi_range(4, ruta.size() - 8)
				var r := rumbo(i)
				var a: float = (q[4] + _azar.randf() * _azar.randf() * 45.0) * (1.0 if _azar.randf() < 0.5 else -1.0)
				x = ruta[i].x - r.z * a
				y = ruta[i].z + r.x * a
			var e := _azar.randf_range(q[2], q[3])
			var h := altura(x, y)
			var dx := altura(x + 4, y) - altura(x - 4, y)
			var dz := altura(x, y + 4) - altura(x, y - 4)
			if absf(x) > 480.0 or absf(y) > 480.0 or h < 3.6 or _lejos_de_todo(x, y) < q[4] - 0.6 or absf(dx) + absf(dz) > q[5]:
				continue
			puestos += 1
			# Los cantiles dan la cara cuesta abajo
			var gira: float = atan2(-dx, -dz) + _azar.randf_range(-0.3, 0.3) if q[0].begins_with("cantil") else _azar.randf() * TAU
			var t := Transform3D(Basis(Vector3.UP, gira).scaled(Vector3.ONE * e), Vector3(x, (_apoyo(x, y, radio * e) if q[0].begins_with("roca") or q[0].begins_with("cantil") else h) - q[6] * e, y))
			if q[7]:
				solido(q[0], t, true)
			elif q[0] in ["aloe", "arbol_seco"]:
				caja(Transform3D(Basis(), Vector3(x, h + 1.2, y)), Vector3(0.35, 2.4, 0.35))
			var clave := Vector2i(floori(x / 320.0), floori(y / 320.0))
			if not trozos.has(clave):
				trozos[clave] = [] as Array[Transform3D]
			trozos[clave].append(t)
		for clave in trozos:
			_muchos(malla, trozos[clave], 520.0 if q[7] else 230.0, q[7] or q[0] == "aloe")


func _lejos_de_todo(x: float, z: float) -> float:
	var d := INF
	for i in range(0, ruta.size(), 3):
		d = minf(d, Vector2(ruta[i].x - x, ruta[i].z - z).length())
	d = minf(d, Vector2(campo.origin.x - x, campo.origin.z - z).length() - 32.0)
	d = minf(d, Vector2(refugio.x - x, refugio.z - z).length() - 46.0)
	return minf(d, Vector2(inicio.x - x, inicio.z - z).length() - 4.0)


func _muchos(m: Mesh, l: Array[Transform3D], lejos: float, sombra := true) -> void:
	if l.is_empty():
		return
	var centro := Vector3.ZERO
	for t in l:
		centro += t.origin / l.size()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = m
	mm.instance_count = l.size()
	for i in l.size():
		mm.set_instance_transform(i, Transform3D(l[i].basis, l[i].origin - centro))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.position = centro
	if not sombra:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = lejos + 170.0
	add_child(mi)
