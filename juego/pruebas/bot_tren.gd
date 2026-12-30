extends "res://pruebas/bot.gd"
## Juega sola la misión 3: godot --headless --path . --fixed-fps 60 res://pruebas/bot_tren.tscn -- <carpeta> 30|31|32 [tactil] [semilla]
var _u := 0
var _ultima: Personaje
var _vida_presa := 0.0
var _terco := 0.0
var _suelta := Vector3.ZERO
var _nueva := 0.0
var limite := 280.0
var _ancla := Vector3.ZERO
var _anclado := 0.0
var _altos := {} ## suelo pisable de la estación, por celdas
var _dist := {}
var _hacia_celda := Vector2i.MAX
const CELDA := 0.7


func _celda(p: Vector3) -> Vector2i:
	return Vector2i(roundi(p.x / CELDA), roundi(p.z / CELDA))


## Mide la estación con las colisiones del juego
func _mide() -> void:
	var espacio := Juego.mundo.get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var bola := SphereShape3D.new()
	bola.radius = 0.42
	q.shape = bola
	q.collision_mask = Juego.CAPA_MUNDO
	for x in range(int(118 / CELDA), int(236 / CELDA)):
		for z in range(int(-98 / CELDA), int(-18 / CELDA)):
			var p := Vector3(x * CELDA, 12, z * CELDA)
			var g := Juego.rayo(p, p - Vector3.UP * 14.0, Juego.CAPA_MUNDO)
			if g.is_empty() or g.position.y < 0.5 or g.normal.y < 0.72:
				continue
			q.transform.origin = g.position + Vector3.UP * 0.8
			if espacio.intersect_shape(q, 1).is_empty():
				_altos[Vector2i(x, z)] = g.position.y


## Cuesta sí, escalón no
func _sube(a: Vector2i, b: Vector2i) -> bool:
	var media: float = (_altos[a] + _altos[b]) / 2
	if absf(_altos[a] - _altos[b]) > 0.6:
		return false
	var p := Vector3((a.x + b.x) * CELDA / 2, media, (a.y + b.y) * CELDA / 2)
	var al_lado := Vector3(b.y - a.y, 0, b.x - a.x) * 0.38
	for q: Vector3 in [p, p + al_lado, p - al_lado]:
		var g := Juego.rayo(q + Vector3.UP * 1.5, q - Vector3.UP * 1.5, Juego.CAPA_MUNDO)
		if g.is_empty() or absf(g.position.y - media) > (0.09 if q == p else 0.2):
			return false
	return true


func _camino(de: Vector3, a: Vector3) -> Vector3:
	if _altos.is_empty():
		_mide()
	var fin := _celda(a)
	if not _altos.has(fin): # la marca cae dentro de algo: la celda libre más próxima
		var mejor := INF
		for c: Vector2i in _altos:
			var d := Vector2(c - fin).length() + absf(_altos[c] - a.y + 1.5)
			if d < mejor:
				mejor = d
				fin = c
	if fin != _hacia_celda and (t > _nueva or Vector2(fin - _hacia_celda).length() > 12.0):
		_nueva = t + 3.0
		_hacia_celda = fin
		_dist = {fin: 0}
		var cola: Array[Vector2i] = [fin]
		var i := 0
		while i < cola.size():
			var c := cola[i]
			i += 1
			for v: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
				if _altos.has(c + v) and not _dist.has(c + v) and _sube(c, c + v):
					_dist[c + v] = _dist[c] + 1
					cola.append(c + v)
	var yo := _celda(de)
	if not _dist.has(yo): # la celda con salida más próxima
		var menos := INF
		for c: Vector2i in _dist:
			var d := Vector2(c - yo).length() + absf(_altos[c] - de.y) * 2.0
			if d < menos:
				menos = d
				yo = c
		return Vector3(yo.x * CELDA, de.y, yo.y * CELDA)
	if _dist[yo] < 3:
		return a
	for i in 2:
		for v: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			if _dist.get(yo + v, 99999) < _dist[yo] and _sube(yo, yo + v):
				yo += v
				break
	var mejor_c := yo
	return Vector3(mejor_c.x * CELDA, de.y, mejor_c.y * CELDA)


func _physics_process(delta: float) -> void:
	if t == 0.0 and OS.get_cmdline_user_args().size() > 4:
		limite = float(OS.get_cmdline_user_args()[4])
	t += delta
	var j := Juego.jugador as Jugador
	var mi := Juego.mision as MisionUltimoTren
	if j == null or mi == null or mi.r == null:
		return
	if mi.fase != fase:
		fase = mi.fase
		print("%6.1f s  fase %s  vida %d  bajas %d" % [t, fase, j.vida, Juego.bajas])
	if t > limite or j.muerto:
		print("MUERTO" if j.muerto else "TIEMPO", " en ", fase, " a los ", int(t), " s, tren a ", mi.r.marcha, " ", j.global_position, " ", Juego.hud.objetivo)
		for e in get_tree().get_nodes_in_group("enemigo"):
			print("   queda ", e.get("tipo"), " en ", e.global_position, " alerta ", e.get("alerta"), " vida ", e.get("vida"), " sale ", _altos.has(_celda(e.global_position)), " pasos ", _dist.get(_celda(j.global_position), -1))
		get_tree().quit(1)
		return
	if j.global_position.distance_to(_ancla) > 3.0 or fase == "presion" or j.coche or not Juego.control:
		_ancla = j.global_position
		_anclado = t
	if t - _anclado > 30.0: # no seguir gastando tiempo si se ha atascado
		limite = t
	if t - dicho > 10.0:
		dicho = t
		print("    %d s  en %s  vida %d  %s" % [t, j.global_position, j.vida, Juego.hud.objetivo + ("  tren %d v %.1f" % [j.coche.vida, j.coche.velocidad] if j.coche else "")])
	if int(t) % 5 == 0:
		foto(fase)
	if Juego.hud._menu:
		await foto("victoria")
		print("FIN BIEN: %d s, bajas %d, locomotora %d" % [t, Juego.bajas, mi.tren.vida])
		get_tree().quit()
		return
	if not Juego.control:
		return
	if j.coche:
		_lleva(j, mi)
	else:
		_anda(j, mi, delta)


