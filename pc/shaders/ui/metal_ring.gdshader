shader_type canvas_item;
// Portrait frame: a forged ring with a bevel, a light sweep from the top-left,
// a thin gold inlay, four rivets and a dark inner lip. Fully procedural.

uniform vec3 metal : source_color = vec3(0.46, 0.44, 0.42);
uniform vec3 gold : source_color = vec3(0.86, 0.66, 0.3);
uniform float inner = 0.39;      // inner radius (uv units, 0.5 = edge)
uniform float glow = 0.0;        // level-up flash

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void fragment() {
	vec2 d = UV - 0.5;
	float r = length(d);
	float a = atan(d.y, d.x);
	float aa = fwidth(r) * 1.2;
	float outer_mask = 1.0 - smoothstep(0.5 - aa, 0.5, r);
	float inner_mask = smoothstep(inner - aa, inner, r);
	float ring = outer_mask * inner_mask;
	// position across the band 0 (inner) .. 1 (outer)
	float t = clamp((r - inner) / (0.5 - inner), 0.0, 1.0);
	// bevel: a rounded profile lit from the top-left
	vec2 n2 = normalize(d + 1e-5);
	float profile = sin(t * 3.14159);
	float facing = dot(n2, normalize(vec2(-0.7, -0.7)));
	float lit = 0.55 + 0.45 * facing * (1.0 - 2.0 * t) + 0.25 * profile;
	// brushed / hammered texture
	float grain = hash(floor(vec2(a * 60.0, t * 8.0))) * 0.12 + hash(UV * 400.0) * 0.05;
	vec3 col = metal * (lit + grain);
	// sharp specular streak
	col += vec3(1.0) * pow(max(0.0, facing), 18.0) * profile * 0.55;
	// gold inlay groove in the middle of the band
	float inlay = 1.0 - smoothstep(0.0, 0.07, abs(t - 0.52));
	col = mix(col, gold * (0.75 + 0.5 * max(0.0, facing)), inlay * 0.9);
	// rivets
	for (int i = 0; i < 4; i++) {
		float ang = 0.785 + float(i) * 1.5708;
		vec2 c = vec2(cos(ang), sin(ang)) * mix(inner, 0.5, 0.52);
		float rd = length(d - c);
		float rv = 1.0 - smoothstep(0.022, 0.03, rd);
		float rl = dot(normalize(d - c + 1e-5), vec2(-0.7, -0.7));
		col = mix(col, gold * (0.6 + 0.6 * rl) + vec3(0.25) * pow(max(rl, 0.0), 6.0), rv);
	}
	// dark edges (outer rim and inner lip)
	col *= 0.55 + 0.45 * smoothstep(0.0, 0.12, t) * smoothstep(1.0, 0.86, t);
	col += gold * glow * 0.8;
	// inner shadow cast onto the portrait
	float shadow = (1.0 - inner_mask) * smoothstep(inner - 0.06, inner, r) * 0.65;
	COLOR = vec4(col, ring);
	COLOR = mix(COLOR, vec4(0.0, 0.0, 0.0, 1.0), shadow * (1.0 - ring));
	if (ring < 0.01 && shadow < 0.01) COLOR.a = 0.0; else COLOR.a = max(ring, shadow);
}
