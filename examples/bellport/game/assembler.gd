extends RefCounted
## Render small batches of repeated parts. Keep an identity for every body and draw index.
const COLOR := {
	"cut":["ddc5a2",0], "buff":["c2a47e",0], "chalk":["f3dfba",0], "soot":["735240",0],
	"brass":["c88938",9], "gunmetal":["586166",9], "oxide":["88352c",0],
	"indigo":["283353",0], "saffron":["cc7218",0], "canvas":["efd9ae",7],
	"ashlar":["ba9e7e",2], "sand":["f5d9a4",2], "travertine":["e5c7a2",2],
	"brick":["b56043",3], "mosaic":["e3bd77",4], "tile":["ca5733",5],
	"slate":["595462",5], "clay":["ac452c",0], "oak":["583426",6],
	"timber":["96603c",6], "gold":["f9b239",0], "orange":["ff7929",0],
	"cream":["ffedcc",0], "rose":["df9274",0], "peach":["f1b080",0],
	"lime":["ead9b9",0], "sienna":["c96f4a",0], "ochre":["e6a453",0],
	"ivory":["f9dfb0",0], "madder":["b42028",7], "red":["f1382a",7],
	"leaf":["61953b",8], "olive":["98af3a",8], "pine":["304e36",8],
	"navy":["244053",0], "rust":["833523",0], "sage":["72845d",0],
	"iron":["352f30",9], "glass":["283a46",9], "pool":["409eb3",9],
	"copper":["258c87",9], "soil":["52322b",0], "glow":["ffb953",10],
	"rock":["917564",0], "marl":["ab927b",0],
	"flagstone":["c5ad8b",1]
}
const PAINT := preload("res://pigment.gdshader")
const WATER := preload("res://tide.gdshader")
var members := {}
var parts := 0
var collisions := 0
var buckets := {}
var meshes := {}
var shapes := {}
# Keep trim at the tail of each existing material/stock cell. K then changes
# only the draw range. Identity, physics and overrides keep the same indices.
var cells := []
var faces := {}
var trim_batches := {}
var trim_count := 0
var finished := true
var appearance := ShaderMaterial.new()


func colour(key: String) -> Color:
	var c := Color(COLOR[key][0])
	c.a = COLOR[key][1]
	return c


func profile(points: Array) -> ArrayMesh:
	var mesh := SurfaceTool.new()
	mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
	var a := []
	var b := []
	for p in points:
		a.append(Vector3(p[0],p[1],.5))
		b.append(Vector3(p[0],p[1],-.5))
	for i in range(1, a.size()-1):
		for v in [a[0],a[i+1],a[i],b[0],b[i],b[i+1]]:
			mesh.add_vertex(v)
	for i in a.size():
		var j := (i+1)%a.size()
		for v in [a[i],a[j],b[i],b[i],a[j],b[j]]:
			mesh.add_vertex(v)
	mesh.generate_normals()
	return mesh.commit()


func stock(shape: String, profiles: Dictionary) -> Mesh:
	if meshes.has(shape):
		return meshes[shape]
	var mesh
	match shape:
		"round","spire","pyramid","nut":
			mesh = CylinderMesh.new()
			mesh.height = 1
			mesh.radial_segments = {"round":20,"spire":12,"pyramid":4,"nut":6}[shape]
			# Straight sides need no intermediate horizontal loop.
			mesh.rings = 0
			mesh.bottom_radius = .5
			mesh.top_radius = .5 if shape in ["round","nut"] else .01
		"fruit":
			mesh = SphereMesh.new()
			mesh.radial_segments = 8
			mesh.rings = 4
		"gable":
			mesh = PrismMesh.new()
			mesh.size = Vector3.ONE
		"block":
			mesh = BoxMesh.new()
		_:
			mesh = profile(profiles[shape])
	meshes[shape] = mesh
	return mesh


