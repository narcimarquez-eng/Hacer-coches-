class_name Recogible
extends Node3D
## Cosas del suelo que se cogen al pasar: armas, balas, botiquines...

signal cogido
var que := ""
var _t := 0.0
var _m: MeshInstance3D


static func crea(cosa: String, donde: Vector3) -> Recogible:
	var r := Recogible.new()
	r.que = cosa
	Juego.mundo.add_child(r)
	r.global_position = Vector3(donde.x, maxf(Juego.mundo.altura(donde.x, donde.z), donde.y - 0.3), donde.z)
	return r


func _ready() -> void:
	_m = MeshInstance3D.new()
	_m.mesh = Juego.malla(que if que.begins_with("arma_") else ("caja_municion" if que.begins_with("balas_") else ("arma_molotov" if que == "molotov" else que)))
	_m.scale = Vector3.ONE * (1.7 if que.begins_with("arma_") else (0.6 if que.begins_with("balas_") else 1.2))
	add_child(_m)
	var anillo := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = 0.42
	t.outer_radius = 0.47
	t.rings = 24
	t.ring_segments = 4
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1, 0.72, 0.25)
	t.material = mat
	anillo.mesh = t
	anillo.position.y = 0.05
	add_child(anillo)


func _process(delta: float) -> void:
	_t += delta
	_m.position.y = (0.55 if que.begins_with("arma_") or que == "molotov" else 0.2) + sin(_t * 2.4) * 0.05
	_m.rotation.y += delta * 1.4
	var j := Juego.jugador
	if j == null or j.muerto or j.coche or j.global_position.distance_to(global_position) > 1.4:
		return
	if que.begins_with("arma_"):
		var a := que.trim_prefix("arma_")
		j.da_arma(a, Armas.FICHAS[a].cargador * (3 if a != "escopeta" else 6))
	elif que.begins_with("balas_"):
		var a := que.trim_prefix("balas_")
		if not j.cargadores.has(a):
			a = j.arma if j.arma != "" else "pistola"
		if not j.cargadores.has(a):
			return
		j.reserva[a] += Armas.FICHAS[a].cargador
		Juego.hud.aviso("+%d balas" % Armas.FICHAS[a].cargador)
	elif que == "botiquin":
		if j.vida >= j.vida_maxima:
			return
		j.cura(50.0)
		Juego.hud.aviso("Botiquín: +50 de vida")
	elif que == "molotov":
		j.molotovs += 2
		Juego.hud.aviso("+2 cócteles molotov")
	Juego.suena_plano("coger")
	cogido.emit()
	queue_free()
