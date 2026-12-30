shader_type spatial;
render_mode diffuse_burley, specular_disabled;
// Suelo agrietado en llano y roca con vetas de mineral en las paredes, como las cortas de Riotinto.
uniform sampler2D suelo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roca : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D grava : source_color, filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
varying vec3 nor;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; nor = NORMAL; }
void fragment() {
	vec3 n = normalize(nor);
	float pared = smoothstep(0.86, 0.66, n.y);
	vec3 lej = texture(suelo, mundo.xz * 0.021).rgb;
	vec3 s = texture(suelo, mundo.xz * 0.17).rgb * mix(vec3(1.0), lej * 2.4, 0.65);
	vec3 g = texture(grava, mundo.xz * 0.23).rgb * vec3(1.1, 0.92, 0.8);
	s = mix(s, g, clamp(COLOR.g * 0.75 + smoothstep(0.62, 0.8, COLOR.a) * 0.5, 0.0, 0.9));
	s = mix(vec3(dot(s, vec3(0.33))), s, 0.45);
	s *= mix(vec3(0.78, 0.6, 0.48), vec3(0.8, 0.44, 0.31), smoothstep(0.35, 0.7, COLOR.a));
	vec3 pasos = abs(n);
	vec3 r = texture(roca, mundo.zy * 0.085).rgb * pasos.x + texture(roca, mundo.xy * 0.085).rgb * pasos.z + texture(roca, mundo.xz * 0.085).rgb * pasos.y;
	r /= pasos.x + pasos.y + pasos.z;
	float h = mundo.y * 0.115 + (lej.r - 0.4) * 1.6;
	float f = fract(h);
	float k = floor(h);
	vec3 a = 0.5 + 0.5 * sin(vec3(k * 2.1, k * 2.1 + 0.55, k * 2.1 + 1.0));
	vec3 b = 0.5 + 0.5 * sin(vec3((k + 1.0) * 2.1, (k + 1.0) * 2.1 + 0.55, (k + 1.0) * 2.1 + 1.0));
	vec3 veta = mix(a, b, smoothstep(0.55, 0.95, f));
	veta = mix(vec3(0.62, 0.2, 0.11), vec3(0.88, 0.62, 0.42), veta.r) * mix(vec3(0.82, 0.8, 0.95), vec3(1.0), veta.g);
	r = mix(vec3(dot(r, vec3(0.33))), r, 0.4) * veta * 1.35;
	vec3 c = mix(s, r, pared);
	c = mix(c, vec3(0.30, 0.055, 0.02), COLOR.b * 0.85);
	ALBEDO = c * COLOR.r * 1.15;
	ROUGHNESS = 1.0;
}
