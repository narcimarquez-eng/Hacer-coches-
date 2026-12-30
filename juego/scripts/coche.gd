class_name Coche
extends VehicleBody3D
## Vehículo exportado desde Parametric Car 3D Studio. Avanza hacia +Z.
## Teclado: flechas o WASD, y espacio para el freno de mano. Para mandarlo desde otro sitio
## (pantalla táctil, IA...) cambia "mando" y "freno_de_mano".

@export_group("Ficha")
@export var potencia_cv := 300.0
@export var velocidad_maxima := 220.0 ## km/h
@export var aceleracion := 7.0 ## m/s² al salir
@export_group("Conducción")
@export var giro_maximo := 0.55 ## radianes, en parado
@export var frenada := 9.0 ## m/s²
@export var agarre_en_curva := 8.0 ## m/s² laterales que se piden como mucho: más = curvas más cerradas
@export var usar_teclado := true
@export_group("Moto")
@export var es_moto := false
@export var eje_direccion := Vector3.UP
@export var radio_delantero := 0.3
@export var radio_trasero := 0.3

signal danado(cuanto: float)
signal revienta

var vida := 100.0
var vida_maxima := 100.0
var roto := false
var intacto := false ## aparcado y sin nadie: no le hacen daño
var mando := Vector2.ZERO ## x: giro (derecha +), y: gas (+) o freno y marcha atrás (-)
var freno_de_mano := false
var velocidad := 0.0 ## m/s hacia delante
var rotulo := "CENIZA Z" ## su nombre en pantalla
var asiento := Vector3(0.36, 0.1, -0.12)
var vista := Vector2(1.75, 6.4) ## alto y distancia de la cámara
var deja_bajar := true

var _ruedas: Array[VehicleWheel3D] = []
var _motrices := 0
var _pinzas := {}
var _pilotos: Array[BaseMaterial3D] = []
var _inclinacion := 0.0
var _batalla := 2.7
@onready var _modelo: Node3D = $Modelo


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	var ejes := []
	for hijo in get_children():
		if hijo is VehicleWheel3D:
			ejes.append(hijo.position.z)
			_ruedas.append(hijo)
			_motrices += int(hijo.use_as_traction)
			var pinza := _modelo.find_child("Pinza_" + str(hijo.name).trim_prefix("Rueda_"), true, false)
			if pinza:
				_pinzas[hijo] = pinza
	_batalla = maxf(1.0, ejes.max() - ejes.min())
	for malla: MeshInstance3D in _modelo.find_children("*", "MeshInstance3D", true, false):
		for i in malla.mesh.get_surface_count():
			var material := malla.mesh.surface_get_material(i)
			if material is BaseMaterial3D and malla.mesh.resource_path.contains("/camion/"):
				material.cull_mode = BaseMaterial3D.CULL_DISABLED # su cabina trae caras del revés
			if material is BaseMaterial3D and material.resource_name == "pilotos":
				var copia: BaseMaterial3D = material.duplicate()
				malla.set_surface_override_material(i, copia)
				_pilotos.append(copia)


func _physics_process(delta: float) -> void:
	velocidad = linear_velocity.dot(global_basis.z)
	var orden := mando
	var mano := freno_de_mano
	if usar_teclado:
		orden += Vector2(_tecla(KEY_RIGHT, KEY_D) - _tecla(KEY_LEFT, KEY_A), _tecla(KEY_UP, KEY_W) - _tecla(KEY_DOWN, KEY_S))
		mano = mano or Input.is_physical_key_pressed(KEY_SPACE)
	orden = orden.clamp(-Vector2.ONE, Vector2.ONE)

	# Cuanto más rápido, menos gira el volante: lo justo para no pedir más agarre del que hay
	var limite := atan(_batalla * agarre_en_curva / maxf(velocidad * velocidad, 1.0))
	var giro := -orden.x * minf(giro_maximo, limite)
	steering = move_toward(steering, giro, 2.2 * delta)

	# Al ir hacia delante, el gas negativo frena; casi parado, mete la marcha atrás
	var fuerza := 0.0
	var freno := 0.25 if is_zero_approx(orden.y) else 0.0
	if orden.y * velocidad < 0.0 and absf(velocidad) > 1.0:
		freno = frenada * absf(orden.y)
	elif not is_zero_approx(orden.y):
		var tope := velocidad_maxima / 3.6 if orden.y > 0.0 else 8.0
		var empuje := minf(aceleracion, potencia_cv * 735.5 * 0.9 / (mass * maxf(absf(velocidad), 3.0)))
		fuerza = orden.y * empuje * mass * (1.0 - pow(minf(absf(velocidad) / tope, 1.0), 6.0))
	if mano:
		fuerza = 0.0
		freno = frenada
	engine_force = fuerza / maxi(_motrices, 1)
	brake = freno * mass * delta / maxi(_ruedas.size(), 1)
	for material in _pilotos:
		material.emission_energy_multiplier = 4.0 if freno > 1.0 else 1.2


func _process(delta: float) -> void:
	# Las pinzas suben y giran con su rueda, pero no ruedan
	for rueda: VehicleWheel3D in _pinzas:
		var pinza: Node3D = _pinzas[rueda]
		pinza.position.y = rueda.position.y
		pinza.rotation.y = rueda.steering
	if es_moto:
		var lateral := velocidad * angular_velocity.dot(global_basis.y)
		_inclinacion = lerpf(_inclinacion, clampf(atan(lateral / 9.8), -0.75, 0.75), 1.0 - exp(-6.0 * delta))
		_modelo.rotation.z = -_inclinacion
		var direccion: Node3D = $Modelo/Direccion
		direccion.basis = Basis(eje_direccion.normalized(), steering * 0.6)
		$Modelo/Direccion/RuedaDelantera.rotate_x(velocidad / radio_delantero * delta)
		$Modelo/RuedaTrasera.rotate_x(velocidad / radio_trasero * delta)


func danar(cuanto: float, _desde: Vector3, _quien: Node) -> void:
	if intacto:
		return
	if roto:
		return
	vida -= cuanto
	danado.emit(cuanto)
	if vida <= 0.0:
		vida = 0.0
		roto = true
		revienta.emit()


## El punto del vehículo más próximo a otro: un tren es muy largo
func cerca(_p: Vector3) -> Vector3:
	return global_position


## Lo que no deben tocar las balas de quien va dentro
func propios() -> Array[RID]:
	return [get_rid()]


## Vuelve a poner el vehículo sobre las ruedas, mirando hacia donde miraba
func enderezar() -> void:
	var rumbo := global_basis.z
	global_transform = Transform3D(Basis(Vector3.UP, atan2(rumbo.x, rumbo.z)), global_position + Vector3.UP * 0.6)
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO


func _tecla(una: Key, otra: Key) -> float:
	return float(Input.is_physical_key_pressed(una) or Input.is_physical_key_pressed(otra))
