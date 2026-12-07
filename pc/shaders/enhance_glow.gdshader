shader_type spatial;
// Enhancement glow (+1 .. +10), drawn as an additive pass over a weapon's own
// materials (next_pass). The mesh is grown a little along its normals so the
// glow reads as a halo; everything is computed from the model-space position,
// so it needs no UVs.
render_mode blend_add, unshaded, depth_draw_never, cull_back, shadows_disabled;

uniform vec4 glow_col : source_color = vec4(0.4, 0.7, 1.0, 1.0);
uniform float energy = 1.0;      // overall brightness (bloom above 1)
uniform float fres_k = 0.0;      // rim halo
uniform float sweep_k = 0.0;     // a band of light running up the weapon
uniform float flow_k = 0.0;      // streaks of energy flowing up the weapon
uniform float pulse_k = 0.0;     // breathing of the whole glow
uniform float rainbow = 0.0;     // 0..1: hue cycling along the weapon (+10)
uniform float grow = 0.003;      // halo thickness in metres
uniform float speed = 1.0;

varying vec3 mpos;

vec3 hue(float h) {
	return clamp(abs(fract(h + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0, 0.0, 1.0);
}

void vertex() {
	mpos = VERTEX;
	VERTEX += NORMAL * grow;
}

void fragment() {
	float t = TIME * speed;
	float fres = pow(1.0 - clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0), 2.0);
	float h = mpos.y;
	float band = exp(-pow((fract(h * 0.55 - t * 0.35) - 0.5) * 9.0, 2.0));
	float f = 0.5 + 0.5 * sin(h * 26.0 - t * 5.0 + sin(mpos.x * 45.0 + mpos.z * 31.0 + t * 1.7) * 2.2);
	f = pow(f, 4.0);
	float pulse = 1.0 - pulse_k * (0.5 + 0.5 * sin(t * 3.2));
	vec3 col = mix(glow_col.rgb, hue(h * 0.9 - t * 0.25), rainbow);
	float e = (fres * fres_k + band * sweep_k + f * flow_k * (0.35 + fres)) * pulse;
	ALBEDO = col * e * energy;
}
