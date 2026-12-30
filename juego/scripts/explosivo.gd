class_name Explosivo
extends StaticBody3D
## Barril rojo: revienta a tiros.

var vida := 30.0


func _ready() -> void:
	collision_layer = Juego.CAPA_MUNDO
	add_to_group("danable")
	var m := MeshInstance3D.new()
	m.mesh = Juego.malla("barril_explosivo")
	m.visibility_range_end = 220.0
	add_child(m)
	var c := CollisionShape3D.new()
	var f := CylinderShape3D.new()
	f.radius = 0.3
	f.height = 0.92
	c.shape = f
	c.position.y = 0.46
	add_child(c)


func danar(cuanto: float, _desde: Vector3, _quien: Node) -> void:
	if vida <= 0.0:
		return
	vida -= cuanto
	if vida <= 0.0:
		remove_from_group("danable")
		await get_tree().create_timer(0.1, false).timeout
		Juego.explosion(global_position + Vector3.UP * 0.5, 6.5, 110.0)
		queue_free()
