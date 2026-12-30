class_name Hud
extends CanvasLayer
## Marcadores, radio, menús y mandos táctiles.

signal pasa
const NARANJA := Color(1.0, 0.55, 0.16)
const HUESO := Color(0.95, 0.89, 0.8)
const ROJO := Color(0.86, 0.16, 0.08)
const NOCHE := Color(0.07, 0.035, 0.025)

var titular: Font = load("res://fuentes/BlackOpsOne-Regular.ttf")
var letra: Font = load("res://fuentes/BarlowCondensed-SemiBold.ttf")
var objetivo := ""
var marca := Vector3.INF
var lienzo: Control
var _menu: Control
var _velo: ColorRect
var _voz := {} ## quién y qué se está diciendo
var _voz_t := 0.0
var _conversacion := 0
var _turno := 0 ## última conversación terminada
var _corte := 0
var _avisos: Array = []
var _acierto := 0.0
var _golpe := 0.0
var _obj_t := 0.0
var _retratos := {}
var _presentado := ["", ""]
var _rotulo_t := 0.0
var jefe: Enemigo ## su vida, en grande, arriba
# Táctil
var _donde := {} ## índice -> última posición del dedo
var _dedos := {} ## índice -> botón, "palanca" o "mirada"
var _centro := Vector2.ZERO
var _palanca := Vector2.ZERO


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for r in ["narciso", "soledad", "marta", "grinyolo", "lider"]:
		_retratos[r] = load("res://retratos/%s.png" % r)
	lienzo = Control.new()
	lienzo.set_anchors_preset(Control.PRESET_FULL_RECT)
	lienzo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lienzo.draw.connect(_dibuja)
	add_child(lienzo)
	_velo = ColorRect.new()
	_velo.color = Color(0, 0, 0, 0)
	_velo.set_anchors_preset(Control.PRESET_FULL_RECT)
	_velo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_velo)


func _process(delta: float) -> void:
	_rotulo_t = maxf(_rotulo_t - delta, 0.0)
	_acierto = move_toward(_acierto, 0.0, delta * 4.0)
	_golpe = move_toward(_golpe, 0.0, delta * 1.6)
	if not get_tree().paused:
		_obj_t += delta
		if not _voz.is_empty():
			_voz_t -= delta
			if _voz_t <= 0.0:
				_voz = {}
				pasa.emit()
		for a in _avisos:
			a[1] -= delta
		_avisos = _avisos.filter(func(a: Array) -> bool: return a[1] > 0.0)
	lienzo.queue_redraw()


func acierto() -> void:
	_acierto = 1.0


func golpe() -> void:
	_golpe = 1.0


func aviso(t: String) -> void:
	_avisos.append([t, 3.0])
	if _avisos.size() > 4:
		_avisos.pop_front()


func pon_objetivo(t: String, donde := Vector3.INF) -> void:
	if t != objetivo and t != "":
		Juego.suena_plano("objetivo", -10.0)
	objetivo = t
	marca = donde
	_obj_t = 0.0


## Dice varias frases seguidas por radio; el juego sigue mientras tanto.
## Si hay otra conversación, espera su turno; con «ya» la corta.
func habla(frases: Array, ya := false) -> void:
	_conversacion += 1
	var yo := _conversacion
	if ya:
		_corte = yo
		if not _voz.is_empty():
			_voz = {}
			pasa.emit()
	while not _voz.is_empty() or _turno < yo - 1 and not ya:
		await pasa
		if yo < _corte:
			return
	for f in frases:
		_voz = {"quien": f[0], "texto": f[1]}
		_voz_t = 1.5 + f[1].length() * 0.052
		Juego.suena_plano("radio", -14.0)
		await pasa
		if yo < _corte:
			return
	_turno = yo
	pasa.emit()


## Nombre y título en grande, para quien entra en escena
func presenta(nombre: String, titulo: String) -> void:
	_presentado = [nombre, titulo]
	_rotulo_t = 4.5


func calla() -> void:
	_voz_t = 0.0


func funde(a: float, tiempo := 0.6) -> void:
	var t := create_tween()
	t.tween_property(_velo, "color:a", a, tiempo)
	await t.finished


