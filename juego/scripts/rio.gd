class_name Rio
extends Mundo
## El valle del Tinto con la vía minera y el tren de vapor. El relieve sale de blender/rio_relieve.py y las piezas de blender/tren.py.

const COCHES := 3
const CARGA := Vector3(0, 0, -13.0) ## la vagoneta con la dinamita que cierra el tren
var despues := false ## once años después: tierra quemada, colisiones y el tren parado en la estación, mirando al puente
var tabla: Node3D ## el puente, suelto para poder tirarlo
var bomba: Node3D
var suelta_en := INF ## metros donde se queda la bomba, si ya va suelta
var conduce: Tren
var via: PackedVector3Array = [] ## la vía, cada 2 m
var marcha := 0.0 ## metros recorridos por el frente de la locomotora
var paso_tren := 8.0 ## m/s
var humea := 1.0
var loco: Node3D
var coches: Array[Node3D] = []
var cruce := Transform3D() ## centro del puente
var _ejes: Array = [] ## [nodo, radio]
var _bielas: Array = []
var _humo: CPUParticles3D
var _purga: Array[CPUParticles3D] = []
var _golpes := 0
var _plantas := PackedFloat32Array()


func _ready() -> void:
	_azar.seed = 1875
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://escenario/rio.json"))
	n = int(d.n)
	lado = d.lado
	paso = lado / (n - 1)
	for p in d.via:
		via.append(Vector3(p[0], p[1], p[2]))
	ruta = via
	puente = [-9, -9]
	inicio = via[40]
	refugio = via[0]
	campo = Transform3D(Basis(), via[60])
	cruce = Transform3D(Basis(Vector3.UP, d.puente[3]), Vector3(d.puente[0], d.puente[1], d.puente[2]))
	_solido = StaticBody3D.new()
	_solido.collision_layer = Juego.CAPA_MUNDO | Juego.CAPA_CAMARA
	add_child(_solido)
	_menudo = StaticBody3D.new()
	_menudo.collision_layer = Juego.CAPA_MUNDO
	add_child(_menudo)
	_cielo()
	_tinta()
	_relieve(d)
	_railes(int(d.puente_i))
	_estacion()
	if despues:
		_ruina()
	_monte()
	_vuelca_montones()
	if despues: # la ruta va ahora de la estación al puente
		via.reverse()
		ruta = via
		nivel_acido = 0.1
	_tren()
	situa(90.0 if not despues else largo_via() - 575.0)


func largo_via() -> float:
	return (via.size() - 1) * 2.0


## Marco de la vía contado como antes de darle la vuelta: metros desde el sur, mirando a la estación
func antiguo(metros: float, lateral := 0.0, alto := 0.0) -> Transform3D:
	var t := sobre_via(largo_via() - metros, -lateral, alto) if despues and ruta == via and via[0].x > via[-1].x else sobre_via(metros, lateral, alto)
	return Transform3D(t.basis * Basis(Vector3.UP, PI), t.origin) if despues and via[0].x > via[-1].x else t


func _tinta() -> void:
	var gira := 222.0
	if despues:
		gira = 205.0
		cielo.set_shader_parameter("vuelta", 0.605 - gira / 360.0)
		entorno.fog_density = 0.0030
		sol.light_energy = 1.45
		sol.rotation = Vector3(deg_to_rad(-27), deg_to_rad(gira), 0)
		return
	cielo.set_shader_parameter("foto", load("res://texturas/cielo_dia.webp"))
	cielo.set_shader_parameter("vuelta", 0.595 - gira / 360.0)
	cielo.set_shader_parameter("contraste", 1.0)
	cielo.set_shader_parameter("fuerza", 1.5)
	cielo.set_shader_parameter("tierra", Vector3(0.22, 0.20, 0.13))
	entorno.ambient_light_color = Color(0.60, 0.70, 0.86)
	entorno.ambient_light_energy = 0.62
	entorno.fog_light_color = Color(0.66, 0.74, 0.84)
	entorno.fog_density = 0.0009
	entorno.adjustment_saturation = 1.06
	entorno.adjustment_contrast = 1.06
	sol.light_color = Color(1.0, 0.94, 0.84)
	sol.light_energy = 1.3
	sol.rotation = Vector3(deg_to_rad(-44), deg_to_rad(gira), 0)
	sol.directional_shadow_max_distance = 90.0


