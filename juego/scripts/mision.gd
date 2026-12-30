class_name Mision
extends Node
## Misión 1, "Las llaves del infierno": robarle el coche a Los Últimos y llegar vivo al refugio.

const NOMBRE := "Las llaves del infierno"
## [avance por la carretera en tramos de 4 m, coche, detrás (-) o delante (+) en tramos, lado]
const OLEADAS := [
	[10, "buggy", -11, 0.0], [48, "buggy", -12, 2.0], [80, "todoterreno", 32, 0.0], [120, "buggy", -11, -2.5], [128, "buggy", -14, 2.5],
	[175, "todoterreno", -12, 0.0], [200, "buggy", 34, 2.0], [225, "todoterreno", -12, 2.0], [262, "buggy", -11, 0.0], [268, "buggy", 36, -2.0],
	[300, "camion", -14, 0.0],
]
var fase := ""
var ceniza: Coche
var jefe: Enemigo
var _i0 := 0
var _avance := 0
var _ola := 0
var _t0 := 0.0
var _abierta := false
var _suelta := 40.0
var _acabando := false

@onready var m: Mundo = Juego.mundo
@onready var j: Jugador = Juego.jugador
@onready var h: Hud = Juego.hud


func empieza(punto: int) -> void:
	_i0 = m.en_ruta(m.campo * Vector3(0, 0, 36))
	_t0 = Juego.lee("tiempo", 0.0) if punto > 0 else 0.0
	Juego.bajas = Juego.lee("bajas", 0) if punto > 0 else 0
	j.muere.connect(func(_q: Personaje) -> void: _pierde())
	_pon_coche(punto)
	if punto == 1:
		j.da_arma("pistola", 48)
	elif punto >= 2:
		j.da_arma("pistola", 36)
		j.da_arma("subfusil", 90)
		j.molotovs = 1
	h._avisos.clear()
	match punto:
		0: _naufragio()
		1:
			j.global_position = m.suelo(m.campo * Vector3(16, 0, 52)) + Vector3.UP * 0.2
			j.mira_a(m.campo.origin)
			_puebla()
			_asalto()
		2:
			_huida()
		_:
			j.global_position = m.suelo(m.refugio + m.puerta.basis * Vector3(4, 0, 4)) + Vector3.UP * 0.3
			_libre()
	Juego.manda(true)


func _anota(p: int) -> void:
	Juego.punto = p
	Juego.guarda("punto", p)
	Juego.guarda("tiempo", _t0)
	Juego.guarda("bajas", Juego.bajas)


func _pon_coche(punto: int) -> void:
	if ceniza:
		ceniza.free()
	ceniza = load("res://coches/ceniza_z/coche.tscn").instantiate()
	ceniza.usar_teclado = false
	ceniza.vida = 260.0
	ceniza.vida_maxima = 260.0
	ceniza.intacto = true
	ceniza.collision_layer = Juego.CAPA_VEHICULO
	ceniza.collision_mask = Juego.CAPA_MUNDO | Juego.CAPA_VEHICULO
	ceniza.freno_de_mano = true
	m.add_child(ceniza)
	var t := m.campo * Transform3D(Basis(), Vector3(0, 0, 5.0))
	if punto > 2:
		t = Transform3D(m.puerta.basis, m.refugio + m.puerta.basis * Vector3(0, 0, 8))
	t.origin.y = m.altura(t.origin.x, t.origin.z) + 0.4
	ceniza.global_transform = t
	var p := Interactivo.new()
	p.texto = "Subir al Ceniza Z"
	ceniza.add_child(p)
	p.position = Vector3(0.9, 0.6, 0)
	p.activo = punto > 2
	p.usado.connect(_monta)
	ceniza.set_meta("puerta", p)


