class_name Personaje
extends CharacterBody3D
## Cuerpo común de jugador, enemigos y vecinos: modelo, animaciones, arma en la mano y daño. Mira hacia +Z.

signal muere(quien: Personaje)

const TREN_ALTO := ["Columna", "Pecho", "Cuello", "Cabeza", "Hombro_L", "Brazo_L", "Antebrazo_L", "Mano_L", "Dedos_L", "Puntas_L", "Pulgar_L", "Hombro_R", "Brazo_R", "Antebrazo_R", "Mano_R", "Dedos_R", "Puntas_R", "Pulgar_R"]
const BUCLES := ["Pistol_Aim_Neutral", "Idle", "Walk", "Jog_Fwd", "Sprint", "Pistol_Idle", "Driving", "Idle_Talking", "Sitting_Idle", "Idle_FoldArms", "Crouch_Idle"]

static var _biblioteca: AnimationLibrary
static var _agarre := Transform3D()

var vida := 100.0
var vida_maxima := 100.0
var muerto := false
var arma := ""
var modelo: Node3D
var esqueleto: Skeleton3D
var arbol: AnimationTree
var torsion: Torsion
var mano: BoneAttachment3D
var _malla_arma: MeshInstance3D
var _fogonazo: MeshInstance3D
var _apunta := 0.0
var _armado := 0.0
var _paso := 0.0
var _choque: CollisionShape3D
var _atras := false
var encara := false ## anda de lado o de espaldas sin dejar de mirar al frente


func monta(quien: String) -> void:
	modelo = load("res://personajes/%s.glb" % quien).instantiate()
	add_child(modelo)
	esqueleto = modelo.find_children("*", "Skeleton3D", true, false)[0]
	for m: MeshInstance3D in modelo.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var mat := m.mesh.surface_get_material(i) as BaseMaterial3D
			if mat and m.name.contains("Pelo"):
				mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				mat.alpha_scissor_threshold = 0.22
				mat.roughness = 1.0
				mat.metallic_specular = 0.15
				mat.albedo_color = Color(1.7, 1.7, 1.7)
				mat.cull_mode = BaseMaterial3D.CULL_DISABLED
				mat.vertex_color_use_as_albedo = true
	if _biblioteca == null:
		_prepara_biblioteca()
	var ap := AnimationPlayer.new()
	modelo.add_child(ap)
	ap.add_animation_library("", _biblioteca)
	_monta_arbol(ap)
	torsion = Torsion.new()
	esqueleto.add_child(torsion)
	mano = BoneAttachment3D.new()
	mano.bone_name = "Mano_R"
	esqueleto.add_child(mano)
	_malla_arma = MeshInstance3D.new()
	_malla_arma.transform = _agarre
	mano.add_child(_malla_arma)
	_fogonazo = MeshInstance3D.new()
	_fogonazo.mesh = Juego.malla("fogonazo")
	_fogonazo.visible = false
	_fogonazo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_malla_arma.add_child(_fogonazo)
	_choque = CollisionShape3D.new()
	var c := CapsuleShape3D.new()
	c.radius = 0.32
	c.height = 1.75
	_choque.shape = c
	_choque.position.y = 0.88
	add_child(_choque)
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.4


func _prepara_biblioteca() -> void:
	var escena: Node = load("res://personajes/animaciones.glb").instantiate()
	var ap: AnimationPlayer = escena.find_children("*", "AnimationPlayer", true, false)[0]
	_biblioteca = ap.get_animation_library("")
	for n in BUCLES:
		_biblioteca.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	# Postura de la mano al apuntar: el arma se coloca para que ahí mire justo hacia delante
	var a := _biblioteca.get_animation("Pistol_Aim_Neutral")
	var global := {}
	for i in esqueleto.get_bone_count():
		var t := esqueleto.get_bone_rest(i)
		for p in a.get_track_count():
			if a.track_get_path(p).get_concatenated_subnames() == esqueleto.get_bone_name(i) and a.track_get_type(p) == Animation.TYPE_ROTATION_3D:
				t.basis = Basis(a.rotation_track_interpolate(p, 0.0))
		var padre := esqueleto.get_bone_parent(i)
		global[i] = global[padre] * t if padre >= 0 else t
	var m: Transform3D = global[esqueleto.find_bone("Mano_R")]
	var d: Transform3D = global[esqueleto.find_bone("Dedos_R")]
	var palma := m.origin.lerp(d.origin, 0.72) + Vector3(0.0, -0.005, 0.02)
	_agarre = m.affine_inverse() * Transform3D(Basis(), palma)
	escena.free()


