class_name Civil
extends Vecino
## Vecino que corre hasta donde se le diga.

signal llega
var meta := Vector3.INF
var _atasco := 0.0
var rapidez := 5.4
var cojea := false
var _t := 0.0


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
	_t += delta
	var v := rapidez * (0.45 + 0.75 * absf(sin(_t * 4.6)) if cojea else 1.0)
	if cojea: # carga el peso en la pierna buena
		modelo.rotation.z = 0.07 * sin(_t * 9.2) if q != Vector3.ZERO else 0.0
	velocity.x = q.x * v
	velocity.z = q.z * v
	var antes := global_position
	move_and_slide()
	if q != Vector3.ZERO:
		_atasco = clampf(_atasco + (delta if global_position.distance_to(antes) < minf(2.0, rapidez * 0.2) * delta else -delta * 0.7), 0.0, 0.8)
	anima(delta, false)


func corre(donde: Vector3) -> void:
	meta = donde
	collision_layer = 0 # que nadie tapone la entrada
	estado("normal")
