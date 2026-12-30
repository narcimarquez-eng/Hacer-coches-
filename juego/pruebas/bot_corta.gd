extends "res://pruebas/bot.gd"
## Juega solo el prólogo (10) , la segunda misión (20) o la cuarta (40 a 42): godot --headless --path . --fixed-fps 60 res://pruebas/bot_corta.tscn -- <carpeta> 10|20|40 [tactil] [semilla]
static var vuelta := 0
var _u := 0


func _ready() -> void:
	vuelta += 1
	if vuelta > 1:
		print("FIN BIEN: tras el prólogo empieza el punto ", Juego.punto)
		get_tree().quit()
		return
	super()


func _physics_process(delta: float) -> void:
	t += delta
	var j := Juego.jugador as Jugador
	var mi := Juego.mision as MisionCorta
	if j == null or mi == null or mi.c == null:
		return
	if mi.fase != fase:
		fase = mi.fase
		print("%6.1f s  fase %s  vida %d  bajas %d" % [t, fase, j.vida, Juego.bajas])
	if t > 400:
		print("SE ACABÓ EL TIEMPO en ", fase, " ", mi.c.campo.affine_inverse() * j.global_position, " objetivo ", Juego.hud.objetivo)
		get_tree().quit(1)
		return
	if j.muerto:
		print("MUERTO en ", fase, " a los ", int(t), " s; reloj ", int(mi._reloj))
		foto("muerto")
		set_physics_process(false)
		await get_tree().create_timer(1.0).timeout
		get_tree().quit(2)
		return
	if Juego.hud._menu:
		if fase == "final":
			await foto("victoria")
			print("FIN BIEN: ", int(t), " s, bajas ", Juego.bajas, ", coche ", int(mi.ceniza.vida), ", sobraban ", int(mi._reloj), " s")
			get_tree().quit()
			return
		_u += 1
		if _u % 90 == 0:
			foto("cartela")
			var e := InputEventMouseButton.new()
			e.button_index = MOUSE_BUTTON_LEFT
			e.pressed = true
			Juego.hud._menu.gui_input.emit(e)
		return
	if int(t) % 6 == 0:
		foto(fase if fase != "" else "vuelo")
	if t - dicho > 8.0:
		dicho = t
		print("    %d s  en %s  %s" % [t, mi.c.campo.affine_inverse() * j.global_position, Juego.hud.objetivo])
	if not Juego.control:
		return
	if j.coche:
		_conduce(j, mi, delta)
	else:
		_anda(j, mi, delta)


func _conduce(j: Jugador, mi: MisionCorta, delta: float) -> void:
	var m := mi.c
	var c := j.coche
	var i := m.en_ruta(c.global_position)
	var s := -1 if fase == "subida" else 1
	var meta := m.ruta[clampi(i + s * (3 + int(absf(c.velocidad) * 0.25)), 0, m.ruta.size() - 1)]
	var q := c.to_local(meta)
	var a := atan2(q.x, q.z)
	peor_v = maxf(peor_v, c.velocidad)
	Input.action_press("derecha", clampf(-a * 2.2, 0, 1))
	Input.action_press("izquierda", clampf(a * 2.2, 0, 1))
	var tope := 17.0 if absf(a) < 0.25 else 9.0
	Input.action_press("adelante", 1.0 if c.velocidad < tope else 0.0)
	Input.action_press("atras", 1.0 if c.velocidad > tope + 4 else 0.0)
	atasco = atasco + delta if absf(c.velocidad) < 0.6 else 0.0
	if atasco > 3:
		print("COCHE ATASCADO ", c.global_position, " tramo ", i, " ", fase, " en la ruta ", (m._en_ruta(i, 0.0).affine_inverse() * c.global_position), " rumbo ", rad_to_deg(a), " mando ", c.mando, " toca ", Juego.rayo(c.global_position + Vector3.UP * 0.7, c.global_position + Vector3.UP * 0.7 + c.global_basis.z * 4.0, 1))
		if atasco > 3 and OS.get_cmdline_user_args().has("para"):
			get_tree().quit()
		atasco = 0.0
	var presa: Node3D = null
	var d := 90.0
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Coche and e.global_position.distance_to(c.global_position) < d:
			d = e.global_position.distance_to(c.global_position)
			presa = e
	if presa:
		var p := presa.global_position + Vector3.UP * 0.8 - Juego.camara.global_position
		j.giro = lerp_angle(j.giro, atan2(p.x, p.z), 0.12)
		j.alto = lerpf(j.alto, atan2(p.y, Vector2(p.x, p.z).length()), 0.12)
		j._mira_quieta = 0.0
	pulsa("disparar", presa != null and j.arma != "")


