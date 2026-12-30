class_name MisionCorta
extends Mision
## Corta Atalaya en dos tiempos: el prólogo (puntos 10 a 12) y «Lo que quedó abajo», once años después (20 a 23).
## Datos reales que salen en los diálogos: README, «Riotinto de verdad».

const TIEMPO_FUEGO := 65.0
const TIEMPO_MECHA := 125.0
var c: Corta
var soledad: Civil
var gente: Array[Civil] = []
var grinyolo: Civil
var salvados := 0
var _reloj := 0.0
var _cae := 0.0
var _visto := 0
var _puerta: Interactivo
var _dicho := 0
var _malos := 0
var _retumba := 0.0


func empieza(punto: int) -> void:
	c = m as Corta
	Juego.bajas = 0
	_t0 = 0.0
	j.muere.connect(func(_q: Personaje) -> void: _pierde())
	_puerta = Interactivo.new()
	_puerta.activo = false
	_puerta.radio = 4.2
	c.add_child(_puerta)
	_puerta.global_transform = c.boca * Transform3D(Basis(), Vector3(0, 1.0, 4.0))
	_puerta.usado.connect(_usa_puerta)
	if c.antes:
		_prologo(punto)
	else:
		_regreso(punto)


func _anota(p: int) -> void:
	Juego.punto = p
	Juego.guarda("punto", p)


func _coche(cual: String, t: Transform3D, texto: String) -> void:
	ceniza = load("res://coches/%s/coche.tscn" % cual).instantiate()
	ceniza.usar_teclado = false
	ceniza.vida = 320.0
	ceniza.vida_maxima = 320.0
	ceniza.intacto = true
	ceniza.collision_layer = Juego.CAPA_VEHICULO
	ceniza.collision_mask = Juego.CAPA_MUNDO | Juego.CAPA_VEHICULO
	ceniza.freno_de_mano = true
	m.add_child(ceniza)
	ceniza.global_transform = Transform3D(t.basis, t.origin + Vector3.UP * 0.7)
	var p := Interactivo.new()
	p.texto = texto
	ceniza.add_child(p)
	p.position = Vector3(0.9, 0.6, 0)
	p.usado.connect(_monta)
	ceniza.set_meta("puerta", p)


func _monta() -> void:
	j.sube(ceniza)
	match fase:
		"borde": _baja_a_la_obra()
		"arriba": _bajada()
		"huye": _subida()


## Conversación de cerca, con su plano; al acabar devuelve los mandos
func _charla(v: Personaje, frases: Array) -> void:
	Juego.manda(false)
	j.velocity = Vector3.ZERO
	var d := j.global_position - v.global_position
	d.y = 0.0
	d = d.normalized() if d.length() > 0.2 else v.global_basis.z
	j.global_position = m.suelo(v.global_position + d * 1.7) + Vector3.UP * 0.1
	v.rotation.y = atan2(d.x, d.z)
	j.mira_a(v.global_position)
	var medio := (j.global_position + v.global_position) / 2 + Vector3.UP * 1.38
	var lado := d.cross(Vector3.UP)
	if Juego.rayo(medio, medio + lado * 3.8, Juego.CAPA_MUNDO):
		lado = -lado
	var cam := Camera3D.new()
	cam.fov = 40
	cam.far = 1500
	m.add_child(cam)
	cam.look_at_from_position(medio + lado * 3.3 + d * 0.7 + Vector3.UP * 0.12, medio)
	cam.make_current()
	Juego.camara = cam
	await h.habla(frases, true)
	j.activa_camara()
	cam.queue_free()
	Juego.manda(true)


func _persona(quien: String, donde: Vector3, mira: Vector3) -> Civil:
	var v := Civil.new()
	v.quien = quien
	m.add_child(v)
	v.global_position = m.suelo(donde) + Vector3.UP * 0.1
	v.rotation.y = atan2(mira.x - donde.x, mira.z - donde.z)
	return v


func _punto(texto: String, donde: Vector3, hace: Callable) -> Interactivo:
	var i := Interactivo.new()
	i.texto = texto
	c.add_child(i)
	i.global_position = donde
	i.usado.connect(func() -> void:
		i.activo = false
		hace.call(), CONNECT_ONE_SHOT)
	return i


# ---------- Dentro y fuera de la galería ----------
func _usa_puerta() -> void:
	_puerta.activo = false
	Juego.manda(false)
	if fase == "fuego" and not c.dentro:
		await _cae_el_cielo()
	await h.funde(1.0, 0.4)
	if c.dentro:
		c.entra(false)
		j.global_position = c.boca * Vector3(0, 0.2, 5.4)
		j.mira_a(c.campo * Vector3(0, 1.5, 20))
	else:
		c.entra(true)
		j.global_position = Corta.SOTANO + Vector3(0.1, 0.15, -1.2)
		j.mira_a(Corta.SOTANO + Vector3(0.7, 1.4, -10))
	j.velocity = Vector3.ZERO
	j._ancla = Vector3.INF
	_puerta.global_position = Corta.SOTANO + Vector3(0, 1.0, 0.3) if c.dentro else c.boca * Vector3(0, 1.0, 4.0)
	Juego.manda(true)
	h.funde(0.0, 0.5)
	if c.dentro:
		_dentro()
	else:
		_fuera()


