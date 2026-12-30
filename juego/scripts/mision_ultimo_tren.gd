class_name MisionUltimoTren
extends Mision
## Misión 3, «El último tren» (puntos 30 a 32): Talleres Mina, la caldera de la 14 y el puente del Tinto.

const PRESION := 48.0
## metros recorridos por el tren y qué pasa
const OLEADAS_VIA := [[14, "buggy", 1], [70, "tiradores", 0], [96, "buggy", 1], [128, "todoterreno", 1], [160, "buggy", -1], [196, "camion", 1], [226, "buggy", 1]]
var r: Rio
var marta: Civil
var tren: Tren
var _malos := 0
var _reloj := 0.0
var _oleada := 0
var _barreras: Array[Barricada] = []
var _dicho := {}
var _salida := 0.0
var _rueda_suena := 0.0


func empieza(punto: int) -> void:
	r = m as Rio
	Juego.bajas = 0
	_t0 = 0.0
	h._avisos.clear()
	r.paso_tren = 0.0
	r.humea = 0.0
	_salida = r.marcha
	tren = Tren.new()
	tren.r = r
	m.add_child(tren)
	tren.aparca(true)
	ceniza = tren
	j.muere.connect(func(_q: Personaje) -> void: _pierde())
	j.da_arma("pistola", 72)
	j.da_arma("subfusil", 180)
	j.molotovs = 3
	await get_tree().physics_frame # hasta aquí no hay suelo que pisar
	await get_tree().physics_frame
	marta = Civil.new()
	marta.quien = "marta"
	m.add_child(marta)
	marta.global_position = _pisa(604.0, 4.4)
	marta.rotation.y = r.antiguo(604.0).basis.get_euler().y - PI / 2
	for s in [92.0, 186.0]:
		_barreras.append(Barricada.crea(r, _salida + s))
	for b in _barreras: # hasta que arranque el tren no estorban a la mira
		b.remove_from_group("enemigo")
	Juego.manda(true)
	if punto >= 32:
		j.global_position = _pisa(577.0, 2.6)
		r.humea = 1.0
		_lista()
	elif punto == 31:
		j.global_position = _pisa(590.0, 3.0)
		j.mira_a(marta.global_position)
		_limpia()
	else:
		_llegada()


## Suelo que se pisa (tierra o andén) en un punto de la vía
func _pisa(s: float, lateral: float) -> Vector3:
	var p := r.antiguo(s, lateral).origin
	var g := Juego.rayo(p + Vector3.UP * 5.0, p - Vector3.UP * 6.0, Juego.CAPA_MUNDO)
	return (g.position if g else m.suelo(p)) + Vector3.UP * 0.1


func _mal(tipo: String, s: float, lateral: float, alerta := false, ronda := []) -> Enemigo:
	var e := Enemigo.new()
	e.tipo = tipo
	for q in ronda:
		e.ronda.append(_pisa(q[0], q[1]))
	m.add_child(e)
	e.global_position = _pisa(s, lateral)
	e.rotation.y = r.antiguo(s).basis.get_euler().y + PI
	e.muere.connect(_cae_uno)
	_malos += 1
	if alerta:
		e.despierta()
	return e


func _llegada() -> void:
	fase = "llegada"
	_punto(30)
	Juego.musica("calma")
	j.global_position = _pisa(505.0, 0.4)
	j.mira_a(r.antiguo(560.0).origin)
	for q in [["pistola", 563, -3.0, [[563, -3.0], [563, 4.0]]], ["pistola", 580, -6.0, [[566, -6.2], [600, -6.2]]], ["subfusil", 577, -6.4, []], ["pistola", 592, 3.0, [[588, 3.2], [612, 3.2]]], ["bomba", 603, -2.0, []], ["pistola", 610, -6.0, [[602, -6.1], [625, -6.1]]], ["pistola", 616, 1.6, []], ["bomba", 622, -10.0, []], ["subfusil", 630, 2.6, []]]:
		_mal(q[0], q[1], q[2], false, q[3])
	for q in [["molotov", 541, 1.5], ["botiquin", 573, -6.4], ["balas_subfusil", 598, -6.2], ["balas_pistola", 552, -2.0], ["botiquin", 612, 4.0], ["botiquin", 594, -2.0], ["molotov", 588, -6.2]]:
		Recogible.crea(q[0], _pisa(q[1], q[2]))
	h.pon_objetivo("Llega a Talleres Mina siguiendo la vía", r.antiguo(570.0, 0.0, 2.5).origin)
	h.habla([
		["Narciso", "Hay humo en Talleres Mina. Humo blanco, Soledad. Eso es vapor."],
		["Soledad", "Han encendido la 14. En los cuadernos del arcón hay un plano de la vía: baja derecha hasta nuestra puerta."],
		["Narciso", "¿Un tren, a estas alturas?"],
		["Soledad", "Un tren cargado de dinamita. Quítaselo antes de que salga."],
	], true)


