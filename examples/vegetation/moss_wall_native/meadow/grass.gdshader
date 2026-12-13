shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
#include "palette.gdshaderinc"

uniform sampler2D leaf : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float breeze_seconds = -1.0;
varying vec3 pigment;

void vertex() {
	vec2 root = MODEL_MATRIX[3].xz;
	if (breeze_seconds >= 0.0) {
		float t = breeze_seconds;
		float swell = sin(dot(root, vec2(2.7, -1.9)) - 2.9 * t);
		float flick = sin(dot(root, vec2(6.2, 5.4)) - 4.4 * t + 3.0 * INSTANCE_CUSTOM.r);
		vec3 bend = vec3(0.19 + 0.14 * swell + 0.045 * flick, 0.0, 0.052 * flick);
		VERTEX += (bend * mat3(MODEL_MATRIX)) * VERTEX.y * VERTEX.y * 1.85;
	}
	float patch_value = textureLod(fields, field_uv(root), 0.0).g;
	vec3 green = grass_tint(patch_value);
	vec3 straw = vec3(0.69, 0.48, 0.15);
	pigment = mix(green, straw, COLOR.g) * (0.50 + COLOR.r) * INSTANCE_CUSTOM.r;
	pigment *= 0.17 + 1.18 * pow(1.0 - UV.y, 0.75);
}

void fragment() {
	float fibre = texture(leaf, UV).r;
	ALBEDO = pigment * (0.30 + 0.96 * fibre);
	// Keep illumination continuous across the two sides of each bent ribbon.
	vec3 up = FRONT_FACING ? NORMAL : -NORMAL;
	vec3 fold = normalize(cross(up, mat3(VIEW_MATRIX) * vec3(1.0, 0.0, 0.0)));
	NORMAL = normalize(up + (UV.x - 0.5) * fold * 0.58);
	ROUGHNESS = 1.0;
}