func _dentro() -> void:
	match fase:
		"obra": _hallazgos()
		"fuego": _a_salvo()
		"limpio": _arcon()


func _fuera() -> void:
	match fase:
		"temblor": _ultimo_dia()
		"mecha":
			fase = "huye"
			ceniza.get_meta("puerta").activo = true
			h.pon_objetivo("¡Al Ceniza Z!", ceniza.global_position + Vector3.UP * 1.6)


# ==================== ANTES ====================
func _prologo(punto: int) -> void:
	Juego.musica("calma")
	h._avisos.clear()
	soledad = _persona("soledad", c.campo * Vector3(9, 0, -7), c.campo * Vector3(0, 0, 0))
	gente = [_persona("quino", c.campo * Vector3(5, 0, 17), c.campo * Vector3(8, 0, 30)), _persona("marta", c.campo * Vector3(-11, 0, -6), c.campo * Vector3(-4, 0, -10))]
	grinyolo = _persona("grinyolo", c.campo * Vector3(4.5, 0, 10), c.campo * Vector3(0, 0, 2))
	grinyolo.rapidez = 1.7
	grinyolo.cojea = true
	if punto == 12:
		grinyolo.global_position = c.suelo(c.campo * Vector3(11, 0, 26)) + Vector3.UP * 0.1
	var t := c._en_ruta(9, -1.5)
	if punto >= 11:
		t = c.campo * Transform3D(Basis(), Vector3(0, 0, 2))
	_coche("minero", t, "Subir al todoterreno")
	ceniza.rotulo = "TODOTERRENO"
	j.global_position = ceniza.global_position + ceniza.global_basis.x * 3.0 + Vector3.UP * 0.2
	if punto >= 11:
		ceniza.get_meta("puerta").activo = false
	if punto == 12:
		fase = "temblor"
		j.global_position = c.boca * Vector3(0, 0.2, 5.4)
		j.mira_a(c.campo * Vector3(0, 1.5, 20))
		Juego.manda(true)
		_ultimo_dia()
	elif punto == 11:
		Juego.manda(true)
		_llega_obra()
	else:
		_anota(10)
		await _vuelo()
		fase = "borde"
		j.mira_a(Vector3(-10, 60, 0))
		j.activa_camara()
		Juego.manda(true)
		h.funde(0.0, 0.6)
		h.pon_objetivo("Sube al todoterreno", ceniza.global_position + Vector3.UP * 1.6)
		h.habla([
			["Soledad", "Narciso, ¿estás ya arriba? Baja con las cajas, que se me acaban las bolsas para las muestras."],
			["Narciso", "Estoy en el borde. Dame un segundo, que esto no se ve todos los días."],
		], true)


## Vuelta por encima de la corta; un toque la salta
func _vuelo() -> void:
	var cam := Camera3D.new()
	cam.fov = 58
	cam.far = 1500
	m.add_child(cam)
	cam.make_current()
	Juego.camara = cam
	j.visible = false
	h.funde(0.0, 1.2)
	h.habla([
		["Corta Atalaya, Minas de Riotinto", "Abierta en 1907. Mil doscientos metros de largo, novecientos de ancho y más de trescientos de hondo."],
		["Corta Atalaya, Minas de Riotinto", "La cerraron en los noventa y el agua empezó a subir: un lago ácido de más de cien metros de fondo."],
		["Corta Atalaya, Minas de Riotinto", "Y debajo de todo, galerías que los romanos picaron hace dos mil años. Una de ellas nos salvó la vida."],
	], true)
	var t := 0.0
	while t < 21.0 and is_inside_tree():
		var a := lerpf(-2.2, 0.9, t / 21.0)
		cam.look_at_from_position(Vector3(sin(a) * 250.0, lerpf(190, 120, t / 21.0), cos(a) * 190.0), Vector3(0, lerpf(40, 15, t / 21.0), 0))
		await get_tree().process_frame
		t += get_process_delta_time()
		if t > 1.0 and (Input.is_action_just_pressed("ui_accept") or Input.is_action_just_pressed("usar") or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)):
			break
	await h.funde(1.0, 0.4)
	h.habla([], true)
	cam.queue_free()
	j.visible = true


