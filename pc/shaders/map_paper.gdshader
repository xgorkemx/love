shader_type canvas_item;
// Illustrated world-map base: posterised terrain colours, ink contour lines,
// toon hill shading, water with shore line and ripples, parchment grain and a
// burnt vignette. Everything is generated from the real height/control maps.

uniform sampler2D height_tex : filter_linear;
uniform sampler2D control_a : filter_linear;
uniform sampler2D control_b : filter_linear;
uniform sampler2D paper_noise : filter_linear, repeat_enable;
uniform float water_level = 1.2;
uniform float texel = 0.00156;     // 1 / height map size

const vec3 INK = vec3(0.24, 0.16, 0.09);

float H(vec2 uv) { return texture(height_tex, uv).r; }

void fragment() {
	vec2 uv = UV;
	float h = H(uv);
	vec4 a = texture(control_a, uv);
	vec4 b = texture(control_b, uv);
	vec3 col =
		a.r * vec3(0.66, 0.68, 0.40) +      // grass
		a.g * vec3(0.80, 0.74, 0.50) +      // steppe
		a.b * vec3(0.90, 0.80, 0.56) +      // sand
		a.a * vec3(0.66, 0.56, 0.43) +      // rock
		b.r * vec3(0.86, 0.79, 0.60) +      // gravel / road
		b.g * vec3(0.82, 0.76, 0.64) +      // paving
		b.b * vec3(0.78, 0.66, 0.46) +      // dry ground
		b.a * vec3(0.46, 0.56, 0.33);       // forest
	col /= max(a.r + a.g + a.b + a.a + b.r + b.g + b.b + b.a, 0.001);
	// posterise into flat comic tones
	col = floor(col * 7.0 + 0.5) / 7.0;
	// toon hill shading from the north-west
	float dx = H(uv + vec2(texel, 0.0)) - H(uv - vec2(texel, 0.0));
	float dz = H(uv + vec2(0.0, texel)) - H(uv - vec2(0.0, texel));
	vec3 n = normalize(vec3(-dx, 4.0, -dz));
	float light = dot(n, normalize(vec3(-0.6, 0.7, -0.5)));
	float band = light > 0.78 ? 1.06 : (light > 0.55 ? 0.94 : 0.8);
	col *= band;
	// ink contour lines: thin every 6 m, stronger every 30 m
	float w = fwidth(h);
	float c1 = 1.0 - smoothstep(0.0, w * 1.2, abs(fract(h / 6.0 + 0.5) - 0.5) * 6.0);
	float c2 = 1.0 - smoothstep(0.0, w * 1.6, abs(fract(h / 30.0 + 0.5) - 0.5) * 30.0);
	if (h > water_level + 0.6) {
		col = mix(col, INK, c1 * 0.22 + c2 * 0.4);
	}
	// water
	if (h < water_level) {
		float depth = clamp((water_level - h) / 3.0, 0.0, 1.0);
		vec3 wc = mix(vec3(0.47, 0.66, 0.62), vec3(0.3, 0.5, 0.52), depth);
		float rip = smoothstep(0.85, 1.0, sin((uv.x * 0.6 + uv.y) * 900.0 + texture(paper_noise, uv * 3.0).r * 12.0));
		wc = mix(wc, vec3(0.75, 0.86, 0.82), rip * 0.35 * depth);
		col = wc;
	}
	// shore ink line
	float shore = 1.0 - smoothstep(0.0, w * 1.5, abs(h - water_level));
	col = mix(col, INK * 1.3, shore * 0.8);
	// parchment: sepia tint, grain, stains, vignette
	float g = texture(paper_noise, uv * 6.0).r;
	float stain = texture(paper_noise, uv * 0.9 + 0.37).r;
	col = mix(col, vec3(0.86, 0.76, 0.56), 0.22);
	col *= 0.9 + g * 0.16;
	col *= mix(0.86, 1.04, smoothstep(0.25, 0.75, stain));
	vec2 e = uv - 0.5;
	float vig = smoothstep(0.32, 0.72, length(e * vec2(1.0, 1.0)));
	col = mix(col, vec3(0.32, 0.2, 0.1), vig * 0.75);
	COLOR = vec4(col, 1.0);
}
