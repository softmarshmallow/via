// Far ground and instances share the loaded-chunk mask within a stream.
shader_type spatial;

#include "res://addons/via_loader/linear.gdshaderinc"

uniform sampler2D loaded : filter_nearest, repeat_disable;
uniform float roughness;

void fragment() {
	if (texelFetch(loaded, ivec2(floor(UV)), 0).r > 0.5) {
		discard;
	}
	ALBEDO = albedo_from_linear(COLOR.rgb);
	ROUGHNESS = roughness;
}
