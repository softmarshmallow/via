shader_type spatial;

uniform sampler2D moss_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool show_moss = true;
uniform bool tinted = false;
uniform vec3 tint_linear = vec3(1.0);

const float TILE_M = 0.094921875;
varying vec3 position_m;
varying vec3 receiver_normal;

// Same mineral noise as the wall example.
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

void vertex() {
	position_m = VERTEX;
	receiver_normal = NORMAL;
}

void fragment() {
	vec3 p = position_m;
	vec3 n = normalize(receiver_normal);
	vec3 dx = dFdx(p);
	vec3 dy = dFdy(p);
	float footprint = max(length(dx), length(dy));
	float fine = 1.0 - smoothstep(0.001, 0.004, footprint);
	float grain = mix(0.5, noise(p * 380.0), fine);
	float grit = mix(0.5, noise(p * 1350.0), 1.0 - smoothstep(0.0002, 0.0012, footprint));
	float chips = noise(p * 115.0);
	float pits = noise(p * 43.0);
	float veins = noise(p * vec3(5.0, 22.0, 5.0) + 1.8 * pits);
	float stain = noise(p * 5.0);
	vec3 stone = mix(vec3(0.085, 0.077, 0.065), vec3(0.30, 0.28, 0.25), stain);
	stone *= 0.08 + 0.30 * grit + 0.32 * veins + 0.37 * pits + 0.44 * chips + 0.36 * grain;
	stone *= mix(0.36, 1.0, smoothstep(0.0, 0.23, p.y));

	// UV carries the baked scalar fields, independent of scan projection.
	float edge = UV.x + 0.50 * (chips - 0.5) + 0.32 * (grain - 0.5);
	float moss = show_moss ? smoothstep(0.43, 0.57, edge) : 0.0;
	vec3 w = pow(abs(n), vec3(7.0));
	w /= dot(w, vec3(1.0));
	vec3 uvw = p / TILE_M;
	vec2 x = vec2(uvw.z, -uvw.y);
	vec2 y = uvw.xz;
	vec2 z = vec2(uvw.x, -uvw.y);
	vec3 pigment = w.x * texture(moss_color, x).rgb
		+ w.y * texture(moss_color, y).rgb + w.z * texture(moss_color, z).rgb;
	// Use the square root of pixel area on the surface to temper grazing-angle fade.
	float repeats = sqrt(length(cross(dx, dy))) / TILE_M;
	float texels = repeats * float(textureSize(moss_color, 0).x);
	float fade = max(smoothstep(14.0, 26.0, repeats * VIEWPORT_SIZE.x),
		smoothstep(8.0, 16.0, texels));
	float leaves = 1.0 - 0.75 * fade;
	pigment = mix(textureLod(moss_color, vec2(0.5), 16.0).rgb, pigment, leaves);
	if (tinted) {
		pigment *= tint_linear;
	} else {
		pigment = mix(vec3(dot(pigment, vec3(0.2126, 0.7152, 0.0722))), pigment, 0.72);
		pigment *= vec3(0.52, 0.65, 0.38);
	}
	pigment *= (0.45 + 0.77 * pits) * mix(0.34, 1.36, UV.y);
	ALBEDO = mix(stone, pigment, moss);
	ROUGHNESS = mix(0.87, 0.95, moss);

	// Each OpenGL green slope points against increasing image V.
	vec2 sx = texture(moss_normal, x).xy * 2.0 - 1.0;
	vec2 sy = texture(moss_normal, y).xy * 2.0 - 1.0;
	vec2 sz = texture(moss_normal, z).xy * 2.0 - 1.0;
	vec3 slope = w.x * vec3(0.0, sx.y, sx.x) + w.y * vec3(sy.x, 0.0, -sy.y)
		+ w.z * vec3(sz.x, sz.y, 0.0);
	slope -= dot(n, slope) * n;
	float height = mix(0.00032 * grit + 0.00068 * grain + 0.0017 * chips + 0.0028 * pits + 0.0008 * veins,
		0.0025 + (0.0028 + 0.002 * fade) * UV.y + 0.0014 * chips + 0.0020 * pits * fade, moss);
	vec3 a = cross(dy, n);
	vec3 b = cross(n, dx);
	float det = dot(dx, a);
	vec3 gradient = (dFdx(height) * a + dFdy(height) * b) * sign(det) / max(abs(det), 1e-10);
	NORMAL = normalize(mat3(VIEW_MATRIX) * (n - gradient + slope * leaves * moss * 0.78));
}
