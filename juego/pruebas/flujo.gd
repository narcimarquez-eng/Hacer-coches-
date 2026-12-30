extends Node
## Toques, pausa, muerte, reintento, portada y modo libre. godot --headless --path . --fixed-fps 60 res://pruebas/flujo.tscn
static var paso := 0
var fallos := 0


func bien(q: String, si: bool) -> void:
	print("  ok  " if si else "  MAL ", q)
	if not si:
		fallos += 1


func espera(s: float) -> void:
	await get_tree().create_timer(s).timeout


func toca(i: int, p: Vector2, si: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = i
	e.position = p * get_tree().root.content_scale_factor * get_tree().root.get_final_transform().get_scale() / get_tree().root.content_scale_factor
	e.pressed = si
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func arrastra(i: int, p: Vector2, rel: Vector2) -> void:
	var e := InputEventScreenDrag.new()
	var k := get_tree().root.get_final_transform().get_scale()
	e.index = i
	e.position = p * k
	e.relative = rel * k
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func boton(t: String) -> void:
	for b: Button in Juego.hud._menu.find_children("*", "Button", true, false):
		if b.text == t:
			b.pressed.emit()
			return
	bien("existe el botón " + t, false)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	paso += 1
	if paso == 1:
		Juego.punto = 1
		Juego.saltar_menu = true
	add_child(load("res://principal.tscn").instantiate())
	await espera(1.0)
	var h: Hud = Juego.hud
	var j: Jugador = Juego.jugador
	var s := h.lienzo.size
	match paso:
		1:
			Juego.tactil = true
			var p0 := j.global_position
			toca(0, Vector2(165, s.y - 165), true)
			arrastra(0, Vector2(165, s.y - 260), Vector2(0, -95))
			await espera(1.0)
			bien("la palanca anda %.1f m" % p0.distance_to(j.global_position), p0.distance_to(j.global_position) > 3.0)
			var g := j.giro
			toca(1, Vector2(s.x * 0.6, s.y * 0.4), true)
			arrastra(1, Vector2(s.x * 0.6 + 90, s.y * 0.4), Vector2(90, 0))
			await espera(0.3)
			bien("arrastrar mira a la vez", absf(j.giro - g) > 0.2)
			toca(1, Vector2.ZERO, false)
			toca(2, Vector2(s.x - 130, s.y - 150), true)
			await espera(1.2)
			bien("FUEGO dispara, quedan %d" % j.cargadores.pistola, j.cargadores.pistola < 12)
			toca(2, Vector2.ZERO, false)
			toca(0, Vector2.ZERO, false)
			await espera(0.8)
			bien("al soltar se para", j.velocity.length() < 0.5 and not Input.is_action_pressed("disparar"))
			toca(3, Vector2(s.x - 60, 52), true)
			await espera(0.2)
			bien("pausa", get_tree().paused and h._menu != null)
			boton("Controles")
			await espera(0.2)
			boton("Volver")
			await espera(0.2)
			bien("vuelve a la pausa", get_tree().paused)
			boton("Seguir")
			bien("sigue", not get_tree().paused and Juego.control)
			j.molotovs = 1
			j._lanza()
			await espera(2.5)
			bien("lanza el molotov", j.molotovs == 0)
			j._rueda = 0.0
			j.vida = 1.0
			j.danar(50.0, Vector3.ZERO, null)
			await espera(3.0)
			bien("muere y sale el menú", j.muerto and h._menu != null)
			print("paso 1, fallos ", fallos)
			boton("Reintentar")
		2:
			bien("reintenta en el campamento", Juego.mision.fase == "asalto" and Juego.control and not j.muerto)
			Juego.mision.portada()
		3:
			bien("vuelve a la portada", h._menu != null and not Juego.control)
			Juego.guarda("punto", 3)
			h._menu = h._menu
			Juego.mision.reintenta()
		4:
			bien("modo libre", Juego.mision.fase == "libre")
			var c: Coche = Juego.mision.ceniza
			j.global_position = c.global_position + c.global_basis.x * 2.0 + Vector3.UP * 0.2
			await espera(0.5)
			bien("se puede subir", j.cerca != null)
			if j.cerca:
				j.cerca.usa()
			bien("sube", j.coche != null)
			await espera(2.5)
			Input.action_press("adelante")
			await espera(4.0)
			bien("el coche corre a %d km/h" % (c.velocidad * 3.6), c.velocidad > 8.0)
			Input.action_release("adelante")
			var m: Mundo = Juego.mundo
			c.global_position = m.ruta[200] + Vector3.UP * 0.6
			c.linear_velocity = Vector3.ZERO
			Juego.mision._suelta = 0.0
			await espera(1.0)
			bien("aparece un kamikaze en la carretera", Kamikaze.vivos > 0)
			await espera(12.0)
			bien("y alcanza al jugador: coche %d/260" % c.vida, c.vida < 260.0)
			c.danar(9999.0, c.global_position, null)
			await espera(3.0)
			bien("coche reventado: menú", h._menu != null)
			print("paso 4, fallos ", fallos)
			get_tree().quit()
	
