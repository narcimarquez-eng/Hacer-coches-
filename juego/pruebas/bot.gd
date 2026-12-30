extends Node
## Juega solo la misión para comprobarla de principio a fin, y saca fotos por el camino.
## godot --path . --fixed-fps 60 res://pruebas/bot.tscn -- <carpeta> [punto] [tactil]
var dir := ""
var t := 0.0
var fase := ""
var fotos := 0
var ultima := -9.0
var hilo := 0
var gira := 0.0
var muertes := 0
var atasco := 0.0
var peor_v := 0.0
var dicho := -9.0


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	dir = a[0]
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(int(a[3]) if a.size() > 3 else 7)
	Juego.punto = int(a[1]) if a.size() > 1 else 0
	Juego.tactil = a.size() > 2 and a[2] == "tactil"
	Juego.saltar_menu = true
	add_child(load("res://principal.tscn").instantiate())
	# sin GPU, dibujar solo las fotos; necesita --fixed-fps
	RenderingServer.render_loop_enabled = false


func foto(n: String) -> void:
	if DisplayServer.get_name() == "headless" or t - ultima < 1.0:
		return
	ultima = t
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/b_%02d_%s.png" % [dir, fotos, n])
	fotos += 1
	RenderingServer.render_loop_enabled = false


func pulsa(a: String, si: bool) -> void:
	if si and not Input.is_action_pressed(a):
		Input.action_press(a)
	elif not si and Input.is_action_pressed(a):
		Input.action_release(a)


func _physics_process(delta: float) -> void:
	t += delta
	var j := Juego.jugador as Jugador
	var mi := Juego.mision as Mision
	if j == null or mi == null or mi.fase == "":
		return
	if mi.fase != fase:
		fase = mi.fase
		print("%6.1f s  fase %s  vida %d  bajas %d" % [t, fase, j.vida, Juego.bajas])
	if t > 420:
		print("SE ACABÓ EL TIEMPO en ", fase, " ", j.global_position)
		get_tree().quit(1)
		return
	if j.muerto:
		print("%6.1f s  MUERTO en %s, coche %d, bajas %d" % [t, fase, mi.ceniza.vida, Juego.bajas])
		foto("muerto")
		set_physics_process(false)
		await get_tree().create_timer(4.0).timeout
		await foto("menu_muerte")
		get_tree().quit(2)
		return
	if fase == "final" or fase == "libre":
		_final()
		return
	if not Juego.control:
		return
	if j.coche:
		_volante(j, delta)
	else:
		_pie(j, mi, delta)


func _pie(j: Jugador, mi: Mision, delta: float) -> void:
	var m: Mundo = Juego.mundo
	var presa: Personaje = null
	var d := 38.0
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Personaje and e.global_position.distance_to(j.global_position) < d and Juego.rayo(j.global_position + Vector3.UP * 1.5, e.global_position + Vector3.UP * 1.25, 1).is_empty():
			d = e.global_position.distance_to(j.global_position)
			presa = e
	var meta := j.global_position
	match fase:
		"naufragio": meta = m.inicio + Vector3(3.2, 0, -1.5)
		"camino": meta = m.campo * Vector3(0, 0, 40)
		"asalto", "llaves", "coche":
			meta = Juego.hud.marca
			if (m.campo.affine_inverse() * j.global_position).z > 29:
				meta = m.campo * Vector3(0, 0, 26)
	var r := meta - j.global_position
	r.y = 0
	gira = lerpf(gira, 0.0, delta * 0.5)
	var hacia := r.normalized()
	if presa and fase in ["asalto", "camino"]:
		if j.fijado is Personaje:
			presa = j.fijado # como una persona: donde ya va la mira
		var q := presa.global_position + Vector3.UP * 1.2 - Juego.camara.global_position
		if j.fijado == null:
			j.giro = lerp_angle(j.giro, atan2(q.x, q.z), 0.16)
			j.alto = lerpf(j.alto, atan2(q.y, Vector2(q.x, q.z).length()), 0.16)
		pulsa("apuntar", d > 9)
		hilo += 1
		pulsa("disparar", absf(angle_difference(j.giro, atan2(q.x, q.z))) < 0.05 and hilo % 16 < 8)
		hacia = Vector3(hacia.z, 0, -hacia.x) * (1 if int(t / 2.0) % 2 else -1) + (-q.normalized() if d < 9 else Vector3.ZERO)
		if int(t * 4) % 23 == 0:
			foto("tiroteo")
	else:
		pulsa("disparar", false)
		pulsa("apuntar", false)
		j.giro = lerp_angle(j.giro, atan2(r.x, r.z), 0.1)
		j.alto = lerpf(j.alto, -0.1, 0.1)
		pulsa("correr", fase in ["camino", "llaves", "coche"])
		if j.cargadores.get(j.arma, 0) < 6 and j.arma != "" and j.recargando() == 0.0:
			Input.action_press("recargar")
			Input.action_release.call_deferred("recargar")
	atasco = atasco + delta if j.velocity.length() < 0.7 and hacia.length() > 0.3 else 0.0
	if atasco > 0.4:
		gira = 1.3 if randf() < 0.5 else -1.3
		atasco = 0.0
	hacia = hacia.rotated(Vector3.UP, gira)
	var ade := Vector3(sin(j.giro), 0, cos(j.giro))
	var der := Vector3(-ade.z, 0, ade.x)
	Input.action_press("adelante", clampf(hacia.dot(ade), 0, 1))
	Input.action_press("atras", clampf(-hacia.dot(ade), 0, 1))
	Input.action_press("derecha", clampf(hacia.dot(der), 0, 1))
	Input.action_press("izquierda", clampf(-hacia.dot(der), 0, 1))
	if t < 12 and int(t) % 5 == 2:
		foto("inicio")
	if fase == "camino" and int(t) % 9 == 0:
		foto("camino")
	if j.cerca:
		pulsa("usar", not Input.is_action_pressed("usar"))
	else:
		pulsa("usar", false)


