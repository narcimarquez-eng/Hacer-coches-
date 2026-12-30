class_name Jugador
extends Personaje
## Darian: cámara al hombro, armas, voltereta, molotov y volante.

const NOMBRE := "darian"
var giro := 0.0 ## hacia donde mira la cámara
var alto := -0.08
var coche: Coche
var cargadores := {} ## arma -> balas puestas
var reserva := {}
var molotovs := 0
var cerca: Node3D ## con qué se puede interactuar
var _lejos := 3.7 ## distancia de la cámara, ya suavizada
var _empuje := 0.0
var _rumbo := 0.0 ## hacia dónde encara el cuerpo
var _alza := 0.0
var _ancla := Vector3.INF
var _bola := SphereShape3D.new()
var _dedo := Vector2.ZERO ## giro del dedo que falta por aplicar
var _intencion := Vector2.ZERO
var _manda_dedo := 0.0 ## segundos en que el dedo manda sobre el seguimiento
var _ritmo := Vector2.ZERO ## velocidad con que la mira sigue al enemigo
var _cam: Camera3D
var _tiembla := 0.0
var _patada := Vector2.ZERO ## retroceso: solo mueve la imagen y vuelve solo a su sitio
var fijado: Node3D ## enemigo que sigue la mira en táctil y con mando
var _suelto := 0.0 ## segundos sin volver a fijar tras soltarse a propósito
var _hombro := 0.75
var _espera := 0.0
var _recarga := 0.0
var _apunto := 0.0
var _rueda := 0.0
var _dir_rueda := Vector3.ZERO
var _sin_dano := 0.0
var _mira_quieta := 0.0
var _motor: AudioStreamPlayer3D
var _derrape: AudioStreamPlayer3D
var _marcha := 0.0
var _atasco := 0.0
var _golpe_v := Vector3.ZERO
var _humo: CPUParticles3D


func _ready() -> void:
	collision_layer = Juego.CAPA_JUGADOR
	collision_mask = Juego.CAPA_MUNDO | Juego.CAPA_ENEMIGO | Juego.CAPA_VEHICULO
	add_to_group("danable")
	vida = 140.0
	vida_maxima = 140.0
	monta(NOMBRE)
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	_bola.radius = 0.2
	_cam = Camera3D.new()
	_cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_cam.top_level = true
	_cam.far = 1100.0
	_cam.near = 0.08
	add_child(_cam)
	Juego.camara = _cam


func activa_camara() -> void:
	_cam.make_current()
	Juego.camara = _cam


func mira_a(p: Vector3) -> void:
	var d := p - global_position
	giro = atan2(d.x, d.z)
	rotation.y = giro


func tiembla(cuanto: float) -> void:
	if Input.is_action_pressed("apuntar"):
		cuanto *= 0.5
	_tiembla = maxf(_tiembla, cuanto)


func gira_camara(rel: Vector2) -> void:
	giro -= rel.x
	alto = clampf(alto - rel.y, -1.0, 0.85)
	_mira_quieta = 0.0


## Arrastre del dedo, en puntos de pantalla. Lento es preciso y rápido gira de verdad.
func arrastra(rel: Vector2) -> void:
	var k := 0.0034 * float(Juego.lee("sensibilidad", 1.0)) * clampf(0.55 + rel.length() / 22.0, 0.55, 1.5)
	if Input.is_action_pressed("apuntar") and coche == null:
		k *= 0.6
	if fijado:
		# El dedo siempre mueve la mira; el seguimiento solo afloja mientras tanto
		k *= 0.75
		_intencion += rel # el temblor se anula solo; un arrastre de verdad suma
		if _intencion.length() > 12.0:
			_manda_dedo = 0.22
	elif coche == null and _busca_enemigo(0.09):
		k *= 0.6 # freno sobre el blanco
	_dedo += rel * k


func _pecho(e: Node3D) -> Vector3:
	return e.global_position + Vector3.UP * (1.22 if e is Personaje else 0.8)


