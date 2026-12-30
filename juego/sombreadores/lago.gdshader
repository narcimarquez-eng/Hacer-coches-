shader_type spatial;
render_mode specular_schlick_ggx;
// Lago ácido de la corta: azul casi negro antes, rojo hierro después.
uniform sampler2D ondas : filter_linear_mipmap, repeat_enable;
uniform vec3 hondo : source_color = vec3(0.02, 0.05, 0.12);
uniform vec3 claro : source_color = vec3(0.05, 0.10, 0.20);
varying vec3 mundo;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 a = texture(ondas, mundo.xz * 0.05 + vec2(0.006, 0.013) * TIME).rg;
	vec2 b = texture(ondas, mundo.xz * 0.083 - vec2(0.010, 0.004) * TIME).rg;
	float f = pow(1.0 - clamp(dot(normalize(VIEW), NORMAL), 0.0, 1.0), 3.0);
	ALBEDO = mix(hondo, claro, clamp(f + (a.x * b.y - 0.25), 0.0, 1.0));
	NORMAL_MAP = vec3((a + b) * 0.5, 1.0);
	NORMAL_MAP_DEPTH = 0.22;
	ROUGHNESS = 0.06;
	SPECULAR = 0.8;
}
