class_name Tren
extends Coche
## La locomotora 14 como vehículo del jugador: gas y freno, y la vía manda. Lleva los coches enganchados.

const LARGO := 26.0
var r: Rio
var marcha := 0.0
var _antes := 0.0
var _vagones: Array[AnimatableBody3D] = []


func _init() -> void:
	var m := Node3D.new()
	m.name = "Modelo"
	add_child(m)


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
	freeze = true
	mass = 30000.0
	collision_layer = Juego.CAPA_VEHICULO
	collision_mask = 0
	usar_teclado = false
	vida_maxima = 300.0
	vida = vida_maxima
	rotulo = "LOCOMOTORA 14"
	asiento = Vector3(0.42, 1.22, -2.62)
	vista = Vector2(3.5, 10.5)
	deja_bajar = false
	velocidad_maxima = 30.0 # km/h
	_forma(self, Vector3(2.3, 3.2, 7.8), Vector3(0, 1.62, 0))
	marcha = r.marcha
	_antes = marcha
	for c in r.coches:
		var b := AnimatableBody3D.new()
		b.sync_to_physics = false
		b.collision_layer = Juego.CAPA_VEHICULO
		b.collision_mask = 0
		_forma(b, Vector3(2.3, 3.1, 8.6), Vector3(0, 1.57, 0))
		r.add_child(b)
		_vagones.append(b)
	r.conduce = self
	_coloca()
	reset_physics_interpolation()


## Parado tapa la vista y las balas como una pared más
func aparca(si: bool) -> void:
	intacto = si
	collision_layer = Juego.CAPA_VEHICULO | (Juego.CAPA_MUNDO if si else 0)
	for b in _vagones:
		b.collision_layer = collision_layer


func _forma(donde: Node3D, tam: Vector3, centro: Vector3) -> void:
	var c := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = tam
	c.shape = b
	c.position = centro
	donde.add_child(c)


func _coloca() -> void:
	r._apoya(self, marcha - 4.1, 1.45)
	for i in _vagones.size():
		r._apoya(_vagones[i], marcha - 13.0 - i * 9.0, 2.75)


func _physics_process(delta: float) -> void:
	_antes = marcha
	var a := -0.12
	if roto or freno_de_mano:
		a = -3.2
	elif mando.y > 0.0:
		a = 1.5 * mando.y * (1.0 - pow(velocidad * 3.6 / velocidad_maxima, 3.0))
	elif mando.y < 0.0:
		a = 2.6 * mando.y
	velocidad = maxf(0.0, velocidad + a * delta)
	marcha = minf(marcha + velocidad * delta, r.largo_via() - 6.0)
	_coloca()
	# En el puente la cámara sube por encima de las vigas
	var lejos := absf(marcha - 4.0 - (r.largo_via() - 338.0))
	vista = Vector2(lerpf(7.6, 3.7, smoothstep(26.0, 52.0, lejos)), lerpf(12.5, 10.5, smoothstep(26.0, 52.0, lejos)))


func _process(_delta: float) -> void:
	pass


func entre(k: float) -> float:
	return lerpf(_antes, marcha, k)


func cerca(p: Vector3) -> Vector3:
	var a := r.en_via(marcha - LARGO)
	var b := r.en_via(marcha - 0.6)
	var medio := r.en_via(marcha - LARGO * 0.5)
	var q := Geometry3D.get_closest_point_to_segment(p, a, medio)
	var w := Geometry3D.get_closest_point_to_segment(p, medio, b)
	return q if p.distance_squared_to(q) < p.distance_squared_to(w) else w


func propios() -> Array[RID]:
	var l: Array[RID] = [get_rid()]
	for b in _vagones:
		l.append(b.get_rid())
	return l
