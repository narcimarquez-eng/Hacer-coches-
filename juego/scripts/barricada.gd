class_name Barricada
extends StaticBody3D
## Traviesas y barriles cruzados en la vía. A tiros revienta; si la embiste el tren, revienta debajo.

var vida := 90.0
var vida_maxima := 90.0
var muerto := false
var metros := 0.0


static func crea(r: Rio, s: float) -> Barricada:
	var b := Barricada.new()
	b.metros = s
	r.add_child(b)
	b.global_transform = r.sobre_via(s)
	return b


func _ready() -> void:
	collision_layer = Juego.CAPA_ENEMIGO
	add_to_group("enemigo")
	add_to_group("danable")
	for q in [["barrera", Vector3(-0.9, 0.1, 0), 0.15], ["barrera", Vector3(0.9, 0.1, 0.1), -0.2], ["barril_explosivo", Vector3(-0.5, 0.1, -0.7), 0.0], ["barril_explosivo", Vector3(0.25, 0.1, -0.8), 0.0], ["barril_explosivo", Vector3(-0.1, 0.1, 0.8), 0.0], ["kit_carga", Vector3(0, 0.95, 0), 0.3]]:
		var m := MeshInstance3D.new()
		m.mesh = Juego.malla(q[0])
		m.position = q[1]
		m.rotation.y = q[2]
		add_child(m)
	var c := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = Vector3(3.6, 1.5, 1.9)
	c.shape = b
	c.position.y = 0.75
	add_child(c)
	Juego.particulas(global_position + Vector3.UP * 1.6, 8, 0.9, Color(1, 0.6, 0.2, 0.8), 0.5, 1.6, {"una": false, "golpe": 0.0, "brilla": true, "gravedad": Vector3(0, 2, 0), "hasta": Color(0.7, 0.1, 0)}).reparent(self)


func danar(cuanto: float, _desde: Vector3, _quien: Node) -> void:
	if muerto:
		return
	vida -= cuanto
	if vida <= 0.0:
		revienta(0.0)


func revienta(dano: float) -> void:
	muerto = true
	remove_from_group("enemigo")
	remove_from_group("danable")
	Juego.explosion(global_position + Vector3.UP * 0.8, 7.0, dano)
	queue_free()
