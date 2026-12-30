shader_type spatial;
render_mode blend_mix, depth_draw_opaque, specular_schlick_ggx;
// Agua del Tinto: naranja encendido en el filo, rojo vino a media hondura y casi negra en el centro. COLOR.r es la hondura.
uniform sampler2D ondas : filter_linear_mipmap, repeat_enable;
uniform sampler2D fondo : source_color, filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float cerca = 1.0 - smoothstep(20.0, 140.0, -VERTEX.z);
	vec2 a = texture(ondas, mundo.xz * 0.06 + vec2(0.030, 0.004) * TIME).rg;
	vec2 b = texture(ondas, mundo.xz * 0.17 - vec2(-0.021, 0.013) * TIME).rg;
	float piso = dot(texture(fondo, mundo.xz * 0.12 + (a - 0.5) * 0.02).rgb, vec3(0.34)) * 3.0;
	float d = COLOR.r * 2.0 + (piso - 0.8) * 0.10;
	vec3 c = mix(vec3(0.40, 0.135, 0.008), vec3(0.21, 0.030, 0.006), smoothstep(0.03, 0.24, d));
	c = mix(c, vec3(0.115, 0.010, 0.008), smoothstep(0.22, 0.75, d));
	c = mix(c, vec3(0.055, 0.005, 0.012), smoothstep(0.7, 1.7, d));
	ALBEDO = c * mix(0.45 + 0.65 * piso, 1.0, smoothstep(0.1, 0.8, d));
	ALPHA = smoothstep(0.0, 0.09, d) * mix(0.86, 1.0, smoothstep(0.05, 0.4, d));
	vec2 o = (a + b - 1.0) * (0.05 + 0.16 * cerca);
	NORMAL = normalize((VIEW_MATRIX * vec4(o.x, 1.0, o.y, 0.0)).xyz);
	ROUGHNESS = 0.05;
	SPECULAR = 0.17;
}
