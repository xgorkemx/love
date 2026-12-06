shader_type canvas_item;
// Panel backing: dark brushed iron with a bevelled edge, a fine gold trim and
// rounded/clipped corners. Size-independent through `px` (rect size in pixels).

uniform vec2 px = vec2(300.0, 90.0);
uniform float corner = 10.0;
uniform vec3 iron : source_color = vec3(0.13, 0.12, 0.115);
uniform vec3 trim : source_color = vec3(0.78, 0.6, 0.28);
uniform float alpha = 0.94;

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// signed distance to a rect with clipped (bevelled) corners
float sd(vec2 p, vec2 h, float c) {
	vec2 q = abs(p) - h;
	float box = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
	float clipd = (abs(p.x) + abs(p.y) - (h.x + h.y - c)) * 0.7071;
	return max(box, clipd);
}

void fragment() {
	vec2 p = (UV - 0.5) * px;
	float d = sd(p, px * 0.5 - 1.0, corner);
	if (d > 0.5) discard;
	float inside = -d;                                   // pixels from the edge
	// brushed horizontal grain
	float g = noise(vec2(p.x * 0.05, p.y * 1.6)) * 0.5 + noise(p * 0.3) * 0.15;
	vec3 col = iron * (0.85 + g * 0.5);
	// vertical light falloff
	col *= mix(1.15, 0.8, UV.y);
	// bevel: bright top-left, dark bottom-right on the outer 5 px
	float bevel = 1.0 - smoothstep(0.0, 5.0, inside);
	vec2 dir = normalize(p + 1e-4);
	float l = dot(dir, normalize(vec2(-0.4, -1.0)));
	col += vec3(0.28, 0.25, 0.2) * bevel * max(l, 0.0);
	col *= 1.0 - bevel * max(-l, 0.0) * 0.5;
	// gold trim line just inside the bevel
	float tl = 1.0 - smoothstep(0.0, 1.0, abs(inside - 6.0));
	col = mix(col, trim * (0.8 + 0.4 * max(l, 0.0)), tl * 0.85);
	// outer dark rim
	col *= smoothstep(0.0, 1.5, inside) * 0.6 + 0.4;
	COLOR = vec4(col, alpha * smoothstep(-0.5, 0.5, inside));
}