# ---------- Dibujo ----------
func _texto(p: Vector2, t: String, tam: int, c := HUESO, alinea := 0, f: Font = null) -> void:
	f = f if f else letra
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
	p.x -= w * alinea * 0.5
	lienzo.draw_string_outline(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, 6, Color(0.05, 0.02, 0.01, 0.75 * c.a))
	lienzo.draw_string(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, c)


func _barra(p: Vector2, tam: Vector2, cuanto: float, c: Color) -> void:
	lienzo.draw_rect(Rect2(p, tam).grow(3), Color(NOCHE, 0.7))
	lienzo.draw_rect(Rect2(p, Vector2(tam.x * clampf(cuanto, 0, 1), tam.y)), c)


func _dibuja() -> void:
	var s := lienzo.size
	var j := Juego.jugador as Jugador
	if _golpe > 0.0:
		for i in 7:
			lienzo.draw_rect(Rect2(Vector2.ONE * i * 9.0, s - Vector2.ONE * i * 18.0), Color(0.7, 0.05, 0.0, _golpe * (0.5 - i * 0.065)), false, 9.0)
	if not _voz.is_empty():
		_dibuja_voz(s)
	if _rotulo_t > 0.0: # presentación de un personaje
		var a := clampf(_rotulo_t, 0.0, 1.0) * clampf((4.5 - _rotulo_t) * 2.0, 0.0, 1.0)
		lienzo.draw_rect(Rect2(0, s.y * 0.62, s.x, 128), Color(NOCHE, 0.6 * a))
		_texto(Vector2(s.x / 2, s.y * 0.62 + 74), _presentado[0], 76, Color(NARANJA, a), 1, titular)
		_texto(Vector2(s.x / 2, s.y * 0.62 + 112), _presentado[1], 28, Color(HUESO, a), 1)
	if j == null or _menu:
		return
	if not Juego.control:
		return
	# Objetivo
	if objetivo != "":
		var c := HUESO.lerp(NARANJA, clampf(1.5 - _obj_t * 0.6, 0, 1))
		lienzo.draw_rect(Rect2(40, 34, 5, 46), NARANJA)
		_texto(Vector2(56, 50), "OBJETIVO", 17, NARANJA)
		_texto(Vector2(56, 78), objetivo, 27, c)
	_dibuja_marca(s, j)
	if is_instance_valid(jefe) and not jefe.muerto:
		var w := minf(s.x * 0.36, 460.0)
		_texto(Vector2(s.x / 2, 40), "GRINYOLO", 22, NARANJA, 1)
		_barra(Vector2((s.x - w) / 2, 50), Vector2(w, 10), jefe.vida / jefe.vida_maxima, ROJO.lightened(0.15))
	# Vida
	# En táctil la vida va arriba, bajo el objetivo, para dejar sitio a los pulgares
	var abajo := s.y - 40.0
	var izq := 44.0
	var der := s.x - 44.0 if not Juego.tactil else s.x * 0.5 + 70.0
	var vida := abajo if not Juego.tactil else 138.0
	if j.coche:
		var v := j.coche.vida / j.coche.vida_maxima
		_texto(Vector2(izq, vida - 14), j.coche.rotulo, 20)
		_barra(Vector2(izq, vida - 6), Vector2(200, 12), v, NARANJA if v > 0.35 else ROJO)
		_texto(Vector2(der, abajo - 22), "%d" % absf(j.coche.velocidad * 3.6), 52, HUESO, 2, titular)
		_texto(Vector2(der, abajo + 4), "km/h", 20, NARANJA, 2)
	else:
		var v := j.vida / j.vida_maxima
		_texto(Vector2(izq, vida - 14), "VIDA", 20)
		_barra(Vector2(izq, vida - 6), Vector2(200, 12), v, HUESO if v > 0.35 else ROJO)
	if j.arma != "":
		var f: Dictionary = Armas.FICHAS[j.arma]
		var y := abajo - 100.0 if j.coche else abajo
		if not j.coche:
			_texto(Vector2(der, y - 26), "%d" % j.cargadores[j.arma] + " / %d" % j.reserva[j.arma], 36, HUESO if j.cargadores[j.arma] > 0 else ROJO, 2, titular)
		else:
			_texto(Vector2(der, y + 12), "%d" % j.cargadores[j.arma], 26, HUESO, 2, titular)
		if not j.coche:
			_texto(Vector2(der, y + 2), f.nombre.to_upper() + ("     MOLOTOV x%d" % j.molotovs if j.molotovs > 0 else ""), 20, NARANJA, 2)
		_dibuja_blanco(j)
		_dibuja_mira(s / 2, j, f)
	if j.cerca:
		_texto(Vector2(s.x / 2, s.y * 0.66), ("" if Juego.tactil else "[E]  ") + j.cerca.texto, 28, NARANJA, 1)
	for i in _avisos.size():
		_texto(Vector2(s.x - 44, 150 + i * 30), _avisos[i][0], 23, Color(HUESO, clampf(_avisos[i][1], 0, 1)), 2)
	if Juego.tactil:
		_dibuja_tactil(s, j)