# ---------- 1. La furgoneta ----------
func _naufragio() -> void:
	fase = "naufragio"
	_anota(0)
	Juego.musica("calma")
	j.mira_a(m.inicio + Vector3(0, 0, 0))
	h.pon_objetivo("Coge la pistola de entre los restos", m.inicio + Vector3(3.2, 0.6, -1.5))
	var r := Recogible.crea("arma_pistola", m.suelo(m.inicio + Vector3(3.2, 0, -1.5)))
	Recogible.crea("botiquin", m.suelo(m.inicio + Vector3(-3.2, 0, -3.0)))
	h.habla([
		["Narciso", "La furgoneta... Tres semanas de medicinas ardiendo por culpa de esos chalados."],
		["Soledad", "¿Narciso? Dime que respiras. He visto la columna de humo desde La Fundición."],
	])
	await r.cogido
	h.pon_objetivo("Llega al campamento de Los Últimos", m.suelo(m.campo * Vector3(16, 0, 42)) + Vector3.UP * 2)
	h.habla([
		["Narciso", "Respiro. Un coche me ha embestido a propósito y ha reventado conmigo delante. El conductor iba riéndose."],
		["Soledad", "Los Últimos. Creen que el mundo no terminó de arder y se han propuesto acabar el trabajo."],
		["Soledad", "Tienen un campamento en la gasolinera, ahí al lado. Y guardan un coche bueno: el Ceniza Z."],
		["Narciso", "Pues vengo sin coche. Se lo voy a pedir prestado."],
	])
	_puebla()
	fase = "camino"


func _puebla() -> void:
	var c := m.campo
	for q in [["pistola", [Vector2(0, 33), Vector2(12, 34), Vector2(-8, 34)]], ["pistola", [Vector2(-16, 14), Vector2(-4, 17), Vector2(-16, 3)]], ["pistola", [Vector2(13, 16), Vector2(19, 2)]], ["subfusil", [Vector2(9, -13), Vector2(-9, -13), Vector2(-20, -8)]], ["pistola", [Vector2(-9, 7.8)]], ["bomba", [Vector2(-11.6, 6.2)]], ["bomba", [Vector2(12.6, 7.4)]], ["subfusil", [Vector2(10.2, 8.6)]], ["bomba", [Vector2(-18, 5)]], ["jefe", [Vector2(2.6, 1.0)]]]:
		var e := Enemigo.new()
		e.tipo = q[0]
		if q[1].size() > 1:
			for p: Vector2 in q[1]:
				e.ronda.append(m.suelo(c * Vector3(p.x, 0, p.y)))
		elif q[0] != "jefe":
			e.reposo = "Idle_Talking" if randf() < 0.5 else "Idle_FoldArms"
		m.add_child(e)
		var p0: Vector2 = q[1][0]
		e.global_position = m.suelo(c * Vector3(p0.x, 0, p0.y)) + Vector3.UP * 0.15
		var mira := c.origin if p0.length() > 12 else c * Vector3(0, 0, 20)
		e.rotation.y = atan2(mira.x - e.global_position.x, mira.z - e.global_position.z)
		if q[0] == "jefe":
			jefe = e
	Recogible.crea("molotov", m.suelo(c * Vector3(-6.6, 0, 14.8)))
	Recogible.crea("balas_pistola", m.suelo(c * Vector3(9.2, 0, 21.5)))
	Recogible.crea("botiquin", m.suelo(c * Vector3(-15, 0, -1)))
	Recogible.crea("balas_pistola", m.suelo(c * Vector3(15, 0, -5)))


# ---------- 2. El campamento ----------
func _asalto() -> void:
	fase = "asalto"
	_anota(1)
	h.pon_objetivo("Quítale las llaves al Mechas", jefe.global_position + Vector3.UP * 2.2)
	h.habla([
		["Soledad", "El de la máscara con dientes es el Mechas, el que reparte la dinamita. Las llaves las lleva siempre encima."],
		["Narciso", "Tienen barriles por todas partes. Gente cuidadosa."],
		["Soledad", "Hay un boquete en la valla de atrás, por si no quieres llamar a la puerta. Ojo con los que llevan chaleco: corren hacia ti y no vuelven."],
	])
	await jefe.muere
	if j.muerto:
		return
	fase = "llaves"
	h.pon_objetivo("Coge las llaves del Ceniza Z", jefe.global_position + Vector3.UP)
	var llaves := Interactivo.new()
	llaves.texto = "Coger las llaves"
	m.add_child(llaves)
	llaves.global_position = jefe.global_position + Vector3.UP * 0.4
	await llaves.usado
	llaves.activo = false
	Juego.suena_plano("coger")
	h.aviso("Llaves del Ceniza Z")
	h.habla([["Narciso", "Gracias por el coche, Mechas. Lo cuidaré mejor que tú."]], true)
	h.pon_objetivo("Súbete al Ceniza Z", ceniza.global_position + Vector3.UP * 1.6)
	fase = "coche"
	ceniza.get_meta("puerta").activo = true