func placement(row: Array) -> Transform3D:
	var axes := Basis(Vector3.UP,deg_to_rad(row[8])) * Basis(Vector3.RIGHT,deg_to_rad(row[9])) * Basis(Vector3.BACK,deg_to_rad(row[10]))
	return Transform3D(axes,Vector3(row[2],row[4],-row[3]))


func show_detail(enable: bool) -> void:
	finished = enable
	for mm: MultiMesh in trim_batches:
		mm.visible_instance_count = -1 if enable else trim_batches[mm]


func build(root: Node3D, data: Dictionary, overrides: Dictionary) -> void:
	appearance.shader = PAINT
	var paving := ShaderMaterial.new()
	paving.shader = PAINT
	paving.set_shader_parameter("street",true)
	paving.set_shader_parameter("ways", ImageTexture.create_from_image(root.get_meta("fields").road))
	var water := ShaderMaterial.new()
	water.shader = WATER
	water.set_shader_parameter("still","--views" in OS.get_cmdline_user_args())
	for item in root.find_children("*","MeshInstance3D",true,false):
		if item.has_meta("via_points"):
			wire(item)
	for item in root.find_children("ground","MeshInstance3D",true,false):
		item.material_override = paving
	for item in root.find_children("water","MeshInstance3D",true,false):
		item.material_override = water
	# The playable sound stops at the southern edge. Continue the water to the horizon
	# only for the sky view. There is no walkable geometry outside the Via surface.
	var sea := MeshInstance3D.new()
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(1400,480)
	sea.mesh = sheet
	sea.position = Vector3(0,0,360)
	sea.material_override = water
	sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(sea)
	var masonry := Node3D.new()
	masonry.name = "Parts"
	root.add_child(masonry)
	for group: String in data.groups:
		var body: StaticBody3D
		for key: String in data.groups[group]:
			var row: Array = data.groups[group][key]
			var id := group+"/"+key
			var xf := placement(row)
			var origin := xf.origin
			var size := Vector3(row[5],row[7],row[6])
			if row[11]:
				if not body:
					body = StaticBody3D.new()
					body.set_meta("owner_id",group)
					masonry.add_child(body)
				var collider := CollisionShape3D.new()
				if not shapes.has(size):
					var box := BoxShape3D.new()
					box.size = size
					shapes[size] = box
				collider.shape = shapes[size]
				collider.transform = xf
				collider.set_meta("member",id)
				body.add_child(collider)
				collisions += 1
			parts += 1
			if row[1] == "proxy":
				continue
			var region := Vector2i(floori(origin.x/32.),floori(origin.z/32.))
			var batch := "%s_%d_%d" % [row[0],region.x,region.y]
			if not buckets.has(batch):
				buckets[batch]=[row[0],[],[]]
			var material: String = overrides.get(id,row[1])
			var layer := 2 if "/finish/" in id else 1
			buckets[batch][layer].append([id,xf.scaled_local(size),colour(material)])
	for batch in buckets:
		var rows: Array = buckets[batch][1]
		var mm := MultiMesh.new()
		var detail: Array = buckets[batch][2]
		if not detail.is_empty():
			trim_batches[mm] = rows.size()
			trim_count += detail.size()
			rows.append_array(detail)
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = stock(buckets[batch][0],data.profiles)
		mm.instance_count = rows.size()
		var ids := PackedStringArray()
		var stock_bounds := mm.mesh.get_aabb()
		var extent := AABB()
		for j in rows.size():
			mm.set_instance_transform(j,rows[j][1])
			mm.set_instance_custom_data(j,rows[j][2])
			ids.append(rows[j][0])
			var xf: Transform3D = rows[j][1]
			var box: AABB = xf * stock_bounds
			extent = box if j==0 else extent.merge(box)
			members[rows[j][0]] = [mm,j,rows[j][2],xf,box]
		cells.append([extent,mm,ids])
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.name = batch
		node.material_override = appearance
		node.set_meta("members",ids)
		masonry.add_child(node)
	print("Draw batches ",buckets.size()," visible parts ",members.size()," trim ",trim_count)
	buckets.clear()
	for row in data.signs:
		var label := Label3D.new()
		label.text = row[0]
		label.font_size = 60
		label.pixel_size = row[5]/48.
		label.outline_size = 1
		label.modulate = Color(COLOR[row[6]][0])
		label.position = Vector3(row[1],row[3],-row[2])
		label.rotation.y = deg_to_rad(row[4])
		masonry.add_child(label)
	for row in data.lamps:
		var light := OmniLight3D.new()
		light.light_color = Color("ffae57")
		light.position = Vector3(row[0],row[2],-row[1])
		light.omni_range = row[3]
		light.light_energy = row[4]
		masonry.add_child(light)
	print("Assembly ",parts," parts, ",collisions," shapes, ",meshes.size()," stocks")