## Enemigo a la vista más cercano a la mira.
func _busca_enemigo(angulo: float) -> Node3D:
	var o := _cam.global_position
	var f := _frente()
	var mejor := angulo
	var sale: Node3D = null
	for e: Node3D in get_tree().get_nodes_in_group("enemigo"):
		if e.get("muerto") == true:
			continue
		var d := _pecho(e) - o
		if d.length() > 60.0:
			continue
		var a := f.angle_to(d) + d.length() * 0.002
		if a >= mejor:
			continue
		if Juego.rayo(o, _pecho(e), Juego.CAPA_MUNDO).is_empty() or Juego.rayo(o, _pecho(e) + Vector3.UP * 0.42, Juego.CAPA_MUNDO).is_empty():
			mejor = a
			sale = e
	return sale


## Lleva la mira hacia el enemigo con velocidad limitada: nunca da saltos
func _sigue(delta: float) -> void:
	_suelto -= delta
	_manda_dedo -= delta
	_intencion *= exp(-7.0 * delta)
	var ayuda: float = Juego.lee("ayuda", 1.0)
	var quiere := Juego.control and coche == null and arma != "" and _rueda <= 0.0 and ayuda > 0.0 and (Juego.tactil or Juego.con_mando) and (Input.is_action_pressed("apuntar") or Input.is_action_pressed("disparar"))
	var meta := Vector2.ZERO
	if not quiere:
		_fija(null)
	else:
		if fijado and (fijado.get("muerto") == true or not fijado.is_in_group("enemigo")):
			_fija(null)
			_suelto = 0.45 # respiro antes de ir a por el siguiente
		if fijado == null and _suelto <= 0.0 and _manda_dedo <= 0.0:
			_fija(_busca_enemigo(0.38 * ayuda))
	if fijado:
		# Si se esconde, la mira se queda quieta donde estaba
		_oculto = _oculto + delta if Juego.rayo(_cam.global_position, _pecho(fijado) + Vector3.UP * 0.42, Juego.CAPA_MUNDO) else 0.0
		var d := _pecho(fijado) - _cam.global_position
		var falta := Vector2(angle_difference(giro, atan2(d.x, d.z)), asin(clampf(d.normalized().y, -1.0, 1.0)) - alto)
		if _oculto > 0.8 or falta.length() > (0.2 if _manda_dedo > 0.0 else 0.7):
			_fija(null)
			_suelto = 0.3
		elif _oculto <= 0.0:
			meta = (falta * 9.0).limit_length(1.8 * ayuda) * (0.15 if _manda_dedo > 0.0 else 1.0)
	_ritmo = _ritmo.move_toward(meta, delta * 11.0)
	giro += _ritmo.x * delta
	alto = clampf(alto + _ritmo.y * delta, -1.0, 0.85)


func _fija(e: Node3D) -> void:
	if e != fijado:
		_oculto = 0.0
	fijado = e


var _oculto := 0.0


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Juego.control and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		gira_camara(e.relative * (0.0016 if Input.is_action_pressed("apuntar") else 0.0026))
	elif e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and Juego.control:
		_cambia(1)


func _frente() -> Vector3:
	return Vector3(sin(giro) * cos(alto), sin(alto), cos(giro) * cos(alto))


func da_arma(cual: String, balas: int) -> void:
	if not cargadores.has(cual):
		cargadores[cual] = Armas.FICHAS[cual].cargador
		reserva[cual] = balas
		empuna(cual)
		Juego.hud.aviso("Has conseguido: %s" % Armas.FICHAS[cual].nombre)
	else:
		reserva[cual] += balas
		Juego.hud.aviso("+%d balas de %s" % [balas, Armas.FICHAS[cual].nombre.to_lower()])