func _baja_a_la_obra() -> void:
	fase = "baja"
	ceniza.get_meta("puerta").activo = false
	h.pon_objetivo("Baja por la rampa hasta la excavación", c.campo.origin + Vector3.UP * 2)
	h.habla([
		["Soledad", "Por la pista de los volquetes, y despacio. El agua del fondo es ácido con metales: ahí no se baña ni un tornillo."],
		["Narciso", "¿Y qué se os ha perdido ahí abajo?"],
		["Soledad", "Roma. Se cayó un talud y apareció una galería. Entre 2014 y 2016 salieron otras en las masas de Salomón, Lago y Dehesa."],
		["Soledad", "Aquí al lado, en Corta del Lago, estaba el poblado. Creemos que las fuentes antiguas lo llamaban Urium."],
	], true)


func _llega_obra() -> void:
	fase = "llegada"
	_anota(11)
	if j.coche:
		j.baja()
	h.pon_objetivo("Habla con Grinyolo", grinyolo.global_position + Vector3.UP * 2)
	h.habla([["Grinyolo", "¡Narciso! ¡Aquí, hombre, que yo no estoy para paseos!"]], true)
	_punto("Hablar con Grinyolo", grinyolo.global_position + Vector3.UP, _con_grinyolo)


func _con_grinyolo() -> void:
	await _charla(grinyolo, [
		["Grinyolo", "Siempre bajando con las cajas y nunca con un café. Veinte años de tajo juntos para esto."],
		["Narciso", "¿Y esa pierna? Te he visto cojear desde lo alto de la rampa."],
		["Grinyolo", "La rodilla, que ya no dobla. El lunes me operan. Hasta entonces, la bomba no se va a mirar sola."],
		["Narciso", "Pide la baja, cabezón. ¿Y si un día hay que salir corriendo?"],
		["Grinyolo", "Pues corres tú, y me mandas una postal."],
		["Narciso", "Te llevo a cuestas. Palabra."],
		["Grinyolo", "Mira que me lo apunto, ¿eh? Anda, sube las cajas, que Soledad está de los nervios. Yo voy a la bomba."],
	])
	grinyolo.corre(c.suelo(c.campo * Vector3(11, 0, 26)))
	h.pon_objetivo("Habla con Soledad", soledad.global_position + Vector3.UP * 2)
	_punto("Entregar las cajas", soledad.global_position + Vector3.UP, func() -> void:
		h.habla([
			["Soledad", "¡Por fin! Marta está con los muros y Quino con la bomba, que el lago sube y nos moja la obra."],
			["Soledad", "Entra y míralo. Hemos puesto literas y una puerta de hierro para dormir ahí cuando llueve. Aguanta lo que le echen."],
			["Narciso", "Suena a frase que luego te persigue."],
		], true)
		fase = "obra"
		_puerta.texto = "Entrar en la galería"
		_puerta.activo = true
		h.pon_objetivo("Entra en la galería romana", _puerta.global_position + Vector3.UP))


func _hallazgos() -> void:
	_visto = 0
	var s := Corta.SOTANO
	h.pon_objetivo("Mira los hallazgos: 0 de 3", s + Vector3(0, 1.6, -22))
	h.habla([["Soledad", "Te hablo por la radio. Los pies, donde pisaban ellos. Hay tres cosas que quiero que veas."]], true)
	for q in [["Mirar las lucernas", Vector3(3.6, 0.9, -19.2), "Lucernas de barro. Con una así, encendida en su hueco, se picaba a oscuras. La de volutas es de los primeros emperadores."],
			["Mirar la noria", Vector3(-2.4, 1.0, -23.0), "Norias de cangilones. Las ponían por parejas y a distintas alturas, para subir el agua de piso en piso. En Riotinto aparecieron dieciséis juntas."],
			["Mirar las ánforas", Vector3(4.6, 0.8, -20.6), "Ánforas y tejas. En Cortalago salió una con letras: el nombre de alguien que estuvo aquí hace dos mil años."]]:
		_punto(q[0], s + q[1], func() -> void:
			_visto += 1
			Juego.suena_plano("coger")
			h.habla([["Soledad", q[2]]], true)
			h.pon_objetivo("Mira los hallazgos: %d de 3" % _visto, s + Vector3(0, 1.6, -22))
			if _visto == 3:
				_temblor())


func _temblor() -> void:
	fase = "temblor"
	await get_tree().create_timer(7.0, false).timeout
	Juego.suena_plano("explosion", 0.0, 0.5)
	j.tiembla(1.0)
	_retumba = 5.0
	Juego.musica("")
	h.habla([
		["Narciso", "¿Eso ha sido un barreno?"],
		["Soledad", "Aquí no se vuela nada desde hace años. Narciso... sal. Sal y mira el cielo."],
	], true)
	_puerta.texto = "Salir"
	_puerta.activo = true
	h.pon_objetivo("Sal de la galería", _puerta.global_position)


