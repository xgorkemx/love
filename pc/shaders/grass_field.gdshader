shader_type spatial;
// Dense grass carpet round the camera (GrassField). Every instance stands on a
// fixed world grid cell: the cell decides its jitter, turn, size and whether it
// grows at all (from the terrain's layer weights), and the terrain's height
// texture lifts it onto the ground, so the carpet never swims as the field
// follows the player.
render_mode cull_disabled;

uniform sampler2D height_map : filter_linear;
uniform sampler2D control_a : filter_linear;
uniform sampler2D control_b : filter_linear;
uniform vec2 terrain_origin = vec2(-640.0);
uniform vec2 terrain_size = vec2(1280.0);
uniform vec2 cells = vec2(641.0);      // texels of the height / control maps
uniform float water_y = 1.2;
uniform float spacing = 0.9;
uniform vec2 centre;                   // the field's world centre (x, z)
uniform float radius = 60.0;
uniform float density = 1.0;
uniform vec3 green : source_color = vec3(0.30, 0.42, 0.16);
uniform vec3 dry : source_color = vec3(0.55, 0.52, 0.30);
uniform vec3 tip : source_color = vec3(0.62, 0.70, 0.34);

varying vec3 tint;
varying float yy;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 cell = floor(root.xz / spacing + 0.5);
	vec2 wp = cell * spacing + (vec2(hash(cell), hash(cell + 17.3)) - 0.5) * spacing * 0.9;
	vec2 uv = (wp - terrain_origin) / terrain_size * ((cells - 1.0) / cells) + 0.5 / cells;
	vec4 a = texture(control_a, uv);
	vec4 b = texture(control_b, uv);
	float h = texture(height_map, uv).r;
	// grass, steppe grass, a little on the forest floor and bare earth
	float grow = a.r + a.g * 0.9 + b.a * 0.45 + b.b * 0.12;
	grow *= 1.0 - smoothstep(0.08, 0.3, a.b + a.a + b.r + b.g);   // no sand, rock, gravel or paving
	grow *= step(water_y + 0.3, h);
	grow *= 1.0 - smoothstep(radius * 0.72, radius, length(wp - centre));
	grow *= density;
	float sc = mix(0.65, 1.35, hash(cell + 5.1)) * (0.55 + 0.45 * smoothstep(0.2, 0.9, grow / max(density, 0.01)));
	if (hash(cell + 11.7) > grow) {
		sc = 0.0;
	}
	float r = hash(cell + 3.3) * 6.2832;
	mat2 rot = mat2(vec2(cos(r), sin(r)), vec2(-sin(r), cos(r)));
	vec3 v = VERTEX * sc;
	v.xz = rot * v.xz;
	// wind: gusts roll across the field, the tips bend most
	float gust = sin(TIME * 1.3 + wp.x * 0.11 + wp.y * 0.07) * 0.5 + sin(TIME * 2.9 + wp.x * 0.37) * 0.2;
	v.x += gust * 0.18 * v.y * v.y;
	v.z += gust * 0.08 * v.y * v.y;
	yy = clamp(v.y / max(sc * 0.6, 0.05), 0.0, 1.0);
	VERTEX = v + vec3(wp.x - root.x, h - root.y - 0.04, wp.y - root.z);
	NORMAL = normalize(vec3(0.0, 1.0, 0.0) + vec3(v.x, 0.0, v.z) * 0.6);
	float dryness = clamp(a.g / max(a.r + a.g, 0.01) * 0.8 + b.b * 1.5, 0.0, 1.0);
	vec3 base = mix(green, dry, dryness) * mix(0.8, 1.15, hash(cell + 9.9));
	tint = base;
}

void fragment() {
	vec3 c = mix(tint * 0.55, mix(tint, tip, 0.35), clamp(yy, 0.0, 1.0));
	ALBEDO = c;
	ROUGHNESS = 0.85;
	SPECULAR = 0.15;
	BACKLIGHT = c * 0.35;
}