func _relieve(d: Dictionary) -> void:
	var f := FileAccess.open("res://escenario/rio.bin", FileAccess.READ)
	var col := int(d.columnas)
	var fil := int(d.filas)
	var total := col * fil
	var v := f.get_buffer(total * 12).to_vector3_array()
	var nor := f.get_buffer(total * 12).to_vector3_array()
	var tono := f.get_buffer(total * 4)
	alturas = f.get_buffer(n * n * 4).to_float32_array()
	var ac := int(d.agua_c)
	var af := int(d.agua_f)
	var va := f.get_buffer(ac * af * 12).to_vector3_array()
	var hon := f.get_buffer(ac * af)
	_plantas = f.get_buffer(int(d.plantas) * 20).to_float32_array()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/valle.gdshader")
	for t in ["orilla", "orilla_n", "monte", "corte", "corte_n", "balasto"]:
		mat.set_shader_parameter(t, load("res://texturas/%s.jpg" % t))
	mat.set_shader_parameter("ceniza", 1.0 if despues else 0.0)
	var trozos := 10
	var q := (col - 1) / trozos
	for s in trozos:
		var vv := v.slice(s * q * fil, ((s + 1) * q + 1) * fil)
		var nn := nor.slice(s * q * fil, ((s + 1) * q + 1) * fil)
		var cc := PackedColorArray()
		cc.resize(vv.size())
		for i in vv.size():
			var k := (s * q * fil + i) * 4
			cc[i] = Color8(tono[k], tono[k + 1], tono[k + 2], tono[k + 3])
		var ind := _indices(q, fil)
		_pinta(_malla_de(vv, nn, ind, PackedVector2Array(), cc), mat)
		if despues:
			_choca(vv, ind)
	var agua := ShaderMaterial.new()
	agua.shader = load("res://sombreadores/tinto.gdshader")
	agua.set_shader_parameter("ondas", load("res://texturas/suelo_n.jpg"))
	agua.set_shader_parameter("fondo", load("res://texturas/orilla.jpg"))
	var na := PackedVector3Array()
	na.resize(va.size())
	na.fill(Vector3.UP)
	var ca := PackedColorArray()
	ca.resize(va.size())
	for i in va.size():
		ca[i] = Color8(hon[i], 0, 0)
	_pinta(_malla_de(va, na, _indices(ac - 1, af), PackedVector2Array(), ca), agua)


func _choca(v: PackedVector3Array, ind: PackedInt32Array) -> void:
	var caras := PackedVector3Array()
	for i in range(0, ind.size(), 3):
		var a := v[ind[i]]
		var b := v[ind[i + 1]]
		var c := v[ind[i + 2]]
		if (b - a).cross(c - a).length_squared() > 0.000001 and minf(a.y, minf(b.y, c.y)) < 60.0:
			caras.append_array([a, b, c])
	var forma := ConcavePolygonShape3D.new()
	forma.backface_collision = true
	forma.set_faces(caras)
	var c := CollisionShape3D.new()
	c.shape = forma
	_solido.add_child(c)


func _indices(columnas: int, filas: int) -> PackedInt32Array:
	var ind := PackedInt32Array()
	for c in columnas:
		for r in filas - 1:
			var a := c * filas + r
			var b := a + filas
			ind.append_array([a, b, a + 1, a + 1, b, b + 1])
	return ind


func _pinta(malla: ArrayMesh, mat: Material) -> MeshInstance3D:
	malla.surface_set_material(0, mat)
	var mi := MeshInstance3D.new()
	mi.mesh = malla
	add_child(mi)
	return mi


## Punto de la vía a tantos metros del principio
func en_via(metros: float) -> Vector3:
	var k := clampf(metros / 2.0, 0.0, via.size() - 1.001)
	return via[int(k)].lerp(via[int(k) + 1], k - int(k))


## Marco apoyado en la vía, mirando hacia delante, desplazado a la izquierda
func sobre_via(metros: float, lateral := 0.0, alto := 0.0) -> Transform3D:
	var r := (en_via(metros + 1.0) - en_via(metros - 1.0)).normalized()
	var b := Basis(Vector3.UP, atan2(r.x, r.z))
	return Transform3D(b, en_via(metros) + b * Vector3(lateral, alto, 0))