func _ultimo_dia() -> void:
	fase = "fuego"
	_anota(12)
	_reloj = TIEMPO_FUEGO
	salvados = 0
	Juego.musica("accion")
	var t := create_tween()
	t.tween_method(c.arde, 0.0, 1.0, 9.0)
	var hueco := c.boca * Vector3(0, 0, 4.6)
	soledad.corre(c.boca * Vector3(2.6, 0, 5.0))
	h.habla([
		["Soledad", "¡El cielo está ardiendo! ¡A la galería, todos a la galería!"],
		["Narciso", "¡Quino y Marta no se enteran! ¡Voy a por ellos!"],
		["Grinyolo", "¡Saca a los chavales, Narciso! ¡Paro la bomba y voy detrás!"],
	], true)
	for i in gente.size():
		var g := gente[i]
		_punto("¡Corre a la galería!", g.global_position + Vector3.UP, func() -> void:
			h.habla([[["Quino", "¡Madre mía! ¡Voy, voy!"], ["Marta", "¡Los cuadernos! ¡Ya, ya, corro!"]][i]], true)
			g.corre(hueco)
			_busca_gente()
			await g.llega
			g.visible = false
			g.global_position = Corta.SOTANO + Vector3(-1.6 + i * 1.2, 0.1, -20.5)
			g.rotation.y = 0.0
			g.visible = true
			salvados += 1).set_meta("quien", g)
	_puerta.texto = "Entrar y cerrar"
	_puerta.activo = true
	_busca_gente()


func _busca_gente() -> void:
	for i in get_tree().get_nodes_in_group("interactivo"):
		if i.activo and i.has_meta("quien"):
			h.objetivo = "Avisa a tu gente"
			h.marca = i.global_position + Vector3.UP
			return
	h.objetivo = "¡Entra en la galería!"
	h.marca = _puerta.global_position + Vector3.UP


## Una bola de fuego que cae y revienta
func _meteoro(p: Vector3, dano: float) -> void:
	var b := MeshInstance3D.new()
	var e := SphereMesh.new()
	e.radius = 0.9
	e.height = 1.8
	e.radial_segments = 10
	e.rings = 6
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1.0, 0.72, 0.3)
	e.material = mat
	b.mesh = e
	c.add_child(b)
	var desde := p + Vector3(randf_range(-60, 60), 130, randf_range(-90, -20))
	b.global_position = desde
	var humo := Juego.particulas(desde, 26, 1.3, Color(1, 0.55, 0.15, 0.9), 3.2, 1.0, {"una": false, "golpe": 0.0, "gravedad": Vector3.ZERO, "medio": Color(0.4, 0.14, 0.06, 0.8), "hasta": Color(0.15, 0.1, 0.1), "crece": [[0.0, 0.7], [1.0, 1.5]]})
	humo.reparent(b)
	var t := b.create_tween()
	t.tween_property(b, "global_position", p, 1.7)
	t.tween_callback(func() -> void:
		Juego.explosion(p + Vector3.UP * 0.4, 5.5, dano)
		b.queue_free())


func _a_salvo() -> void:
	fase = "refugio"
	Juego.manda(false)
	var faltan := 2 - salvados
	for g in gente: # quien ya iba corriendo llega a tiempo
		if g.meta != Vector3.INF:
			faltan -= 1
	soledad.meta = Vector3.INF
	soledad.global_position = j.global_position + Vector3(0.2, 0, -2.4)
	soledad.rotation.y = 0.0
	soledad.estado("Idle_Talking")
	Juego.musica("calma")
	Juego.suena_plano("porton", 2.0, 0.7)
	_retumba = 9.0
	await h.habla([
		["Soledad", "La puerta... ¡Echa el cerrojo!"],
		["Narciso", ["¿Estamos todos?", "Falta uno. Soledad, falta uno.", "Quino. Marta. No los he traído..."][clampi(faltan, 0, 2)]],
		["Soledad", ["Todos. Dos mil años después, esta mina vuelve a esconder gente.", "Ya no hay nadie a quien abrir, Narciso. Lo siento.", "Has traído lo que has podido. Siéntate. Respira."][clampi(faltan, 0, 2)]],
	], true)
	_retumba = 0.0
	await h.funde(1.0, 1.0)
	h._velo.color.a = 0.0
	for t in ["A Grinyolo le dimos por muerto.\nNadie volvió al lago a buscarlo.",
			"Estuvimos once días ahí abajo, a la luz de las lucernas.\nCuando abrimos la puerta, el lago era rojo y no quedaba un pino en pie.",
			"Las minas de Riotinto siguieron ardiendo por dentro.\nA aquello lo llamaron el Último Día.",
			"No fue el último. Quedó gente, y quedaron coches.\nEn La Fundición, un puñado de vecinos volvió a encender los hornos.",
			"Pero hay quien cree que el mundo debió arder entero.\nSe llaman Los Últimos. Cargan sus coches de dinamita y se estrellan contra lo que siga en pie.",
			"Once años después, esta mañana,\nse han estrellado contra Narciso."]:
		await h.cartela(t)
	h._velo.color.a = 1.0
	Juego.guarda("punto", 0)
	reintenta()


