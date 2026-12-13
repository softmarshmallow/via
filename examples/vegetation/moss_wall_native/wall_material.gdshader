shader_type spatial;

uniform sampler2D coverage : filter_linear_mipmap, repeat_disable;
uniform sampler2D moss_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool show_patina = false;
uniform bool show_moss = true;
uniform bool use_moss_tint = false;
uniform vec3 moss_tint_linear = vec3(1.0);

uniform bool stone_receiver = true;
uniform vec3 mineral_color = vec3(0.07, 0.054, 0.036);
uniform float texture_frequency = 64.0;

varying vec3 wall_position;
varying vec3 wall_normal;

float hash(vec3 point) {
	point = fract(point * 0.3183099 + 0.17);
	point *= 17.0;
	return fract(point.x * point.y * point.z * (point.x + point.y + point.z));
}

float noise(vec3 point) {
	vec3 cell = floor(point);
	vec3 t = fract(point);
	t = t * t * (3.0 - 2.0 * t);
	vec2 along_x_bottom = mix(vec2(hash(cell), hash(cell + vec3(0, 0, 1))),
		vec2(hash(cell + vec3(1, 0, 0)), hash(cell + vec3(1, 0, 1))), t.x);
	vec2 along_x_top = mix(vec2(hash(cell + vec3(0, 1, 0)), hash(cell + vec3(0, 1, 1))),
		vec2(hash(cell + vec3(1, 1, 0)), hash(cell + vec3(1, 1, 1))), t.x);
	vec2 along_y = mix(along_x_bottom, along_x_top, t.y);
	return mix(along_y.x, along_y.y, t.z);
}

float inside(vec2 position, vec2 low, vec2 high) {
	vec2 bounds = step(low, position) * step(position, high);
	return bounds.x * bounds.y;
}