func _cambia(cuanto: int) -> void:
	var l := cargadores.keys()
	if l.size() > 1 and _recarga <= 0.0:
		empuna(l[posmod(l.find(arma) + cuanto, l.size())])
		_espera = 0.25


func _process(delta: float) -> void:
	var eje := Input.get_vector("mira_i", "mira_d", "mira_ar", "mira_ab", 0.15) if InputMap.has_action("mira_i") else Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
	if eje.length() > 0.18 and Juego.control:
		gira_camara(eje * delta * 2.6)
	_mira_quieta += delta
	_tiembla = move_toward(_tiembla, 0.0, delta * 1.8)
	_patada = _patada.lerp(Vector2.ZERO, 1.0 - exp(-11.0 * delta))
	var paso := _dedo * (1.0 - exp(-32.0 * delta))
	_dedo -= paso
	if paso != Vector2.ZERO:
		gira_camara(paso)
	if fijado and not is_instance_valid(fijado):
		fijado = null
	_sigue(delta)
	var apunta := Input.is_action_pressed("apuntar") and coche == null and arma != ""
	var ancla: Vector3
	var largo := 3.7
	var hombro := 0.8
	var campo := 64.0
	if coche:
		ancla = coche.get_global_transform_interpolated().origin + Vector3.UP * coche.vista.x
		largo = coche.vista.y + clampf(coche.velocidad, 0.0, 45.0) * 0.045
		hombro = 0.0
		campo = 68.0 + clampf(absf(coche.velocidad), 0.0, 45.0) * 0.28
		var f := coche.global_basis.z
		if _mira_quieta > 0.9 and absf(coche.velocidad) > 3.0:
			giro = lerp_angle(giro, atan2(f.x, f.z), 1.0 - exp(-3.2 * delta))
			alto = lerpf(alto, -0.13, 1.0 - exp(-2.5 * delta))
	else:
		ancla = get_global_transform_interpolated().origin + Vector3.UP * 1.52
		if apunta:
			largo = 2.5
			hombro = 0.85
			campo = 50.0
		if global_position.y < -40.0: # galería: más cerca y casi centrada, que hay poca anchura
			largo = 2.0 if apunta else 2.6
			hombro = 0.4
		# Junto a una pared el hombro se recoge para no meter la cámara dentro
		var lado := Vector3(-cos(giro), 0, sin(giro))
		var tope := Juego.rayo(ancla, ancla + lado * (hombro + 0.25), Juego.CAPA_CAMARA)
		if tope:
			hombro = maxf(ancla.distance_to(tope.position) - 0.25, 0.0)
	var b := Basis(Vector3.UP, giro + PI) * Basis(Vector3.RIGHT, clampf(alto + _patada.y, -1.2, 1.2)) * Basis(Vector3.UP, _patada.x)
	_hombro = lerpf(_hombro, hombro, 1.0 - exp(-7.0 * delta))
	# Escalones y baches del suelo no llegan a la cámara; un traslado largo sí, de golpe
	if _ancla.distance_to(ancla) > 4.0 or not _ancla.is_finite():
		_ancla = ancla
	_ancla = Vector3(ancla.x, lerpf(_ancla.y, ancla.y, 1.0 - exp(-14.0 * delta)), ancla.z)
	var desde := _ancla + b.x * _hombro
	# Solo la apartan paredes y peñas, y siempre poco a poco
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _bola
	q.transform.origin = desde
	q.motion = b.z * largo
	q.collision_mask = Juego.CAPA_CAMARA
	var hueco := maxf(get_world_3d().direct_space_state.cast_motion(q)[0] * largo, 0.7)
	var w := 8.0 if hueco < _lejos else 4.0
	_empuje += (w * w * (hueco - _lejos) - 2.0 * w * _empuje) * minf(delta, 0.05)
	_lejos = maxf(_lejos + _empuje * minf(delta, 0.05), 0.6)
	_cam.global_transform = Transform3D(b, desde + b.z * _lejos)
	_cam.fov = lerpf(_cam.fov, campo, 1.0 - exp(-10.0 * delta))
	var s := _tiembla * _tiembla
	_cam.h_offset = randf_range(-1, 1) * s * 0.2
	_cam.v_offset = randf_range(-1, 1) * s * 0.2
	_busca_interaccion()


