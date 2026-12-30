class_name Vecino
extends Personaje
var quien := "soledad"


func _ready() -> void:
	collision_layer = Juego.CAPA_MUNDO
	collision_mask = Juego.CAPA_MUNDO | Juego.CAPA_VEHICULO
	add_to_group("vecino")
	monta(quien)
	estado("Idle_Talking")