func _volante(j: Jugador, delta: float) -> void:
	var m: Mundo = Juego.mundo
	var c := j.coche
	var i := m.en_ruta(c.global_position)
	var meta := m.ruta[mini(i + 4 + int(maxf(c.velocidad, 0) * 0.2), m.ruta.size() - 1)]
	if m.ruta[i].distance_to(c.global_position) > 14 and c.global_position.distance_to(m.campo.origin) < 40:
		meta = m.campo * Vector3(0, 0, 40)
	var q := c.to_local(meta)
	var a := atan2(q.x, q.z)
	peor_v = maxf(peor_v, c.velocidad)
	Input.action_press("derecha", clampf(-a * 2.2, 0, 1))
	Input.action_press("izquierda", clampf(a * 2.2, 0, 1))
	var tope := 27.0 if absf(a) < 0.2 else 15.0
	Input.action_press("adelante", 1.0 if c.velocidad < tope else 0.0)
	Input.action_press("atras", 1.0 if c.velocidad > tope + 6 else 0.0)
	atasco = atasco + delta if absf(c.velocidad) < 0.6 else 0.0
	if atasco > 3:
		print("COCHE ATASCADO ", c.global_position, " tramo ", i)
		atasco = 0.0
	var presa: Node3D = null
	var d := 60.0
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Coche and e.global_position.distance_to(c.global_position) < d:
			d = e.global_position.distance_to(c.global_position)
			presa = e
	if presa:
		var p := presa.global_position + Vector3.UP * 0.8 - Juego.camara.global_position
		j.giro = lerp_angle(j.giro, atan2(p.x, p.z), 0.12)
		j.alto = lerpf(j.alto, atan2(p.y, Vector2(p.x, p.z).length()), 0.12)
		j._mira_quieta = 0.0
	pulsa("disparar", presa != null)
	if int(t * 2) % 15 == 0:
		if t - dicho > 1.0:
			dicho = t
			foto("huida")
			print("%6.1f s  tramo %d  %d km/h  coche %d  kamikazes %d  bajas %d" % [t, i, c.velocidad * 3.6, c.vida, Kamikaze.vivos, Juego.bajas])


var acaba := 0.0
func _final() -> void:
	if acaba == 0.0:
		print("%6.1f s  LLEGA. coche %d, bajas %d, punta %d km/h" % [t, Juego.mision.ceniza.vida, Juego.bajas, peor_v * 3.6])
		for a in ["adelante", "atras", "izquierda", "derecha", "disparar"]:
			Input.action_release(a)
	acaba += 1.0 / 60
	if int(acaba * 60) in [30, 420, 900]:
		foto("final")
	if Juego.hud._menu:
		await foto("victoria")
		print("FIN BIEN")
		get_tree().quit()
	elif acaba > 60:
		print("NO SALE EL FINAL")
		get_tree().quit(1)
