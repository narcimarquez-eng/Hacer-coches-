class_name Enemigo
extends Personaje
## Los Últimos: pistoleros, ametralladoras, hombres bomba y su jefe, el Mechas.

const FICHAS := {
	"pistola": {"modelo": "mecha2", "vida": 62.0, "arma": "pistola", "corre": 3.9, "cerca": 8.0, "lejos": 17.0, "rafaga": 2, "pausa": 1.25, "error": 4.6, "dano": 0.34},
	"subfusil": {"modelo": "mecha3", "vida": 58.0, "arma": "subfusil", "corre": 4.4, "cerca": 6.0, "lejos": 14.0, "rafaga": 6, "pausa": 1.5, "error": 2.6, "dano": 0.4},
	"bomba": {"modelo": "mecha1", "vida": 46.0, "arma": "", "corre": 6.1, "cerca": 0.0, "lejos": 0.0, "rafaga": 0, "pausa": 9.0, "error": 0.0, "dano": 0.0},
	"jefe": {"modelo": "jefe", "vida": 290.0, "arma": "escopeta", "corre": 4.7, "cerca": 4.0, "lejos": 9.0, "rafaga": 1, "pausa": 1.7, "error": 2.0, "dano": 0.3},
	"lider": {"modelo": "lider", "vida": 1100.0, "arma": "subfusil", "corre": 3.0, "cerca": 7.0, "lejos": 15.0, "rafaga": 7, "pausa": 2.3, "error": 3.6, "dano": 0.24},
}
static var _turno := 0.0 ## cuándo puede empezar a disparar el siguiente: no tiran todos a la vez
var tipo := "pistola"
var ficha: Dictionary
var alerta := false
var ronda: Array[Vector3] = []
var reposo := "Idle_FoldArms"
var _sospecha := 0.0
var _espera := 0.0
var _quedan := 0
var _lado := 1.0
var _cambia := 0.0
var _punto := 0
var _prende := -1.0
var _mira := 0.0
var _esquiva := 0.0
var _t := 0.0


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	ficha = FICHAS[tipo]
	collision_layer = Juego.CAPA_ENEMIGO
	collision_mask = Juego.CAPA_MUNDO | Juego.CAPA_ENEMIGO | Juego.CAPA_VEHICULO | Juego.CAPA_JUGADOR
	add_to_group("danable")
	add_to_group("enemigo")
	monta(ficha.modelo)
	vida = ficha.vida
	vida_maxima = vida
	if tipo == "jefe":
		scale = Vector3.ONE * 1.08
	if ronda.is_empty():
		estado(reposo)
	if ficha.arma != "":
		empuna(ficha.arma)
		_malla_arma.visible = ronda.size() > 0
	_espera = randf_range(0.6, 1.6)
	_t = randf()


func oye(donde: Vector3, radio: float) -> void:
	if not muerto and global_position.distance_to(donde) < radio:
		despierta(randf_range(0.15, 0.9))


func despierta(tarda := 0.0) -> void:
	if alerta or muerto:
		return
	alerta = true
	await get_tree().create_timer(tarda + 0.01, false).timeout
	if muerto:
		return
	estado("normal")
	_malla_arma.visible = true
	if tipo == "bomba":
		_mecha()
	get_tree().call_group("enemigo", "oye", global_position, 11.0)


func _mecha() -> void:
	var p := Juego.particulas(global_position, 8, 0.3, Color(1, 0.8, 0.3), 0.12, 2.5, {"una": false, "golpe": 0.0, "brilla": true})
	p.reparent(self)
	p.position = Vector3(0, 1.25, 0.2)
	var s := AudioStreamPlayer3D.new()
	var w: AudioStreamWAV = load("res://sonidos/mecha.wav")
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_end = w.data.size() / 2
	s.stream = w
	s.unit_size = 7.0
	add_child(s)
	s.play()


var _parado := 0.0
var _ancla := Vector3.ZERO
var _desvio := 0.0
var _por := 1.0


func _physics_process(delta: float) -> void:
	velocity.y = -0.5 if is_on_floor() else velocity.y - 19.0 * delta
	if muerto:
		if not is_on_floor():
			velocity = Vector3(0, velocity.y, 0)
			global_position.y = maxf(global_position.y + velocity.y * delta, Juego.mundo.altura(global_position.x, global_position.z))
		return
	_t += delta
	var j := Juego.jugador
	var quiere := Vector3.ZERO
	var rapidez := 0.0
	var apunta := false
	if j == null or j.muerto:
		pass
	elif not alerta:
		if ronda.size() > 0:
			var d := ronda[_punto] - global_position
			d.y = 0
			if d.length() < 0.8:
				_punto = (_punto + 1) % ronda.size()
			quiere = d.normalized()
			rapidez = 1.4
		_vigila(delta, j)
	else:
		var meta := j.global_position
		var d := meta - global_position
		d.y = 0
		var lejos := d.length()
		var ve := _ve(j)
		if tipo == "bomba":
			quiere = d.normalized()
			rapidez = ficha.corre
			if lejos < 2.3 and _prende < 0.0:
				_prende = 0.32
				Juego.suena("pitido", global_position, 6.0, 1.4)
			if _prende >= 0.0:
				_prende -= delta
				rapidez = 1.0
				if _prende < 0.0:
					danar(9999.0, global_position, null)
					return
		else:
			_cambia -= delta
			if _cambia <= 0.0:
				_cambia = randf_range(1.0, 2.6)
				_lado = [-1.0, 1.0, 0.0][randi() % 3]
			var hacia := d.normalized()
			var lado := Vector3(-hacia.z, 0, hacia.x) * _lado
			if not ve:
				quiere = hacia
				rapidez = ficha.corre
			else:
				apunta = true
				quiere = lado
				if lejos > ficha.lejos:
					quiere += hacia
				elif lejos < ficha.cerca:
					quiere -= hacia
				rapidez = 2.5 if quiere.length() > 0.1 else 0.0
				quiere = quiere.normalized()
			rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), 1.0 - exp(-9.0 * delta))
			_mira = atan2(j.global_position.y + (0.6 if j.coche else 1.2) - global_position.y - 1.4, maxf(lejos, 0.5))
			_tira(delta, ve, j, lejos)
	if quiere.length() > 0.1:
		quiere = _rodea(quiere)
		# Si en unos segundos no avanza, rodea lo que sea por un lado; la próxima vez, por el otro
		_parado = 0.0 if apunta or rapidez < 2.0 or global_position.distance_to(_ancla) > 1.6 else _parado + delta
		if _parado == 0.0:
			_ancla = global_position
		if _parado > 3.2:
			_parado = 0.0
			_desvio = randf_range(1.8, 3.6)
			_por = -_por
		_desvio -= delta
		if _desvio > 0.0 and not apunta:
			quiere = _rodea(quiere.rotated(Vector3.UP, 1.75 * _por))
		if not apunta and not (alerta and tipo != "bomba" and rapidez == 0.0):
			rotation.y = lerp_angle(rotation.y, atan2(quiere.x, quiere.z), 1.0 - exp(-8.0 * delta))
	var v := Vector3(velocity.x, 0, velocity.z).lerp(quiere * rapidez, 1.0 - exp(-8.0 * delta))
	velocity.x = v.x
	velocity.z = v.z
	move_and_slide()
	anima(delta, apunta, _mira)


