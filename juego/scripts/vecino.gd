class_name Vecino
extends Personaje
var quien := "soledad"


func _ready() -> void:
	collision_layer = Juego.CAPA_MUNDO
	add_to_group("vecino")
	monta(quien)
	estado("Idle_Talking")
