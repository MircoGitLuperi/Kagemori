// Sovrapposizione a tutto schermo: vignettatura, nebbia che scorre
// e bordi rossi quando si perde una vita. Non legge lo schermo:
// disegna solo un velo colorato sopra il gioco (leggero anche su mobile).
shader_type canvas_item;

uniform float vignette = 0.5;   // scurisce i bordi
uniform float mist = 1.0;       // intensita' della nebbia (0 = niente)
uniform float damage = 0.0;     // 0..1, bordi rossi

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * noise(p);
		p *= 2.03;
		a *= 0.5;
	}
	return v;
}

// colore "sopra" un altro (alpha non premoltiplicato)
vec4 over(vec4 dst, vec4 src) {
	float a = src.a + dst.a * (1.0 - src.a);
	vec3 c = (src.rgb * src.a + dst.rgb * dst.a * (1.0 - src.a)) / max(a, 0.0001);
	return vec4(c, a);
}

void fragment() {
	vec2 uv = UV;
	vec4 col = vec4(0.0);

	// nebbia: due strati che scorrono a velocita' diverse, solo nella fascia del prato
	vec2 q = vec2(uv.x * 2.2, uv.y * 7.0);
	float n = fbm(q + vec2(TIME * 0.035, 0.0)) * 0.6 + fbm(q * 1.7 + vec2(-TIME * 0.05, 3.1)) * 0.4;
	float band = smoothstep(0.28, 0.45, uv.y) * (1.0 - smoothstep(0.78, 0.9, uv.y));
	float m = smoothstep(0.42, 0.78, n) * band * mist * 0.22;
	col = over(col, vec4(0.72, 0.78, 0.95, m));

	// vignettatura
	float d = length((uv - 0.5) * vec2(1.0, 0.85));
	col = over(col, vec4(0.0, 0.0, 0.03, smoothstep(0.32, 0.78, d) * vignette));

	// danno: bordi rossi che pulsano
	float r = smoothstep(0.3, 0.75, d) * damage;
	col = over(col, vec4(0.85, 0.05, 0.08, r * 0.8));

	COLOR = col;
}