func _anim(n: String) -> AnimationNodeAnimation:
	var a := AnimationNodeAnimation.new()
	a.animation = n
	return a


func _monta_arbol(ap: AnimationPlayer) -> void:
	var r := AnimationNodeBlendTree.new()
	var andar := AnimationNodeBlendSpace1D.new()
	andar.min_space = -4.0
	andar.max_space = 8.0
	andar.sync = true
	for q in [["Idle", 0.0], ["Walk", 1.5], ["Jog_Fwd", 4.2], ["Sprint", 7.0]]:
		andar.add_blend_point(_anim(q[0]), q[1], -1, q[0])
	r.add_node("andar", andar)
	r.add_node("ritmo", AnimationNodeTimeScale.new())
	r.connect_node("ritmo", 0, "andar")
	var antes := "ritmo"
	for q in [["armado", "Pistol_Idle"], ["apunta", "Pistol_Aim_Neutral"]]:
		r.add_node(q[0] + "_a", _anim(q[1]))
		antes = _mezcla(r, AnimationNodeBlend2.new(), q[0], antes, true)
	for q in [["tiro", "Pistol_Shoot", true], ["recarga", "Pistol_Reload", true], ["dolor", "Hit_Chest", true], ["lanza", "OverhandThrow", true], ["rueda", "Roll", false], ["usa", "Interact", false]]:
		r.add_node(q[0] + "_a", _anim(q[1]))
		var o := AnimationNodeOneShot.new()
		o.fadein_time = 0.04 if q[0] in ["tiro", "dolor"] else 0.12
		o.fadeout_time = 0.18
		antes = _mezcla(r, o, q[0], antes, q[2])
	var estado := AnimationNodeTransition.new()
	estado.xfade_time = 0.18
	estado.input_count = 7
	var otros := ["normal", "Death01", "Driving", "Idle_Talking", "Sitting_Idle", "Idle_FoldArms", "Crouch_Idle"]
	for i in otros.size():
		estado.set_input_name(i, otros[i])
	r.add_node("estado", estado)
	r.connect_node("estado", 0, antes)
	for i in range(1, otros.size()):
		r.add_node("e%d" % i, _anim(otros[i]))
		r.connect_node("estado", i, "e%d" % i)
	r.connect_node("output", 0, "estado")
	arbol = AnimationTree.new()
	arbol.tree_root = r
	modelo.add_child(arbol)
	arbol.anim_player = arbol.get_path_to(ap)
	arbol.root_node = arbol.get_path_to(modelo)
	arbol.active = true


func _mezcla(r: AnimationNodeBlendTree, nodo: AnimationNode, nombre: String, antes: String, alto: bool) -> String:
	if alto:
		nodo.filter_enabled = true
		for h: String in TREN_ALTO:
			nodo.set_filter_path(NodePath(str(modelo.get_path_to(esqueleto)) + ":" + h), true)
	r.add_node(nombre, nodo)
	r.connect_node(nombre, 0, antes)
	r.connect_node(nombre, 1, nombre + "_a")
	return nombre


func estado(cual: String) -> void:
	arbol.set("parameters/estado/transition_request", cual)


