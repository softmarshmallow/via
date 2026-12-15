extends RefCounted
## Export a local sample of the bound assembly. The same crop applies to every owner.
var regions: Array[AABB] = []
var stream: FileAccess
var count := 0


func write_faces(id: String, kind: int, xf: Transform3D, mesh: Mesh) -> void:
	var box := xf * mesh.get_aabb()
	if not regions.any(func(r): return r.intersects(box)):
		return
	var points: PackedVector3Array = xf * mesh.get_faces()
	stream.store_pascal_string(id)
	stream.store_32(kind)
	stream.store_32(points.size())
	stream.store_buffer(points.to_byte_array())
	count += 1


func dump(port, path: String) -> void:
	stream = FileAccess.open(path, FileAccess.WRITE)
	if "--crop" in port.args:
		# ENU millimetres. Keep every owner's members in the requested area.
		var q: Array = JSON.parse_string(port.args[port.args.find("--crop")+1])
		var lo := Vector3(q[0],q[2],-q[4])*.001
		var hi := Vector3(q[3],q[5],-q[1])*.001
		regions.append(AABB(lo,hi-lo))
	for band in port.data.descent.uses.values():
		var a := Vector3(band.a[0],band.a[2],-band.a[1]) * .001
		var b := Vector3(band.b[0],band.b[2],-band.b[1]) * .001
		var box := AABB(a,Vector3.ZERO).expand(b)
		box.size.y += band.height*.001
		regions.append(box.grow(band.width*.0005 + .6))
	var parts: Node3D = port.world.get_node("Parts")
	var headless := DisplayServer.get_name()=="headless"
	for node in parts.get_children():
		if node is MultiMeshInstance3D:
			var mm: MultiMesh = node.multimesh
			var ids: PackedStringArray = node.get_meta("members")
			for slot in ids.size():
				if mm.visible_instance_count >= 0 and slot >= mm.visible_instance_count:
					continue
				var xf: Transform3D = port.kit.members[ids[slot]][3] if headless else mm.get_instance_transform(slot)
				write_faces(ids[slot],0,node.global_transform*xf,mm.mesh)
		elif node is StaticBody3D:
			for item in node.get_children():
				if not item is CollisionShape3D or item.disabled:
					continue
				if not item.shape is BoxShape3D:
					push_error("Unmeasured collider "+str(item.get_meta("member")))
					return
				var mesh := BoxMesh.new()
				mesh.size = item.shape.size
				write_faces(item.get_meta("member"),1,item.global_transform,mesh)
	stream.close()
	print("PASS bound ",count," pre-upload=" if headless else " display=",path)
