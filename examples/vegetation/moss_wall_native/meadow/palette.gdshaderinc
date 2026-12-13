// The field is data. Both surfaces sample the same linear green channel in metres.
uniform sampler2D fields : filter_linear, repeat_disable;
uniform bool macro_enabled = true;

vec3 grass_tint(float patch) {
	float t = macro_enabled ? smoothstep(0.12, 0.88, patch) : 0.5;
	return mix(vec3(0.046, 0.120, 0.042), vec3(0.325, 0.422, 0.088), t);
}

vec2 field_uv(vec2 p) {
	return ((p + 16.0) * 8.0 + 0.5) / 257.0;
}