func _monta() -> void:
	if fase == "coche":
		_huida()
	else:
		j.sube(ceniza)


# ---------- 3. La huida ----------
func _huida() -> void:
	fase = "huida"
	_anota(2)
	j.sube(ceniza)
	for a in j.cargadores:
		j.cargadores[a] = Armas.FICHAS[a].cargador
	if j.cargadores.has("subfusil"):
		j.empuna("subfusil")
	Juego.musica("accion")
	h.pon_objetivo("Escapa por la carretera hasta La Fundición", _delante())
	h.habla([
		["Narciso", "Arranca, arranca... ¡Eso es! Soledad, voy para allá con visita."],
		["Soledad", "¡Te siguen! Sus coches van cargados: si te tocan, revientan. Dispárales antes de que lleguen."],
	], true)


func _delante() -> Vector3:
	return m.ruta[mini(maxi(_avance, _i0) + 45, m.ruta.size() - 1)] + Vector3.UP * 3


func _process(delta: float) -> void:
	if j == null or j.muerto:
		return
	if fase != "libre" and fase != "final":
		_t0 += delta
	match fase:
		"camino":
			if j.global_position.distance_to(m.campo.origin) < 47.0 or jefe.alerta:
				_asalto()
		"asalto":
			if is_instance_valid(jefe):
				h.marca = jefe.global_position + Vector3.UP * 2.2
		"huida":
			_persecucion()
		"libre":
			_vagabundeo(delta)


func _persecucion() -> void:
	if j.coche == null:
		h.pon_objetivo("Vuelve al Ceniza Z", ceniza.global_position + Vector3.UP * 1.6)
		return
	var i := m.en_ruta(j.coche.global_position)
	if i > _avance:
		_avance = i
	var falta := (m.ruta.size() - 1 - i) * 4
	h.objetivo = "Escapa hasta La Fundición: %d m" % falta
	h.marca = _delante()
	while _ola < OLEADAS.size() and _avance - _i0 >= OLEADAS[_ola][0]:
		var o: Array = OLEADAS[_ola]
		_ola += 1
		if Kamikaze.vivos < (3 if Juego.tactil else 4):
			_suelta_kamikaze(o[1], i, o[2], o[3])
		if o[1] == "camion":
			h.habla([["Soledad", "¡Ese es el camión! Lleva dinamita para medio valle. ¡No dejes que cruce el puente contigo!"]], true)
		elif _ola == 5:
			h.habla([["Narciso", "Pero ¿cuántos quedan?"], ["Soledad", "Menos que esta mañana. Sigue."]])
	if not _abierta and falta < 300:
		_abierta = true
		m.abre_puerta(true)
		h.habla([["Soledad", "¡Veo tus faros! Puerta abierta. ¡Entra y no frenes!"]], true)
	if j.coche.global_position.distance_to(m.refugio) < 34.0 and not _acabando:
		_llega()


func _suelta_kamikaze(cual: String, i: int, tramos: int, lado: float) -> void:
	var v := maxf(j.coche.velocidad if j.coche else 0.0, 8.0)
	if tramos < 0:
		Kamikaze.crea(cual, i + tramos, 1.0, v + 3.0, lado)
	else:
		Kamikaze.crea(cual, mini(i + tramos, m.ruta.size() - 20), -1.0, 14.0, lado)


