extends Node
## Imagen limpia de la portada, sin menú: cartel de la página web
func _ready() -> void:
	Juego.saltar_menu = false
	add_child(load("res://principal.tscn").instantiate())
	await get_tree().create_timer(1.5).timeout
	Juego.hud.visible = false
	for i in 5:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	get_tree().quit()
