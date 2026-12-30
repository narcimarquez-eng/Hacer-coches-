shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Asfalto agrietado (Poly Haven: asphalt_02) comido por el polvo rojo.
uniform sampler2D asfalto : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D asfalto_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D suelo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 mundo;
varying vec3 nor;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; nor = NORMAL; }
void fragment() {
	vec2 q = vec2(UV.x * 12.5, UV.y);
	vec3 a = texture(asfalto, q * 0.19).rgb;
	float g = dot(a, vec3(0.33));
	float m = texture(suelo, mundo.xz * 0.03).r;
	float m2 = texture(suelo, mundo.xz * 0.11).r;
	vec3 asf = a * vec3(1.02, 0.93, 0.86) * mix(0.62, 1.0, smoothstep(0.1, 0.35, m));
	float x = abs(UV.x - 0.5) * 2.0;
	float rodada = exp(-pow((abs(x - 0.30)) * 7.0, 2.0)) + exp(-pow((abs(x - 0.62)) * 7.0, 2.0));
	asf *= 1.0 - rodada * 0.22;
	float raya = step(abs(UV.x - 0.5), 0.009) * step(0.5, fract(UV.y / 9.0)) + smoothstep(0.011, 0.006, abs(x - 0.86));
	asf = mix(asf, vec3(0.5, 0.44, 0.33), raya * smoothstep(0.07, 0.17, g) * smoothstep(0.12, 0.3, m2) * 0.8);
	vec3 polvo = texture(suelo, mundo.xz * 0.24).rgb * 0.95;
	float p = smoothstep(0.80, 1.0, x + (m - 0.25) * 0.9) + smoothstep(0.22, 0.42, m + (m2 - 0.25) * 0.6) * 0.5 * (1.0 - rodada * 0.7);
	p = clamp(p, 0.0, 1.0);
	ALBEDO = mix(asf, polvo, p);
	ALPHA = smoothstep(1.0, 0.88, x + (m2 - 0.25) * 0.4);
	vec2 rn = (texture(asfalto_n, q * 0.19).rg * 2.0 - 1.0) * (1.0 - p);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(nor + vec3(rn.x, 0.0, rn.y) * 0.6), 0.0)).xyz);
	ROUGHNESS = mix(0.72, 1.0, p);
	SPECULAR = 0.35;
}