## Esquinas y vida del enemigo que sigue la mira
func _dibuja_blanco(j: Jugador) -> void:
	if j.fijado == null or not is_instance_valid(j.fijado) or Juego.camara == null or Juego.camara.is_position_behind(j.fijado.global_position):
		return
	var alto := 1.85 if j.fijado is Personaje else 1.7
	var a := Juego.camara.unproject_position(j.fijado.global_position + Vector3.UP * alto)
	var b := Juego.camara.unproject_position(j.fijado.global_position)
	var h := maxf(b.y - a.y, 26.0) * 0.5 + 6.0
	var w := h * 0.55
	var c := (a + b) / 2
	var q := minf(w * 0.6, 16.0)
	for x: float in [-1.0, 1.0]:
		for y: float in [-1.0, 1.0]:
			var p := c + Vector2(x * w, y * h)
			lienzo.draw_polyline(PackedVector2Array([p - Vector2(x * q, 0), p, p - Vector2(0, y * q)]), Color(ROJO.lightened(0.15), 0.95), 3.0)
	if j.fijado.has_method("punto_debil"):
		var r := Juego.camara.unproject_position(j.fijado.punto_debil())
		lienzo.draw_arc(r, 13.0 + 3.0 * sin(Juego.reloj * 9.0), 0, TAU, 24, NARANJA, 3.0)
	if "vida" in j.fijado and "vida_maxima" in j.fijado:
		_barra(c + Vector2(-26, -h - 14), Vector2(52, 5), j.fijado.vida / j.fijado.vida_maxima, ROJO.lightened(0.15))


func _dibuja_mira(c: Vector2, j: Jugador, f: Dictionary) -> void:
	var r: float = 7.0 + f.dispersion * (2.0 if Input.is_action_pressed("apuntar") else 4.5)
	for d in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
		lienzo.draw_line(c + d * (r - 1), c + d * (r + 10), Color(0, 0, 0, 0.5), 4.0)
		lienzo.draw_line(c + d * r, c + d * (r + 9), HUESO, 2.0)
	lienzo.draw_circle(c, 1.8, HUESO)
	if _acierto > 0.0:
		for a in 4:
			var d := Vector2.from_angle(PI / 4 + a * PI / 2)
			lienzo.draw_line(c + d * 8, c + d * 19, Color(ROJO.lightened(0.2), _acierto), 3.0)
	var q := j.recargando()
	if q > 0.0:
		lienzo.draw_arc(c, 30, -PI / 2, -PI / 2 + TAU * q, 32, NARANJA, 4.0)


