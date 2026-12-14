extends MeshInstance3D
## The exposed top belongs to finish.gd. The fixed apron has no top or wall-facing skin.

const Finish := preload("res://finish.gd")
const COLORS := {"sand": Color("e9bb77"), "lagoon": Color("267b81"), "ember": Color("bc4928")}
var owners := []


func _ready() -> void:
	rebuild(Finish.PANELS)


func surface(target: ArrayMesh, name_key: String, color: Color, points: PackedVector3Array,
		normals: PackedVector3Array, ids: Array) -> void:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	target.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	target.surface_set_material(owners.size(), material)
	target.surface_set_name(owners.size(), name_key)
	owners.append(ids)


func rebuild(rows: Array) -> void:
	var target := ArrayMesh.new()
	owners.clear()
	for finish in COLORS:
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var ids := []
		for row in rows:
			if row[1] != finish:
				continue
			var a := Vector3(row[2], 0, -row[3]) / 64.0
			var c := Vector3(row[4], 0, -row[5]) / 64.0
			var b := Vector3(c.x, 0, a.z)
			var d := Vector3(a.x, 0, c.z)
			# Godot uses clockwise fronts. Keep the owner of each triangle across batching.
			points.append_array(PackedVector3Array([a, c, b, a, d, c]))
			for i in 6:
				normals.append(Vector3.UP)
			ids.append_array([row[0], row[0]])
		if not points.is_empty():
			surface(target, finish, COLORS[finish], points, normals, ids)
	# Four outside faces of a wall-mounted sill. This part never changes with the finish.
	var a := Vector3.ZERO
	var b := Vector3(1.25, 0, 0)
	var c := Vector3(1.25, 0, -0.5)
	var d := Vector3(0, 0, -0.5)
	var drop := Vector3.DOWN * 0.125
	var rim := PackedVector3Array()
	var normals := PackedVector3Array()
	for quad in [[b, a, a + drop, b + drop], [c, b, b + drop, c + drop],
			[a, d, d + drop, a + drop], [a + drop, d + drop, c + drop, b + drop]]:
		var normal: Vector3 = (quad[1] - quad[0]).cross(quad[2] - quad[0]).normalized()
		for i in [0, 2, 1, 0, 3, 2]:
			rim.append(quad[i])
			normals.append(normal)
	var ids := []
	ids.resize(8)
	ids.fill("rim")
	surface(target, "apron", Color("b47b4b"), rim, normals, ids)
	mesh = target