func _physics_process(delta: float) -> void:
	if muerto:
		return
	_espera -= delta
	_sin_dano += delta
	if _sin_dano > 5.0 and vida < vida_maxima * 0.6:
		vida = minf(vida + 11.0 * delta, vida_maxima * 0.6)
	if _recarga > 0.0:
		_recarga -= delta
		if _recarga <= 0.0:
			var falta: int = Armas.FICHAS[arma].cargador - cargadores[arma]
			var hay: int = falta if coche else mini(falta, reserva[arma])
			cargadores[arma] += hay
			if not coche:
				reserva[arma] -= hay
	if coche:
		_conduce(delta)
	else:
		_anda(delta)
	if Juego.control:
		_armas(delta)
		if Input.is_action_just_pressed("usar"):
			if coche:
				if coche.deja_bajar and absf(coche.velocidad) < 4.0:
					baja()
			elif cerca:
				cerca.usa()


func _anda(delta: float) -> void:
	var m := Input.get_vector("izquierda", "derecha", "atras", "adelante", 0.15) if Juego.control else Vector2.ZERO
	var adelante := Vector3(sin(giro), 0, cos(giro))
	var derecha := Vector3(-adelante.z, 0, adelante.x)
	var quiere := derecha * m.x + adelante * m.y
	_apunto -= delta
	var apunta := Juego.control and arma != "" and (Input.is_action_pressed("apuntar") or _apunto > 0.0)
	var rapidez := 2.7 if apunta else (6.6 if Input.is_action_pressed("correr") or (Juego.tactil and m.length() > 0.93) else 4.3)
	if _rueda > 0.0:
		_rueda -= delta
		velocity.x = _dir_rueda.x * 6.2
		velocity.z = _dir_rueda.z * 6.2
	else:
		var v := Vector3(velocity.x, 0, velocity.z).lerp(quiere * rapidez, 1.0 - exp(-11.0 * delta))
		velocity.x = v.x
		velocity.z = v.z
		# Con el arma en la mano el cuerpo mira siempre a la mira, salvo a la carrera
		encara = Juego.control and arma != "" and (apunta or rapidez < 6.0)
		_rumbo = giro
		_alza = alto
		if apunta:
			# La cámara va por encima del hombro: se apunta al sitio donde dará la bala
			var d := _meta() - (global_position + Vector3.UP * 1.42)
			if d.length() > 2.0:
				_rumbo = atan2(d.x, d.z)
				_alza = asin(clampf(d.normalized().y, -1.0, 1.0))
		if encara:
			rotation.y = lerp_angle(rotation.y, _rumbo, 1.0 - exp(-(26.0 if apunta else 14.0) * delta))
		elif quiere.length() > 0.1:
			rotation.y = lerp_angle(rotation.y, atan2(quiere.x, quiere.z), 1.0 - exp(-11.0 * delta))
		if Juego.control and Input.is_action_just_pressed("rodar") and is_on_floor():
			_dir_rueda = quiere.normalized() if quiere.length() > 0.2 else global_basis.z
			rotation.y = atan2(_dir_rueda.x, _dir_rueda.z)
			_rueda = 0.75
			_recarga = 0.0
			gesto("rueda")
	velocity.y = -0.5 if is_on_floor() else velocity.y - 19.0 * delta
	move_and_slide()
	if _rueda > 0.0:
		encara = false
	anima(delta, apunta and _rueda <= 0.0, _alza)
	if global_position.y < (Juego.mundo as Mundo).nivel_acido and global_position.y > -40.0: # la galería de la corta está más abajo
		danar(35.0 * delta, global_position, null)


