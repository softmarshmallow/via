extends RefCounted
## Optional native evidence from the same MultiMeshes as the player sees.
const OWNERS := ["plots#spice_0/shops/","plots#spice_1/shops/","plots#spice_2/shops/",
	"plots#copper_1/","abbey/minster/","abbey/campanile/","bourse/","salt/"]


static func dump(kit, folder: String) -> void:
	var out := FileAccess.open(folder.path_join("draw.bin"),FileAccess.WRITE)
	var cache := {}
	var count := 0
	for batch in kit.cells.size():
		var cell: Array = kit.cells[batch]
		var mm: MultiMesh = cell[1]
		for slot in cell[2].size():
			var id: String = cell[2][slot]
			if not OWNERS.any(func(prefix): return id.begins_with(prefix)):
				continue
			if not cache.has(mm.mesh):
				cache[mm.mesh] = mm.mesh.get_faces()
			var points: PackedVector3Array = mm.get_instance_transform(slot) * cache[mm.mesh]
			out.store_pascal_string(id)
			out.store_32(batch)
			out.store_32(slot)
			out.store_32(points.size())
			count += 1
			out.store_buffer(points.to_byte_array())
	out.close()
	print("PASS native records ",count)


static func sweep(port, cam: Camera3D, folder: String) -> void:
	# Small lateral dolly with a fixed target. Include the return to the same pose.
	for key in ["counter","shutters","rose","pier","work"]:
		var p: Array = port.SHOTS[key]
		cam.fov = p[6]
		var start := Vector3(p[0],2+p[2],-p[1])
		var target := Vector3(p[3],2+p[5],-p[4])
		var side := (target-start).cross(Vector3.UP).normalized()
		for frame in 49:
			cam.position = start + side * (1.0 - absf(frame-24)/12.0) * .69
			cam.look_at(target)
			await port.get_tree().process_frame
			RenderingServer.force_draw(false)
			var image: Image = port.get_viewport().get_texture().get_image()
			if image.save_png(folder.path_join("%s_%02d.png" % [key,frame])) != OK:
				push_error("Failed to save sweep")
				port.get_tree().quit(1)
				return
		print("PASS sweep ",key)

