class_name Torsion
extends SkeletonModifier3D
## Sobre la animación: las piernas miran hacia donde se anda y la espalda sigue a la mira.

var piernas := 0.0 ## giro de la cadera respecto al cuerpo
var altura := 0.0 ## inclinación de la mira (arriba +)
var fuerza := 0.0


func _process_modification_with_delta(_delta: float) -> void:
	var e := get_skeleton()
	if e == null:
		return
	if absf(piernas) > 0.01:
		var c := e.find_bone("Caderas")
		e.set_bone_pose_rotation(c, Quaternion(Vector3.UP, piernas) * e.get_bone_pose_rotation(c))
		var p := e.find_bone("Columna")
		e.set_bone_pose_rotation(p, Quaternion(Vector3.UP, -piernas) * e.get_bone_pose_rotation(p))
	if fuerza > 0.01 and absf(altura) > 0.01:
		for h in ["Columna", "Pecho"]:
			var b := e.find_bone(h)
			e.set_bone_pose_rotation(b, Quaternion(Vector3.RIGHT, -altura * 0.5 * fuerza) * e.get_bone_pose_rotation(b))