func _vigila(delta: float, j: Jugador) -> void:
	if not Juego.control:
		return
	var d := j.global_position - global_position
	var lejos := d.length()
	var ve := lejos < 27.0 and global_basis.z.angle_to(d) < 1.15 and _ve(j)
	if lejos < 3.5:
		ve = true
	_sospecha = clampf(_sospecha + (delta * (2.4 - lejos * 0.06) if ve else -delta * 0.4), 0.0, 1.0)
	if _sospecha >= 1.0:
		despierta()


var _visto := false
var _mirado := -1.0
func _ve(j: Jugador) -> bool:
	if _t - _mirado > 0.16:
		_mirado = _t
		_visto = Juego.rayo(global_position + Vector3.UP * 1.55, j.global_position + Vector3.UP * 1.2, Juego.CAPA_MUNDO).is_empty()
	return _visto


## Se aparta de lo que tenga delante
func _rodea(q: Vector3) -> Vector3:
	var o := global_position + Vector3.UP * 0.6
	_esquiva -= get_physics_process_delta_time()
	for a: float in ([0.0, 0.7, -0.7, 1.4, -1.4] if _esquiva <= 0.0 or _lado >= 0.0 else [0.0, -0.7, 0.7, -1.4, 1.4]):
		var d := q.rotated(Vector3.UP, a)
		var p := global_position + d * 1.7
		if Juego.rayo(o, o + d * 1.7, Juego.CAPA_MUNDO).is_empty() and (global_position.y < 2.0 or Juego.mundo.altura(p.x, p.z) > Juego.mundo.nivel_acido + 0.8):
			if a != 0.0 and _esquiva <= 0.0:
				_esquiva = 1.2
			return d
	return -q


func _tira(delta: float, ve: bool, j: Jugador, lejos: float) -> void:
	_espera -= delta
	if _espera > 0.0 or not ve or _apunta < 0.85 or lejos > (19.0 if tipo == "jefe" else 45.0):
		return
	if _quedan <= 0:
		var ahora := Juego.reloj
		if ahora < _turno and _turno - ahora < 5.0:
			return
		_turno = ahora + 0.95
		_quedan = ficha.rafaga
	_quedan -= 1
	_espera = Armas.FICHAS[arma].cadencia * (1.4 if tipo != "pistola" else 2.2) if _quedan > 0 else ficha.pausa * randf_range(0.8, 1.4)
	fogonazo()
	var meta := j.global_position + Vector3.UP * (0.8 if j.coche else 1.2)
	dispara_a(global_position + Vector3.UP * 1.45 + global_basis.z * 0.4, meta, Juego.CAPA_MUNDO | Juego.CAPA_JUGADOR | Juego.CAPA_VEHICULO, ficha.error, ficha.dano)


func danar(cuanto: float, desde: Vector3, quien: Node) -> void:
	if quien is Enemigo:
		cuanto *= 0.35
	despierta()
	super.danar(cuanto, desde, quien)


func _cae() -> void:
	super._cae()
	remove_from_group("enemigo")
	Juego.bajas += 1
	velocity = Vector3.ZERO
	if tipo == "bomba":
		await get_tree().create_timer(0.0 if _prende != -1.0 else 0.55, false).timeout
		Juego.explosion(global_position + Vector3.UP * 0.8, 4.6, 52.0, self)
		queue_free()
		return
	Recogible.crea("balas_" + ficha.arma, global_position + global_basis.x * 0.5)
	if tipo == "subfusil":
		Recogible.crea("arma_subfusil", global_position - global_basis.x * 0.5)
	elif tipo == "jefe":
		Recogible.crea("arma_escopeta", global_position - global_basis.x * 0.6)
	elif randf() < 0.4:
		Recogible.crea("botiquin", global_position - global_basis.x * 0.6)
	_malla_arma.visible = false
	await get_tree().create_timer(14.0, false).timeout
	var t := create_tween()
	t.tween_property(self, "position:y", position.y - 0.6, 2.0)
	t.tween_callback(queue_free)
