extends Node
## Fotos de las escenas de Grinyolo: godot --path . --fixed-fps 60 res://pruebas/fotos_lago.tscn -- <carpeta> prologo|cielo|trono|jefe|final
var t := 0.0
var sig := 0.0
var n := 0
var que := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	que = OS.get_cmdline_user_args()[1]
	Juego.punto = {"prologo": 11, "cielo": 12, "trono": 40, "jefe": 41, "final": 41}[que]
	Juego.tactil = true
	Juego.saltar_menu = true
	add_child(load("res://principal.tscn").instantiate())
	# sin GPU, dibujar solo las fotos; necesita --fixed-fps
	RenderingServer.render_loop_enabled = false
	await get_tree().create_timer(1.0).timeout
	var mi: Variant = Juego.mision
	match que:
		"prologo": mi._con_grinyolo()
		"cielo": mi._usa_puerta()
		"trono":
			Juego.jugador.baja()
			mi._presenta()
		"jefe", "final":
			Juego.jugador.vida_maxima = 1e6
			Juego.jugador.vida = 1e6
			for e in mi.escolta:
				if is_instance_valid(e) and not e.is_in_group("danable"):
					await get_tree().create_timer(3.0).timeout
				e.danar(999, Vector3.ZERO, null)
			if que == "final":
				mi.lider.muerto = true
				mi._final()


func _process(delta: float) -> void:
	t += delta
	if t < {"cielo": 12.5, "final": 40.0}.get(que, 1.2) or t < sig:
		return
	var paso: float = {"prologo": 9.0, "cielo": 0.35, "trono": 4.0, "jefe": 2.0, "final": 2.2}[que]
	sig = t + paso
	if n >= 24:
		get_tree().quit()
	n += 1
	RenderingServer.render_loop_enabled = true
	for i in 2:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg("%s/g_%s_%02d.jpg" % [OS.get_cmdline_user_args()[0], que, n])
	RenderingServer.render_loop_enabled = false
