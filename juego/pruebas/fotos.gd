extends Node3D
## Fotos fijas del mundo: godot --path . res://pruebas/fotos.tscn -- <carpeta>
func _ready() -> void:
	var dir: String = OS.get_cmdline_user_args()[0]
	Juego.mundo = Mundo.new()
	add_child(Juego.mundo)
	var m: Mundo = Juego.mundo
	print("mundo en ", Time.get_ticks_msec(), " ms")
	var cam := Camera3D.new()
	cam.far = 1100
	cam.fov = 62
	add_child(cam)
	cam.make_current()
	Engine.max_physics_steps_per_frame = 60
	var x := 0
	for q in ["narciso", "mecha1", "mecha2", "mecha3", "jefe", "soledad"]:
		var p := Personaje.new()
		m.add_child(p)
		p.monta(q)
		p.global_position = m.suelo(m.campo * Vector3(-3.0 + x * 1.2, 0, 12))
		p.rotation.y = m.campo.basis.get_euler().y
		var a: String = ["pistola", "", "pistola", "subfusil", "escopeta", ""][x]
		p.empuna(a)
		if x in [0, 3, 4]:
			for k in 30:
				p.anima(0.05, true)
		x += 1
	var i := m.puente[0] as int
	var c: Coche = load("res://coches/ceniza_z/coche.tscn").instantiate()
	c.usar_teclado = false
	c.freno_de_mano = true
	m.add_child(c)
	c.global_transform = Transform3D(Basis(Vector3.UP, atan2(m.rumbo(60).x, m.rumbo(60).z)), m.ruta[60] + Vector3.UP * 0.7)
	await get_tree().create_timer(8.0).timeout
	for f in [["campo", m.campo * Vector3(-24, 9, 38), m.campo.origin], ["gente", m.campo * Vector3(0, 1.6, 16.5), m.campo * Vector3(0, 1.0, 12)], ["lado", m.campo * Vector3(6.5, 1.5, 14), m.campo * Vector3(-1, 1.2, 12)], ["ruta", m.ruta[140] + Vector3.UP * 2.6, m.ruta[156] + Vector3.UP], ["puente", m.ruta[i - 6] + Vector3(-20, 9, 12), m.ruta[i + 8]], ["refugio", m.puerta * Vector3(9, 5, 42), m.puerta * Vector3(0, 3, 0)], ["dentro", m.refugio + Vector3(20, 9, 24), m.refugio], ["cerca", m.campo * Vector3(1.0, 1.7, 10.5), m.campo * Vector3(6, 0.6, 3)], ["cantil", m.ruta[60] + Vector3.UP * 3.0, m.ruta[74]], ["casa", m.campo * Vector3(5, 2.0, -5), m.campo * Vector3(0, 1.4, -14)], ["casa2", m.campo * Vector3(9, 3.0, -11), m.campo * Vector3(0, 1.4, -15)], ["casa3", m.campo * Vector3(-8, 3.5, -22), m.campo * Vector3(0, 1.4, -15)], ["totem", m.campo * Vector3(-5.2, 3.0, 34.2), m.campo * Vector3(-6.5, 3.2, 31)], ["taller", m.refugio + Vector3(12, 4, 8), m.refugio + Vector3(0, 2, -6)], ["rodada", m.ruta[60] + Vector3(2.2, 0.75, 2.2), m.ruta[60] + Vector3.UP * 0.4], ["roca1", m.ruta[74] + Vector3.UP * 14, m.ruta[66]], ["roca2", m.ruta[48] + Vector3.UP * 7, m.ruta[70]], ["roca3", m.ruta[200] + Vector3.UP * 9, m.ruta[215]], ["roca4", m.ruta[110] + Vector3.UP * 4, m.ruta[122]], ["alto", m.ruta[230] + Vector3(-50, 55, 60), m.ruta[260]]]:
		if OS.get_cmdline_user_args().size() > 1 and not f[0] in OS.get_cmdline_user_args():
			continue
		var o: Vector3 = f[1]
		o.y = maxf(o.y, m.altura(o.x, o.z) + 1.4)
		cam.look_at_from_position(o, f[2])
		for k in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/m_%s.png" % [dir, f[0]])
		print(f[0], " dibujos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangulos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
