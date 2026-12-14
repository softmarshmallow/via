// The far water mesh carries depth-dependent opacity at each vertex.
shader_type spatial;
render_mode blend_mix, cull_disabled;

uniform sampler2D loaded : filter_nearest, repeat_disable;
uniform vec4 colour : source_color;

void fragment() {
	if (texelFetch(loaded, ivec2(floor(UV)), 0).r > 0.5) {
		discard;
	}
	ALBEDO = colour.rgb;
	ALPHA = COLOR.a;
	ROUGHNESS = 0.25;
	SPECULAR = 0.3;
}
