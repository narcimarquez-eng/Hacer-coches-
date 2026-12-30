extends Node
## Lo que comparten todas las piezas: referencias, mandos, ajustes, sonido y efectos.

const CAPA_MUNDO := 1
const CAPA_JUGADOR := 2
const CAPA_ENEMIGO := 4
const CAPA_VEHICULO := 8
const CAPA_CAMARA := 16 ## lo bastante grande para apartar la cámara
const ACCIONES := {
	"adelante": [KEY_W, KEY_UP], "atras": [KEY_S, KEY_DOWN], "izquierda": [KEY_A, KEY_LEFT], "derecha": [KEY_D, KEY_RIGHT],
	"correr": [KEY_SHIFT], "rodar": [KEY_SPACE], "usar": [KEY_E], "recargar": [KEY_R], "molotov": [KEY_G], "cambiar": [KEY_Q], "pausa": [KEY_ESCAPE, KEY_P],
	"arma1": [KEY_1], "arma2": [KEY_2], "arma3": [KEY_3],
}
const BOTONES := {"correr": JOY_BUTTON_LEFT_STICK, "rodar": JOY_BUTTON_B, "usar": JOY_BUTTON_Y, "recargar": JOY_BUTTON_X, "molotov": JOY_BUTTON_LEFT_SHOULDER, "cambiar": JOY_BUTTON_RIGHT_SHOULDER, "pausa": JOY_BUTTON_START}

var mundo: Node3D
var jugador: CharacterBody3D
var hud: CanvasLayer
var mision: Node
var camara: Camera3D
var tactil := false
var con_mando := false
var punto := 0 ## punto de control desde el que se empieza al cargar
var saltar_menu := false
var control := false ## el jugador manda
var bajas := 0
var reloj := 0.0 ## segundos de juego, sin contar pausas
var datos := ConfigFile.new()
var _utileria := {}
var _voces: Array[AudioStreamPlayer3D] = []
var _voz := 0
var _planas: Array[AudioStreamPlayer] = []
var _plana := 0
var _musica: AudioStreamPlayer
var _pista := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	tactil = DisplayServer.is_touchscreen_available()
	datos.load("user://partida.cfg")
	ajusta()
	get_tree().root.size_changed.connect(ajusta)
	for accion: String in ACCIONES:
		InputMap.add_action(accion)
		for tecla: Key in ACCIONES[accion]:
			var e := InputEventKey.new()
			e.physical_keycode = tecla
			InputMap.action_add_event(accion, e)
		if BOTONES.has(accion):
			var b := InputEventJoypadButton.new()
			b.button_index = BOTONES[accion]
			InputMap.action_add_event(accion, b)
	for eje in [["izquierda", JOY_AXIS_LEFT_X, -1.0], ["derecha", JOY_AXIS_LEFT_X, 1.0], ["adelante", JOY_AXIS_LEFT_Y, -1.0], ["atras", JOY_AXIS_LEFT_Y, 1.0], ["disparar", JOY_AXIS_TRIGGER_RIGHT, 1.0], ["apuntar", JOY_AXIS_TRIGGER_LEFT, 1.0]]:
		if not InputMap.has_action(eje[0]):
			InputMap.add_action(eje[0])
		var m := InputEventJoypadMotion.new()
		m.axis = eje[1]
		m.axis_value = eje[2]
		InputMap.action_add_event(eje[0], m)
	for i in 14:
		var v := AudioStreamPlayer3D.new()
		v.unit_size = 14.0
		v.max_distance = 220.0
		v.attenuation_filter_cutoff_hz = 20500.0
		add_child(v)
		_voces.append(v)
	for i in 5:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_planas.append(p)
	_musica = AudioStreamPlayer.new()
	_musica.volume_db = -13.0
	add_child(_musica)


## Letra más grande en pantallas táctiles y 3D a la resolución que aguante el aparato
func ajusta() -> void:
	var v := get_tree().root
	v.content_scale_factor = 1.25 if tactil else 1.0
	v.msaa_3d = Viewport.MSAA_DISABLED if tactil else Viewport.MSAA_2X
	_nitidez = clampf((760.0 if tactil else 1080.0) / maxf(v.size.y, 1.0), 0.4, 1.0)
	v.scaling_3d_scale = _nitidez


var _nitidez := 1.0
var _lento := 0.0
func _process(delta: float) -> void:
	if not control or get_tree().paused:
		return
	_lento = maxf(_lento + (delta if Engine.get_frames_per_second() < 27 else -delta), 0.0)
	if _lento > 4.0 and _nitidez > 0.45:
		_lento = 0.0
		_nitidez = maxf(_nitidez - 0.12, 0.45)
		get_tree().root.scaling_3d_scale = _nitidez


func _physics_process(delta: float) -> void:
	if not get_tree().paused:
		reloj += delta


