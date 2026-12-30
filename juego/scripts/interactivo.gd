class_name Interactivo
extends Node3D
## Algo que se usa con la tecla E (o el botón Usar).

signal usado
var texto := ""
var activo := true


func _ready() -> void:
	add_to_group("interactivo")


func puede() -> bool:
	return activo


func usa() -> void:
	usado.emit()
