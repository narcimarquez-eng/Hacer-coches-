class_name Molotov
extends Node3D
var velocidad := Vector3.ZERO


func _ready() -> void:
	var m := MeshInstance3D.new()
	m.mesh = Juego.malla("arma_molotov")
	add_child(m)
	var p := Juego.particulas(global_position, 10, 0.35, Color(1, 0.6, 0.2), 0.25, 0.8, {"una": false, "golpe": 0.0, "brilla": true})
	p.reparent(self)
	p.position = Vector3.UP * 0.2


func _physics_process(delta: float) -> void:
	velocidad.y -= 13.0 * delta
	var va := global_position + velocidad * delta
	rotate_object_local(Vector3.RIGHT, 9.0 * delta)
	var golpe := Juego.rayo(global_position, va, Juego.CAPA_MUNDO | Juego.CAPA_ENEMIGO | Juego.CAPA_VEHICULO)
	if golpe or va.y < -20:
		Juego.explosion(golpe.position + Vector3.UP * 0.3 if golpe else va, 5.5, 85.0, Juego.jugador)
		set_physics_process(false)
		queue_free()
	global_position = va