# Keep the reader's endpoints and midpoint. Give the overhead line a visible jacket.
# Full resident kit, independent of frustum, occlusion, lights and passes.
func inventory() -> Dictionary:
	var counts := {}
	var by_shape := {}
	var total := 0
	var trim := 0
	for key: String in meshes:
		var mesh: Mesh = meshes[key]
		counts[mesh] = [mesh.get_faces().size()/3, "profile" if key.begins_with("section") else key]
	for cell in cells:
		var mm: MultiMesh = cell[1]
		var triangles: int = counts[mm.mesh][0]
		var key: String = counts[mm.mesh][1]
		var n := triangles * mm.instance_count
		by_shape[key] = by_shape.get(key,0) + n
		total += n
		trim += triangles * (mm.instance_count - int(trim_batches.get(mm,mm.instance_count)))
	return {"members":parts,"drawn":members.size(),"shapes":collisions,"stocks":meshes.size(),
		"batches":cells.size(),"triangles":total,"by_shape":by_shape,"trim":trim_count,"trim_triangles":trim}


# Debug selection works in the same named instances as the renderer.
# Narrow a ray by batch, then member, then faces of the common stock.
func pick(start: Vector3, end: Vector3) -> String:
	var best := ""
	for cell in cells:
		if cell[0].intersects_segment(start,end)==null:
			continue
		var mm: MultiMesh = cell[1]
		var count := mm.visible_instance_count
		for i in (mm.instance_count if count<0 else count):
			var id: String = cell[2][i]
			var slot: Array = members[id]
			if slot[4].intersects_segment(start,end)==null:
				continue
			var xf: Transform3D = slot[3]
			var inv := xf.affine_inverse()
			var a := inv * start
			var b := inv * end
			if not faces.has(mm.mesh):
				faces[mm.mesh] = mm.mesh.get_faces()
			var tris: PackedVector3Array = faces[mm.mesh]
			for j in range(0,tris.size(),3):
				var hit = Geometry3D.segment_intersects_triangle(a,b,tris[j],tris[j+1],tris[j+2])
				if hit!=null:
					var point: Vector3 = xf * hit
					if point.distance_squared_to(start)<end.distance_squared_to(start):
						best = id
						end = point
	return best


func wire(item: MeshInstance3D) -> void:
	var p: PackedVector3Array = item.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	if p.size()!=3:
		return
	var cable := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("342934")
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	cable.surface_begin(Mesh.PRIMITIVE_TRIANGLES,mat)
	var a := p[0]
	var dip := p[1]-(p[0]+p[2])*.5
	var side := Vector3.UP.cross(p[2]-p[0]).normalized()*.031
	for i in range(1,13):
		var t := i/12.
		var b := p[0].lerp(p[2],t)+4*t*(1-t)*dip
		for axis in [side,Vector3.UP*.032]:
			for v in [a+axis,a-axis,b+axis,b+axis,a-axis,b-axis]:
				cable.surface_add_vertex(v)
		a = b
	cable.surface_end()
	item.mesh = cable
