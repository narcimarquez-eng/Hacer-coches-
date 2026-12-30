class_name Civil
extends Vecino
## Vecino que corre hasta donde se le diga.

signal llega
var meta := Vector3.INF
var _atasco := 0.0


func _physics_process(delta: float) -> void:
	velocity.y = -0.5 if is_on_floor() else velocity.y - 19.0 * delta
	var q := Vector3.ZERO
	if meta != Vector3.INF:
		var d := meta - global_position
		d.y = 0
		if d.length() < 1.3:
			meta = Vector3.INF
			estado("Idle_Talking")
			llega.emit()
		else:
			q = d.normalized()
			if _atasco > 0.3:
				q = q.rotated(Vector3.UP, 1.2)
			rotation.y = lerp_angle(rotation.y, atan2(q.x, q.z), 1.0 - exp(-9.0 * delta))
	velocity.x = q.x * 5.4
	velocity.z = q.z * 5.4
	var antes := global_position
	move_and_slide()
	if q != Vector3.ZERO:
		_atasco = clampf(_atasco + (delta if global_position.distance_to(antes) < 2.0 * delta else -delta * 0.7), 0.0, 0.8)
	anima(delta, false)


func corre(donde: Vector3) -> void:
	meta = donde
	collision_layer = 0 # que nadie tapone la entrada
	estado("normal")