func _railes(ip: int) -> void:
	var z := "rio"
	for i in int(via.size() * 2.0 / 0.62) - 4:
		var s := 2.0 + i * 0.62
		if absf(s - ip * 2.0) > 24.2:
			pon("traviesa", sobre_via(s, _azar.randf_range(-0.03, 0.03)), z + str(int(s / 90.0)))
	# Carriles de sección cuadrada con la cabeza pulida
	var oxido := StandardMaterial3D.new()
	oxido.albedo_color = Color(0.26, 0.15, 0.10)
	oxido.roughness = 0.8
	var pulido := StandardMaterial3D.new()
	pulido.albedo_color = Color(0.62, 0.60, 0.58)
	pulido.metallic = 0.85
	pulido.roughness = 0.28
	for desvio in [0.0, -4.2, -8.0]:
		var a := 0.0 if desvio == 0.0 else 560.0
		var b := via.size() * 2.0 - 4.0 if desvio == 0.0 else 640.0
		for s in [-0.555, 0.555]:
			_carril(a, b, desvio + s, oxido, pulido)
		if desvio != 0.0:
			for i in int((b - a) / 0.62):
				pon("traviesa", sobre_via(a + i * 0.62, desvio), z)
	tabla = Node3D.new()
	add_child(tabla)
	tabla.global_transform = cruce
	_pieza(tabla, "puente")
	if despues:
		caja(cruce * Transform3D(Basis(), Vector3(0, -0.22, 0)), Vector3(4.4, 0.4, 52.0))
		for s in [-1, 1]:
			caja(cruce * Transform3D(Basis(), Vector3(s * 2.1, 1.6, 0)), Vector3(0.3, 4.0, 48.0))
	for s in [-1, 1]:
		pon("pila", cruce * Transform3D(Basis(), Vector3(0, 0, s * 24.6)), z)
	for i in 15:
		var s := 40.0 + i * 46.0
		if absf(s - ip * 2.0) > 30.0:
			var t := sobre_via(s, 3.6)
			t.origin = suelo(t.origin)
			pon("poste_hilo", t, z)
			if despues:
				caja(t * Transform3D(Basis(), Vector3(0, 1.5, 0)), Vector3(0.3, 3, 0.3))


func _carril(a: float, b: float, lateral: float, oxido: Material, pulido: Material) -> void:
	for parte in 2:
		var perfil: Array = [Vector2(-0.055, 0.0), Vector2(-0.02, 0.03), Vector2(-0.02, 0.085), Vector2(-0.034, 0.09), Vector2(-0.034, 0.12)] if parte == 0 else [Vector2(-0.034, 0.12), Vector2(0.034, 0.12)]
		if parte == 0:
			var otro: Array = []
			for q: Vector2 in perfil:
				otro.push_front(Vector2(-q.x, q.y))
			perfil = perfil + otro
		var v := PackedVector3Array()
		var nn := PackedVector3Array()
		var ind := PackedInt32Array()
		var pasos := int((b - a) / 2.0)
		for i in pasos + 1:
			var t := sobre_via(a + i * 2.0, lateral)
			for q: Vector2 in perfil:
				v.append(t * Vector3(q.x, q.y - 0.12, 0))
				nn.append(t.basis * (Vector3.UP if parte else Vector3(signf(q.x), 0.35, 0).normalized()))
		var m := perfil.size()
		for i in pasos:
			for k in m - 1:
				if parte == 0 and k == m / 2 - 1:
					continue
				var o := i * m + k
				ind.append_array([o, o + 1, o + m, o + 1, o + m + 1, o + m])
		_pinta(_malla_de(v, nn, ind, PackedVector2Array(), PackedColorArray()), pulido if parte else oxido)


func _estacion() -> void:
	var z := "rio"
	var a := sobre_via(600.0, 2.95)
	pon("anden", a, z)
	for q in [[-19.2, 0.0], [19.2, PI]]:
		pon("rampa", a * Transform3D(Basis(Vector3.UP, q[1]), Vector3(0, 0, q[0])), z)
	if despues:
		caja(a * Transform3D(Basis(), Vector3(0, 0.1, 0)), Vector3(3.1, 1.04, 34.1))
		caja(a * Transform3D(Basis(), Vector3(6.4, 2.5, 0)), Vector3(5.3, 4.4, 11.1))
		for s in [-1, 1]:
			caja(a * Transform3D(Basis(Vector3.RIGHT, s * 0.166), Vector3(0, 0.047, s * 19.7)), Vector3(3.0, 0.3, 5.6))
	pon("estacion", a * Transform3D(Basis(Vector3.UP, PI), Vector3(6.4, 0.6, 0)), z)
	pon("cartel_estacion", a * Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(0.9, 0.62, -11)), z)
	for y in [-7.0, 8.5, 12.0]:
		pon("banco", a * Transform3D(Basis(Vector3.UP, PI), Vector3(0.9, 0.62, y)), z)
	for q in [["caja_madera", -9.0, 0.3], ["caja_madera", -9.9, -0.2], ["barril", 6.6, 0.0], ["bidon", 14.0, 0.0]]:
		pon(q[0], a * Transform3D(Basis(Vector3.UP, q[2]), Vector3(0.5, 0.62, q[1])), z)
	# Vagonetas olvidadas en las vías muertas, como en las cocheras de verdad
	for i in 9:
		_vagoneta(572.0 + i * 3.75, -4.2, i % 3 == 1)
	for i in 6:
		_vagoneta(588.0 + i * 3.75, -8.0, i % 2 == 0)


