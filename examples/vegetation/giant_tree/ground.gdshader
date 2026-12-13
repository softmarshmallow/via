shader_type spatial;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
varying vec2 point;

void vertex() {
	point = VERTEX.xz;
	float distance_out = length(point);
	float folds = sin(point.x * 0.029 + 0.7 * cos(point.y * 0.017))
		+ cos(point.y * 0.04) * 0.45 + sin(dot(point, vec2(0.06, 0.03))) * 0.32;
	VERTEX.y += smoothstep(87.0, 265.0, distance_out) * (folds * 7.0 + 6.0);
}

void fragment() {
	float soil = texture(grain, point * 0.027).r;
	float grit = texture(grain, point * 0.38).r;
	float speckle = texture(grain, point * 2.7).r;
	float light = smoothstep(3.0, 38.0, length(point));
	ALBEDO = mix(vec3(0.022, 0.019, 0.013), vec3(0.038, 0.043, 0.025),
		smoothstep(0.24, 0.77, soil + grit * 0.25 - 0.13)) * (0.52 + grit * 0.35 + speckle * 0.48) * (0.45 + light * 0.55);
	NORMAL = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	if (dot(NORMAL, VIEW) < 0.0) {
		NORMAL *= -1.0;
	}
	ROUGHNESS = 1.0;
}