func _dibuja_marca(s: Vector2, j: Jugador) -> void:
	if marca == Vector3.INF or Juego.camara == null:
		return
	var cam := Juego.camara
	var p := cam.unproject_position(marca)
	if not p.is_finite():
		return
	var c := s / 2
	if cam.is_position_behind(marca):
		p = c - (p - c)
		p = c + (p - c).normalized() * s.length()
	var caja := Rect2(Vector2(80, 120), s - Vector2(160, 300))
	var dentro := caja.has_point(p)
	if not dentro:
		var d := p - c
		var k := minf(absf((caja.size.x / 2) / (d.x if absf(d.x) > 0.01 else 0.01)), absf((caja.size.y / 2) / (d.y if absf(d.y) > 0.01 else 0.01)))
		p = caja.get_center() + d * k
		p = p.clamp(caja.position, caja.end)
	var lejos := j.global_position.distance_to(marca)
	if lejos < 2.5 or j.fijado or (p.distance_to(c) < 70.0 and Input.is_action_pressed("apuntar")):
		return # que no tape la mira
	lienzo.draw_colored_polygon(PackedVector2Array([p + Vector2(0, 12), p + Vector2(-10, -2), p + Vector2(0, -16), p + Vector2(10, -2)]), NOCHE)
	lienzo.draw_colored_polygon(PackedVector2Array([p + Vector2(0, 8), p + Vector2(-7, -2), p + Vector2(0, -12), p + Vector2(7, -2)]), NARANJA)
	_texto(p + Vector2(0, 34), "%d m" % lejos, 20, HUESO, 1)


func _dibuja_voz(s: Vector2) -> void:
	var quien: String = _voz.quien
	var w := minf(s.x - 80, 760) if not Juego.tactil else minf(s.x - 560, 640)
	var cara := "lider" if quien == "Grinyolo" and Juego.punto >= 40 else quien.to_lower()
	var x := 116.0 if _retratos.has(cara) else 22.0
	# La caja crece con el texto: ninguna frase se corta
	var alto := maxf(104.0, 50.0 + letra.get_multiline_string_size(_voz.texto, HORIZONTAL_ALIGNMENT_LEFT, w - x - 20, 25).y)
	var o := Vector2((s.x - w) / 2, 102 if Juego.tactil else s.y - 30 - alto)
	if Juego.control == false:
		o.y = s.y - 66 - alto
	lienzo.draw_rect(Rect2(o, Vector2(w, alto)), Color(NOCHE, 0.84))
	lienzo.draw_rect(Rect2(o, Vector2(4, alto)), NARANJA)
	if _retratos.has(cara):
		var t: Texture2D = _retratos[cara]
		var k := t.get_size()
		var l := minf(k.x, k.y * 0.9)
		lienzo.draw_texture_rect_region(t, Rect2(o + Vector2(12, 8), Vector2(88, 88)), Rect2((k.x - l) / 2, 0, l, l))
	lienzo.draw_string(letra, o + Vector2(x, 28), quien.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, NARANJA)
	lienzo.draw_multiline_string(letra, o + Vector2(x, 56), _voz.texto, HORIZONTAL_ALIGNMENT_LEFT, w - x - 20, 25, -1, HUESO)


# ---------- Táctil ----------
func _botones(s: Vector2, j: Jugador) -> Array:
	var l := []
	if j.coche:
		l = [["adelante", Vector2(s.x - 105, s.y - 130), 68, "GAS"], ["atras", Vector2(s.x - 255, s.y - 85), 52, "FRENO"], ["disparar", Vector2(s.x - 240, s.y - 225), 56, "FUEGO"], ["rodar", Vector2(s.x - 95, s.y - 275), 42, "MANO"]]
		if j.coche.deja_bajar and absf(j.coche.velocidad) < 4.0:
			l.append(["usar", Vector2(s.x - 215, s.y - 335), 40, "BAJAR"])
	else:
		if j.arma != "":
			l = [["disparar", Vector2(s.x - 130, s.y - 150), 66, "FUEGO"], ["apuntar", Vector2(s.x - 285, s.y - 95), 46, "MIRA"], ["recargar", Vector2(s.x - 270, s.y - 215), 38, "CARGAR"]]
			if j.cargadores.size() > 1:
				l.append(["cambiar", Vector2(s.x - 180, s.y - 295), 38, "ARMA"])
			if j.molotovs > 0:
				l.append(["molotov", Vector2(s.x - 70, s.y - 285), 40, "MOLOTOV"])
		l.append(["rodar", Vector2(s.x - 395, s.y - 75), 38, "RODAR"])
		if j.cerca:
			l.append(["usar", Vector2(s.x / 2, s.y * 0.72 + 30), 48, "USAR"])
	l.append(["pausa", Vector2(s.x - 60, 52), 30, "II"])
	return l


