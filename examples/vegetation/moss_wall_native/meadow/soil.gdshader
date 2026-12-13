shader_type spatial;
#include "palette.gdshaderinc"
varying vec3 world;

float hash(vec2 p) {
	vec3 h = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	h += dot(h, h.yzx + 33.33);
	return fract((h.x + h.y) * h.z);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
		mix(hash(i + vec2(0, 1)), hash(i + vec2(1)), f.x), f.y);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	vec3 f = texture(fields, field_uv(p)).rgb;
	float clods = value_noise(7.0 * p);
	float grit = value_noise(49.0 * p);
	float dust = value_noise(201.0 * p);
	float rough = 0.41 * clods + 0.34 * grit + 0.25 * dust;
	float track = smoothstep(0.18, 0.80, f.b + 0.82 * (rough - 0.5));
	vec3 turf = grass_tint(f.g) * mix(0.29, 0.66, f.r);
	vec3 earth = mix(vec3(0.105, 0.062, 0.032), vec3(0.54, 0.366, 0.188), rough);
	ALBEDO = mix(turf, earth, track) * (0.39 + rough * 1.16);
	ROUGHNESS = 1.0;
	vec3 dx = dFdx(world);
	vec3 dy = dFdy(world);
	vec3 n = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
	vec3 a = cross(dy, n);
	vec3 b = cross(n, dx);
	float det = dot(dx, a);
	float height = 0.013 * clods + 0.004 * grit + 0.0013 * dust;
	vec3 slope = dFdx(height) * a + dFdy(height) * b;
	NORMAL = normalize(mat3(VIEW_MATRIX) * (n - slope * sign(det) / max(abs(det), 1e-10)));
}
