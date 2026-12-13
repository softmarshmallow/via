shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
#include "palette.gdshaderinc"

uniform sampler2D leaf : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
varying vec3 pigment;

void vertex() {
	vec2 root = MODEL_MATRIX[3].xz;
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
