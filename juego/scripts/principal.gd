extends Node3D
## Monta el mundo, el jugador y la misión, y enseña la portada.

var _vista: Camera3D
var _t := 0.0


func _ready() -> void:
	Juego.limpia()
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF # solo lo que se mueve con la física
	Juego.mundo = Mundo.new()
	var h := Hud.new()
	Juego.hud = h
	add_child(h)
	h._velo.color.a = 1.0
	add_child(Juego.mundo)
	var m: Mundo = Juego.mundo
	var j := Jugador.new()
	Juego.jugador = j
	m.add_child(j)
	j.global_position = m.suelo(m.inicio + Vector3(1.5, 0, 4.5)) + Vector3.UP * 0.1
	_furgoneta(m)
	var mi := Mision.new()
	Juego.mision = mi
	add_child(mi)
	# Compila los sombreadores del combate antes de jugar, tras la pantalla negra
	Juego.explosion(m.inicio + Vector3.UP * 30, 0.1, 0.0)
	await get_tree().create_timer(0.3).timeout
	if Juego.saltar_menu:
		_empieza(Juego.punto)
	else:
		mi._pon_coche(0)
		j.visible = false
		_vista = Camera3D.new()
		_vista.fov = 50
		_vista.far = 1100
		m.add_child(_vista)
		_vista.make_current()
		Juego.musica("calma")
		h.portada(_nueva, func() -> void: _empieza(Juego.lee("punto", 0)))
	h.funde(0.0, 0.8)


func _process(delta: float) -> void:
	if _vista:
		_t += delta * 0.04
		var m: Mundo = Juego.mundo
		var c := m.campo * Vector3(-1.6, 0, 6)
		_vista.look_at_from_position(m.campo * Vector3(sin(_t * 0.5 + 0.35) * 8.0, 1.5, 5.0 + cos(_t * 0.5 + 0.35) * 8.0), c + Vector3.UP * 1.5)


func _nueva() -> void:
	var h: Hud = Juego.hud
	await h.funde(1.0, 0.5)
	h._velo.color.a = 0.0
	for t in ["Un día el cielo se encendió y las minas de Riotinto ardieron por dentro.\nA aquello lo llamaron el Último Día.",
			"No fue el último. Quedó gente, y quedaron coches.\nEn La Fundición, un puñado de vecinos volvió a encender los hornos.",
			"Pero hay quien cree que el mundo debió arder entero.\nSe llaman Los Últimos. Cargan sus coches de dinamita y se estrellan contra todo lo que siga en pie.",
			"Esta mañana se han estrellado contra Darian, mensajero."]:
		await h.cartela(t)
	h._velo.color.a = 1.0
	Juego.guarda("punto", 0)
	_empieza(0)
	h.funde(0.0, 1.2)


func _empieza(punto: int) -> void:
	Juego.hud.quita_menu()
	if _vista:
		_vista.queue_free()
		_vista = null
	Juego.punto = punto
	Juego.jugador.visible = true
	Juego.jugador.activa_camara()
	Juego.mision.empieza(punto)


func _furgoneta(m: Mundo) -> void:
	var f: Node3D = load("res://coches/restos/carroceria.glb").instantiate()
	var negro := StandardMaterial3D.new()
	negro.albedo_texture = load("res://texturas/roca.jpg")
	negro.albedo_color = Color(0.22, 0.17, 0.15)
	negro.uv1_triplanar = true
	for mi: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
		mi.material_override = negro
	m.add_child(f)
	var t := Transform3D(Basis(Vector3.UP, 0.7) * Basis(Vector3.BACK, 0.16), m.suelo(m.inicio + Vector3(-1.5, 0, -1)) - Vector3.UP * 0.25)
	f.global_transform = t
	m.caja(t * Transform3D(Basis(), Vector3(0, 0.8, 0)), Vector3(1.8, 1.6, 4.6))
	m._fuego(t.origin + Vector3(0.3, 1.2, 0.5))
	m._fuego(t.origin + Vector3(-0.5, 0.9, -1.0))
	Juego.particulas(t.origin + Vector3.UP * 2, 22, 7.0, Color(0.08, 0.06, 0.05, 0.75), 5.0, 4.5, {"una": false, "golpe": 0.0, "abre": 10.0, "gravedad": Vector3(0.5, 0.4, 0.2), "roce": 0.1, "hasta": Color(0.3, 0.2, 0.17), "crece": [[0.0, 0.3], [1.0, 1.6]]})
