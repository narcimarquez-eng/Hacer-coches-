extends Node
## ¿Se hunden los coches? Distancia del punto más bajo de cada rueda al asfalto que se ve, y al suelo de choque.
func _ready() -> void:
	var m := Mundo.new()
	Juego.mundo = m
	add_child(m)
	var peor := 0.0
	var alza := 0.0
	for i in range(4, m.ruta.size() - 6):
		if i >= m.puente[0] - 1 and i <= m.puente[1] + 1:
			continue
		for x in [-4.0, -2.0, 0.0, 2.0, 4.0]:
			var r := m.rumbo(i)
			var p: Vector3 = m.ruta[i] + Vector3(-r.z, 0, r.x) * x
			var asfalto := maxf(m.ruta[i].y, m.altura(p.x, p.z)) + 0.05
			alza = maxf(alza, asfalto - m.altura(p.x, p.z))
	print("asfalto por encima del suelo de choque: hasta %.2f m" % alza)
	for q in ["ceniza_z", "buggy", "todoterreno", "camion"]:
		for i in [40, 200, 300]:
			var c: Coche = load("res://coches/%s/coche.tscn" % q).instantiate()
			c.usar_teclado = false
			c.collision_mask = 1
			c.collision_layer = 8
			m.add_child(c)
			var r := m.rumbo(i)
			c.global_transform = Transform3D(Basis(Vector3.UP, atan2(r.x, r.z)), m.ruta[i] + Vector3.UP * 0.6)
			await get_tree().create_timer(2.0).timeout
			var t := ""
			for w: VehicleWheel3D in c._ruedas:
				var g := w.global_position
				var golpe := Juego.rayo(g + Vector3.UP, g + Vector3.DOWN * 3, 1)
				t += " %.2f/%s" % [w.wheel_radius, "%.2f" % (g.y - golpe.position.y) if golpe else "-"]
			print(q, " ", i, " radio/altura del eje sobre el choque:", t, " y ruta ", "%.2f" % (m.ruta[i].y - m.altura(m.ruta[i].x, m.ruta[i].z)))
			c.free()
	get_tree().quit()