## El satélite que cae sobre Grinyolo: le dan por muerto y cierran la puerta
func _cae_el_cielo() -> void:
	fase = "cielo"
	h.habla([], true)
	h.pon_objetivo("")
	await h.funde(1.0, 0.3)
	var g := c.campo
	var en := func(x: float, y: float, z: float) -> Vector3: return c.suelo(g * Vector3(x, 0, z)) + Vector3.UP * y
	j.visible = true
	j.global_position = en.call(15.4, 0.1, -9.5)
	j.velocity = Vector3.ZERO
	j.mira_a(en.call(11, 0, 24))
	soledad.meta = Vector3.INF
	soledad.global_position = en.call(17.2, 0.1, -10.2)
	soledad.estado("normal")
	soledad.rotation.y = j.rotation.y
	grinyolo.meta = Vector3.INF
	grinyolo.global_position = en.call(10.5, 0.1, 25)
	grinyolo.corre(en.call(15, 0, -9))
	var cam := Camera3D.new()
	cam.far = 1500
	cam.fov = 34
	m.add_child(cam)
	cam.make_current()
	Juego.camara = cam
	cam.look_at_from_position(en.call(13.8, 1.5, 16), en.call(11.2, 1.45, 24))
	h.funde(0.0, 0.3)
	await h.habla([["Grinyolo", "¡Narciso! ¡Esperadme, que esta rodilla no da más!"]], true)
	cam.fov = 40
	cam.look_at_from_position(en.call(14.0, 1.5, -4.6), en.call(16.2, 1.45, -10))
	await h.habla([["Narciso", "¡Aguanta, Grinyolo! ¡Voy a por ti!"], ["Soledad", "¡Narciso, arriba! ¡Eso viene hacia aquí!"]], true)
	# Contrapicado desde detrás de Grinyolo: la cámara sigue lo que cae
	grinyolo.global_position = en.call(12.5, 0.1, 19)
	grinyolo.meta = Vector3.INF
	grinyolo.rotation.y = g.basis.get_euler().y
	cam.fov = 62
	cam.global_position = en.call(14.6, 1.0, 12.5)
	var s := c.una("satelite", Transform3D(Basis(), g * Vector3(-14, 62, 88)))
	s.scale = Vector3.ONE * 2.2
	var cola := Juego.particulas(s.global_position, 40, 1.6, Color(1, 0.6, 0.2, 0.95), 5.0, 1.0, {"una": false, "golpe": 0.0, "gravedad": Vector3.ZERO, "medio": Color(0.45, 0.16, 0.07, 0.8), "hasta": Color(0.12, 0.09, 0.09), "crece": [[0.0, 0.8], [1.0, 1.7]]})
	cola.reparent(s)
	var luz := OmniLight3D.new()
	luz.light_color = Color(1, 0.6, 0.3)
	luz.light_energy = 6.0
	luz.omni_range = 45.0
	s.add_child(luz)
	Juego.suena_plano("silbato", -8.0, 0.35)
	var fin := g * Vector3(9, 0, 33)
	fin.y = 4.4
	var t := create_tween().set_parallel()
	t.tween_property(s, "global_position", fin, 2.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_property(s, "rotation", Vector3(5, 3, 7), 2.6)
	t.tween_method(func(_q: float) -> void: cam.look_at(s.global_position.lerp(grinyolo.global_position + Vector3.UP * 3.0, 0.25)), 0.0, 1.0, 2.6)
	await t.finished
	j.tiembla(1.0)
	Juego.explosion(fin, 16.0, 0.0)
	Juego.explosion(fin + Vector3.UP * 4, 11.0, 0.0)
	Juego.suena_plano("explosion", 4.0, 0.5)
	var agua := {"hacia": Vector3.UP, "abre": 24.0, "gravedad": Vector3(0, -15, 0), "hasta": Color(0.30, 0.10, 0.06, 0.7), "crece": [[0.0, 0.5], [1.0, 1.5]]}
	Juego.particulas(fin, 60, 3.0, Color(0.55, 0.20, 0.13, 0.95), 7.0, 26.0, agua)
	# La ola que barre la orilla
	for i in 9:
		Juego.particulas(g * Vector3(1.0 + i * 2.4, -1.0, 29), 14, 2.4, Color(0.48, 0.16, 0.10, 0.95), 5.0, 9.0, {"hacia": Vector3(0, 0.75, 0) + g.basis.z * -0.7, "abre": 25.0, "gravedad": Vector3(0, -8, 0), "hasta": Color(0.30, 0.10, 0.06, 0.6), "crece": [[0.0, 0.6], [1.0, 1.4]]})
	await get_tree().create_timer(0.45, false).timeout
	grinyolo.visible = false
	grinyolo.meta = Vector3.INF
	cola.emitting = false
	t = create_tween().set_parallel()
	t.tween_property(s, "global_position", fin - Vector3.UP * 1.6, 5.0)
	t.tween_method(func(q: float) -> void: cam.h_offset = sin(q * 50.0) * (1.0 - q) * 0.25, 0.0, 1.0, 1.6)
	await get_tree().create_timer(2.2, false).timeout
	cam.fov = 36
	cam.look_at_from_position(en.call(12.9, 1.6, -5.6), (j.global_position + soledad.global_position) / 2 + Vector3.UP * 1.35)
	await h.habla([
		["Narciso", "¡¡Grinyolo!!"],
		["Soledad", "Narciso... no sale nadie de ahí abajo. Se lo ha llevado el lago."],
		["Narciso", "Le dije que lo llevaría a cuestas. Se lo dije."],
		["Soledad", "¡Adentro! ¡Adentro o nos quedamos todos!"],
	], true)
	await h.funde(1.0, 0.5)
	j.activa_camara()
	cam.queue_free()
	fase = "fuego"


# ==================== DESPUÉS ====================
func _regreso(punto: int) -> void:
	Juego.musica("calma")
	h._avisos.clear()
	j.da_arma("pistola", 60)
	j.da_arma("subfusil", 150)
	j.molotovs = 3
	var t := c._en_ruta(9, -1.5)
	if punto >= 21:
		t = c._en_ruta(m.ruta.size() - 8, 0.0)
	_coche("ceniza_z", t, "Subir al Ceniza Z")
	j.global_position = ceniza.global_position + ceniza.global_basis.x * 2.6 + Vector3.UP * 0.2
	j.mira_a(Vector3(-10, 70, 0) if punto < 21 else c.campo * Vector3(8, 2, -8))
	_puebla_corta()
	Juego.manda(true)
	if punto >= 21:
		_campamento()
		return
	fase = "arriba"
	_anota(20)
	h.pon_objetivo("Súbete al Ceniza Z", ceniza.global_position + Vector3.UP * 1.6)
	h.habla([
		["Narciso", "Once años sin asomarme aquí. El lago era azul, Soledad."],
		["Soledad", "Los Últimos guardan la dinamita en nuestra galería. En la nuestra."],
		["Soledad", "Y dentro sigue el arcón que dejamos: antibióticos, semillas y los cuadernos de la excavación. Tráelo. Y que no vuelvan a usar ese sitio."],
	], true)


func _puebla_corta() -> void:
	for q in [["pistola", [Vector2(-9, 4), Vector2(3, 9)]], ["pistola", [Vector2(16, 6), Vector2(24, 0)]], ["subfusil", [Vector2(2, -5), Vector2(-9, -5)]], ["bomba", [Vector2(5.6, 2.6)]], ["pistola", [Vector2(20, -8.5)]], ["bomba", [Vector2(21.5, -2.6)]], ["subfusil", [Vector2(14, -8), Vector2(22, -8)]], ["pistola", [Vector2(8, -12)]], ["jefe", [Vector2(17, -9)]]]:
		var e := Enemigo.new()
		e.tipo = q[0]
		if q[1].size() > 1:
			for p: Vector2 in q[1]:
				e.ronda.append(m.suelo(c.campo * Vector3(p.x, 0, p.y)))
		elif q[0] != "jefe":
			e.reposo = "Idle_Talking"
		m.add_child(e)
		e.global_position = m.suelo(c.campo * Vector3(q[1][0].x, 0, q[1][0].y)) + Vector3.UP * 0.15
		e.rotation.y = c.campo.basis.get_euler().y
		e.muere.connect(_cae_uno)
		_malos += 1
	for q in [["molotov", 1, 3], ["balas_pistola", 9, -4], ["botiquin", -11, -10], ["botiquin", 23, -9], ["balas_subfusil", 11, -12.6]]:
		Recogible.crea(q[0], m.suelo(c.campo * Vector3(q[1], 0, q[2])))


func _bajada() -> void:
	if fase == "arriba":
		fase = "bajada"
		ceniza.get_meta("puerta").activo = false
		h.pon_objetivo("Baja hasta el campamento del fondo", c.campo.origin + Vector3.UP * 3)
		h.habla([["Soledad", "Si te oyen, mandarán coches rampa arriba. Dispárales de lejos, que ahí no hay sitio para apartarse."]], true)


func _campamento() -> void:
	fase = "campamento"
	_anota(21)
	ceniza.get_meta("puerta").activo = false
	if j.coche:
		j.baja()
	Juego.musica("accion")
	h.habla([["Narciso", "Ya estoy abajo. Han puesto su calavera en la puerta de la excavación."], ["Soledad", "Pues bájasela."]], true)
	_cuenta()


func _cae_uno(_q: Personaje) -> void:
	_malos -= 1
	if fase == "campamento":
		_cuenta()


func _cuenta() -> void:
	if _malos > 0:
		h.objetivo = "Limpia el campamento: quedan %d" % _malos
		return
	fase = "limpio"
	Juego.musica("calma")
	_puerta.texto = "Entrar en la galería"
	_puerta.activo = true
	h.pon_objetivo("Entra en la galería romana", _puerta.global_position + Vector3.UP)
	h.habla([["Narciso", "No queda nadie. Voy a entrar."]], true)


func _arcon() -> void:
	fase = "arcon"
	# El coche espera ya mirando cuesta arriba, en llano: al talud de la rampa no se sube a pie
	var t := c._en_ruta(m.ruta.size() - 8, 0.0, PI)
	ceniza.global_transform = Transform3D(t.basis, t.origin + Vector3.UP * 0.6)
	ceniza.linear_velocity = Vector3.ZERO
	ceniza.angular_velocity = Vector3.ZERO
	var s := Corta.SOTANO
	for q in [[-0.6, -19.4], [0.1, -19.9], [-1.0, -20.3], [1.6, -22.0]]:
		c.una("kit_carga", Transform3D(Basis(Vector3.UP, q[0] * 3.0), s + Vector3(q[0], 0.02, q[1])))
	h.pon_objetivo("Recupera el arcón del refugio", s + Vector3(9.3, 1.0, -20.9))
	h.habla([["Narciso", "Las lucernas siguen encendidas. Alguien las cuida. Y en la pared han rayado una fecha: un lunes."]], true)
	_punto("Coger el arcón", s + Vector3(9.3, 0.6, -21.2), func() -> void:
		Juego.suena_plano("coger")
		h.aviso("Antibióticos, semillas y cuadernos")
		h.habla([["Soledad", "¿Está todo? ¿Los cuadernos también?"], ["Narciso", "Todo. Hasta la lista de las guardias, con tu letra. Ahora, la dinamita."]], true)
		h.pon_objetivo("Prende la mecha de la dinamita", s + Vector3(-0.4, 1.0, -19.8))
		_punto("Prender la mecha", s + Vector3(-0.4, 0.6, -19.8), func() -> void:
			fase = "mecha"
			_anota(21)
			_reloj = TIEMPO_MECHA
			Juego.suena_plano("mecha", 0.0)
			Juego.musica("accion")
			_puerta.texto = "Salir"
			_puerta.activo = true
			h.pon_objetivo("¡Sal de la galería!", _puerta.global_position)
			h.habla([["Narciso", "Perdona, vieja mina. Mecha larga: dos minutos."], ["Soledad", "¡Sal de ahí y no pares hasta el borde!"]], true)))


func _subida() -> void:
	fase = "subida"
	ceniza.get_meta("puerta").activo = false
	_avance = m.ruta.size() - 1
	_ola = 0
	h.habla([["Soledad", "¡Bajan a por ti! ¡Rampa arriba, Narciso, rampa arriba!"]], true)


func _final() -> void:
	fase = "final"
	Juego.manda(false)
	for k in get_tree().get_nodes_in_group("enemigo"):
		if k is Coche:
			k.danar(9999.0, k.global_position, null)
	await h.funde(1.0, 0.5)
	h.pon_objetivo("")
	var cam := Camera3D.new()
	cam.fov = 60
	cam.far = 1500
	m.add_child(cam)
	cam.look_at_from_position(m.ruta[14] + Vector3(-6, 12, -6), c.campo * Vector3(10, 10, 0))
	cam.make_current()
	Juego.camara = cam
	await h.funde(0.0, 0.5)
	for i in 9:
		var p := c.boca * Vector3(randf_range(-22, 22) * minf(i / 3.0, 1.0), 2 + i * 1.5, 1.0)
		Juego.explosion(p, 12.0, 0.0)
		Juego.particulas(p, 16, 4.0, Color(0.5, 0.34, 0.24, 0.9), 14.0, 16.0, {"hasta": Color(0.35, 0.25, 0.2), "gravedad": Vector3(0, -2, 0), "crece": [[0.0, 0.3], [1.0, 1.5]]})
		await get_tree().create_timer(0.35, false).timeout
	await h.habla([
		["Narciso", "Ya está. El refugio ya no existe."],
		["Soledad", "Existió once días, y aquí seguimos. Con lo de ese arcón pasamos el invierno, y quizá sembramos en primavera."],
		["Narciso", "Quino habría hecho un chiste malo."],
		["Soledad", "Quino habría pedido un volquete para subirlo. Vuelve a casa, Narciso."],
	], true)
	Juego.guarda("corta", true)
	Juego.guarda("punto", 3)
	h.victoria(["Tiempo: %d:%02d" % [int(_t0) / 60, int(_t0) % 60], "Últimos eliminados: %d" % Juego.bajas, "Estado del Ceniza Z: %d %%" % roundi(ceniza.vida / ceniza.vida_maxima * 100.0)], func() -> void: reintenta(), "Lo que quedó abajo", 20)


# ==================== Cada fotograma ====================
func _process(delta: float) -> void:
	if c == null or j == null or j.muerto:
		return
	_t0 += delta
	if _retumba > 0.0:
		_retumba -= delta
		if randf() < delta * 2.0:
			j.tiembla(0.35)
			Juego.suena_plano("explosion", -14.0, 0.45)
	# El lago es ácido
	if j.coche == null and not c.dentro and j.global_position.y < 3.6:
		j.danar(45.0 * delta, j.global_position, null)
	var coche := j.coche
	match fase:
		"baja":
			if coche and coche.global_position.distance_to(c.campo.origin) < 24.0:
				coche.mando = Vector2.ZERO
				_llega_obra()
		"bajada":
			if coche:
				var i := m.en_ruta(coche.global_position)
				if _ola < 2 and i > [70, 165][_ola]:
					_ola += 1
					Kamikaze.crea("buggy", i + 32, -1.0, 9.0, 0.0)
				if coche.global_position.distance_to(c.campo.origin) < 34.0:
					_campamento()
		"campamento":
			var cerca := INF
			for e in get_tree().get_nodes_in_group("enemigo"):
				if e is Enemigo and not e.muerto and e.global_position.distance_to(j.global_position) < cerca:
					cerca = e.global_position.distance_to(j.global_position)
					h.marca = e.global_position + Vector3.UP * 2.2
		"fuego":
			_reloj -= delta
			_cae -= delta
			if _cae <= 0.0:
				_cae = randf_range(0.5, 1.2)
				# Cerca, pero nunca encima; el resto, por las paredes
				var a := randf() * TAU
				if randf() < 0.45:
					_meteoro(m.suelo(j.global_position + Vector3(sin(a), 0, cos(a)) * randf_range(9, 18)), 22.0)
				else:
					_meteoro(m.suelo(Vector3(sin(a) * randf_range(60, 200), 0, cos(a) * randf_range(60, 150))), 0.0)
			_busca_gente()
			h.objetivo += " · %d s" % ceili(_reloj)
			if _reloj <= 0.0:
				for i in 5:
					Juego.explosion(j.global_position + Vector3(randf_range(-4, 4), 0, randf_range(-4, 4)), 9.0, 0.0)
				j.danar(9999.0, j.global_position, null)
		"mecha", "huye", "subida":
			_reloj -= delta
			if fase == "subida" and coche:
				var i := m.en_ruta(coche.global_position)
				_avance = mini(_avance, i)
				h.objetivo = "Sube hasta el borde: %d m · %d s" % [maxi(i - 26, 0) * 4, ceili(_reloj)]
				h.marca = m.ruta[maxi(_avance - 30, 18)] + Vector3.UP * 3
				if _ola < 4 and i < [235, 175, 120, 75][_ola]:
					Kamikaze.crea(["buggy", "buggy", "todoterreno", "buggy"][_ola], i + (15 if _ola % 2 == 0 else -38), -1.0 if _ola % 2 == 0 else 1.0, 14.0, 0.0)
					_ola += 1
				if randf() < delta * 0.35:
					Juego.explosion(m.ruta[mini(i + 14, m.ruta.size() - 1)] + Vector3(randf_range(-6, 6), 0, randf_range(-6, 6)), 5.0, 0.0)
				if i <= 27:
					_final()
			elif fase == "mecha":
				h.objetivo = "¡Sal de la galería! · %d s" % ceili(_reloj)
			else:
				h.objetivo = "¡Al Ceniza Z! · %d s" % ceili(_reloj)
				h.marca = ceniza.global_position + Vector3.UP * 1.6
			if _reloj <= 0.0 and fase != "final":
				Juego.explosion(j.global_position, 14.0, 0.0)
				if coche:
					coche.danar(9999.0, coche.global_position, null)
				else:
					j.danar(9999.0, j.global_position, null)


func _pierde() -> void:
	var motivo := {"fuego": "El Último Día te ha pillado fuera del refugio.", "baja": "El todoterreno no ha llegado al fondo.", "bajada": "No has llegado al fondo de la corta."}.get(fase, "La corta se ha quedado contigo.") as String
	Juego.manda(false)
	await get_tree().create_timer(2.2, false).timeout
	h.muerte(motivo)