func _punto(p: int) -> void:
	Juego.punto = p
	Juego.guarda("punto", p)


func _cae_uno(_q: Personaje) -> void:
	_malos -= 1
	if fase == "estacion" and _malos <= 0:
		_limpia()


func _asalta() -> void:
	fase = "estacion"
	Juego.musica("accion")


func _limpia() -> void:
	fase = "marta"
	_malos = 0
	_punto(31)
	Juego.musica("calma")
	var i := _interactivo("Soltar a Marta", marta.global_position + Vector3.UP, func() -> void:
		Juego.suena_plano("coger")
		h.habla([
			["Marta", "¿Narciso? ¿Narciso, el de los recados?"],
			["Narciso", "¡Marta! Te dábamos por muerta."],
			["Marta", "Me querían viva: soy la única que sabe llevar esta caldera. Mañana al alba la lanzaban contra La Fundición."],
			["Narciso", "Pues hoy sale antes de hora. ¿Cuánto necesitas?"],
			["Marta", "Abre el tiro desde la cabina y dame menos de un minuto. En cuanto suba el vapor, nos van a ver desde Nerva."],
		], true)
		_a_la_caldera())
	i.radio = 3.4
	h.pon_objetivo("Suelta a Marta", marta.global_position + Vector3.UP * 2.1)
	h.habla([["Narciso", "Despejado. Hay alguien atado en el andén."]], true)


func _interactivo(texto: String, donde: Vector3, hace: Callable) -> Interactivo:
	var i := Interactivo.new()
	i.texto = texto
	m.add_child(i)
	i.global_position = donde
	i.usado.connect(func() -> void:
		i.activo = false
		hace.call(), CONNECT_ONE_SHOT)
	return i


## Junto a la cabina, por el lado del andén
func _cabina() -> Vector3:
	return r.loco.global_transform * Vector3(-1.9, 1.3, -2.7)


func _a_la_caldera() -> void:
	fase = "caldera"
	marta.corre(_pisa(585.5, 2.3))
	h.pon_objetivo("Abre el tiro de la locomotora", _cabina() + Vector3.UP * 0.8)
	var i := _interactivo("Echar carbón y abrir el tiro", _cabina(), _enciende)
	i.radio = 3.6


func _enciende() -> void:
	fase = "presion"
	_reloj = PRESION
	_oleada = 0
	r.humea = 1.0
	Juego.musica("accion")
	Juego.suena("escape", r.loco.global_position + Vector3.UP * 3, 8.0, 0.6)
	Recogible.crea("botiquin", _pisa(581.0, 2.6))
	Recogible.crea("balas_subfusil", _pisa(588.0, 2.6))
	h.pon_objetivo("Defiende la locomotora", _cabina() + Vector3.UP * 2)
	h.habla([["Marta", "¡Carbón dentro! ¡Que no se acerquen a la caldera!"], ["Soledad", "Los oigo por la radio. Van para allá, por los dos lados de la vía."]], true)


func _lista() -> void:
	fase = "sube"
	_punto(32)
	h.pon_objetivo("Sube a la locomotora", _cabina() + Vector3.UP * 0.8)
	h.habla([["Marta", "¡Hay presión! ¡Sube, Narciso, que esto anda!"]], true)
	Juego.suena("silbato", r.loco.global_position + Vector3.UP * 3, 8.0)
	var i := _interactivo("Subir a la locomotora 14", _cabina(), _arranca)
	i.radio = 4.0


func _arranca() -> void:
	fase = "tren"
	_oleada = 0
	for b in _barreras:
		b.add_to_group("enemigo")
	tren.aparca(false)
	j.sube(tren)
	for a in j.cargadores:
		j.cargadores[a] = Armas.FICHAS[a].cargador
	j.empuna("subfusil")
	marta.collision_layer = 0
	marta.process_mode = Node.PROCESS_MODE_DISABLED
	marta.reparent(r.coches[0], false)
	marta.transform = Transform3D(Basis(Vector3.UP, PI / 2), Vector3(0.4, 1.05, 2.9))
	Juego.musica("accion")
	h.habla([
		["Marta", "Gas para andar y freno para parar. Girar, gira ella sola."],
		["Soledad", "Han cortado la vía con barricadas. Vuélalas de lejos: si las embistes, adiós caldera."],
	], true)


