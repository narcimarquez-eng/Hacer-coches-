class_name MisionLago
extends MisionCorta
## Misión 4, «El hombre del lago» (puntos 40 a 42): Grinyolo no murió. Manda en Los Últimos desde un trono hecho con el satélite.

var lider: Lider
var escolta: Array[Enemigo] = []
var _lluvia := 7.0
var _cada := Vector2(3.6, 6.0)
var _quien := 0


func empieza(punto: int) -> void:
	c = m as Corta
	Juego.bajas = 0
	_t0 = 0.0
	h._avisos.clear()
	j.muere.connect(func(_q: Personaje) -> void: _pierde())
	_puerta = Interactivo.new()
	_puerta.activo = false
	c.add_child(_puerta)
	j.da_arma("pistola", 72)
	j.da_arma("subfusil", 270)
	j.molotovs = 3
	lider = Lider.new()
	m.add_child(lider)
	lider.global_transform = c.trono * Transform3D(Basis().scaled(Vector3.ONE * 1.1), Vector3(0, 0.62, 0.05))
	lider.estado("Sitting_Idle")
	lider.dobla.connect(_se_dobla)
	lider.vencido.connect(_final)
	# Los suyos le guardan el pasillo sin disparar
	for q in [["pistola", 11, 9.5], ["subfusil", 19, 9.5], ["pistola", 9.5, 16], ["pistola", 20.5, 16], ["subfusil", 11, 22.5], ["pistola", 19, 22.5]]:
		var e := Enemigo.new()
		e.tipo = q[0]
		m.add_child(e)
		e.global_position = _aqui(q[1], q[2])
		e.rotation.y = c.campo.basis.get_euler().y + (PI / 2 if q[1] < 15 else -PI / 2)
		e.remove_from_group("enemigo")
		e.remove_from_group("danable")
		e.collision_layer = Juego.CAPA_MUNDO
		e.set_physics_process(false)
		escolta.append(e)
	for q in [["botiquin", 3, 9], ["botiquin", 27, 9], ["botiquin", 15, 1], ["balas_subfusil", 2, 14], ["balas_subfusil", 28, 18], ["molotov", 15, 4]]:
		Recogible.crea(q[0], _aqui(q[1], q[2]))
	_coche("ceniza_z", c._en_ruta(m.ruta.size() - (40 if punto <= 40 else 6), 0.0), "Subir al Ceniza Z")
	ceniza.get_meta("puerta").activo = false
	if punto >= 41:
		j.global_position = _aqui(15, 4.5)
		j.mira_a(lider.global_position)
		if punto >= 42:
			for e in escolta:
				e.queue_free()
			_reto()
		else:
			_ataca()
		Juego.manda(true)
		return
	fase = "cita"
	_anota(40)
	Juego.musica("calma")
	j.sube(ceniza)
	Juego.manda(true)
	h.pon_objetivo("Baja a la orilla del lago", _aqui(15, 6) + Vector3.UP * 3)
	h.habla([
		["Narciso", "Han encendido hogueras hasta la orilla. Y no disparan. Me están esperando."],
		["Soledad", "Esa voz de la radio... Llevo toda la noche queriendo no reconocerla."],
		["Narciso", "Grinyolo está muerto, Soledad. Lo vimos."],
		["Soledad", "Vimos caer el cielo. A él no fuimos a buscarlo."],
	], true)


func _aqui(x: float, z: float) -> Vector3:
	return m.suelo(c.campo * Vector3(x, 0, z)) + Vector3.UP * 0.1


func _monta() -> void:
	j.sube(ceniza)


