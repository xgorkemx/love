shader_type canvas_item;
// Radial cooldown sweep over a skill slot: the remaining fraction is a dark
// wedge that unwinds clockwise from 12 o'clock, with a bright leading edge.
// `locked` greys the whole slot (level too low / not enough MP).

uniform float remaining : hint_range(0.0, 1.0) = 0.0;
uniform float locked : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 d = UV - 0.5;
	float a = atan(d.x, -d.y);                 // 0 at top, clockwise
	a = a < 0.0 ? a + 6.2831853 : a;
	float f = a / 6.2831853;
	float covered = step(1.0 - remaining, f) * step(0.001, remaining);
	float edge = (1.0 - smoothstep(0.0, 0.025, abs(f - (1.0 - remaining)))) * step(0.001, remaining) * step(remaining, 0.999);
	vec4 c = vec4(0.0, 0.0, 0.0, covered * 0.68 + locked * 0.5);
	c.rgb = mix(c.rgb, vec3(1.0, 0.85, 0.45), edge * 0.9);
	c.a = max(c.a, edge * 0.8 * step(length(d), 0.7));
	COLOR = c;
}
