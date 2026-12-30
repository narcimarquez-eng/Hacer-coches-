shader_type spatial;
render_mode specular_schlick_ggx;
uniform sampler2D ondas : filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 a = texture(ondas, mundo.xz * 0.06 + vec2(0.01, 0.035) * TIME).rg;
	vec2 b = texture(ondas, mundo.xz * 0.09 - vec2(0.02, 0.012) * TIME).rg;
	ALBEDO = mix(vec3(0.32, 0.035, 0.008), vec3(0.6, 0.16, 0.03), smoothstep(0.35, 0.75, a.x * b.y * 2.2));
	NORMAL_MAP = vec3((a + b) * 0.5, 1.0);
	NORMAL_MAP_DEPTH = 0.6;
	ROUGHNESS = 0.12;
	METALLIC = 0.1;
	SPECULAR = 0.7;
}