## Grinyolo se presenta
func _presenta() -> void:
	fase = "presenta"
	Juego.manda(false)
	Juego.musica("")
	await h.funde(1.0, 0.4)
	h.pon_objetivo("")
	j.global_position = _aqui(15, 17)
	j.velocity = Vector3.ZERO
	j.mira_a(lider.global_position)
	j.empuna("")
	var t := c.trono
	var cam := Camera3D.new()
	cam.fov = 40
	cam.far = 1500
	m.add_child(cam)
	cam.make_current()
	Juego.camara = cam
	cam.look_at_from_position(t * Vector3(1.6, 0.9, 9.0), t * Vector3(0, 2.1, 0))
	var viaje := create_tween()
	viaje.tween_property(cam, "global_position", t * Vector3(0.9, 1.3, 5.2), 7.0).set_trans(Tween.TRANS_SINE)
	h.funde(0.0, 0.8)
	await h.habla([
		["Grinyolo", "Mira quién baja otra vez a la corta. Y otra vez sin café."],
		["Narciso", "Esa voz... No puede ser."],
	], true)
	# Se levanta: la rodillera primero, la cara después
	lider.estado("normal")
	lider.global_position = t * Vector3(0, 0.62, 0.95)
	cam.fov = 30
	cam.look_at_from_position(t * Vector3(-0.9, 0.95, 3.2), t * Vector3(-0.1, 1.12, 0.95))
	Juego.suena("chapa", lider.global_position, 0.0, 1.5)
	await get_tree().create_timer(1.3, false).timeout
	viaje = create_tween()
	var cara := t * Vector3(0, 2.38, 0.95)
	var desde := cam.global_transform
	var hasta := Transform3D(Basis(), t * Vector3(-0.45, 2.3, 3.4)).looking_at(cara)
	viaje.tween_method(func(q: float) -> void: cam.global_transform = desde.interpolate_with(hasta, q), 0.0, 1.0, 1.8).set_trans(Tween.TRANS_SINE)
	await viaje.finished
	Juego.suena_plano("explosion", -8.0, 0.4)
	h.presenta("GRINYOLO", "Líder de Los Últimos")
	await get_tree().create_timer(3.6, false).timeout
	await h.habla([["Narciso", "Grinyolo... Te vimos morir."], ["Grinyolo", "Visteis agua. El lago me tuvo dentro tres días y luego me escupió. A él tampoco le gusté."]], true)
	cam.fov = 36
	cam.look_at_from_position(t * Vector3(0.9, 2.5, -0.1), j.global_position + Vector3.UP * 1.3)
	await h.habla([
		["Grinyolo", "Subí a gatas hasta la galería. La puerta estaba cerrada. Y os oí dentro, Narciso. Os oí contar cuántos faltaban."],
		["Narciso", "Creíamos que... Tendría que haber salido. Tendría que haber salido a mirar."],
	], true)
	cam.fov = 26
	cam.global_transform = hasta
	await h.habla([
		["Grinyolo", "«Te llevo a cuestas. Palabra.» Me lo apunté, ¿te acuerdas?"],
		["Grinyolo", "Me arreglé la rodilla con lo que me cayó encima. Y entonces lo entendí: el cielo no falló. Fallamos los que quedamos."],
		["Narciso", "La dinamita, los coches, el tren... Eras tú."],
		["Grinyolo", "El Mechas ponía la mecha. Yo soy el que la enciende. ¡Últimos! ¡Que le caiga el cielo encima!"],
	], true)
	# El primer barril le tira de espaldas, hasta detrás del parapeto
	Juego.explosion(_aqui(15, 14), 8.0, 0.0)
	await h.funde(1.0, 0.25)
	j.global_position = _aqui(15, 4.5)
	j.mira_a(lider.global_position)
	j.activa_camara()
	j.empuna("subfusil")
	cam.queue_free()
	Juego.manda(true)
	h.funde(0.0, 0.3)
	_ataca()


func _ataca() -> void:
	fase = "guardia"
	_anota(41)
	Juego.musica("accion")
	lider.estado("normal")
	lider.global_position = c.trono * Vector3(0, 0.62, 0.95)
	_malos = 0
	for i in escolta.size(): # salen de dos en dos, los de delante primero
		_suelta_enemigo(escolta[i], (i / 2) * 9.0)
	h.habla([["Soledad", "¡Te están tirando barriles desde los bancales! ¡Cuando veas el círculo rojo, sal de ahí!"]], true)