func gesto(cual: String) -> void:
	arbol.set("parameters/%s/request" % cual, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


func en_gesto(cual: String) -> bool:
	return arbol.get("parameters/%s/active" % cual)


## Mueve las piernas según la velocidad que lleva el cuerpo
func anima(delta: float, apuntando: bool, mira := 0.0) -> void:
	var v := Vector3(velocity.x, 0, velocity.z)
	var rapidez := v.length()
	var local := v * global_basis
	var atras := false
	var giro := 0.0
	if rapidez > 0.3 and (apuntando or encara or _apunta > 0.5):
		giro = atan2(local.x, local.z)
		_atras = absf(giro) > (1.75 if _atras else 2.05)
		if _atras:
			atras = true
			giro = wrapf(giro + PI, -PI, PI)
	torsion.piernas = lerp_angle(torsion.piernas, clampf(giro, -1.5, 1.5), 1.0 - exp(-12.0 * delta))
	var antes: float = arbol.get("parameters/andar/blend_position")
	arbol.set("parameters/andar/blend_position", lerpf(antes, rapidez, 1.0 - exp(-12.0 * delta)))
	arbol.set("parameters/ritmo/scale", -1.0 if atras else 1.0)
	_apunta = move_toward(_apunta, 1.0 if apuntando and arma != "" else 0.0, delta * 7.0)
	_armado = move_toward(_armado, 1.0 if arma != "" and rapidez < 5.6 else 0.0, delta * 5.0)
	arbol.set("parameters/apunta/blend_amount", _apunta)
	arbol.set("parameters/armado/blend_amount", _armado)
	torsion.fuerza = _apunta
	torsion.altura = lerpf(torsion.altura, mira, 1.0 - exp(-18.0 * delta))
	if is_on_floor() and rapidez > 0.8:
		_paso += rapidez * delta
		if _paso > (1.1 if rapidez < 3.0 else 1.55):
			_paso = 0.0
			Juego.suena("paso", global_position, -12.0 if self != Juego.jugador else -16.0)


func empuna(cual: String) -> void:
	arma = cual
	_malla_arma.mesh = Juego.malla(Armas.FICHAS[cual].malla) if cual != "" else null


func boca() -> Vector3:
	if arma == "":
		return global_position + Vector3.UP * 1.4
	return _malla_arma.global_transform * (Armas.FICHAS[arma].boca as Vector3)


func fogonazo() -> void:
	_fogonazo.position = Armas.FICHAS[arma].boca
	_fogonazo.rotation.z = randf() * TAU
	_fogonazo.scale = Vector3.ONE * (1.7 if arma == "escopeta" else randf_range(0.7, 1.1))
	_fogonazo.visible = true
	get_tree().create_timer(0.045, false).timeout.connect(func() -> void:
		if is_instance_valid(_fogonazo):
			_fogonazo.visible = false)
	gesto("tiro")


## Lanza las balas de un disparo desde un punto hacia otro. Devuelve si ha dado a alguien.
func dispara_a(desde: Vector3, meta: Vector3, capas: int, aumento := 1.0, dano_por := 1.0, sin: Array[RID] = []) -> bool:
	var f: Dictionary = Armas.FICHAS[arma]
	var dado := false
	var ignora: Array[RID] = [get_rid()]
	ignora.append_array(sin)
	for i in f.balas:
		var dir := (meta - desde).normalized()
		var lado := dir.cross(Vector3.UP).normalized()
		var a := randf() * TAU
		var r := deg_to_rad(f.dispersion * aumento) * sqrt(randf())
		dir = (dir + (lado * cos(a) + lado.cross(dir) * sin(a)) * tan(r)).normalized()
		var golpe := Juego.rayo(desde, desde + dir * f.alcance, capas, ignora)
		var fin: Vector3 = golpe.position if golpe else desde + dir * f.alcance
		if i % 3 == 0:
			Juego.estela(boca(), fin)
		if golpe:
			if i % 2 == 0:
				Juego.impacto(golpe)
			if golpe.collider.has_method("danar"):
				dado = true
				var cabeza: bool = golpe.collider is Personaje and golpe.position.y > golpe.collider.global_position.y + 1.52
				if golpe.collider.has_method("tocado"):
					golpe.collider.tocado(golpe.position)
				golpe.collider.danar(f.dano * dano_por * (2.4 if cabeza else 1.0), global_position, self)
	Juego.suena(f.sonido, boca(), 0.0)
	return dado


func danar(cuanto: float, _desde: Vector3, _quien: Node) -> void:
	if muerto:
		return
	vida -= cuanto
	if vida <= 0.0:
		vida = 0.0
		_cae()
	else:
		gesto("dolor")


func _cae() -> void:
	muerto = true
	estado("Death01")
	torsion.fuerza = 0.0
	torsion.piernas = 0.0
	_choque.set_deferred("disabled", true)
	remove_from_group("danable")
	muere.emit(self)