func _dibuja_tactil(s: Vector2, j: Jugador) -> void:
	for b in _botones(s, j):
		var a: bool = b[0] in _dedos.values() or (b[0] == "apuntar" and Input.is_action_pressed("apuntar"))
		lienzo.draw_circle(b[1], b[2], Color(NARANJA if a else NOCHE, 0.55 if a else 0.42))
		lienzo.draw_arc(b[1], b[2], 0, TAU, 40, Color(NARANJA if b[0] in ["disparar", "usar", "adelante"] else HUESO, 0.8), 2.5, true)
		_texto(b[1] + Vector2(0, 7), b[3], 19 if b[2] > 36 else 17, HUESO, 1)
	var c := _centro if "palanca" in _dedos.values() else Vector2(165, s.y - 165)
	lienzo.draw_circle(c, 88, Color(NOCHE, 0.3))
	lienzo.draw_arc(c, 88, 0, TAU, 48, Color(HUESO, 0.5), 2.5, true)
	lienzo.draw_circle(c + _palanca * 66, 36, Color(NARANJA, 0.65))


func _input(e: InputEvent) -> void:
	if e.is_action_pressed("pausa") and Juego.control and not get_tree().paused:
		pausa()
		get_viewport().set_input_as_handled()
		return
	if not _voz.is_empty() and not Juego.control and _menu == null and (e is InputEventScreenTouch or e is InputEventKey or e is InputEventMouseButton) and e.is_pressed() and not e.is_echo():
		if not (e is InputEventMouseButton and e.device == InputEvent.DEVICE_ID_EMULATION):
			calla()
		return
	var j := Juego.jugador as Jugador
	if e is InputEventScreenTouch:
		if not e.pressed:
			_suelta(e.index)
		elif Juego.control and j and _menu == null:
			_donde[e.index] = e.position
			var s := lienzo.size
			for b in _botones(s, j):
				if b[1].distance_to(e.position) < b[2] + 10:
					if b[0] == "pausa":
						pausa()
						return
					_dedos[e.index] = b[0]
					if b[0] == "apuntar" and Input.is_action_pressed("apuntar"):
						Input.action_release("apuntar")
					else:
						Input.action_press(b[0])
					return
			if e.position.x < s.x * 0.42:
				# Si se perdió el aviso de soltar el dedo anterior, este toma la palanca
				for k in _dedos.keys():
					if _dedos[k] == "palanca":
						_dedos.erase(k)
				_dedos[e.index] = "palanca"
				_centro = e.position.clamp(Vector2(100, 200), Vector2(s.x, s.y - 100))
				_mueve_palanca(e.position)
			else:
				_dedos[e.index] = "mirada"
	elif e is InputEventScreenDrag and _dedos.has(e.index) and Juego.control and j:
		match _dedos[e.index]:
			"palanca":
				_mueve_palanca(e.position)
			"mirada", "disparar", "apuntar":
				# Cada dedo lleva su propia cuenta: algunos navegadores mezclan los recorridos
				var rel: Vector2 = e.position - _donde.get(e.index, e.position)
				if rel.length() < 160.0:
					j.arrastra(rel)
		_donde[e.index] = e.position


func _mueve_palanca(p: Vector2) -> void:
	_palanca = ((p - _centro) / 80.0).limit_length(1.0)
	var coche: bool = Juego.jugador.coche != null
	for q in [["izquierda", -_palanca.x], ["derecha", _palanca.x], ["adelante", -_palanca.y], ["atras", _palanca.y]]:
		if coche and q[0] in ["adelante", "atras"]:
			continue
		if q[1] > 0.08:
			Input.action_press(q[0], q[1])
		else:
			Input.action_release(q[0])


func _suelta(i: int) -> void:
	if not _dedos.has(i):
		return
	var que: String = _dedos[i]
	_dedos.erase(i)
	if que == "palanca":
		_palanca = Vector2.ZERO
		for a in ["izquierda", "derecha"]:
			Input.action_release(a)
		if Juego.jugador and not Juego.jugador.coche:
			Input.action_release("adelante")
			Input.action_release("atras")
	elif que != "mirada" and que != "apuntar":
		Input.action_release(que)