func _anda(j: Jugador, mi: MisionCorta, delta: float) -> void:
	var presa: Personaje = null
	var d := 40.0
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Personaje and e.global_position.distance_to(j.global_position) < d and Juego.rayo(j.global_position + Vector3.UP * 1.5, e.global_position + Vector3.UP * 1.25, 1).is_empty():
			d = e.global_position.distance_to(j.global_position)
			presa = e
	var meta: Vector3 = Juego.hud.marca
	var cerca := INF
	for i in get_tree().get_nodes_in_group("interactivo"):
		var q: float = i.global_position.distance_to(j.global_position)
		if fase == "obra" and mi.c.dentro and i.activo and i != mi._puerta and q < cerca:
			cerca = q
			meta = i.global_position
	if mi.c.dentro and meta.x > 7.0 and j.global_position.x < 5.0: # el cuarto se entra por su pasillo
		meta = Corta.SOTANO + (Vector3(5.5, 0, -23.0) if j.global_position.z < -19.0 else Vector3(1.5, 0, -20.0))
	elif mi.c.dentro and meta.x < 5.0 and j.global_position.x > 5.0:
		meta = Corta.SOTANO + Vector3(4.6 if j.global_position.z < -22.0 and j.global_position.z > -24.0 else 7.5, 0, -23.0)
	elif mi.c.dentro and meta.z > -2.0 and j.global_position.z < -18.5:
		meta = Corta.SOTANO + Vector3(0, 0, -17.5)
	if j.vida < 70.0 and fase in ["guardia", "lider"]: # a por el botiquín, como haría cualquiera
		for r in get_tree().root.find_children("*", "Recogible", true, false):
			if r.que == "botiquin" and r.global_position.distance_to(j.global_position) < cerca:
				cerca = r.global_position.distance_to(j.global_position)
				meta = r.global_position
				presa = null
	if not meta.is_finite():
		meta = j.global_position
	var r := meta - j.global_position
	r.y = 0
	gira = lerpf(gira, 0.0, delta * 0.5)
	var hacia := r.normalized()
	if presa and j.arma != "":
		if j.fijado is Personaje:
			presa = j.fijado
		var q := j._pecho(presa) - Juego.camara.global_position
		if j.fijado == null:
			j.giro = lerp_angle(j.giro, atan2(q.x, q.z), 0.16)
			j.alto = lerpf(j.alto, atan2(q.y, Vector2(q.x, q.z).length()), 0.16)
		pulsa("apuntar", d > 9)
		hilo += 1
		pulsa("disparar", absf(angle_difference(j.giro, atan2(q.x, q.z))) < 0.05 and hilo % 16 < 8)
		hacia = Vector3(hacia.z, 0, -hacia.x) * (1 if int(t / 2.0) % 2 else -1) + (-q.normalized() if d < 9 else Vector3.ZERO)
	else:
		pulsa("disparar", false)
		pulsa("apuntar", false)
		j.giro = lerp_angle(j.giro, atan2(r.x, r.z), 0.1)
		j.alto = lerpf(j.alto, -0.1, 0.1)
		pulsa("correr", r.length() > 5.0 and not mi.c.dentro)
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
	_u += 1
	if j.cerca and not (fase == "fuego" and j.cerca == mi._puerta and Juego.hud.marca.distance_to(mi._puerta.global_position) > 2.0):
		pulsa("usar", _u % 20 < 3)
	else:
		pulsa("usar", false)
