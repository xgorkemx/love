shader_type spatial;
// The picture of one effect particle (Vfx), drawn here instead of read from
// a texture: a flame tongue, an ice crystal, a jagged spark, a smoke wisp, a
// four-point star, a stone chip or a needle. The particle's colour and
// fading come from its colour ramp (COLOR); GPUParticles3D turns the quad to
// the camera (and, for sparks and needles, along the flight).
// Vfx makes a second copy of this shader with blend_mix for dark smoke.
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform int shape = 0;
uniform float glow = 1.5;

varying float v_seed;

void vertex() {
	v_seed = fract(sin(float(INSTANCE_ID) * 12.9898) * 43758.5453);
}

// 1 below lo, 0 above hi
float fall(float lo, float hi, float x) {
	return 1.0 - smoothstep(lo, hi, x);
}

void fragment() {
	// p: -1..1, +y is the top of the quad (the head of a spark or needle)
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0);
	float a = 0.0;
	float hot = 0.0;
	if (shape == 0) {
		// flame: wide at the foot, a thin tip that licks sideways
		float y = p.y * 0.5 + 0.5;
		float w = mix(0.72, 0.1, y);
		float x = p.x + 0.14 * sin(p.y * 6.0 + v_seed * 40.0 + TIME * 9.0) * y;
		a = fall(w * 0.25, w, abs(x)) * smoothstep(-1.0, -0.55, p.y) * fall(0.3, 1.0, p.y);
		hot = fall(0.0, 0.5, length(vec2(x * 2.0, p.y + 0.35)));
	} else if (shape == 1) {
		// crystal: a tall diamond with two lit and two dim faces
		float d = abs(p.x) * 1.9 + abs(p.y);
		a = fall(0.88, 1.0, d) * (0.5 + 0.5 * step(0.0, p.x * (p.y + 0.2)));
		hot = fall(0.0, 0.3, d);
	} else if (shape == 2) {
		// spark: a jagged streak along the flight
		float x = p.x + 0.24 * sin(p.y * 7.0 + v_seed * 50.0) * (1.0 - abs(p.y));
		a = fall(0.0, 0.17, abs(x)) * fall(0.5, 1.0, abs(p.y));
		hot = fall(0.0, 0.06, abs(x));
	} else if (shape == 3) {
		// wisp: a soft, uneven puff
		float r = length(p * vec2(1.0, 0.85));
		float n = 0.5 + 0.5 * sin(p.x * 5.0 + v_seed * 30.0) * sin(p.y * 4.0 - v_seed * 17.0 + TIME * 2.0);
		a = fall(0.1, 1.0, r) * (0.55 + 0.45 * n);
	} else if (shape == 4) {
		// star: a bright point with four rays
		float r = length(p);
		float core = exp(-r * 7.0);
		float rays = max(exp(-abs(p.x) * 22.0) * (1.0 - abs(p.y)), exp(-abs(p.y) * 22.0) * (1.0 - abs(p.x)));
		a = clamp(core * 1.4 + rays * 0.9, 0.0, 1.0) * fall(0.6, 1.0, r);
		hot = core;
	} else if (shape == 5) {
		// chip: a small uneven shard
		float d = max(abs(p.x) * 1.3 + p.y * 0.3, abs(p.y) * 1.15 - p.x * 0.2);
		a = fall(0.5, 0.75, d);
	} else {
		// needle: a thin line, bright at the head, fading to the tail
		float t = p.y * 0.5 + 0.5;
		a = fall(0.0, 0.05 + 0.07 * t, abs(p.x)) * smoothstep(0.0, 0.9, t) * fall(0.92, 1.0, t);
		hot = fall(0.0, 0.03, abs(p.x)) * t;
	}
	ALBEDO = COLOR.rgb * glow * (1.0 + hot * 0.9);
	ALPHA = clamp(a, 0.0, 1.0) * COLOR.a;
}