func suelta_todo() -> void:
	for i in _dedos.keys():
		_suelta(i)
	_dedos.clear()


# ---------- Menús ----------
func _pagina(fondo: float) -> VBoxContainer:
	quita_menu()
	suelta_todo()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_menu = ColorRect.new()
	_menu.color = Color(NOCHE, fondo)
	_menu.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_menu)
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 90
	v.offset_right = -90
	v.offset_top = 40
	v.offset_bottom = -40
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 12)
	_menu.add_child(v)
	return v


func _rotulo(v: Control, t: String, tam: int, c := HUESO, f: Font = null) -> Label:
	var l := Label.new()
	l.text = t
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_override("font", f if f else letra)
	l.add_theme_font_size_override("font_size", tam)
	l.add_theme_color_override("font_color", c)
	v.add_child(l)
	return l


func _boton(v: Control, t: String, hace: Callable) -> Button:
	var b := Button.new()
	b.text = t
	b.custom_minimum_size = Vector2(340, 52)
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_override("font", letra)
	b.add_theme_font_size_override("font_size", 28)
	for q in [["normal", Color(NOCHE, 0.75), HUESO], ["hover", NARANJA, NOCHE], ["pressed", ROJO, HUESO], ["focus", Color(1, 1, 1, 0), HUESO]]:
		var e := StyleBoxFlat.new()
		e.bg_color = q[1]
		e.content_margin_left = 22
		e.border_width_left = 4
		e.border_color = NARANJA
		if q[0] == "focus":
			e.draw_center = false
			e.set_border_width_all(2)
		b.add_theme_stylebox_override(q[0], e)
	b.add_theme_color_override("font_color", HUESO)
	b.add_theme_color_override("font_hover_color", NOCHE)
	b.pressed.connect(func() -> void:
		Juego.suena_plano("coger")
		hace.call())
	v.add_child(b)
	if v.find_children("*", "Button", false, false).size() == 1:
		b.grab_focus.call_deferred()
	return b


## Botón que va pasando por las opciones de un ajuste y lo guarda
func _ajuste(v: Control, titulo: String, clave: String, opciones: Array) -> void:
	var pon := func(b: Button) -> void:
		for o in opciones:
			if is_equal_approx(o[1], Juego.lee(clave, 1.0)):
				b.text = "%s: %s" % [titulo, o[0]]
	var b: Button
	b = _boton(v, titulo, func() -> void:
		var i := 0
		for k in opciones.size():
			if is_equal_approx(opciones[k][1], Juego.lee(clave, 1.0)):
				i = k
		Juego.guarda(clave, opciones[(i + 1) % opciones.size()][1])
		pon.call(v.get_node("aj_" + clave)))
	b.name = "aj_" + clave
	pon.call(b)


func quita_menu() -> void:
	if _menu:
		_menu.queue_free()
		_menu = null


func portada(empieza: Callable, sigue: Callable) -> void:
	var v := _pagina(0.28)
	_rotulo(v, "CENIZA ROJA", 104, NARANJA, titular)
	_rotulo(v, "Riotinto, once años después del Último Día", 28)
	var hueco := Control.new()
	hueco.custom_minimum_size.y = 40
	v.add_child(hueco)
	if Juego.lee("punto", -1) >= 0:
		_boton(v, "Continuar", sigue)
	_boton(v, "Nueva partida", empieza)
	_boton(v, "Elegir misión", func() -> void: _misiones(func() -> void: portada(empieza, sigue)))
	_boton(v, "Controles", func() -> void: _controles(func() -> void: portada(empieza, sigue)))


func _misiones(vuelve: Callable) -> void:
	var v := _pagina(0.75)
	_rotulo(v, "MISIONES", 54, NARANJA, titular)
	for q in [["Presentación: el tren del Tinto", 9], ["Prólogo: el Último Día", 10], ["1. Las llaves del infierno", 0], ["2. Lo que quedó abajo", 20], ["3. El último tren", 30], ["4. El hombre del lago", 40], ["Carretera libre", 3]]:
		_boton(v, q[0], func() -> void:
			Juego.guarda("punto", q[1])
			Juego.mision.reintenta())
	_boton(v, "Volver", vuelve)


