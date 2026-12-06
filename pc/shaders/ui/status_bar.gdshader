shader_type canvas_item;
// Glossy resource bar: recessed groove, a lagging "recent loss" trail, a
// two-tone gradient fill with a glass highlight, faint segment notches, a
// moving sheen and a pulse when low.

uniform float value : hint_range(0.0, 1.0) = 1.0;
uniform float trail : hint_range(0.0, 1.0) = 1.0;
uniform vec3 top_col : source_color = vec3(0.95, 0.3, 0.22);
uniform vec3 bottom_col : source_color = vec3(0.45, 0.05, 0.04);
uniform vec3 trail_col : source_color = vec3(0.95, 0.85, 0.55);
uniform float segments = 10.0;
uniform float low_pulse = 0.0;
uniform vec2 px = vec2(190.0, 16.0);

void fragment() {
	vec2 uv = UV;
	vec2 p = uv * px;
	float edge = min(min(p.x, px.x - p.x), min(p.y, px.y - p.y));
	// groove
	vec3 col = mix(vec3(0.02, 0.02, 0.025), vec3(0.08, 0.075, 0.07), uv.y);
	col *= 0.6 + 0.4 * smoothstep(0.0, 3.0, edge);
	// trail (damage taken / mana spent recently)
	if (uv.x < trail && uv.x >= value) {
		col = trail_col * mix(0.95, 0.6, uv.y);
	}
	if (uv.x < value) {
		vec3 f = mix(top_col, bottom_col, smoothstep(0.0, 1.0, uv.y));
		// glass highlight on the upper half
		f += vec3(0.35) * (1.0 - smoothstep(0.08, 0.5, uv.y)) * smoothstep(0.0, 0.08, uv.y);
		// moving sheen
		float s = fract(TIME * 0.18) * 1.6 - 0.3;
		f += vec3(0.25) * (1.0 - smoothstep(0.0, 0.06, abs(uv.x - s - (uv.y - 0.5) * 0.08)));
		// leading edge glint
		f += vec3(0.5) * (1.0 - smoothstep(0.0, 2.0, abs(p.x - value * px.x)));
		f *= 1.0 + low_pulse * (0.35 + 0.35 * sin(TIME * 8.0));
		col = f;
	}
	// segment notches
	float seg = abs(fract(uv.x * segments + 0.5) - 0.5) * px.x / segments;
	col *= 1.0 - (1.0 - smoothstep(0.0, 0.8, seg)) * 0.35;
	// inner shadow and frame line
	col *= 0.55 + 0.45 * smoothstep(0.0, 2.5, edge);
	float frame = 1.0 - smoothstep(0.0, 1.0, edge);
	col = mix(col, vec3(0.55, 0.45, 0.28), frame * 0.85);
	COLOR = vec4(col, 1.0);
}