func _suelta_enemigo(e: Enemigo, tarda := 0.0) -> void:
	_malos += 1
	if tarda > 0.0:
		await get_tree().create_timer(tarda, false).timeout
	e.collision_layer = Juego.CAPA_ENEMIGO
	e.add_to_group("enemigo")
	e.add_to_group("danable")
	e.set_physics_process(true)
	e.muere.connect(_cae_uno)
	e.despierta(randf_range(0.2, 1.4))


func _refuerzo(cuales: Array) -> void:
	for i in cuales.size():
		var e := Enemigo.new()
		e.tipo = cuales[i]
		m.add_child(e)
		e.global_position = _aqui([-6, 30, -4, 28][(i + _quien) % 4], [2, 2, 12, 6][(i + _quien) % 4])
		_suelta_enemigo(e)
	_quien += 1


func _cae_uno(_q: Personaje) -> void:
	_malos -= 1
	if fase == "guardia" and _malos <= 0:
		_reto()


func _reto() -> void:
	fase = "lider"
	_anota(42)
	_lluvia = 6.0
	Juego.musica("accion")
	lider.estado("normal")
	lider.global_position = _aqui(15, 23.6)
	lider.baja_del_trono()
	h.jefe = lider
	_cada = Vector2(6.0, 9.0)
	Recogible.crea("botiquin", _aqui(5, 14))
	Recogible.crea("balas_subfusil", _aqui(25, 13))
	h.habla([["Grinyolo", "Quita. Este es mío."], ["Soledad", "Las placas paran las balas, Narciso. ¡La rodilla! ¡Siempre fue la rodilla!"]], true)


func _se_dobla(veces: int) -> void:
	Recogible.crea("botiquin", _aqui([26, 4][veces - 1], 8))
	Recogible.crea("balas_subfusil", _aqui([4, 26][veces - 1], 12))
	_refuerzo([["pistola", "bomba"], ["pistola", "subfusil", "bomba"]][veces - 1])
	_cada *= 0.8
	h.habla([[["Grinyolo", "¡Sigue doliendo igual que aquel día!"], ["Grinyolo", "¡Once años, Narciso! ¡Once años bajando esta rampa yo solo!"]][veces - 1]], true)


## Barril que cae donde estabas: el círculo rojo avisa
func _mortero(p: Vector3) -> void:
	var a := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = 3.5
	t.outer_radius = 3.9
	t.rings = 40
	t.ring_segments = 4
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1, 0.16, 0.05)
	t.material = mat
	a.mesh = t
	a.scale.y = 0.15
	a.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	c.add_child(a)
	a.global_position = p + Vector3.UP * 0.12
	Juego.suena("pitido", p, 4.0, 0.7)
	await get_tree().create_timer(0.35, false).timeout
	_meteoro(p, 28.0)
	await get_tree().create_timer(1.75, false).timeout
	a.queue_free()


