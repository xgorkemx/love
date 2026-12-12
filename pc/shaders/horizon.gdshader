shader_type spatial;
// Distant ranges beyond the region (Horizon): lit vertex colours, then a haze
// of our own (the scene fog would bleach them white at 1-3 km). Vertex alpha
// is the row (0 near, 0.5 middle, 1 far): each row paler, mist at every foot.
// Points past COMPRESS_FROM are drawn nearer along the eye's line (the same
// place on screen, the same order in depth), so the far rows fit inside the
// camera's far plane.
render_mode cull_disabled, world_vertex_coords;

uniform vec3 haze_color : source_color = vec3(0.72, 0.74, 0.78);
const float COMPRESS_FROM = 1900.0;
const float COMPRESS = 0.2;

varying float dist;
varying float row;
varying float height;
varying float up;

void vertex() {
	vec3 v = VERTEX - CAMERA_POSITION_WORLD;
	dist = length(v.xz);
	row = COLOR.a;
	height = VERTEX.y;
	up = NORMAL.y;
	if (dist > COMPRESS_FROM) {
		float d2 = COMPRESS_FROM + (dist - COMPRESS_FROM) * COMPRESS;
		VERTEX = CAMERA_POSITION_WORLD + v * (d2 / dist);
	}
}

void fragment() {
	ALBEDO = pow(COLOR.rgb, vec3(2.2));   // vertex colours are sRGB
	// snow on the tallest summits only, where the slope can hold it (Horizon.SNOW_H)
	float snow_h = row < 0.25 ? 430.0 : (row < 0.75 ? 470.0 : 560.0);
	float snow = smoothstep(snow_h, snow_h + 25.0, height) * smoothstep(0.35, 0.7, abs(up));
	ALBEDO = mix(ALBEDO, vec3(0.82, 0.85, 0.9), snow * 0.9);
	ROUGHNESS = 1.0;
	SPECULAR = 0.05;
	// aerial perspective by distance, and by row (ink: each row behind paler)
	float haze = mix(0.18, 0.62, smoothstep(500.0, 3200.0, dist)) + row * 0.12;
	// mist lying at the foot of every row
	haze += (1.0 - smoothstep(10.0, 150.0 + row * 120.0, height)) * 0.35;
	FOG = vec4(haze_color, clamp(haze, 0.0, 0.92));
}
