shader_type spatial;
render_mode diffuse_burley, specular_disabled;
// Tierra roja con cantos en llano y estratos de cantera en las paredes, como las cortas de Riotinto.
// Fotos de Poly Haven: red_mud_stones, dry_ground_rocks y cliff_side.
uniform sampler2D suelo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D suelo_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D roca : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roca_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D grava : source_color, filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
varying vec3 nor;
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; nor = NORMAL; }
void fragment() {
	vec3 n = normalize(nor);
	float lejos = smoothstep(12.0, 90.0, -VERTEX.z);
	float pared = smoothstep(0.88, 0.70, n.y);
	// Suelo: la misma foto a dos tamaños para que no se note la repetición
	vec3 lej = texture(suelo, mundo.xz * 0.019).rgb;
	float mancha = dot(lej, vec3(0.5, 0.35, 0.15));
	vec3 s = mix(texture(suelo, mundo.xz * 0.24).rgb, texture(suelo, mundo.zx * 0.053).rgb, 0.25 + lejos * 0.6);
	vec3 g = mix(texture(grava, mundo.xz * 0.27).rgb, texture(grava, mundo.zx * 0.061).rgb, 0.2 + lejos * 0.6) * vec3(0.8, 0.6, 0.5);
	float kg = COLOR.g * 0.7 + smoothstep(0.55, 0.85, COLOR.a) * 0.35 + (mancha - 0.14) * 2.2;
	float hg = dot(g, vec3(0.5));
	s = mix(s, g, smoothstep(0.25, 0.75, kg + (hg - 0.25) * 0.8));
	s = mix(vec3(dot(s, vec3(0.34))), s, 0.72) * vec3(0.92, 0.86, 0.86);
	s *= 0.62 + mancha * 1.2;
	vec2 sn = (texture(suelo_n, mundo.xz * 0.24).rg * 2.0 - 1.0) * (1.0 - lejos * 0.7);
	// Pared: los estratos de la foto siguen horizontales en las dos caras
	vec2 ca = vec2(mundo.z, -mundo.y) * 0.071;
	vec2 cb = vec2(mundo.x, -mundo.y) * 0.071;
	float w = smoothstep(0.35, 0.65, abs(n.x) / (abs(n.x) + abs(n.z) + 0.001));
	vec3 r = mix(texture(roca, cb).rgb, texture(roca, ca).rgb, w);
	vec3 rl = mix(texture(roca, cb * 0.23).rgb, texture(roca, ca * 0.23).rgb, w);
	r = r * mix(vec3(0.75), rl * 3.2, 0.55);
	vec2 rn = mix(texture(roca_n, cb).rg, texture(roca_n, ca).rg, w) * 2.0 - 1.0;
	r = mix(vec3(dot(r, vec3(0.34))), r, 0.75);
	r *= mix(vec3(1.0), vec3(0.95, 0.72, 0.66), smoothstep(0.3, 0.7, COLOR.a));
	vec3 c = mix(s, r, pared);
	c = mix(c, vec3(0.30, 0.055, 0.02) * (0.6 + mancha * 2.0), COLOR.b * 0.85);
	vec3 llano = vec3(n.x + sn.x * 0.8, n.y, n.z - sn.y * 0.8);
	vec3 alza = n + mix(vec3(rn.x, rn.y, 0.0), vec3(0.0, rn.y, rn.x), w) * 0.9;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(llano, alza, pared), 0.0)).xyz);
	ALBEDO = c * COLOR.r * 1.12;
	ROUGHNESS = 1.0;
}
