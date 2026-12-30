shader_type spatial;
render_mode diffuse_burley, specular_disabled;
// Valle del Tinto. Vértices: r ocre de la orilla, g monte, b roca cortada, a balasto. Fotos de Poly Haven.
uniform sampler2D orilla : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orilla_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D monte : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D corte : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D corte_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D balasto : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float ceniza = 0.0; // 0 antes, 1 once años después
varying vec3 mundo;
varying vec3 nor;
void vertex() { mundo = VERTEX; nor = NORMAL; }
void fragment() {
	vec3 n = normalize(nor);
	float lejos = smoothstep(25.0, 160.0, -VERTEX.z);
	vec4 k = COLOR;
	float man = texture(orilla, mundo.xz * 0.013).g;
	float man2 = texture(monte, mundo.zx * 0.021).r;
	// Orilla: costra de ocre, amarillo de jarosita y sales blancas
	vec3 o1 = texture(orilla, mundo.xz * 0.16).rgb;
	vec3 o2 = texture(orilla, mundo.zx * 0.047 + 0.3).rgb;
	float lo = dot(mix(o1, o2, 0.35 + 0.3 * lejos), vec3(0.34)) * 4.2;
	float alto = clamp(mundo.y / 1.5, 0.0, 1.0);
	vec3 tinte = mix(vec3(0.46, 0.115, 0.02), vec3(0.55, 0.27, 0.075), smoothstep(0.02, 0.30, mundo.y + man * 0.3 - 0.06));
	tinte = mix(tinte, vec3(0.47, 0.32, 0.17), smoothstep(0.35, 0.95, alto + man2 * 0.8 - 0.25));
	tinte = mix(tinte, vec3(0.66, 0.60, 0.50), smoothstep(0.62, 0.80, man2 + man * 0.6) * smoothstep(0.05, 0.25, mundo.y) * 0.45);
	vec3 oc = tinte * tinte * vec3(1.0, 1.02, 1.05) * (0.26 + 0.38 * min(lo, 2.2));
	// Ladera: tierra rojiza seca y hojarasca
	vec3 h = mix(texture(monte, mundo.xz * 0.11).rgb, texture(monte, mundo.zx * 0.031).rgb, 0.3 + 0.4 * lejos);
	float lh = dot(h, vec3(0.34));
	vec3 tierra = vec3(0.25, 0.115, 0.045) * (0.15 + 0.80 * lo);
	vec3 verde = mix(h * vec3(0.62, 0.70, 0.55), vec3(0.085, 0.105, 0.040) * (0.5 + 2.6 * lh), 0.35 + 0.45 * lejos);
	float vg = smoothstep(0.18, 0.62, k.g * 0.9 + (man2 - 0.35) * 0.9);
	vec3 c = mix(tierra, verde * 0.72, vg);
	c = mix(c, oc, clamp(k.r * 1.3, 0.0, 1.0));
	// Roca vista en taludes y trincheras
	vec2 ca = vec2(mundo.z, -mundo.y) * 0.13;
	vec2 cb = vec2(mundo.x, -mundo.y) * 0.13;
	float w = smoothstep(0.35, 0.65, abs(n.x) / (abs(n.x) + abs(n.z) + 0.001));
	vec3 r = mix(texture(corte, cb).rgb, texture(corte, ca).rgb, w);
	c = mix(c, r * vec3(0.68, 0.62, 0.56), smoothstep(0.25, 0.7, k.b));
	vec3 bal = texture(balasto, mundo.xz * 0.55).rgb * vec3(1.25, 1.2, 1.18);
	c = mix(c, bal, smoothstep(0.25, 0.65, k.a + (lo - 1.0) * 0.12));
	float gris = dot(c, vec3(0.34));
	c = mix(c, vec3(gris) * vec3(1.18, 0.86, 0.66), ceniza * 0.6 * (1.0 - k.r * 0.5));
	c *= mix(1.0, 0.55 + 0.75 * man2, ceniza);
	// Mojado junto al agua
	float humedo = smoothstep(0.28, 0.02, mundo.y) * step(0.05, k.r);
	c *= 1.0 - 0.45 * humedo;
	vec2 sn = (texture(orilla_n, mundo.xz * 0.16).rg * 2.0 - 1.0) * (1.0 - lejos);
	vec2 rn = (mix(texture(corte_n, cb).rg, texture(corte_n, ca).rg, w) * 2.0 - 1.0) * smoothstep(0.25, 0.7, k.b);
	vec3 nn = n + vec3(sn.x, 0.0, -sn.y) * 0.55 + mix(vec3(rn.x, rn.y, 0.0), vec3(0.0, rn.y, rn.x), w) * 0.9;
	NORMAL = normalize((VIEW_MATRIX * vec4(nn, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = 1.0;
}