func _suelta_ola(o: Array) -> void:
	var i := int(tren.marcha / 2.0)
	match o[1]:
		"tiradores":
			for q in [[tren.marcha + 62.0, 5.5], [tren.marcha + 70.0, -5.5], [tren.marcha + 78.0, 5.5]]:
				_mal("pistola", r.largo_via() - q[0], q[1], true)
		_:
			if o[2] > 0:
				Kamikaze.crea(o[1], maxi(int((tren.marcha - Tren.LARGO) / 2.0) - 24, 3), 1.0, tren.velocidad + 5.0, 0.0)
			else:
				Kamikaze.crea(o[1], i + 45, -1.0, 9.0, 0.0)
	if o[1] == "camion":
		h.habla([["Soledad", "¡Os sigue el camión grande! ¡Con eso levantan el puente entero!"], ["Marta", "¿El puente? Buena idea. ¡Tú crúzalo!"]], true)


func _process(delta: float) -> void:
	if r == null or j == null or j.muerto:
		return
	_t0 += delta
	match fase:
		"llegada":
			var alerta := j.global_position.distance_to(r.antiguo(566.0).origin) < 26.0
			for e in get_tree().get_nodes_in_group("enemigo"):
				alerta = alerta or (e is Enemigo and e.alerta)
			if alerta and _malos > 0:
				_asalta()
		"estacion":
			h.objetivo = "Limpia la estación: quedan %d" % _malos
			_marca_cercano()
		"caldera":
			pass
		"presion":
			_reloj -= delta
			h.objetivo = "Defiende la locomotora: presión %d %%" % clampi(roundi(100.0 * (1.0 - _reloj / PRESION)), 0, 100)
			h.marca = _cabina() + Vector3.UP * 2
			var olas := [[45.0, [["pistola", 548, 0.0], ["pistola", 545, 2.0]]], [33.0, [["subfusil", 650, 0.0], ["bomba", 648, -2.0]]], [20.0, [["pistola", 546, -1.0], ["bomba", 543, 1.0], ["subfusil", 548, 1.5]]], [9.0, [["pistola", 650, -1.0], ["pistola", 647, 1.0]]]]
			if _oleada < olas.size() and _reloj < olas[_oleada][0]:
				for q in olas[_oleada][1]:
					_mal(q[0], q[1], q[2], true)
				_oleada += 1
			if _reloj <= 0.0:
				_lista()
		"tren":
			_viaje(delta)


func _marca_cercano() -> void:
	var cerca := INF
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Enemigo and e.global_position.distance_to(j.global_position) < cerca:
			cerca = e.global_position.distance_to(j.global_position)
			h.marca = e.global_position + Vector3.UP * 2.2


func _una_vez(clave: String, frases: Array) -> void:
	if not _dicho.has(clave):
		_dicho[clave] = true
		h.habla(frases, true)


func _viaje(_delta: float) -> void:
	var puente_m := r.largo_via() - 338.0
	var falta := puente_m + 24.0 - tren.marcha
	h.objetivo = "Cruza el puente del Tinto: %d m" % maxi(roundi(falta), 0) if falta > 0 else "¡Saca el tren del puente!"
	h.marca = r.en_via(minf(tren.marcha + 60.0, puente_m)) + Vector3.UP * 3
	var hecho := tren.marcha - _salida
	while _oleada < OLEADAS_VIA.size() and hecho > OLEADAS_VIA[_oleada][0]:
		_suelta_ola(OLEADAS_VIA[_oleada])
		_oleada += 1
	for b in _barreras:
		if not is_instance_valid(b) or b.muerto:
			continue
		var d := b.metros - tren.marcha
		if d < 85.0 and d > 0.0:
			_una_vez("barricada", [["Marta", "¡Barricada! ¡Dale a los barriles, que esto no frena en un palmo!"]])
			if d < 60.0:
				h.objetivo = "¡Vuela la barricada! · %d m" % roundi(d)
				h.marca = b.global_position + Vector3.UP * 2
		if d < 1.2:
			b.revienta(0.0)
			tren.danar(130.0, b.global_position, null)
			tren.velocidad *= 0.35
			j.tiembla(1.0)
	# La dinamita se queda en medio del puente
	if r.suelta_en == INF and tren.marcha - 27.6 >= puente_m:
		r.suelta_en = puente_m
		Juego.suena("chapa", r.bomba.global_position, 4.0)
		h.habla([["Marta", "¡Vagoneta suelta! ¡Ahí tienen su dinamita!"]], true)
	if tren.marcha > puente_m + 78.0:
		_final()


