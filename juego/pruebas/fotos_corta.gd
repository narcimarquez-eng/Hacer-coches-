extends Node3D
## Fotos fijas de Corta Atalaya: godot --path . res://pruebas/fotos_corta.tscn -- <carpeta> antes|despues [nombres]
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var m := Corta.new()
	m.antes = a[1] == "antes"
	Juego.mundo = m
	add_child(m)
	print("mundo en ", Time.get_ticks_msec(), " ms; boca en la explanada: ", m.campo.affine_inverse() * m.boca.origin)
	var cam := Camera3D.new()
	cam.far = 1400
	cam.fov = 62
	add_child(cam)
	cam.make_current()
	var x := 0
	for q in ["narciso", "soledad", "quino", "marta"]:
		var p := Vecino.new()
		p.quien = q
		m.add_child(p)
		p.global_position = m.suelo(m.campo * Vector3(4.0 + x * 1.3, 0, -6))
		p.rotation.y = m.campo.basis.get_euler().y
		x += 1
	var s := Corta.SOTANO
	for f in [["vista", m.ruta[8] + Vector3(0, 6, -9), Vector3(-10, 25, -40)], ["alto", Vector3(-150, 175, 215), Vector3(20, 20, -20)], ["lago", m.campo * Vector3(-30, 12, 14), m.campo * Vector3(20, 4, 20)], ["plaza", m.campo * Vector3(-14, 5, 10), m.campo * Vector3(6, 1, -10)], ["boca", m.boca * Vector3(4, 2.4, 11), m.boca * Vector3(0, 1.6, 0)], ["gente", m.campo * Vector3(6, 1.7, -1.5), m.campo * Vector3(6, 1.1, -6)], ["rampa", m.ruta[60] + Vector3.UP * 2.5, m.ruta[72] + Vector3.UP], ["fondo", m.campo * Vector3(4, 3, 14), m.campo * Vector3(0, 60, -60)], ["tunel", s + Vector3(0.2, 1.8, -0.4), s + Vector3(0.7, 1.3, -9)], ["sala", s + Vector3(2.6, 2.6, -17.6), s + Vector3(-1.5, 1.8, -25)], ["cuarto", s + Vector3(7.6, 1.9, -23), s + Vector3(12, 1, -23.4)]]:
		if a.size() > 2 and not f[0] in a:
			continue
		m.entra(f[1].y < -40)
		cam.look_at_from_position(f[1], f[2])
		for k in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/c_%s_%s.png" % [a[0], a[1], f[0]])
		print(f[0], " dibujos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangulos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
