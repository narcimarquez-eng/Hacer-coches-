shader_type spatial;
render_mode diffuse_burley, specular_disabled;
uniform sampler2D grava : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D suelo : source_color, filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float g = texture(grava, mundo.xz * 0.3).r;
	float m = texture(suelo, mundo.xz * 0.03).r;
	float grieta = texture(suelo, mundo.xz * 0.11).g;
	vec3 asf = vec3(0.135, 0.12, 0.115) * (0.65 + g * 0.8);
	asf *= mix(0.55, 1.0, smoothstep(0.16, 0.3, grieta));
	float x = abs(UV.x - 0.5) * 2.0;
	float raya = step(abs(UV.x - 0.5), 0.011) * step(0.5, fract(UV.y / 9.0)) + smoothstep(0.012, 0.006, abs(x - 0.86));
	asf = mix(asf, vec3(0.55, 0.46, 0.3), raya * smoothstep(0.3, 0.5, m + g * 0.25) * 0.75);
	vec3 polvo = texture(suelo, mundo.xz * 0.17).rgb;
	polvo = mix(vec3(dot(polvo, vec3(0.33))), polvo, 0.45) * vec3(0.75, 0.55, 0.43);
	float p = smoothstep(0.78, 1.0, x + (m - 0.4) * 0.8) + smoothstep(0.55, 0.85, m) * 0.45;
	ALBEDO = mix(asf, polvo, clamp(p, 0.0, 1.0));
	ALPHA = smoothstep(1.0, 0.9, x + (g - 0.4) * 0.12);
	ROUGHNESS = 0.95;
}