func _vagoneta(s: float, lateral: float, llena: bool) -> void:
	var t := sobre_via(s, lateral)
	pon("vagoneta_llena" if llena else "vagoneta", t, "rio")
	if despues:
		caja(t * Transform3D(Basis(), Vector3(0, 0.9, 0)), Vector3(2.0, 1.8, 3.2))
	for y in [-0.85, 0.85]:
		pon("eje_menor", t * Transform3D(Basis().scaled(Vector3(0.95, 0.9, 0.9)), Vector3(0, 0.36, y)), "rio")


## Dos tarjetas cruzadas con el ejemplar entero: [columna, fila] de cada cara en el atlas
func _tarjeta(a: Vector2, b: Vector2, recorte := 0.0) -> ArrayMesh:
	var v := PackedVector3Array()
	var nn := PackedVector3Array()
	var uv := PackedVector2Array()
	var ind := PackedInt32Array()
	for k in 2:
		var q: Vector2 = [a, b][k]
		var eje: Vector3 = [Vector3.RIGHT, Vector3.BACK][k]
		var o := v.size()
		for p in [Vector2(-0.5, 0), Vector2(0.5, 0), Vector2(0.5, 1), Vector2(-0.5, 1)]:
			v.append(eje * p.x + Vector3.UP * (p.y - recorte))
			nn.append(Vector3.UP)
			uv.append(Vector2((q.x + clampf(p.x + 0.5, 0.004, 0.996)) / 4.0, (q.y + 1.0 - clampf(p.y, 0.004, 0.996)) / 2.0))
		ind.append_array([o, o + 1, o + 2, o, o + 2, o + 3])
	return _malla_de(v, nn, ind, uv, PackedColorArray())


func _monte() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/plantas.gdshader")
	mat.set_shader_parameter("hoja", load("res://texturas/monte_plantas.webp"))
	mat.set_shader_parameter("ceniza", 1.0 if despues else 0.0)
	# malla y sombra de cada clase
	var clases := [
		[_tarjeta(Vector2(0, 0), Vector2(1, 0)), true], [_tarjeta(Vector2(2, 0), Vector2(3, 0)), true], [_tarjeta(Vector2(0, 1), Vector2(1, 1)), true],
		[_tarjeta(Vector2(2, 1), Vector2(2, 1), 0.04), false], [_tarjeta(Vector2(3, 1), Vector2(3, 1), 0.04), false],
	]
	for c in clases.size():
		var q: Array = clases[c]
		var trozos := {}
		for i in range(0, _plantas.size(), 5):
			if int(_plantas[i]) != c or despues and i % 3 != 0: # ardió la mayoría
				continue
			var p := Vector3(_plantas[i + 1], _plantas[i + 2] - 0.12, _plantas[i + 3])
			var clave := int((p.x + 340.0) / 68.0)
			if not trozos.has(clave):
				trozos[clave] = []
			var e := _plantas[i + 4]
			trozos[clave].append(Transform3D(Basis(Vector3.UP, _azar.randf() * TAU).scaled(Vector3(e * _azar.randf_range(0.85, 1.15), e, e)), p))
		for clave in trozos:
			var l: Array = trozos[clave]
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.mesh = q[0]
			mm.instance_count = l.size()
			for i in l.size():
				mm.set_instance_transform(i, l[i])
				var g := _azar.randf_range(0.62, 1.0)
				mm.set_instance_color(i, Color(g * _azar.randf_range(0.92, 1.15), g, g * _azar.randf_range(0.7, 0.95)))
			var mi := MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.material_override = mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if q[1] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
	# Peñas en la orilla
	for i in 90:
		var x := _azar.randf_range(-300, 300)
		var p := Vector3(x, 0, _eje_rio(x) + (1 if i % 2 else -1) * _azar.randf_range(11, 24))
		p.y = altura(p.x, p.z)
		if p.y < 0.1 or p.y > 3.5 or p.distance_to(via[_cerca_via(p)]) < 5.0:
			continue
		var e := _azar.randf_range(0.5, 1.5)
		pon(["roca_b", "roca_c", "roca_a"][i % 3], Transform3D(Basis(Vector3.UP, _azar.randf() * TAU).scaled(Vector3.ONE * e), p - Vector3.UP * 0.2 * e), "rio")