var _toque := -9999 ## el navegador puede inventar un ratón tras cada toque
## El dedo enseña los mandos táctiles; un ratón de verdad los quita
func _input(evento: InputEvent) -> void:
	if evento is InputEventJoypadButton or evento is InputEventJoypadMotion and absf(evento.axis_value) > 0.4:
		con_mando = true
	elif evento is InputEventMouseMotion and evento.device != InputEvent.DEVICE_ID_EMULATION:
		con_mando = false
	if evento is InputEventScreenTouch:
		_toque = Time.get_ticks_msec()
	if evento is InputEventScreenTouch and not tactil:
		tactil = true
		ajusta()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif evento is InputEventMouseButton and Time.get_ticks_msec() - _toque > 1500 and evento.device != InputEvent.DEVICE_ID_EMULATION and evento.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		if tactil:
			tactil = false
			ajusta()
		if control:
			if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
				return
			var accion := "disparar" if evento.button_index == MOUSE_BUTTON_LEFT else "apuntar"
			if evento.pressed:
				Input.action_press(accion)
			else:
				Input.action_release(accion)


## Da o quita el mando al jugador
func manda(si: bool) -> void:
	control = si
	for a in ["disparar", "apuntar", "adelante", "atras", "izquierda", "derecha", "correr"]:
		Input.action_release(a)
	if not tactil and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if si else Input.MOUSE_MODE_VISIBLE


## Olvida lo que era de la escena anterior
func limpia() -> void:
	mundo = null
	jugador = null
	hud = null
	mision = null
	camara = null
	control = false


func guarda(clave: String, valor: Variant) -> void:
	datos.set_value("partida", clave, valor)
	datos.save("user://partida.cfg")


func lee(clave: String, por_defecto: Variant) -> Variant:
	return datos.get_value("partida", clave, por_defecto)


## Malla de la utilería por su nombre
func malla(nombre: String) -> Mesh:
	# Las piezas de la corta solo se cargan si hacen falta
	for ruta in ["res://escenario/utileria.glb", "res://escenario/rocas.glb", "res://escenario/polyhaven.glb", "res://escenario/corta_piezas.glb", "res://escenario/tren.glb", "res://escenario/satelite.glb"]:
		if _utileria.has(nombre):
			break
		if not _utileria.has(ruta):
			_utileria[ruta] = null
			var escena: Node = load(ruta).instantiate()
			for m: MeshInstance3D in escena.find_children("*", "MeshInstance3D", true, false):
				_utileria[str(m.name)] = m.mesh
			escena.free()
	return _utileria[nombre]


func suena(nombre: String, donde: Vector3, volumen := 0.0, tono := 1.0) -> void:
	var v := _voces[_voz]
	_voz = (_voz + 1) % _voces.size()
	v.stream = load("res://sonidos/%s.wav" % nombre)
	v.global_position = donde
	v.volume_db = volumen
	v.pitch_scale = tono * randf_range(0.94, 1.06)
	v.play()


func suena_plano(nombre: String, volumen := -6.0, tono := 1.0) -> void:
	var v := _planas[_plana]
	_plana = (_plana + 1) % _planas.size()
	v.stream = load("res://sonidos/%s.wav" % nombre)
	v.volume_db = volumen
	v.pitch_scale = tono
	v.play()


func musica(nombre: String) -> void:
	if nombre == _pista:
		return
	_pista = nombre
	if nombre == "":
		_musica.stop()
		return
	var pista: AudioStreamOggVorbis = load("res://sonidos/musica_%s.ogg" % nombre)
	pista.loop = true
	_musica.stream = pista
	_musica.play()


func particulas(donde: Vector3, cuantas: int, vida: float, color: Color, tam: float, rapidez: float, extra := {}) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.emitting = false
	p.one_shot = extra.get("una", true)
	p.explosiveness = extra.get("golpe", 0.95)
	p.amount = cuantas
	p.lifetime = vida
	p.direction = extra.get("hacia", Vector3.UP)
	p.spread = extra.get("abre", 70.0)
	p.gravity = extra.get("gravedad", Vector3(0, -6, 0))
	p.initial_velocity_min = rapidez * 0.35
	p.initial_velocity_max = rapidez
	p.damping_min = extra.get("roce", 1.0)
	p.damping_max = extra.get("roce", 1.0) * 1.5
	p.scale_amount_min = tam * 0.6
	p.scale_amount_max = tam
	p.angle_min = -180.0
	p.angle_max = 180.0
	var crece := Curve.new()
	for q in extra.get("crece", [[0.0, 1.0], [1.0, 0.2]]):
		crece.add_point(Vector2(q[0], q[1]))
	p.scale_amount_curve = crece
	var g := Gradient.new()
	g.set_color(0, color)
	var fin: Color = extra.get("hasta", color)
	fin.a = 0.0
	g.set_color(1, fin)
	if extra.has("medio"):
		g.add_point(0.35, extra["medio"])
	p.color_ramp = g
	p.mesh = extra.get("malla", _cuadro(extra.get("brilla", false)))
	mundo.add_child(p)
	p.global_position = donde
	p.emitting = true
	if p.one_shot:
		get_tree().create_timer(vida + 0.3, false).timeout.connect(p.queue_free)
	return p


