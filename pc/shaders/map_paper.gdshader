shader_type canvas_item;
// Illustrated world-map base, painted from the real height and control maps:
// soft watercolour land colours (no posterised steps), relief shading from
// the north-west, ink contour lines that fade out on flat ground, canopy
// texture in the forests, ripples on the sand, water with depth, shore lines
// and a sandy beach, parchment grain, stains and a burnt vignette.
// Region borders come from the terrain, which bends them (Terrain._warp), and
// the paint wobbles a few metres on top so no border is a ruled line.

uniform sampler2D height_tex : filter_linear;
uniform sampler2D control_a : filter_linear;
uniform sampler2D control_b : filter_linear;
uniform sampler2D paper_noise : filter_linear, repeat_enable;
uniform float water_level = 1.2;
uniform vec2 texel = vec2(0.00156);   // 1 / height map size (x, z)

const vec3 INK = vec3(0.24, 0.16, 0.09);

float H(vec2 uv) { return texture(height_tex, uv).r; }
float N(vec2 uv) { return texture(paper_noise, uv).r; }

void fragment() {
	vec2 uv = UV;
	// a small wobble (about 3 m) for the colour borders only
	vec2 wob = (vec2(N(uv * 7.0), N(uv * 7.0 + 0.37)) - 0.5) * 0.005;
	float h = H(uv);
	vec4 a = texture(control_a, uv + wob);
	vec4 b = texture(control_b, uv + wob);
	float grass = a.r, steppe = a.g, sand = a.b, rock = a.a;
	float road = b.r, paving = b.g, dry = b.b, forest = b.a;
	vec3 col =
		grass * vec3(0.63, 0.67, 0.40) +
		steppe * vec3(0.76, 0.72, 0.49) +
		sand * vec3(0.89, 0.79, 0.57) +
		rock * vec3(0.62, 0.55, 0.45) +
		road * vec3(0.84, 0.77, 0.60) +
		paving * vec3(0.80, 0.74, 0.62) +
		dry * vec3(0.74, 0.64, 0.46) +
		forest * vec3(0.38, 0.49, 0.30);
	col /= max(grass + steppe + sand + rock + road + paving + dry + forest, 0.001);
	// mottled paint: large soft patches of lighter and darker colour
	float m1 = N(uv * 2.3 + 0.11);
	float m2 = N(uv * 11.0 + 0.6);
	col *= 0.92 + m1 * 0.1 + m2 * 0.06;
	// forest canopy: round crowns, light on their north-west side
	float crowns = N(uv * 22.0);
	float crowns_l = N(uv * 22.0 - vec2(0.018));
	col = mix(col, col * (0.78 + smoothstep(0.45, 0.75, crowns) * 0.32 + (crowns_l - crowns) * 0.9), clamp(forest * 1.3, 0.0, 1.0));
	// grass dabs on the meadows
	col *= 1.0 - (smoothstep(0.62, 0.72, N(uv * 34.0)) * 0.08) * grass;
	// wind ripples on the sand
	float rip = sin((uv.x * 1.0 + uv.y * 0.35 + N(uv * 3.0) * 0.06) * 1400.0);
	col *= 1.0 - smoothstep(0.75, 1.0, rip) * 0.07 * sand;
	// relief: soft light from the north-west, deeper in the steep valleys
	float dx = H(uv + vec2(texel.x, 0.0)) - H(uv - vec2(texel.x, 0.0));
	float dz = H(uv + vec2(0.0, texel.y)) - H(uv - vec2(0.0, texel.y));
	vec3 n = normalize(vec3(-dx, 3.2, -dz));
	float light = dot(n, normalize(vec3(-0.62, 0.62, -0.48)));
	float shade = 0.66 + clamp(light, 0.0, 1.0) * 0.46;
	col *= shade;
	// height tint: the high ground grows paler and greyer
	float hi = smoothstep(40.0, 140.0, h);
	col = mix(col, vec3(0.78, 0.74, 0.68) * shade, hi * 0.45);
	// ink contours every 10 m, stronger every 50 m; faint where the ground is flat
	float w = max(fwidth(h), 0.0001);
	float steep = smoothstep(0.02, 0.25, length(vec2(dx, dz)));
	float c1 = 1.0 - smoothstep(0.0, w * 1.1, abs(fract(h / 10.0 + 0.5) - 0.5) * 10.0);
	float c2 = 1.0 - smoothstep(0.0, w * 1.5, abs(fract(h / 50.0 + 0.5) - 0.5) * 50.0);
	if (h > water_level + 0.8) {
		col = mix(col, INK, (c1 * 0.14 + c2 * 0.3) * (0.35 + steep * 0.65));
	}
	// beach: a pale band just above the water
	float beach = 1.0 - smoothstep(0.0, 1.1, h - water_level);
	col = mix(col, vec3(0.9, 0.83, 0.64), beach * 0.75);
	// water: shallow to deep, with shore lines echoing the coast inside it
	if (h < water_level) {
		float depth = clamp((water_level - h) / 3.2, 0.0, 1.0);
		vec3 wc = mix(vec3(0.56, 0.72, 0.68), vec3(0.27, 0.46, 0.5), pow(depth, 0.7));
		float dw = water_level - h;
		float lines = 0.0;
		for (int k = 1; k <= 3; k++) {
			float at = float(k) * 0.42;
			lines += (1.0 - smoothstep(0.0, w * 1.3, abs(dw - at))) * (0.55 - float(k) * 0.12);
		}
		wc = mix(wc, vec3(0.2, 0.33, 0.35), lines);
		float glint = smoothstep(0.86, 1.0, sin((uv.x * 0.5 + uv.y) * 1100.0 + N(uv * 4.0) * 14.0));
		wc = mix(wc, vec3(0.8, 0.9, 0.86), glint * 0.25 * depth);
		col = wc;
	}
	// the coast itself, inked
	float shore = 1.0 - smoothstep(0.0, w * 1.6, abs(h - water_level));
	col = mix(col, INK * 1.2, shore * 0.85);
	// parchment: sepia wash, grain, stains, burnt edges
	float g = N(uv * 9.0);
	float stain = N(uv * 0.9 + 0.37);
	col = mix(col, vec3(0.87, 0.78, 0.58), 0.16);
	col *= 0.93 + g * 0.1;
	col *= mix(0.9, 1.03, smoothstep(0.25, 0.75, stain));
	vec2 e = uv - 0.5;
	float vig = smoothstep(0.38, 0.74, length(e) + (N(uv * 1.7) - 0.5) * 0.06);
	col = mix(col, vec3(0.34, 0.21, 0.1), vig * 0.7);
	COLOR = vec4(col, 1.0);
}
