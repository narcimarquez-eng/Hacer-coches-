extends Node
## La presentación del tren, entera o saltándola: godot --headless --path . --fixed-fps 60 res://pruebas/presentacion.tscn -- <carpeta> [salta]
static var vuelta := 0
var t := 0.0
var plano := -1


func _ready() -> void:
	vuelta += 1
	if vuelta > 1:
		print("%s  tras el tren empieza el punto %d con %s" % ["ok " if Juego.punto == 10 else "MAL", Juego.punto, Juego.mision.get_script().get_global_name() if Juego.mision else "nada"])
		get_tree().quit(0 if Juego.punto == 10 else 1)
		return
	Juego.punto = 9
	Juego.saltar_menu = true
	get_tree().root.add_child.call_deferred(load("res://principal.tscn").instantiate())


func _process(delta: float) -> void:
	t += delta
	var mi := Juego.mision as MisionTren
	if mi == null:
		if vuelta == 1 and Juego.mision is MisionCorta:
			print("ok   llega al prólogo a los %.0f s, punto %d" % [t, Juego.punto])
			get_tree().quit()
		return
	if mi._plano != plano:
		plano = mi._plano
		print("%5.1f s  plano %d, tren en %.0f m a %.1f m/s" % [t, plano, mi.r.marcha, mi.r.paso_tren])
	if "salta" in OS.get_cmdline_user_args() and t > 3.0 and t < 3.2:
		var e := InputEventScreenTouch.new()
		e.pressed = true
		e.position = Vector2(600, 300)
		Input.parse_input_event(e)
	if t > 80:
		print("MAL  no acaba")
		get_tree().quit(1)
