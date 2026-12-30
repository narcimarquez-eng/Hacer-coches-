extends Node3D
## Un fotograma por cada trozo de la presentación: godot --path . res://pruebas/fotos_tren.tscn -- <carpeta> [planos]
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	Juego.punto = 9
	Juego.saltar_menu = true
	# sin GPU, dibujar solo las fotos; necesita --fixed-fps
	RenderingServer.render_loop_enabled = false
	add_child(load("res://principal.tscn").instantiate())
	await get_tree().create_timer(1.5).timeout
	var mi := Juego.mision as MisionTren
	mi.set_process(false)
	print("mundo ", Time.get_ticks_msec(), " ms")
	for p in MisionTren.PLANOS.size():
		if a.size() > 1 and not str(p) in a.slice(1):
			continue
		for k in 2:
			mi._plano = p
			mi._t = MisionTren.PLANOS[p][0] * [0.12, 0.85][k]
			mi.r.situa(MisionTren.PLANOS[p][1])
			mi.r.set_process(false)
			var hasta: float = mi._t * MisionTren.PLANOS[p][2] * (0.72 if p == 5 else 1.0)
			# el humo necesita su recorrido
			for i in 300:
				mi.r.situa(MisionTren.PLANOS[p][1] + hasta - (299 - i) * mi.r.paso_tren / 60.0)
				mi.r.marcha -= mi.r.paso_tren / 60.0
				mi.r._process(1.0 / 60.0)
				mi._mira()
				await get_tree().process_frame
			RenderingServer.render_loop_enabled = true
			for i in 3:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/t_%d%d.png" % [a[0], p, k])
			RenderingServer.render_loop_enabled = false
			print(p, k, " dibujos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " tri ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
