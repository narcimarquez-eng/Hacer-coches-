extends "res://pruebas/punteria.gd"
## Andar y apuntar a la vez: mide tirones de la cámara fotograma a fotograma.
## godot --headless --path . --fixed-fps 90 res://pruebas/camara.tscn
func _ready() -> void:
	seed(7)
	Juego.punto = 1
	Juego.saltar_menu = true
	add_child(load("res://principal.tscn").instantiate())
	await espera(1.0)
	Juego.tactil = true
	Juego.ajusta()
	var j: Jugador = Juego.jugador
	Juego.manda(true)
	j.vida_maxima = 99999.0
	j.vida = 99999.0
	j.da_arma("subfusil", 9000)
	for e in get_tree().get_nodes_in_group("enemigo"):
		e.vida = 400.0
	var m: Mundo = Juego.mundo
	var fallos := 0
	for caso in [["en llano", m.campo * Vector3(0, 0, 60), PI], ["entre cajas", m.campo * Vector3(3, 0, 18), PI], ["junto a la valla", m.campo * Vector3(-24, 0, 12), 1.2], ["gasolinera", m.campo * Vector3(-3, 0, 3), 2.6]]:
		j.global_position = m.suelo(caso[1]) + Vector3.UP * 0.2
		j.giro = m.campo.basis.get_euler().y + caso[2]
		j.alto = -0.08
		await espera(0.6)
		var s: Vector2 = Juego.hud.lienzo.size
		var c := Vector2(165, s.y - 165)
		var mira := s - Vector2(285, 95)
		var fuego := s - Vector2(130, 150)
		toca(0, c, true)
		toca(1, mira, true)
		toca(1, mira, false)
		var dedo := fuego
		var g0 := Vector3.ZERO
		var v0 := Vector3.ZERO
		var p0 := Vector3.ZERO
		var pv0 := Vector3.ZERO
		var giros: Array[float] = []
		var saltos: Array[float] = []
		var peor := ""
		for i in 540:
			var a := i * 0.02
			arrastra(0, c + Vector2(sin(a), -cos(a * 0.7)) * 80.0, Vector2.ZERO)
			if i % 120 == 10:
				dedo = fuego
				toca(2, dedo, true)
			elif i % 120 == 90:
				toca(2, dedo, false)
			elif i % 120 > 10 and i % 120 < 90:
				var d := Vector2(sin(i * 0.05) * 2.0, cos(i * 0.09) * 0.6)
				dedo += d
				arrastra(2, dedo, d)
			await get_tree().process_frame
			var f: Vector3 = -Juego.camara.global_basis.z
			var q: Vector3 = Juego.camara.global_position
			var v := f - g0
			var pv := q - p0
			if i > 4:
				giros.append(rad_to_deg((v - v0).length()))
				saltos.append((pv - pv0).length() * 100.0)
			g0 = f; v0 = v; p0 = q; pv0 = pv
		toca(2, dedo, false)
		toca(1, mira, true)
		toca(1, mira, false)
		toca(0, c, false)
		giros.sort()
		saltos.sort()
		var n := giros.size()
		var bien: bool = giros[n - 1] < 1.2 and saltos[n - 1] < 6.0
		fallos += 0 if bien else 1
		print("  ok  " if bien else "  MAL ", "%s: tirón de giro p95 %.2f° peor %.2f°, tirón de posición p95 %.1f cm peor %.1f cm" % [caso[0], giros[int(n * 0.95)], giros[n - 1], saltos[int(n * 0.95)], saltos[n - 1]])
		await espera(0.3)
	print("cámara, fallos ", fallos)
	get_tree().quit()
