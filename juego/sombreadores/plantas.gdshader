shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_disabled;
// Plantas escaneadas en tarjetas cruzadas; el color de cada ejemplar viene en COLOR
uniform sampler2D hoja : source_color, filter_linear_mipmap, repeat_disable;
uniform float ceniza = 0.0;
varying vec3 tono;
void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	tono = COLOR.rgb;
	VERTEX.x += sin(TIME * 1.3 + p.x * 0.3 + p.z * 0.2) * 0.02 * VERTEX.y;
	NORMAL = normalize(vec3(VERTEX.x * 0.8, 0.9, VERTEX.z * 0.8));
}
void fragment() {
	vec4 h = texture(hoja, UV);
	h.rgb = mix(h.rgb, dot(h.rgb, vec3(0.34)) * vec3(1.05, 0.74, 0.50), ceniza * 0.9);
	ALBEDO = h.rgb * tono * 0.78 * (0.55 + 0.55 * clamp(1.0 - fract(UV.y * 2.0), 0.0, 1.0));
	ALPHA = h.a * (1.0 + 0.9 * smoothstep(20.0, 140.0, -VERTEX.z));
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	NORMAL = normalize(NORMAL * (FRONT_FACING ? 1.0 : -1.0));
	ROUGHNESS = 1.0;
	BACKLIGHT = vec3(0.10, 0.12, 0.04);
}
