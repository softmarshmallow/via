extends RefCounted

# Each lower tier retains a prefix of the same blades, widening their silhouettes.
static func build(variant: int, tier: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 8241 + variant
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count: int = [13, 8, 5][tier]
	var segments: int = [3, 2, 1][tier]
	for i in count:
		var angle := i * 2.4 + rng.randf_range(-0.5, 0.5)
		var out := Vector3(cos(angle), 0.0, sin(angle))
		var root := out * rng.randf_range(0.005, 0.087)
		var height := rng.randf_range(0.11, 0.31)
		var reach := rng.randf_range(0.04, 0.19)
		var width := rng.randf_range(0.006, 0.013) * (1.0 + tier * 0.56)
		var across := out.rotated(Vector3.UP, rng.randf_range(0.65, 2.48))
		var colour := Color(rng.randf_range(0.22, 0.90), rng.randf_range(0.0, 0.10), 0)
		if variant == 2 and i == 0:
			height = 0.41
			reach = 0.055
			width = 0.002
			colour.g = 0.58
			if tier < 2:
				var base := root + Vector3.UP * height + out * reach
				ribbon(surface, base, out, across, 0.061, 0.019, 0.0035, 3, Color(0.23, 0.94, 0))
				if tier == 0:
					for k in 6:
						var branch := base + Vector3.UP * (k * 0.007) + out * (k * 0.001)
						var axis := across if k % 2 == 0 else -across
						ribbon(surface, branch, axis, out, 0.022, 0.007, 0.002, 2, Color(0.34, 0.92, 0))
		ribbon(surface, root, out, across, height, reach, width, segments, colour)
	surface.index()
	return surface.commit()


static func ribbon(surface: SurfaceTool, root: Vector3, out: Vector3, across: Vector3,
		height: float, reach: float, width: float, segments: int, colour: Color) -> void:
	var previous := root
	var head := colour.g > 0.9
	var edge := across * width * (0.22 if head else 1.0)
	var v := 0.3 if head else 1.0
	surface.set_color(colour)
	surface.set_normal((Vector3.UP + out * 0.45).normalized())
	for j in range(1, segments + 1):
		var t := float(j) / segments
		var centre := root + out * reach * t * t + Vector3.UP * height * t * (1.35 - t * 0.35)
		var next_edge := across.rotated(Vector3.UP, t * 0.51) * width * (1.0 - t * t)
		var next_v := (1.0 - t) * (0.3 if head else 1.0)
		point(surface, previous - edge, 0, v)
		point(surface, previous + edge, 1, v)
		point(surface, centre - next_edge, 0.5 if j == segments else 0.0, next_v)
		if j < segments:
			point(surface, centre - next_edge, 0, next_v)
			point(surface, previous + edge, 1, v)
			point(surface, centre + next_edge, 1, next_v)
		previous = centre
		edge = next_edge
		v = next_v


static func point(surface: SurfaceTool, p: Vector3, u: float, v: float) -> void:
	surface.set_uv(Vector2(u, v))
	surface.add_vertex(p)