# ---------- 4. La Fundición ----------
func _llega() -> void:
	_acabando = true
	fase = "final"
	Juego.manda(false)
	m.abre_puerta(false)
	for k in get_tree().get_nodes_in_group("enemigo"):
		if k is Coche:
			k.danar(9999.0, k.global_position, null)
	Juego.musica("calma")
	_anota(3)
	await get_tree().create_timer(2.6, false).timeout
	await h.funde(1.0)
	j.baja()
	var b := m.puerta.basis
	j.global_position = m.suelo(ceniza.global_position + ceniza.global_basis.x * 2.2) + Vector3.UP * 0.1
	var s := Vecino.new()
	s.quien = "soledad"
	m.add_child(s)
	s.global_position = m.suelo(j.global_position + ceniza.global_basis.x * 1.7 + ceniza.global_basis.z * 0.2)
	s.rotation.y = atan2(j.global_position.x - s.global_position.x, j.global_position.z - s.global_position.z)
	j.mira_a(s.global_position)
	j.velocity = Vector3.ZERO
	j.empuna("")
	var cam := Camera3D.new()
	cam.fov = 42
	m.add_child(cam)
	var medio := (j.global_position + s.global_position) / 2 + Vector3.UP * 1.35
	var lado := (s.global_position - j.global_position).normalized().cross(Vector3.UP)
	if lado.dot(ceniza.global_position - medio) > 0:
		lado = -lado
	cam.look_at_from_position(medio + lado * 3.6 + Vector3.UP * 0.25, medio)
	cam.make_current()
	Juego.camara = cam
	await h.funde(0.0)
	await h.habla([
		["Soledad", "Sales con una furgoneta de medicinas y vuelves con el coche de un asesino. Lo tuyo no es el reparto."],
		["Narciso", "Las medicinas ardieron, Soledad. Todas."],
		["Soledad", "Lo sé. Pero ellos han perdido su mejor coche y al que hacía las bombas. Eso también salva gente."],
		["Narciso", "¿Y ahora?"],
		["Soledad", "Ahora saben tu cara. Y tú sabes por dónde vienen. Bienvenido a la guerra."],
	], true)
	j.empuna(j.cargadores.keys()[-1])
	h.victoria(["Tiempo: %d:%02d" % [int(_t0) / 60, int(_t0) % 60], "Últimos eliminados: %d" % Juego.bajas, "Estado del Ceniza Z: %d %%" % roundi(ceniza.vida / ceniza.vida_maxima * 100.0)], func() -> void:
		h.quita_menu()
		ceniza.vida = ceniza.vida_maxima
		j.activa_camara()
		_libre()
		Juego.manda(true))


# ---------- Después: carretera libre ----------
func _libre() -> void:
	fase = "libre"
	_anota(3)
	Juego.musica("calma")
	ceniza.get_meta("puerta").activo = true
	m.abre_puerta(true)
	h.pon_objetivo("Explora la mina. Los Últimos siguen en la carretera")
	if get_tree().get_nodes_in_group("vecino").is_empty():
		var s := Vecino.new()
		s.quien = "soledad"
		m.add_child(s)
		s.global_position = m.suelo(m.refugio + m.puerta.basis * Vector3(-3, 0, -6))
		s.rotation.y = m.puerta.basis.get_euler().y


func _vagabundeo(delta: float) -> void:
	if j.coche == null or j.global_position.distance_to(m.refugio) < 120.0:
		return
	_suelta -= delta
	if _suelta <= 0.0 and Kamikaze.vivos < 3:
		_suelta = randf_range(14, 30)
		var i := m.en_ruta(j.global_position)
		_suelta_kamikaze(["buggy", "todoterreno", "buggy", "camion"][randi() % 4], clampi(i, 40, m.ruta.size() - 60), -12 if randf() < 0.6 else 34, randf_range(-2, 2))


# ---------- Derrota ----------
func _pierde() -> void:
	var motivo := "Los Últimos han acabado contigo en el campamento." if fase != "huida" else "El Ceniza Z ha reventado en la carretera."
	Juego.manda(false)
	Juego.guarda("tiempo", _t0)
	await get_tree().create_timer(2.2, false).timeout
	h.muerte(motivo)


func reintenta() -> void:
	Juego.punto = Juego.lee("punto", 0)
	Juego.saltar_menu = true
	_recarga()


func portada() -> void:
	Juego.saltar_menu = false
	_recarga()


func _recarga() -> void:
	get_tree().paused = false
	Juego.limpia()
	get_tree().reload_current_scene()