## Punto al que mira el centro de la pantalla, con ayuda si hay un enemigo casi centrado
func _meta() -> Vector3:
	if fijado and _oculto <= 0.0:
		var d := _pecho(fijado) - _cam.global_position
		if _frente().angle_to(d) < 0.12:
			return _pecho(fijado)
	var o := _cam.global_position
	var f := _frente()
	var fin := o + f * 120.0
	var ayuda := 0.075 if Juego.tactil else 0.02
	if coche:
		ayuda = 0.6 if Juego.tactil else 0.3
	var mejor := ayuda
	var meta := Vector3.ZERO
	for e in get_tree().get_nodes_in_group("enemigo"):
		var p: Vector3 = e.global_position + Vector3.UP * (1.25 if e is Personaje else 0.8)
		var d := p - o
		var a := f.angle_to(d)
		if a < mejor and d.length() < 95.0:
			var ve := Juego.rayo(o, p, Juego.CAPA_MUNDO)
			if ve.is_empty():
				mejor = a
				meta = p
				if e is VehicleBody3D:
					meta += e.linear_velocity * 0.03
	if meta != Vector3.ZERO:
		return meta
	var ignora: Array[RID] = [get_rid()]
	if coche:
		ignora.append_array(coche.propios())
	var golpe := Juego.rayo(o + f * _lejos * 0.8, fin, Juego.CAPA_MUNDO | Juego.CAPA_ENEMIGO | Juego.CAPA_VEHICULO, ignora)
	return golpe.position if golpe else fin


func _armas(_delta: float) -> void:
	for i in 3:
		if Input.is_action_just_pressed("arma%d" % (i + 1)) and i < cargadores.size() and _recarga <= 0.0:
			empuna(cargadores.keys()[i])
	if Input.is_action_just_pressed("cambiar"):
		_cambia(1)
	if Input.is_action_just_pressed("molotov") and molotovs > 0 and coche == null and _rueda <= 0.0:
		_lanza()
	if arma == "" or _rueda > 0.0:
		return
	var f: Dictionary = Armas.FICHAS[arma]
	if _recarga > 0.0:
		return
	if Input.is_action_just_pressed("recargar") and cargadores[arma] < f.cargador:
		_empieza_recarga()
		return
	var tira := Input.is_action_pressed("disparar") if f.auto or Juego.tactil or coche else Input.is_action_just_pressed("disparar")
	if not tira or _espera > 0.0:
		return
	if cargadores[arma] <= 0:
		_empieza_recarga()
		return
	_apunto = 0.9
	if coche == null and absf(angle_difference(rotation.y, _rumbo)) > 0.2:
		return
	_espera = f.cadencia
	cargadores[arma] -= 1
	var ignora: Array[RID] = []
	if coche:
		ignora.append_array(coche.propios())
	fogonazo()
	var meta := _meta()
	var desde := boca()
	# Si algo tapa el cañón, la bala sale de la cámara para que dé donde apunta la mira
	if coche or Juego.rayo(global_position + Vector3.UP * 1.4, desde, Juego.CAPA_MUNDO):
		desde = (coche.global_position + Vector3.UP * (coche.vista.x + 0.15)) if coche else global_position + Vector3.UP * 1.45
	var dado := dispara_a(desde, meta, Juego.CAPA_MUNDO | Juego.CAPA_ENEMIGO | Juego.CAPA_VEHICULO, 0.45 if Input.is_action_pressed("apuntar") else 1.0, 1.0, ignora)
	if dado:
		Juego.hud.acierto()
	_patada += Vector2(randf_range(-0.25, 0.25), 1.0) * f.retroceso * (0.009 if Input.is_action_pressed("apuntar") else 0.013)
	_patada = _patada.limit_length(0.05)
	if f.retroceso > 2.0:
		tiembla(0.25)
	get_tree().call_group("enemigo", "oye", global_position, 24.0)


