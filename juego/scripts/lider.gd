class_name Lider
extends Enemigo
## Grinyolo, once años después. Las placas del satélite paran las balas: hay que darle en la rodillera.

signal dobla(veces: int) ## hinca la rodilla al perder cada tercio
signal vencido
var manda := false ## mientras no baja del trono no pelea ni se le puede herir
var veces := 0
var _en_rodilla := false
var _de_rodillas := false
var _hueso := -1


func _init() -> void:
	tipo = "lider"


func _ready() -> void:
	super()
	scale = Vector3.ONE * 1.1
	remove_from_group("enemigo")
	remove_from_group("danable")
	set_physics_process(false)
	_malla_arma.visible = false
	_hueso = esqueleto.find_bone("Pierna_R")


func punto_debil() -> Vector3:
	return esqueleto.global_transform * esqueleto.get_bone_global_pose(_hueso).origin


func baja_del_trono() -> void:
	manda = true
	add_to_group("enemigo")
	add_to_group("danable")
	set_physics_process(true)
	despierta()


func _physics_process(delta: float) -> void:
	super(delta)
	modelo.rotation.z = 0.06 * sin(_t * 8.0) if Vector2(velocity.x, velocity.z).length() > 0.6 else 0.0


func tocado(donde: Vector3) -> void:
	_en_rodilla = donde.distance_to(punto_debil()) < 0.42


func danar(cuanto: float, _desde: Vector3, quien: Node) -> void:
	var rodilla := _en_rodilla
	_en_rodilla = false
	if muerto or not manda or _de_rodillas or quien is Enemigo:
		return
	vida -= cuanto * (1.0 if rodilla else 0.22)
	if vida <= 0.0:
		vida = 1.0
		muerto = true
		remove_from_group("enemigo")
		remove_from_group("danable")
		_hinca()
		vencido.emit()
	elif vida < vida_maxima * (1.0 - (veces + 1) / 3.0):
		veces += 1
		dobla.emit(veces)
		_hinca()
		await get_tree().create_timer(3.4, false).timeout
		if not muerto:
			_de_rodillas = false
			estado("normal")
			set_physics_process(true)


func _hinca() -> void:
	_de_rodillas = true
	velocity = Vector3.ZERO
	set_physics_process(false)
	torsion.fuerza = 0.0
	estado("Crouch_Idle")
	Juego.suena("chapa", global_position, 4.0, 1.4)
	Juego.particulas(punto_debil(), 18, 0.6, Color(1, 0.8, 0.35), 0.12, 5.0, {"brilla": true})
