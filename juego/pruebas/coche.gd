extends Node3D
func _ready() -> void:
	var m := Corta.new()
	m.antes = true
	Juego.mundo = m
	add_child(m)
	var cam := Camera3D.new()
	cam.fov = 45
	add_child(cam)
	cam.make_current()
	Engine.max_physics_steps_per_frame = 60
	var c: Coche = load("res://coches/%s/coche.tscn" % OS.get_cmdline_user_args()[1]).instantiate()
	c.usar_teclado = false
	c.freno_de_mano = true
	m.add_child(c)
	var t := m.campo * Transform3D(Basis(), Vector3(0, 0, 2))
	c.global_transform = Transform3D(t.basis, t.origin + Vector3.UP * 0.7)
	await get_tree().create_timer(5).timeout
	var i := 0
	for o in [Vector3(4.5, 1.6, 5), Vector3(-5, 2.6, -5), Vector3(6, 1.0, 0)]:
		cam.look_at_from_position(c.global_position + t.basis * o, c.global_position + Vector3.UP * 0.7)
		for k in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/k_%d.png" % [OS.get_cmdline_user_args()[0], i])
		i += 1
	get_tree().quit()