func _final() -> void:
	fase = "final"
	h.jefe = null
	Juego.manda(false)
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Enemigo:
			e.danar(9999.0, e.global_position, null)
	Juego.musica("")
	await get_tree().create_timer(1.4, false).timeout
	await h.funde(1.0, 0.5)
	h.pon_objetivo("")
	lider.global_position = _aqui(15, 23.4)
	lider.rotation.y = c.campo.basis.get_euler().y + PI
	j.global_position = _aqui(15.2, 20.9)
	j.velocity = Vector3.ZERO
	j.mira_a(lider.global_position)
	j.empuna("")
	var cam := Camera3D.new()
	cam.fov = 40
	cam.far = 1500
	m.add_child(cam)
	cam.look_at_from_position(_aqui(11.2, 21.6) + Vector3.UP * 1.2, _aqui(15, 22.4) + Vector3.UP * 1.05)
	cam.make_current()
	Juego.camara = cam
	await h.funde(0.0, 0.5)
	await h.habla([
		["Narciso", "Se acabó. Suelta eso y ven a casa. Hay médico. Hay camas."],
		["Grinyolo", "Me operaban el lunes, Narciso. Llevo once años esperando ese lunes."],
		["Narciso", "No fui a buscarte. Eso es culpa mía, y la voy a llevar siempre."],
		["Grinyolo", "Eso sí te lo creo."],
		["Grinyolo", "Pero esto no se apaga con un perdón. Debajo de tu Fundición hay una mina entera, y la tengo cargada."],
	], true)
	Juego.suena_plano("mecha", 0.0)
	await get_tree().create_timer(0.8, false).timeout
	for i in 6:
		Juego.explosion(c.trono * Vector3([0, -3, 3, -1.5, 2, 0][i], 1.0 + i % 2, [0, 1.5, 1.5, -1, -1, 1.5][i]), 8.0, 0.0)
		if i == 2:
			lider.visible = false
			c.trono_malla.visible = false
			h._velo.color = Color(1, 0.86, 0.7, 0.0)
			h.funde(1.0, 0.35)
		await get_tree().create_timer(0.2, false).timeout
	await get_tree().create_timer(0.9, false).timeout
	var b := c.una("bisagra", Transform3D(Basis(Vector3.UP, 0.7), _aqui(15, 23.2) + Vector3.UP * -0.03))
	b.scale = Vector3.ONE * 1.3
	j.global_position = _aqui(15.6, 21.6)
	j.mira_a(b.global_position)
	cam.fov = 34
	cam.look_at_from_position(_aqui(13.3, 25.6) + Vector3.UP * 0.55, _aqui(15.2, 22.3) + Vector3.UP * 0.75)
	await h.funde(0.0, 1.2)
	h._velo.color = Color(0, 0, 0, 0)
	await h.habla([
		["Soledad", "¿Narciso? Contesta. ¿Era él?"],
		["Narciso", "Era él. Y se ha ido por el lago, dejándose media rodilla."],
		["Soledad", "¿Y ahora qué hacemos?"],
		["Narciso", "Lo que no hicimos aquella vez. Ir a buscarlo."],
	], true)
	Juego.guarda("lago", true)
	Juego.guarda("punto", 3)
	h.victoria(["Tiempo: %d:%02d" % [int(_t0) / 60, int(_t0) % 60], "Últimos eliminados: %d" % Juego.bajas], func() -> void: reintenta(), "El hombre del lago", 40)


func _process(delta: float) -> void:
	if c == null or j == null or j.muerto:
		return
	_t0 += delta
	if j.coche == null and j.global_position.y < 3.6:
		j.danar(45.0 * delta, j.global_position, null)
	match fase:
		"cita":
			if j.coche:
				if j.coche.global_position.distance_to(c.campo.origin) < 21.0:
					j.coche.mando = Vector2.ZERO
					j.baja()
					h.pon_objetivo("Acércate al trono", lider.global_position + Vector3.UP * 2.6)
					h.habla([["Grinyolo", "Deja el coche. Lo que queda, andando. Yo lo hago todos los días."]], true)
			elif j.global_position.distance_to(lider.global_position) < 17.0:
				_presenta()
		"guardia", "lider":
			_lluvia -= delta
			if _lluvia <= 0.0:
				_lluvia = randf_range(_cada.x, _cada.y)
				_mortero(m.suelo(j.global_position + Vector3(randf_range(-1.5, 1.5), 0, randf_range(-1.5, 1.5))))
			if fase == "lider":
				h.objetivo = "Dispara a la rodillera de Grinyolo"
				h.marca = lider.global_position + Vector3.UP * 2.4
			else:
				h.objetivo = "Acaba con su guardia: quedan %d" % _malos
				var cerca := INF
				for e in get_tree().get_nodes_in_group("enemigo"):
					if e is Enemigo and e.global_position.distance_to(j.global_position) < cerca:
						cerca = e.global_position.distance_to(j.global_position)
						h.marca = e.global_position + Vector3.UP * 2.2


func _pierde() -> void:
	var motivo := "Grinyolo ha cobrado la deuda." if fase != "cita" else "No has llegado a la orilla."
	Juego.manda(false)
	await get_tree().create_timer(2.2, false).timeout
	h.muerte(motivo)