func _eje_rio(x: float) -> float:
	return 38.0 * sin(x / 47.0 + 0.4) + 14.0 * sin(x / 23.5 + 1.7) * smoothstep(340.0, 100.0, absf(x))


func _cerca_via(p: Vector3) -> int:
	var mejor := 0
	var d := INF
	for i in range(0, via.size(), 3):
		var q := Vector2(via[i].x - p.x, via[i].z - p.z).length_squared()
		if q < d:
			d = q
			mejor = i
	return mejor


## Lo que han hecho Los Últimos con Talleres Mina
func _ruina() -> void:
	var z := "rio"
	for q in [["totem", 556, -2.6, 0.0], ["totem", 556, 3.0, 0.0], ["hoguera", 590, -10.4, 0.0], ["hoguera", 632, 1.8, 0.0], ["barrera", 566, 2.6, 0.2], ["barrera", 571, -2.2, -0.3], ["barrera", 584, -6.2, 0.5], ["barrera", 618, -2.0, 0.0], ["barrera", 548, 0.4, 0.1], ["neumaticos", 562, -7.0, 0.0], ["neumaticos", 622, -6.0, 0.0], ["cajon_militar", 606, -11.0, 0.4], ["barril", 569, -10.5, 0.0], ["barril_azul", 570, -10.9, 0.0], ["generador", 615, -11.2, 0.3], ["contenedor_a", 640, -8.0, 0.1], ["barrera", 524, 2.4, 0.4], ["neumaticos", 532, -2.6, 0.0]]:
		var t := sobre_via(q[1], q[2])
		t.origin = suelo(t.origin)
		t.basis = t.basis * Basis(Vector3.UP, q[3])
		pon(q[0], t, z)
		match q[0]:
			"hoguera":
				caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.55, 0.9, 0.55))
				_fuego(t.origin + Vector3.UP * 0.75)
			"contenedor_a": solido(q[0], t)
			"barrera": caja(t * Transform3D(Basis(), Vector3(0, 0.42, 0)), Vector3(2.2, 0.85, 0.42))
			_: caja(t * Transform3D(Basis(), Vector3(0, 0.4, 0)), Vector3(0.9, 0.8, 0.8))
	for q in [[563, 1.6], [580, -10.2], [613, -5.6], [628, -3.0]]:
		var b := Explosivo.new()
		add_child(b)
		b.global_position = suelo(sobre_via(q[0], q[1]).origin)
	for i in 28: # nadie se sale del valle
		var a := TAU * i / 28
		caja(Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 335.0, 40, cos(a) * 335.0)), Vector3(80, 120, 2))
	caja(Transform3D(Basis(), Vector3(0, -4.0, 0)), Vector3(700, 1, 700))