var _cuadros := {}
func _cuadro(brilla: bool) -> Mesh:
	if not _cuadros.has(brilla):
		var q := QuadMesh.new()
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.billboard_keep_scale = true
		m.vertex_color_use_as_albedo = true
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if brilla else BaseMaterial3D.BLEND_MODE_MIX
		var t := GradientTexture2D.new()
		t.width = 64
		t.height = 64
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(0.5, 0.02)
		var g := Gradient.new()
		g.set_color(0, Color.WHITE)
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.45, Color(1, 1, 1, 0.75))
		t.gradient = g
		m.albedo_texture = t
		q.material = m
		_cuadros[brilla] = q
	return _cuadros[brilla]


func explosion(donde: Vector3, radio := 6.0, dano := 90.0, quien: Node = null) -> void:
	suena("explosion", donde, 6.0)
	particulas(donde, 26, 0.55, Color(1, 0.85, 0.45, 1), 3.4, 9.0, {"brilla": true, "medio": Color(1, 0.4, 0.08, 0.9), "hasta": Color(0.4, 0.05, 0.0), "gravedad": Vector3(0, 3, 0), "roce": 6.0, "crece": [[0.0, 0.4], [0.3, 1.0], [1.0, 0.6]]})
	particulas(donde + Vector3.UP * 0.5, 18, 2.6, Color(0.12, 0.09, 0.08, 0.85), 5.0, 6.0, {"hasta": Color(0.3, 0.24, 0.2), "gravedad": Vector3(0.6, 2.2, 0), "roce": 3.0, "crece": [[0.0, 0.3], [0.4, 0.8], [1.0, 1.3]]})
	particulas(donde, 14, 1.4, Color(0.6, 0.4, 0.3), 0.8, 17.0, {"malla": malla("metralla"), "gravedad": Vector3(0, -14, 0), "roce": 0.2, "crece": [[0.0, 1.0], [1.0, 0.8]]})
	var luz := OmniLight3D.new()
	luz.light_color = Color(1, 0.55, 0.2)
	luz.light_energy = 9.0
	luz.omni_range = radio * 3.0
	mundo.add_child(luz)
	luz.global_position = donde + Vector3.UP
	var t := luz.create_tween()
	t.tween_property(luz, "light_energy", 0.0, 0.5)
	t.tween_callback(luz.queue_free)
	if camara and is_instance_valid(camara) and jugador:
		jugador.tiembla(clampf(1.6 - donde.distance_to(jugador.global_position) / 26.0, 0.0, 1.0))
	for otro in get_tree().get_nodes_in_group("danable"):
		if otro == quien or not is_instance_valid(otro):
			continue
		var d: float = (otro.cerca(donde) if otro is Coche else otro.global_position).distance_to(donde)
		if d < radio:
			otro.danar(dano * (1.0 - pow(d / radio, 2.0) * 0.8), donde, quien)


func estela(desde: Vector3, hasta: Vector3) -> void:
	var largo := desde.distance_to(hasta)
	if largo < 1.5:
		return
	var m := MeshInstance3D.new()
	var c := BoxMesh.new()
	c.size = Vector3(0.022, 0.022, minf(largo, 7.0))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1, 0.8, 0.4)
	c.material = mat
	m.mesh = c
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mundo.add_child(m)
	var dir := (hasta - desde).normalized()
	m.look_at_from_position(desde + dir * c.size.z * 0.5, hasta, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT)
	var t := m.create_tween()
	t.tween_property(m, "global_position", hasta - dir * c.size.z * 0.5, largo / 260.0)
	t.tween_callback(m.queue_free)


func rayo(desde: Vector3, hasta: Vector3, capas: int, sin: Array[RID] = []) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(desde, hasta, capas, sin)
	return mundo.get_world_3d().direct_space_state.intersect_ray(q)


## Impacto de bala: chispas o polvo según lo que toque
func impacto(golpe: Dictionary) -> void:
	if golpe.collider is VehicleBody3D:
		particulas(golpe.position, 8, 0.3, Color(1, 0.8, 0.4), 0.09, 6.0, {"brilla": true, "hacia": golpe.normal})
		suena("rebote", golpe.position, -8.0)
	elif golpe.collider is CharacterBody3D:
		particulas(golpe.position, 9, 0.4, Color(0.45, 0.04, 0.02, 0.9), 0.16, 3.0, {"hacia": golpe.normal})
		suena("impacto", golpe.position, -3.0)
	else:
		particulas(golpe.position, 6, 0.7, Color(0.62, 0.42, 0.3, 0.7), 0.4, 2.5, {"hacia": golpe.normal, "gravedad": Vector3(0, -1, 0), "crece": [[0.0, 0.4], [1.0, 1.0]]})
