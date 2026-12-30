extends Node3D
## Cabezas de cerca, por delante y por detrás. Con «retratos» guarda los de la radio.
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	Juego.mundo = Node3D.new()
	add_child(Juego.mundo)
	var e := WorldEnvironment.new()
	e.environment = Environment.new()
	e.environment.background_mode = Environment.BG_COLOR
	e.environment.background_color = Color(0.17, 0.07, 0.04)
	e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.environment.ambient_light_color = Color(0.75, 0.75, 0.85)
	e.environment.ambient_light_energy = 0.7
	e.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	add_child(e)
	var l := DirectionalLight3D.new()
	l.rotation_degrees = Vector3(-30, 35, 0)
	l.light_energy = 1.3
	l.light_color = Color(1, 0.86, 0.7)
	add_child(l)
	var cam := Camera3D.new()
	cam.fov = 20
	add_child(cam)
	cam.make_current()
	for q in (["narciso", "soledad", "marta", "grinyolo", "lider"] if a.size() > 1 else ["narciso", "soledad", "marta", "grinyolo", "lider", "jefe", "mecha1", "mecha2", "mecha3"]):
		var p := Personaje.new()
		add_child(p)
		p.monta(q)
		p.set_physics_process(false)
		for g in [0.0, 2.6]:
			p.rotation.y = g + 0.35
			for k in 8:
				await get_tree().process_frame
			var b := p.esqueleto.global_transform * p.esqueleto.get_bone_global_pose(p.esqueleto.find_bone("Cabeza"))
			cam.look_at_from_position(b.origin + Vector3(0, 0.08, 1.15), b.origin + Vector3(0, 0.06, 0))
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var i := get_viewport().get_texture().get_image()
			i = i.get_region(Rect2i(280, 0, 720, 720))
			if a.size() > 1 and g == 0.0 and q != "narciso":
				var r: Image = i.duplicate()
				r.resize(192, 192, Image.INTERPOLATE_LANCZOS)
				r.save_png("res://retratos/%s.png" % q)
			i.save_png("%s/c_%s_%d.png" % [a[0], q, int(g)])
		p.queue_free()
	get_tree().quit()
