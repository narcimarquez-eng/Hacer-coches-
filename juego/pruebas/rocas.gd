extends Node3D
## Primeros planos de las rocas, a ras de suelo y desde arriba: godot --path . res://pruebas/rocas.tscn -- <carpeta>
func _ready() -> void:
	var dir: String = OS.get_cmdline_user_args()[0]
	Juego.mundo = Mundo.new()
	add_child(Juego.mundo)
	var m: Mundo = Juego.mundo
	var cam := Camera3D.new()
	cam.far = 900
	add_child(cam)
	cam.make_current()
	var hechas := {}
	for mm: MultiMeshInstance3D in m.find_children("*", "MultiMeshInstance3D", true, false):
		var malla := mm.multimesh.mesh
		var q := ""
		for n in ["cantil_a", "cantil_b", "roca_a", "roca_b", "roca_c"]:
			if malla == Juego.malla(n):
				q = n
		if q == "" and malla.get_aabb().size.y > 1.0 and malla.surface_get_material(0) == null and mm.material_override and "cull_mode" in mm.material_override and mm.material_override.cull_mode == BaseMaterial3D.CULL_DISABLED:
			q = "geolo"
		if q == "" or hechas.get(q, 0) >= 2:
			continue
		hechas[q] = hechas.get(q, 0) + 1
		var t := mm.global_transform * mm.multimesh.get_instance_transform(0)
		var c := t * malla.get_aabb().get_center()
		var r := (t.basis * malla.get_aabb().size).length() * 0.5
		for k in 2:
			var a: float = 2.3 * k + 0.6 * hechas[q]
			var o := c + Vector3(sin(a), 0, cos(a)) * r * 1.7
			o.y = m.altura(o.x, o.z) + (1.2 if k == 0 else r * 1.5)
			cam.look_at_from_position(o, c)
			for f in 3:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/p_%s_%d%d.png" % [dir, q, hechas[q], k])
	print("rocas ", hechas)
	get_tree().quit()