# ---------- El tren ----------
func _pieza(padre: Node3D, nombre: String, donde := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = Juego.malla(nombre)
	padre.add_child(mi)
	mi.position = donde
	return mi


func _tren() -> void:
	loco = Node3D.new()
	add_child(loco)
	_pieza(loco, "loco")
	for y in [-1.45, 0.0, 1.45]:
		_ejes.append([_pieza(loco, "eje_motriz", Vector3(0, 0.53, y)), 0.53])
	for s in [-1.0, 1.0]:
		_bielas.append([_pieza(loco, "biela"), _pieza(loco, "biela_motriz"), _pieza(loco, "cruceta"), s])
	for i in (2 if despues else COCHES):
		var c := Node3D.new()
		add_child(c)
		_pieza(c, "coche_viejo" if despues else "coche")
		for y in [-3.37, -2.13, 2.13, 3.37]:
			_ejes.append([_pieza(c, "eje_menor", Vector3(0, 0.40, y)), 0.40])
		coches.append(c)
	if despues:
		_pieza(loco, "kit_morro", Vector3(0, 0.62, 4.15))
		_pieza(loco, "totem", Vector3(0, 1.1, 3.7)).scale = Vector3.ONE * 0.55
		bomba = Node3D.new()
		add_child(bomba)
		_pieza(bomba, "vagoneta_llena")
		for y in [-0.85, 0.85]:
			_ejes.append([_pieza(bomba, "eje_menor", Vector3(0, 0.36, y)), 0.36])
		for q in [[-0.3, 0.5], [0.35, -0.4], [0.0, 0.0]]:
			_pieza(bomba, "kit_carga", Vector3(q[0], 1.62, q[1])).rotation.y = q[0] * 3.0
	_humo = Juego.particulas(Vector3.ZERO, 170, 6.5, Color(0.93, 0.93, 0.95, 0.62), 8.5, 6.0, {"una": false, "golpe": 0.0, "abre": 9.0, "gravedad": Vector3(0.7, 0.55, 0.3), "roce": 0.9, "medio": Color(0.80, 0.80, 0.83, 0.45), "hasta": Color(0.72, 0.73, 0.77), "crece": [[0.0, 0.12], [0.12, 0.40], [0.4, 0.7], [1.0, 1.0]]})
	for s in [-1.0, 1.0]:
		_purga.append(Juego.particulas(Vector3.ZERO, 26, 1.3, Color(0.97, 0.97, 1.0, 0.55), 1.5, 3.2, {"una": false, "golpe": 0.0, "abre": 16.0, "hacia": Vector3(s, -0.1, 0.2), "gravedad": Vector3(0, 0.8, 0), "roce": 1.6, "hasta": Color(0.9, 0.9, 0.93), "crece": [[0.0, 0.15], [1.0, 1.0]]}))


## Pone el tren con el frente de la locomotora a esos metros
func situa(metros: float) -> void:
	marcha = metros
	_apoya(loco, metros - 4.1, 1.45)
	for i in coches.size():
		_apoya(coches[i], metros - 13.0 - i * 9.0, 2.75)
	if bomba:
		_apoya(bomba, minf(metros - 27.6, suelta_en), 0.85)
	for q in _ejes:
		(q[0] as Node3D).rotation.x = fmod(metros / q[1], TAU)
	for q in _bielas:
		var a := metros / 0.53 + (PI / 2 if q[3] > 0.0 else 0.0)
		var x: float = q[3] * 0.80
		# La muñequilla está arriba (+Y) con giro cero
		var p := Vector3(x, 0.53 + 0.24 * cos(a), 0.24 * sin(a))
		(q[0] as Node3D).position = p
		var b := p + Vector3(q[3] * 0.05, 0, 0)
		var alza := asin(clampf((0.60 - b.y) / 1.7, -1.0, 1.0))
		(q[1] as Node3D).transform = Transform3D(Basis(Vector3.RIGHT, -alza), b)
		(q[2] as Node3D).position = Vector3(b.x, 0.60, b.z + 1.7 * cos(alza))


func _apoya(nodo: Node3D, s: float, medio: float) -> void:
	var a := en_via(s - medio)
	var b := en_via(s + medio)
	var r := b - a
	nodo.transform = Transform3D(Basis(Vector3.UP, atan2(r.x, r.z)), (a + b) * 0.5)


func _process(delta: float) -> void:
	if conduce: # lo lleva el cuerpo físico: aquí solo se dibuja entre dos pasos
		paso_tren = conduce.velocidad
		situa(conduce.entre(Engine.get_physics_interpolation_fraction()))
	else:
		situa(marcha + paso_tren * delta)
	_humo.global_position = loco.global_transform * Vector3(0, 3.6, 3.18)
	_humo.emitting = humea > 0.05
	if despues: # quemando lo que pillan: humo más pardo, y claro al conducir para ver la vía
		_humo.color = _humo.color.lerp(Color(0.55, 0.50, 0.47, 0.2 if conduce and not conduce.intacto else 0.5), 1.0 - exp(-2.0 * delta))
	for i in 2:
		_purga[i].global_position = loco.global_transform * Vector3((i * 2 - 1) * 1.0, 0.55, 3.1)
		_purga[i].emitting = humea > 0.6
	# Cuatro golpes de escape por vuelta de rueda
	var g := int(marcha / (TAU * 0.53) * 2.0)
	if g != _golpes and paso_tren > 0.3:
		_golpes = g
		Juego.suena("escape", loco.global_position + Vector3.UP * 3.0, 5.0 if g % 2 else 2.0, 0.85)
	if int(marcha / 11.0) != int((marcha - paso_tren * delta) / 11.0):
		Juego.suena("traqueteo", coches[0].global_position, -2.0)