func _empieza_recarga() -> void:
	if not coche and reserva[arma] <= 0:
		if _espera <= 0.0:
			_espera = 0.35
			Juego.suena_plano("vacio")
			for otra in cargadores:
				if cargadores[otra] + reserva[otra] > 0:
					empuna(otra)
					break
		return
	_recarga = Armas.FICHAS[arma].recarga
	Juego.suena_plano("recarga", -8.0)
	gesto("recarga")


func recargando() -> float:
	return clampf(1.0 - _recarga / Armas.FICHAS[arma].recarga, 0.0, 1.0) if arma != "" and _recarga > 0.0 else 0.0


func _lanza() -> void:
	molotovs -= 1
	rotation.y = giro
	gesto("lanza")
	await get_tree().create_timer(0.42, false).timeout
	if muerto:
		return
	var m := Molotov.new()
	Juego.mundo.add_child(m)
	m.global_position = global_position + Vector3.UP * 1.8 + global_basis.z * 0.5
	m.velocidad = _frente() * 15.0 + Vector3.UP * 4.5


func _busca_interaccion() -> void:
	cerca = null
	if not Juego.control or coche:
		return
	var d := INF
	for i in get_tree().get_nodes_in_group("interactivo"):
		var q: float = i.global_position.distance_to(global_position)
		if q < d and q < i.radio and i.puede():
			d = q
			cerca = i


# ---------- Coche ----------
func sube(c: Coche) -> void:
	coche = c
	velocity = Vector3.ZERO
	_choque.disabled = true
	remove_from_group("danable")
	estado("Driving")
	torsion.piernas = 0.0
	torsion.fuerza = 0.0
	_malla_arma.visible = false
	c.usar_teclado = false
	c.intacto = false
	var f := c.global_basis.z
	giro = atan2(f.x, f.z)
	_mira_quieta = 2.0
	if _motor == null:
		_motor = AudioStreamPlayer3D.new()
		var s: AudioStreamWAV = load("res://sonidos/motor.wav")
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = s.data.size() / 2
		_motor.stream = s
		_motor.unit_size = 12.0
		add_child(_motor)
		_derrape = AudioStreamPlayer3D.new()
		var d: AudioStreamWAV = load("res://sonidos/derrape.wav")
		d.loop_mode = AudioStreamWAV.LOOP_FORWARD
		d.loop_end = d.data.size() / 2
		_derrape.stream = d
		_derrape.unit_size = 10.0
		_derrape.volume_db = -60.0
		add_child(_derrape)
	if not c is Tren:
		_motor.play()
		_derrape.play()
	if not c.danado.is_connected(_coche_danado):
		c.danado.connect(_coche_danado)
		c.revienta.connect(_coche_revienta)
	c.add_to_group("danable")
	Juego.suena("chapa", c.global_position, -8.0, 1.5)


func baja() -> void:
	var c := coche
	coche = null
	c.mando = Vector2.ZERO
	c.freno_de_mano = true
	c.intacto = true
	c.remove_from_group("danable")
	global_position = c.global_position + c.global_basis.x * 1.9 + Vector3.UP * 0.3
	rotation = Vector3(0, giro, 0)
	_choque.disabled = false
	add_to_group("danable")
	estado("normal")
	_malla_arma.visible = true
	_motor.stop()
	_derrape.stop()


