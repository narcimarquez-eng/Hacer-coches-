shader_type sky;
// Medio cielo fotografiado (Poly Haven); el sol de la foto cae donde la luz del mundo.
uniform sampler2D foto : source_color, filter_linear, repeat_enable;
uniform float vuelta = 0.222;
uniform float contraste = 1.35;
uniform float fuerza = 1.0;
uniform vec3 tierra = vec3(0.23, 0.11, 0.065);
uniform float arde = 0.0; // el Último Día
void sky() {
	float u = atan(EYEDIR.x, EYEDIR.z) / TAU + vuelta;
	float v = asin(clamp(EYEDIR.y, -1.0, 1.0)) / (PI * 0.5);
	vec3 c = textureLod(foto, vec2(u, 1.0 - clamp(v, 0.004, 0.996)), 0.0).rgb;
	c = pow(c, vec3(contraste)) * fuerza;
	c = mix(c, vec3(1.0, 0.22, 0.04) * (0.25 + dot(c, vec3(0.5))) * (1.1 - 0.5 * EYEDIR.y), arde);
	c = mix(c, tierra, smoothstep(0.0, -0.12, EYEDIR.y));
	COLOR = c;
}