void vertex() {
	wall_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wall_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 p = wall_position;
	vec3 n = normalize(wall_normal);
	float horizontal = (p.x + 2.5) / 4.5;
	vec2 front_uv = vec2(horizontal, 1.0 - p.y / 2.7);
	// Match the padded course projection in prepare.py.
	vec2 course_uv = vec2(horizontal, (p.z + 0.025) / 0.185);
	vec4 front_sample = texture(coverage, front_uv);
	vec4 course_sample = texture(coverage, course_uv);
	float front_gate = step(0.48, n.z) * step(-0.045, p.z);
	float front = front_sample.r * front_gate;
	float course_gate = step(0.736, p.y) * step(p.y, 0.805);
	float course_surface = step(0.48, n.y) * course_gate
		* inside(course_uv, vec2(0.0), vec2(1.0));
	float course = course_sample.g * course_surface;
	float reserved = inside(p.xy, vec2(-0.385, 1.26), vec2(-0.065, 1.413));
	float opening = inside(p.xy, vec2(0.62, 0.79), vec2(1.35, 1.88));
	float moss = show_moss ? clamp(max(front, course), 0.0, 1.0) * (1.0 - max(reserved, opening)) : 0.0;

	vec3 dx = dFdx(p);
	vec3 dy = dFdy(p);
	float footprint = max(length(dx), length(dy));
	float grain_weight = 1.0 - smoothstep(0.002, 0.011, footprint);
	float grain = mix(0.5, noise(p * 128.0), grain_weight);
	float spall = noise(p * 45.0);
	float mottles = noise(p * 12.0);
	float strata = noise(p * vec3(16.0, 63.0, 16.0));
	vec3 stone = COLOR.rgb * (0.35 + 0.16 * mottles + 0.12 * spall + 0.17 * grain + 0.09 * strata);
	if (show_patina) {
		vec2 protected_margin = min(p.xy - vec2(-0.385, 1.26), vec2(-0.065, 1.413) - p.xy);
		float reserve = smoothstep(-0.030, 0.0, min(protected_margin.x, protected_margin.y));
		float runnel = noise(p * vec3(14.0, 1.8, 7.4));
		float iron = smoothstep(0.28, 0.81, runnel) * (1.0 - reserve);
		stone = mix(stone, mix(vec3(0.11, 0.033, 0.012), vec3(0.33, 0.118, 0.037), mottles), 0.72 * iron);
	}

	// Via's ashlar UVs unwrap the wall face and both lips at the scan's tile scale.
	vec2 duv_dx = dFdx(UV);
	vec2 duv_dy = dFdy(UV);
	vec2 scan_size = vec2(textureSize(moss_color, 0));
	float scan_footprint = max(length(duv_dx * scan_size), length(duv_dy * scan_size));
	// Estimate tile repeats per viewport width from local UV derivatives. This
	// keeps the fade at the same framing on displays with different pixel counts.
	// Also fade over one mip octave if a pixel covers many scan texels.
	float repeats_across_frame = max(length(duv_dx), length(duv_dy)) * VIEWPORT_SIZE.x;
	float repetition = smoothstep(18.0, 36.0, repeats_across_frame);
	float minification = smoothstep(8.0, 16.0, scan_footprint);
	float scan_weight = 1.0 - max(repetition, minification);
	// Keep a small amount of the already filtered leaves where the repeat recedes.
	float leaf_weight = mix(0.25, 1.0, scan_weight);
	float terminal_lod = ceil(log2(max(scan_size.x, scan_size.y)));
	vec3 mean_pigment = textureLod(moss_color, vec2(0.5), terminal_lod).rgb;
	vec3 pigment = mix(mean_pigment, texture(moss_color, UV).rgb, leaf_weight);

	// Each baked density is premultiplied by coverage in its own projection.
	// Undo that weighting after sampling so a soft edge does not darken the moss.
	float colony_density = (front_sample.b * front_gate + course_sample.a * course_surface)
		/ max(front + course, 0.00001);
	float colony_tone = mix(0.58, 1.42, colony_density);
	pigment *= mix(colony_tone, 1.0, scan_weight);
	if (use_moss_tint) {
		pigment *= moss_tint_linear * (0.68 + 0.39 * mottles);
	} else {
		pigment = mix(vec3(dot(pigment, vec3(0.2126, 0.7152, 0.0722))), pigment, 0.64);
		pigment *= vec3(0.53, 0.63, 0.41) * (0.68 + 0.39 * mottles);
	}
	ALBEDO = mix(stone, pigment, moss);
	ROUGHNESS = mix(0.91, 0.95, moss);

	// Reconstruct the scan frame from the unwrapped coordinates. The scan is
	// OpenGL +Y, so its green slope runs opposite Godot's image-space V.
	float uv_det = duv_dx.x * duv_dy.y - duv_dx.y * duv_dy.x;
	vec3 tangent = sign(uv_det) * (dx * duv_dy.y - dy * duv_dx.y);
	vec3 scan_up = sign(uv_det) * (dx * duv_dy.x - dy * duv_dx.x);
	vec2 slope = (texture(moss_normal, UV).xy * 2.0 - 1.0) * leaf_weight;
	vec3 scan_normal = n;
	if (dot(tangent, tangent) > 1e-20 && dot(scan_up, scan_up) > 1e-20) {
		tangent = normalize(tangent - n * dot(n, tangent));
		vec3 bitangent = cross(n, tangent);
		bitangent *= sign(dot(bitangent, scan_up));
		scan_normal = normalize(n + (tangent * slope.x + bitangent * slope.y) * 0.65);
	}

	// A sub-millimetre surface gradient adds relief to the ashlar without extra geometry.
	float height = (0.00080 * grain + 0.00096 * spall + 0.00030 * strata);
	vec3 dx_perp = cross(dy, n);
	vec3 dy_perp = cross(n, dx);
	float determinant = dot(dx, dx_perp);
	float inverse_determinant = sign(determinant) / max(abs(determinant), 0.0000000001);
	vec3 grain_normal = (dFdx(height) * dx_perp + dFdy(height) * dy_perp) * inverse_determinant;
	vec3 sand_normal = normalize(n - grain_normal);
	// A shallow relief lets directional light pick up the baked clumps where
	// the leaf normal recedes. Fade it at the edge of the moss coverage.
	float tissue_height = 0.0030 * colony_density * smoothstep(0.1, 0.7, moss);
	vec3 tissue_gradient = (dFdx(tissue_height) * dx_perp + dFdy(tissue_height) * dy_perp)
		* inverse_determinant;
	vec3 surface_normal = normalize(mix(sand_normal, scan_normal - tissue_gradient * (1.0 - scan_weight), moss));

	if (!stone_receiver) {
		float aggregate = noise(p * texture_frequency);
		float variation = noise(p * (texture_frequency * 0.09));
		ALBEDO = mineral_color * (0.57 + 0.55 * variation + 0.31 * aggregate);
		ROUGHNESS = 0.97;
		surface_normal = sand_normal;
	}
	NORMAL = normalize(mat3(VIEW_MATRIX) * surface_normal);
}
