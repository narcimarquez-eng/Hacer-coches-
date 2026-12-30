class_name MisionTren
extends Mision
## Presentación: el tren minero baja junto al Tinto el último día. Un toque la salta. Datos reales: README, «Riotinto de verdad».

var r: Rio
var cam: Camera3D
var _plano := -1
var _t := 0.0
var _fin := false
## [segundos, metros del tren al empezar, velocidad]
const PLANOS := [[9.0, 236.0, 8.0], [7.0, 118.0, 8.0], [6.5, 150.0, 8.0], [8.5, 322.0, 7.5], [10.0, 398.0, 7.0], [9.5, 555.0, 7.5]]


func empieza(_punto: int) -> void:
	r = m as Rio
	Juego.punto = 9
	Juego.guarda("punto", 9)
	Juego.musica("calma")
	h._avisos.clear()
	h.objetivo = ""
	h.marca = Vector3.INF
	Juego.manda(false)
	j.process_mode = Node.PROCESS_MODE_DISABLED
	cam = Camera3D.new()
	cam.far = 1400
	cam.near = 0.08
	m.add_child(cam)
	cam.make_current()
	Juego.camara = cam
	var oye := AudioListener3D.new()
	cam.add_child(oye)
	oye.make_current()
	var agua := AudioStreamPlayer.new()
	agua.stream = load("res://sonidos/rio.wav")
	agua.volume_db = -16.0
	add_child(agua)
	agua.play()
	agua.finished.connect(agua.play)
	# Narciso viaja asomado a la ventanilla del segundo coche
	j.visible = true
	j.anima(0.05, false)
	_siguiente()


func _siguiente() -> void:
	_plano += 1
	_t = 0.0
	if _plano >= PLANOS.size():
		_acaba()
		return
	r.situa(PLANOS[_plano][1])
	r.paso_tren = PLANOS[_plano][2]
	_mira()
	match _plano:
		0:
			h.habla([["Río Tinto, Huelva", "La mañana del Último Día. El agua baja roja por el hierro, y tan ácida que casi nada vive en ella."]], true)
			Juego.suena_plano.call_deferred("silbato", -6.0)
		1: h.habla([["Ferrocarril de Riotinto", "Lo abrieron en 1875 para llevar el mineral hasta el puerto de Huelva. Dejó de hacerlo en 1984."]], true)
		2: h.habla([["Locomotora n.º 14", "Beyer Peacock, Mánchester, 1875. Lleva viajeros junto al río desde los noventa."]], true)
		4: h.habla([
			["Soledad", "Narciso, ¿vienes en el tren? Te tengo un todoterreno esperando en Talleres Mina, con las cajas cargadas."],
			["Narciso", "Voy en la ventanilla. Si el mundo se acabara hoy, que me pille mirando esto."],
		], true)
		5: Juego.suena_plano("silbato", -4.0)


func _process(delta: float) -> void:
	if r == null or _fin or _plano < 0:
		return
	_t += delta
	if _plano == 5: # frena al llegar al andén
		r.paso_tren = maxf(0.0, 7.5 * (1.0 - pow(clampf(_t / 8.6, 0.0, 1.0), 1.6)))
		r.humea = 0.4 if _t > 7.0 else 1.0
	_mira()
	if _t > PLANOS[_plano][0]:
		_siguiente()


## Por eventos y no por estado: un toque corto cabe entero entre dos fotogramas
func _input(e: InputEvent) -> void:
	if _plano > 0 or _t > 0.6:
		if e.is_action_pressed("ui_accept") or (e is InputEventScreenTouch or e is InputEventMouseButton) and e.pressed:
			_acaba()


func _mira() -> void:
	var k := clampf(_t / PLANOS[mini(_plano, PLANOS.size() - 1)][0], 0.0, 1.0)
	var s := smoothstep(0.0, 1.0, k)
	var tren := r.loco.global_position
	cam.fov = 55
	var c := r.coches[1].global_transform
	var rio := _lado_rio(r.marcha)
	j.global_transform = c * Transform3D(Basis(Vector3.UP, rio * 0.75), Vector3(rio * 0.66, 0.59, 0.02))
	match _plano:
		0: # vuelo río arriba
			var x := lerpf(-150.0, -84.0, s)
			_pon(Vector3(x, lerpf(46.0, 27.0, s), r._eje_rio(x)), r.cruce.origin.lerp(tren, 0.55 * s) + Vector3.UP * lerpf(6.0, -2.0, s))
		1: # a ras de agua
			var p := r.en_via(168.0)
			var o := Vector3(p.x + 8.0, 0.0, r._eje_rio(p.x + 8.0))
			_pon(Vector3(o.x, 1.1 + 0.5 * s, o.z), tren + Vector3(0, 0.6, 0))
			cam.fov = lerpf(40.0, 33.0, s)
		2: # pegado a las bielas
			var t := r.loco.global_transform
			var lado := _lado_rio(r.marcha)
			_pon(t * Vector3(lado * lerpf(2.7, 3.9, s), lerpf(0.75, 1.7, s), lerpf(-1.6, 6.8, s)), t * Vector3(0, lerpf(0.9, 1.7, s), lerpf(0.8, 0.6, s)))
			cam.fov = 58
		3: # el puente desde arriba
			_pon(r.cruce * Vector3(lerpf(-21, -15, s), lerpf(25, 17, s), lerpf(-46, -36, s)), r.cruce * Vector3(0, 0, lerpf(-6, 8, s)))
			cam.fov = 60
		4: # Narciso en la ventanilla, mirando al río
			_pon(c * Vector3(rio * lerpf(3.2, 2.1, s), lerpf(2.45, 2.32, s), lerpf(3.6, 0.28, s)), c * Vector3(rio * 0.6, 2.2, lerpf(-0.8, 0.05, s)))
			cam.fov = lerpf(50.0, 34.0, s)
		_: # llegada a la estación
			var a := r.sobre_via(605.0)
			_pon(a * Vector3(lerpf(-2.6, -3.4, s), lerpf(1.5, 2.3, s), lerpf(9.0, 6.0, s)), (tren + Vector3.UP * 1.8).lerp(a * Vector3(1.5, 1.8, -12), 0.35))
			cam.fov = 56


func _lado_rio(metros: float) -> float:
	var t := r.sobre_via(metros)
	return 1.0 if t.basis.x.z * (r._eje_rio(t.origin.x) - t.origin.z) > 0.0 else -1.0


func _pon(o: Vector3, a: Vector3) -> void:
	if _plano != 4 and _plano != 3:
		o.y = maxf(o.y, maxf(r.altura(o.x, o.z), 0.0) + 0.5)
	cam.look_at_from_position(o, a)


func _acaba() -> void:
	if _fin:
		return
	_fin = true
	await h.funde(1.0, 0.7)
	h.habla([], true)
	Juego.guarda("punto", 10)
	reintenta()