func _conduce(delta: float) -> void:
	var c := coche
	global_transform = c.global_transform * Transform3D(Basis(), c.asiento)
	c.freno_de_mano = false
	if Juego.control:
		c.mando = Vector2(Input.get_axis("izquierda", "derecha"), Input.get_axis("atras", "adelante"))
		c.freno_de_mano = Input.is_action_pressed("rodar")
	else:
		c.mando = Vector2(0, clampf(-c.velocidad * 0.3, -1, 1))
	var v := absf(c.velocidad)
	# Cinco marchas de oído
	var marcha := clampf(floorf(v / 9.5), 0, 4)
	var rev := 0.55 + (v - marcha * 9.5) / 9.5 * 0.75 + marcha * 0.07 + absf(c.mando.y) * 0.15
	_marcha = lerpf(_marcha, rev, 1.0 - exp(-9.0 * delta))
	_motor.pitch_scale = maxf(0.3, _marcha)
	_motor.volume_db = -9.0 + absf(c.mando.y) * 5.0
	var lateral := absf(c.linear_velocity.dot(c.global_basis.x))
	_derrape.volume_db = lerpf(_derrape.volume_db, -14.0 if lateral > 3.0 else -60.0, 1.0 - exp(-10.0 * delta))
	# Golpes contra el decorado
	var cambio := (c.linear_velocity - _golpe_v).length()
	_golpe_v = c.linear_velocity
	if cambio > 7.0:
		Juego.suena("chapa", c.global_position, 0.0)
		tiembla(clampf(cambio / 18.0, 0.2, 0.8))
		c.danar(minf((cambio - 6.0) * 0.8, 10.0), c.global_position, null)
	if c.global_basis.y.y < 0.3 and v < 3.0:
		_mira_quieta += delta
		c.enderezar()
	# Acelera y no se mueve: tras cuatro segundos vuelve al centro de la carretera
	_atasco = _atasco + delta if v < 0.8 and not c is Tren and absf(c.mando.y) > 0.5 else 0.0
	if _atasco > 4.0:
		_atasco = 0.0
		var m: Mundo = Juego.mundo
		var i: int = m.en_ruta(c.global_position)
		if m.ruta[i].distance_to(c.global_position) < 40.0:
			var r: Vector3 = m.rumbo(i)
			var s := signf(c.global_basis.z.dot(r))
			c.global_transform = Transform3D(Basis(Vector3.UP, atan2(r.x * s, r.z * s)), m.ruta[i] + Vector3.UP * 0.7)
			c.linear_velocity = Vector3.ZERO
			c.angular_velocity = Vector3.ZERO
			c.reset_physics_interpolation()
			_golpe_v = Vector3.ZERO
	if c.global_position.y < 1.5 and not c is Tren:
		c.danar(60.0 * delta, c.global_position, null)


func _coche_danado(cuanto: float) -> void:
	if cuanto > 4.0:
		tiembla(clampf(cuanto / 30.0, 0.2, 1.0))
		Juego.hud.golpe()
	if coche and coche.vida < 45.0 and _humo == null:
		_humo = Juego.particulas(coche.global_position, 16, 1.6, Color(0.1, 0.08, 0.07, 0.7), 1.6, 3.0, {"una": false, "golpe": 0.0, "gravedad": Vector3(0, 2, 0), "crece": [[0.0, 0.4], [1.0, 1.4]]})
		_humo.reparent(coche)
		_humo.position = Vector3(0, 1.1, 1.6)


func _coche_revienta() -> void:
	var c := coche
	if c == null:
		return
	Juego.explosion(c.global_position + Vector3.UP * 0.6, 5.0, 0.0, c)
	coche = null
	_motor.stop()
	_derrape.stop()
	visible = false
	muerto = true
	muere.emit(self)


# ---------- Daño ----------
func danar(cuanto: float, desde: Vector3, quien: Node) -> void:
	if muerto or _rueda > 0.15 or not Juego.control:
		return
	_sin_dano = 0.0
	if OS.has_feature("editor") and "--dano" in OS.get_cmdline_user_args():
		print("   daño %d de %s" % [cuanto, quien.tipo if quien is Enemigo else str(quien)])
	Juego.hud.golpe()
	if cuanto > 3.0:
		tiembla(clampf(cuanto / 40.0, 0.15, 0.9))
		Juego.suena_plano("herido", -8.0)
	super.danar(cuanto, desde, quien)


func cura(cuanto: float) -> void:
	vida = minf(vida + cuanto, vida_maxima)
