shader_type spatial;
render_mode diffuse_burley, specular_disabled, cull_disabled;
// Bancales de Corta Atalaya: el color de cada franja viene en los vértices; las fotos de Poly Haven ponen el grano.
uniform sampler2D suelo_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D roca : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roca_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D grava : source_color, filter_linear_mipmap, repeat_enable;
uniform float ceniza = 0.0; // 0 antes, 1 once años después
uniform float brasas = 0.0;
varying vec3 mundo;
varying vec3 nor;
void vertex() { mundo = VERTEX; nor = NORMAL; }
void fragment() {
	vec3 cara = normalize(cross(dFdy(mundo), dFdx(mundo)));
	vec3 n = normalize(nor);
	cara *= sign(dot(cara, n) + 0.0001);
	n = normalize(mix(n, cara, 0.65));
	float lejos = smoothstep(14.0, 120.0, -VERTEX.z);
	float pared = smoothstep(0.90, 0.70, n.y);
	vec3 g = mix(texture(grava, mundo.xz * 0.27).rgb, texture(grava, mundo.zx * 0.045).rgb, 0.25 + lejos * 0.5);
	float gl = dot(g, vec3(0.34)) * 3.1;
	vec2 ca = vec2(mundo.z, -mundo.y) * 0.085;
	vec2 cb = vec2(mundo.x, -mundo.y) * 0.085;
	float w = smoothstep(0.35, 0.65, abs(n.x) / (abs(n.x) + abs(n.z) + 0.001));
	vec3 r = mix(texture(roca, cb).rgb, texture(roca, ca).rgb, w);
	vec3 rl = mix(texture(roca, cb * 0.21).rgb, texture(roca, ca * 0.21).rgb, w);
	float rg = mix(dot(r, vec3(0.34)) * 3.4, dot(rl, vec3(0.34)) * 3.4, 0.45);
	vec3 base = COLOR.rgb * COLOR.rgb;
	base = mix(vec3(dot(base, vec3(0.4, 0.45, 0.15))), base, 0.62) * vec3(1.0, 0.98, 1.0);
	// Rodadas y polvo claro en la pista
	vec3 c = base * mix(0.45 + 0.6 * gl, 0.18 + 0.95 * rg, pared) * 0.98;
	float pista = COLOR.a * (1.0 - pared);
	c = mix(c, vec3(0.33, 0.26, 0.20) * (0.5 + 0.55 * gl), pista * 0.7);
	// Después: hollín, óxido y grietas que aún arden
	float man = texture(grava, mundo.xz * 0.011 + mundo.y * 0.013).r;
	c = mix(c, vec3(dot(c, vec3(0.34))) * vec3(1.05, 0.72, 0.58), ceniza * 0.55);
	c *= mix(1.0, 0.42 + 1.5 * man, ceniza);
	float grieta = smoothstep(0.55, 0.9, 1.0 - rg * 1.25) * pared * smoothstep(0.32, 0.5, man + 0.10 * sin(mundo.y * 0.21));
	EMISSION = vec3(1.6, 0.34, 0.05) * grieta * brasas * (0.75 + 0.25 * sin(TIME * 1.7 + mundo.x * 0.2));
	vec2 rn = (mix(texture(roca_n, cb).rg, texture(roca_n, ca).rg, w) * 2.0 - 1.0) * (1.0 - lejos * 0.5);
	vec2 sn = (texture(suelo_n, mundo.xz * 0.24).rg * 2.0 - 1.0) * (1.0 - lejos * 0.8);
	vec3 llano = n + vec3(sn.x, 0.0, -sn.y) * 0.6;
	vec3 alza = n + mix(vec3(rn.x, rn.y, 0.0), vec3(0.0, rn.y, rn.x), w) * 0.9;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(llano, alza, pared), 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = 1.0;
}