func _final() -> void:
	fase = "final"
	Juego.manda(false)
	await h.funde(1.0, 0.4)
	h.pon_objetivo("")
	tren.vida = maxf(tren.vida, 1.0)
	tren.intacto = true
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Coche:
			e.queue_free()
	var cam := Camera3D.new()
	cam.fov = 58
	cam.far = 1400
	m.add_child(cam)
	cam.make_current()
	Juego.camara = cam
	var c := r.cruce
	var lado := 1.0 if c.basis.x.x * 1.0 + c.basis.x.z * 0.0 > 0.0 else -1.0
	cam.look_at_from_position(c * Vector3(-13 * lado, 10.5, -39), c * Vector3(0, -1, -2))
	# Los que venían detrás entran en el puente
	var perseguidores: Array[Coche] = []
	var ip := int((r.largo_via() - 338.0) / 2.0)
	for q in [["todoterreno", -14], ["buggy", -18], ["camion", -23]]:
		var k := Kamikaze.crea(q[0], ip + q[1], 1.0, 13.0)
		k._fuera = true
		k.set_physics_process(false)
		k.coche.mando = Vector2(0, 0.35)
		perseguidores.append(k.coche)
	await h.funde(0.0, 0.4)
	await get_tree().create_timer(2.1, false).timeout
	Juego.suena_plano("mecha", 0.0)
	await get_tree().create_timer(0.9, false).timeout
	r.bomba.visible = false
	for i in 7:
		var z: float = [0.0, -7.0, 6.0, -15.0, 13.0, -21.0, 20.0][i]
		Juego.explosion(c * Vector3(randf_range(-1, 1), 0.5, z), 9.0, 0.0)
		if i == 1:
			_cae_puente()
			for k in perseguidores:
				if is_instance_valid(k):
					k.danar(9999.0, k.global_position, null)
		await get_tree().create_timer(0.24, false).timeout
	await get_tree().create_timer(1.6, false).timeout
	Juego.suena_plano("silbato", -5.0)
	await h.habla([
		["Marta", "Once años cuidando ese puente en los planos, y lo vuelo yo."],
		["Narciso", "Seguro que te perdonan."],
		["Soledad", "¿Marta? ¿Esa voz es la de Marta?"],
		["Marta", "La misma. Pon agua a hervir, Soledad. Os llevo un tren."],
		["???", "Bonito puente, Narciso. Yo lo habría cruzado a cuestas."],
		["Narciso", "¿Quién habla? ¿De quién es esa voz?"],
		["???", "Baja al lago y me ves. Ya casi no cojeo."],
	], true)
	Juego.guarda("tren", true)
	Juego.guarda("punto", 3)
	h.victoria(["Tiempo: %d:%02d" % [int(_t0) / 60, int(_t0) % 60], "Últimos eliminados: %d" % Juego.bajas, "Estado de la locomotora 14: %d %%" % roundi(tren.vida / tren.vida_maxima * 100.0)], func() -> void: reintenta(), "El último tren", 30)


func _cae_puente() -> void:
	var t := create_tween().set_parallel()
	var fin := r.tabla.transform
	fin = fin * Transform3D(Basis(Vector3.RIGHT, 0.11) * Basis(Vector3.BACK, 0.16), Vector3(0.8, -5.2, 0))
	t.tween_property(r.tabla, "position", fin.origin, 1.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_property(r.tabla, "quaternion", fin.basis.get_rotation_quaternion(), 1.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await get_tree().create_timer(1.35, false).timeout
	Juego.suena_plano("chapa", 2.0, 0.5)
	for z in [-14.0, 0.0, 14.0]:
		Juego.particulas(r.cruce * Vector3(0, -5.8, z), 26, 2.2, Color(0.42, 0.06, 0.03, 0.8), 3.2, 11.0, {"hacia": Vector3.UP, "abre": 35.0, "gravedad": Vector3(0, -9, 0), "hasta": Color(0.3, 0.05, 0.03), "crece": [[0.0, 0.3], [1.0, 1.0]]})


func _pierde() -> void:
	var motivo := "Los Últimos han lanzado el tren contra La Fundición."
	if fase == "tren":
		motivo = "La caldera de la 14 ha reventado antes del puente."
	Juego.manda(false)
	await get_tree().create_timer(2.2, false).timeout
	h.muerte(motivo)