func _controles(vuelve: Callable) -> void:
	var v := _pagina(0.88)
	_rotulo(v, "CONTROLES", 54, NARANJA, titular)
	if Juego.tactil:
		_rotulo(v, "Palanca izquierda: andar. Empújala a fondo para correr.\nArrastra por la derecha: mirar. También mientras disparas.\nFUEGO y MIRA siguen solos al enemigo que tengas cerca de la mira; arrastra hacia otro para cambiar.\nRODAR esquiva las balas. En Pausa puedes cambiar la sensibilidad y la ayuda.\nEn coche: la palanca gira, GAS y FRENO aparte, FUEGO apunta solo al coche que tengas delante de la mira.", 26)
	else:
		_rotulo(v, "WASD: moverse o conducir      Ratón: mirar\nClic izquierdo: disparar      Clic derecho: apuntar\nMayús: correr      Espacio: rodar o freno de mano\nR: recargar      Q o rueda: cambiar de arma      G: molotov\nE: usar, subir y bajar del coche      Esc: pausa\nTambién funciona con mando.", 26)
	_boton(v, "Volver", vuelve)


func pausa() -> void:
	if get_tree().paused:
		return
	get_tree().paused = true
	var v := _pagina(0.75)
	_rotulo(v, "PAUSA", 64, NARANJA, titular)
	_rotulo(v, objetivo, 26)
	_boton(v, "Seguir", func() -> void:
		quita_menu()
		get_tree().paused = false
		Juego.manda(true))
	_boton(v, "Controles", func() -> void: _controles(func() -> void:
		get_tree().paused = false
		pausa()))
	_ajuste(v, "Sensibilidad", "sensibilidad", [["baja", 0.65], ["media", 1.0], ["alta", 1.5]])
	_ajuste(v, "Ayuda de puntería", "ayuda", [["no", 0.0], ["suave", 0.5], ["completa", 1.0]])
	_boton(v, "Volver al último punto", func() -> void: Juego.mision.reintenta())
	_boton(v, "Salir a la portada", func() -> void: Juego.mision.portada())


func muerte(motivo: String) -> void:
	var v := _pagina(0.62)
	_rotulo(v, "HAS CAÍDO", 80, ROJO, titular)
	_rotulo(v, motivo, 28)
	_boton(v, "Reintentar", func() -> void: Juego.mision.reintenta())
	_boton(v, "Salir a la portada", func() -> void: Juego.mision.portada())


func victoria(lineas: Array, sigue: Callable, titulo := "Las llaves del infierno", desde := 0) -> void:
	var v := _pagina(0.7)
	_rotulo(v, "MISIÓN CUMPLIDA", 70, NARANJA, titular)
	_rotulo(v, titulo, 30)
	for l in lineas:
		_rotulo(v, l, 26)
	var sigue_a: Array = {0: ["Lo que quedó abajo", 20], 20: ["El último tren", 30], 30: ["El hombre del lago", 40]}.get(desde, [])
	if sigue_a:
		_boton(v, "Siguiente misión: " + sigue_a[0], func() -> void:
			Juego.guarda("punto", sigue_a[1])
			Juego.mision.reintenta())
	_boton(v, "Salir a la carretera", sigue)
	_boton(v, "Repetir la misión", func() -> void:
		Juego.guarda("punto", desde)
		Juego.mision.reintenta())


## Texto de historia a pantalla completa
func cartela(t: String) -> void:
	var v := _pagina(1.0)
	var l := _rotulo(v, t, 34)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.modulate.a = 0.0
	var p := _rotulo(v, "Toca para seguir" if Juego.tactil else "Pulsa para seguir", 20, NARANJA)
	p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var tw := create_tween()
	tw.tween_property(l, "modulate:a", 1.0, 0.7)
	var espera := {"ya": false}
	_menu.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed:
			espera.ya = true)
	var t0 := Time.get_ticks_msec()
	await get_tree().process_frame
	while not espera.ya and Time.get_ticks_msec() - t0 < 11000:
		await get_tree().process_frame
		if Input.is_action_just_pressed("ui_accept"):
			break
