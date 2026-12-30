extends Node
## Puntería con dedos simulados: godot --headless --path . --fixed-fps 60 res://pruebas/punteria.tscn -- <carpeta> [foto]
## Aprieta FUEGO con el pulgar temblando y mide si la mira sigue al enemigo y si la cámara se escapa.


func espera(s: float) -> void:
	await get_tree().create_timer(s).timeout


func pon(ang: float, lejos: float, corre := 0.0) -> Enemigo:
	var j: Jugador = Juego.jugador
	var e := Enemigo.new()
	e.tipo = "pistola"
	Juego.mundo.add_child(e)
	var a := j.giro + ang
	e.global_position = Juego.mundo.suelo(j.global_position + Vector3(sin(a), 0, cos(a)) * lejos)
	e.set_physics_process(false)
	e.vida = 4000.0
	e.vida_maxima = 4000.0
	e.set_meta("corre", Vector3(cos(a), 0, -sin(a)) * corre)
	return e


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	Juego.punto = 0
	Juego.saltar_menu = true
	add_child(load("res://principal.tscn").instantiate())
	await espera(1.0)
	Juego.tactil = true
	Juego.ajusta()
	for i in 2:
		Juego.hud.calla()
		await espera(0.2)
	var j: Jugador = Juego.jugador
	Juego.manda(true)
	j.da_arma("pistola", 900)
	j.da_arma("subfusil", 900)
	# Un llano sin nada delante
	j.global_position = Juego.mundo.ruta[70] + Vector3.UP * 0.3
	var r: Vector3 = Juego.mundo.rumbo(70)
	var fallos := 0
	for caso in [["quieto a 12 m, 10°", 0.17, 12.0, 0.0], ["quieto a 25 m, 20°", -0.35, 25.0, 0.0], ["muy cerca, 4 m", 0.3, 4.0, 0.0], ["corriendo de lado a 14 m", 0.1, 14.0, 4.0], ["corriendo de lado a 28 m", -0.2, 28.0, -5.0]]:
		j.giro = atan2(r.x, r.z)
		j.alto = -0.08
		j.cargadores[j.arma] = 30
		j._recarga = 0.0
		await espera(0.4)
		var e := pon(caso[1], caso[2], caso[3])
		await espera(0.1)
		var s: Vector2 = Juego.hud.lienzo.size
		var p := s - Vector2(130, 150)
		toca(2, p, true)
		var peor := 0.0
		var salto := 0.0
		var canon := 0.0
		var antes: Vector3 = -Juego.camara.global_basis.z
		for i in 100:
			await get_tree().physics_frame
			e.global_position += e.get_meta("corre") / 60.0
			e.global_position.y = Juego.mundo.altura(e.global_position.x, e.global_position.z)
			arrastra(2, p + Vector2(randf_range(-1.2, 1.2), randf_range(-1.0, 1.0)), Vector2.ZERO)
			var f: Vector3 = -Juego.camara.global_basis.z
			if i > 55:
				peor = maxf(peor, rad_to_deg(f.angle_to(j._pecho(e) - Juego.camara.global_position)))
				var arma: Vector3 = j._malla_arma.global_basis.z.normalized()
				var hacia: Vector3 = j._pecho(e) - j._malla_arma.global_position
				canon += rad_to_deg(absf(angle_difference(atan2(arma.x, arma.z), atan2(hacia.x, hacia.z)))) / 44.0
				salto = maxf(salto, rad_to_deg(f.angle_to(antes)))
			antes = f
			if i == 60 and args.size() > 1:
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png("%s/p_%d.png" % [args[0], int(caso[2])])
		toca(2, p, false)
		var bien := peor < 5.0 and canon < 5.0 and e.vida < 3975.0
		fallos += 0 if bien else 1
		print("  ok  " if bien else "  MAL ", caso[0], ": se aparta como mucho %.1f°, salto por fotograma %.2f°, cañón a %.1f° del blanco, daño %d" % [peor, salto, canon, 4000 - e.vida])
		e.free()
		await espera(0.3)
	# Un tirón cambia de enemigo, y sin enemigos la cámara no se mueve al disparar
	j.giro = atan2(r.x, r.z)
	var a := pon(0.12, 14.0)
	var b := pon(-0.35, 14.0)
	var p: Vector2 = Juego.hud.lienzo.size - Vector2(130, 150)
	toca(2, p, true)
	await espera(0.5)
	var uno: bool = j.fijado == a
	for i in 14:
		arrastra(2, p + Vector2(9.0 * (i + 1), 0), Vector2.ZERO)
		await get_tree().physics_frame
	await espera(0.9)
	var dos: bool = j.fijado == b
	print("  ok  " if uno and dos else "  MAL ", "fija al cercano y el tirón pasa al otro")
	fallos += 0 if uno and dos else 1
	toca(2, p, false)
	a.free()
	b.free()
	await espera(0.4)
	var g := j.giro
	var al := j.alto
	j.cargadores[j.arma] = 30
	toca(2, p, true)
	await espera(1.5)
	toca(2, p, false)
	await espera(0.5)
	var f: Vector3 = -Juego.camara.global_basis.z
	var deriva := rad_to_deg(f.angle_to(Vector3(sin(g) * cos(al), sin(al), cos(g) * cos(al))))
	print("  ok  " if deriva < 0.6 else "  MAL ", "tras una ráfaga la cámara vuelve a su sitio: %.2f°" % deriva)
	fallos += 0 if deriva < 0.6 else 1
	# Sin apuntar, andando de lado y hacia atrás, el arma tampoco puede mirar a otra parte
	var desvio := 0.0
	for q in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2.ZERO]:
		var c := Vector2(165, Juego.hud.lienzo.size.y - 165)
		toca(0, c, true)
		arrastra(0, c + q * 65.0, Vector2.ZERO)
		j.giro += 1.2
		await espera(0.7)
		var z: Vector3 = j._malla_arma.global_basis.z
		var cam: Vector3 = -Juego.camara.global_basis.z
		desvio = maxf(desvio, rad_to_deg(absf(angle_difference(atan2(z.x, z.z), atan2(cam.x, cam.z)))))
		toca(0, c, false)
	print("  ok  " if desvio < 35.0 else "  MAL ", "andando sin apuntar, el arma se desvía de la mira %.0f° como mucho" % desvio)
	fallos += 0 if desvio < 35.0 else 1
	print("puntería, fallos ", fallos)
	get_tree().quit()


func _k() -> Vector2:
	return get_tree().root.get_final_transform().get_scale()


func toca(i: int, p: Vector2, si: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = i
	e.position = p * _k()
	e.pressed = si
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func arrastra(i: int, p: Vector2, rel: Vector2) -> void:
	var e := InputEventScreenDrag.new()
	e.index = i
	e.position = p * _k()
	e.relative = rel * _k()
	Input.parse_input_event(e)
	Input.flush_buffered_events()
