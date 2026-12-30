class_name Kamikaze
extends Node
## Conductor suicida: persigue al jugador y revienta al alcanzarlo.

const COCHES := {"buggy": 70.0, "todoterreno": 120.0, "camion": 330.0}
static var vivos := 0

var coche: Coche
var tipo := "buggy"
var _parado := 0.0
var _pita := 0.0
var _fuera := false
var _sonido: AudioStreamPlayer3D


## Aparece sobre la ruta, en el punto i, mirando en el sentido s (1 o -1)
static func crea(cual: String, i: int, s: float, v: float, lado := 0.0) -> Kamikaze:
	var m := Juego.mundo as Mundo
	i = clampi(i, 1, m.ruta.size() - 2)
	var r := m.rumbo(i) * s
	var k := Kamikaze.new()
	k.tipo = cual
	var c: Coche = load("res://coches/%s/coche.tscn" % cual).instantiate()
	k.coche = c
	c.usar_teclado = false
	c.collision_layer = Juego.CAPA_VEHICULO
	c.collision_mask = Juego.CAPA_MUNDO | Juego.CAPA_VEHICULO
	m.add_child(c)
	c.global_transform = Transform3D(Basis(Vector3.UP, atan2(r.x, r.z)), m.ruta[i] + Vector3(-r.z, 0, r.x) * lado + Vector3.UP * 0.5)
	c.linear_velocity = r * v
	c.add_child(k)
	return k


func _ready() -> void:
	vivos += 1
	coche.vida = COCHES[tipo]
	coche.vida_maxima = coche.vida
	coche.velocidad_maxima = 185.0
	coche.aceleracion = maxf(coche.aceleracion, 9.0)
	coche.agarre_en_curva = 9.5
	coche.add_to_group("enemigo")
	coche.add_to_group("danable")
	coche.revienta.connect(_revienta)
	var frente := 0.0
	var techo := 0.0
	for c: CollisionShape3D in coche.find_children("Colision*", "CollisionShape3D", false, false):
		for p: Vector3 in c.shape.points:
			frente = maxf(frente, p.z)
			techo = maxf(techo, p.y)
	for q in [["kit_morro", Vector3(0, 0.25, frente + 0.05)], ["kit_carga", Vector3(0, techo - 0.04, -0.35 if tipo != "camion" else 0.3)]]:
		var m := MeshInstance3D.new()
		m.mesh = Juego.malla(q[0])
		m.position = q[1]
		coche.get_node("Modelo").add_child(m)
	_sonido = AudioStreamPlayer3D.new()
	var s: AudioStreamWAV = load("res://sonidos/motor.wav")
	s.loop_mode = AudioStreamWAV.LOOP_FORWARD
	s.loop_end = s.data.size() / 2
	_sonido.stream = s
	_sonido.unit_size = 9.0
	_sonido.pitch_scale = 1.1
	coche.add_child(_sonido)
	_sonido.play()


func _exit_tree() -> void:
	vivos -= 1


func _physics_process(delta: float) -> void:
	var j := Juego.jugador
	if j == null or j.muerto or coche.roto or _fuera:
		coche.mando = Vector2(0, -1 if coche.velocidad > 1.0 else 0)
		return
	var m := Juego.mundo as Mundo
	var objeto: Node3D = j.coche if j.coche else j
	var d := objeto.global_position - coche.global_position
	var lejos := d.length()
	var v := maxf(coche.velocidad, 0.0)
	var suya: Vector3 = j.coche.linear_velocity if j.coche else j.velocity
	var meta := objeto.global_position + suya * clampf(lejos / 40.0, 0.0, 0.7)
	if lejos > 26.0:
		# Lejos, por la carretera
		var yo := m.en_ruta(coche.global_position)
		var el := m.en_ruta(objeto.global_position)
		if absi(el - yo) > 5:
			meta = m.ruta[clampi(yo + signi(el - yo) * (3 + int(v * 0.12)), 0, m.ruta.size() - 1)]
	var hacia := coche.to_local(meta)
	var angulo := atan2(hacia.x, hacia.z)
	# Persigue un poco más rápido que su presa; así siempre hay pelea, pero se le puede ganar
	var de_frente := suya.dot(coche.global_basis.z) < -4.0
	var tope := (suya.length() + clampf(lejos * 0.22, 3.0, 13.0)) if not de_frente else 21.0
	tope = clampf(tope, 13.0, 47.0)
	if absf(angulo) > 0.9:
		tope = minf(tope, 11.0)
	coche.mando = Vector2(clampf(-angulo * 2.4, -1, 1), clampf((tope - v) * 0.4, -1, 1))
	_sonido.pitch_scale = clampf(0.6 + v * 0.028, 0.6, 1.9)
	_pita -= delta
	if lejos < 24.0 and _pita <= 0.0:
		_pita = clampf(lejos * 0.028, 0.09, 0.6)
		Juego.suena("pitido", coche.global_position, 2.0, 1.0 + (24.0 - lejos) * 0.025)
	if lejos < (3.9 if tipo != "camion" else 5.0) if j.coche else lejos < 3.2:
		coche.danar(9999.0, coche.global_position, null)
		return
	_parado = _parado + delta if v < 2.0 else 0.0
	if coche.global_position.y < 2.0 or (_parado > 5.0 and lejos < 40.0):
		coche.danar(9999.0, coche.global_position, null)
	elif _parado > 3.0 or lejos > 260.0:
		_fuera = true
		coche.queue_free()


func _revienta() -> void:
	Juego.bajas += 1
	coche.remove_from_group("enemigo")
	coche.remove_from_group("danable")
	var p := coche.global_position + Vector3.UP * 0.8
	var fuerte := tipo == "camion"
	Juego.explosion(p, 8.0 if fuerte else 6.2, 40.0 if fuerte else 24.0, coche)
	var j := Juego.jugador
	if j and j.coche:
		var d: Vector3 = j.coche.global_position - p
		if d.length() < 8.0:
			j.coche.apply_central_impulse((d.normalized() + Vector3.UP * 0.35) * j.coche.mass * (4.5 if fuerte else 2.8))
	var negro := StandardMaterial3D.new()
	negro.albedo_color = Color(0.06, 0.05, 0.045)
	negro.roughness = 1.0
	for m: MeshInstance3D in coche.find_children("*", "MeshInstance3D", true, false):
		m.material_override = negro
		if str(m.name) == "kit_carga":
			m.visible = false
	_sonido.stop()
	coche.mando = Vector2.ZERO
	coche.collision_layer = 0
	coche.apply_central_impulse(Vector3.UP * coche.mass * 4.5)
	coche.apply_torque_impulse(Vector3(randf_range(-1, 1), randf_range(-0.5, 0.5), randf_range(-1, 1)) * coche.mass * 3.0)
	var h := Juego.particulas(p, 14, 1.5, Color(1, 0.5, 0.15, 0.9), 1.7, 3.0, {"una": false, "golpe": 0.0, "medio": Color(0.2, 0.12, 0.1, 0.8), "hasta": Color(0.1, 0.1, 0.1), "gravedad": Vector3(0, 3, 0), "crece": [[0.0, 0.5], [1.0, 1.5]]})
	h.reparent(coche)
	get_tree().create_timer(7.0, false).timeout.connect(func() -> void:
		if is_instance_valid(coche):
			coche.queue_free())