func _lleva(j: Jugador, mi: MisionUltimoTren) -> void:
	var presa: Node3D = null
	var d := 85.0
	var frena := false
	for e: Node3D in get_tree().get_nodes_in_group("enemigo"):
		if e.get("muerto") == true:
			continue
		var q := e.global_position.distance_to(j.coche.cerca(e.global_position))
		if e is Barricada and q < 45.0:
			frena = true
			q *= 0.4
		if q < d:
			d = q
			presa = e
	Input.action_press("adelante", 0.0 if frena else 1.0)
	Input.action_press("atras", 1.0 if frena and j.coche.velocidad > 3.0 else 0.0)
	if presa:
		var p := presa.global_position + Vector3.UP * 0.8 - Juego.camara.global_position
		j.giro = lerp_angle(j.giro, atan2(p.x, p.z), 0.12)
		j.alto = lerpf(j.alto, atan2(p.y, Vector2(p.x, p.z).length()), 0.12)
		j._mira_quieta = 0.0
	pulsa("disparar", presa != null)


func _anda(j: Jugador, mi: MisionUltimoTren, delta: float) -> void:
	var presa: Personaje = null
	var d := 38.0
	for e in get_tree().get_nodes_in_group("enemigo"):
		if e is Personaje and e.global_position.distance_to(j.global_position) < d and Juego.rayo(j.global_position + Vector3.UP * 1.5, e.global_position + Vector3.UP * 1.25, 1).is_empty():
			d = e.global_position.distance_to(j.global_position)
			presa = e
	# Si no le da, algo tapa el tiro: que avance un poco antes de insistir
	if presa and (presa != _ultima or presa.vida < _vida_presa):
		_ultima = presa
		_vida_presa = presa.vida
		_terco = 0.0
	elif presa:
		_terco += delta
		if _terco > 3.0:
			presa = null
		if _terco > 5.0:
			_terco = 0.0
	var meta := _camino(j.global_position, Juego.hud.marca)
	var r: Vector3 = meta - j.global_position
	r.y = 0
	gira = lerpf(gira, 0.0, delta * 0.5)
	var hacia := r.normalized() if r.length() > (1.5 if j.global_position.distance_to(Juego.hud.marca) < 3.0 else 0.2) else Vector3.ZERO
	if presa:
		var q := presa.global_position + Vector3.UP * 1.2 - Juego.camara.global_position
		if j.fijado == null:
			j.giro = lerp_angle(j.giro, atan2(q.x, q.z), 0.16)
			j.alto = lerpf(j.alto, atan2(q.y, Vector2(q.x, q.z).length()), 0.16)
		pulsa("apuntar", d > 9)
		hilo += 1
		pulsa("disparar", absf(angle_difference(j.giro, atan2(q.x, q.z))) < 0.05 and hilo % 16 < 8)
		var p := q
		p.y = 0
		hacia = Vector3(p.z, 0, -p.x).normalized() * (1 if int(t / 2.0) % 2 else -1) + (-p.normalized() if d < 9 else Vector3.ZERO)
	else:
		pulsa("disparar", false)
		pulsa("apuntar", false)
		j.giro = lerp_angle(j.giro, atan2(r.x, r.z), 0.1)
		j.alto = lerpf(j.alto, -0.1, 0.1)
		pulsa("correr", j.global_position.distance_to(Juego.hud.marca) > 5.0)
		if j.cargadores.get(j.arma, 0) < 8 and j.arma != "" and j.recargando() == 0.0:
			Input.action_press("recargar")
			Input.action_release.call_deferred("recargar")
	atasco = atasco + delta if j.velocity.length() < 0.7 and hacia.length() > 0.3 else 0.0
	if atasco > 0.4:
		gira = 1.3 if randf() < 0.5 else -1.3
		atasco = 0.0
	hacia = hacia.rotated(Vector3.UP, gira)
	if presa == null and t - _anclado > 3.0 and fmod(t - _anclado, 3.0) < 0.9: # como cualquiera: un paso atrás y otra vez
		if fmod(t - _anclado, 3.0) < delta * 1.5:
			_suelta = Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU)
		hacia = _suelta
	if presa and _altos.get(_celda(j.global_position + hacia * 1.6), -INF) == -INF:
		hacia = -hacia
	var ade := Vector3(sin(j.giro), 0, cos(j.giro))
	var der := Vector3(-ade.z, 0, ade.x)
	Input.action_press("adelante", clampf(hacia.dot(ade), 0, 1))
	Input.action_press("atras", clampf(-hacia.dot(ade), 0, 1))
	Input.action_press("derecha", clampf(hacia.dot(der), 0, 1))
	Input.action_press("izquierda", clampf(-hacia.dot(der), 0, 1))
	_u += 1
	pulsa("usar", j.cerca != null and _u % 20 < 3)
