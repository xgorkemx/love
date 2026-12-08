shader_type spatial;
// Distant ranges beyond the region: lit vertex colours, then a haze of our
// own (the scene fog would bleach them white at 1-2 km).
render_mode cull_disabled;

uniform vec3 haze_color : source_color = vec3(0.72, 0.74, 0.78);
uniform float haze_near = 0.12;
uniform float haze_far = 0.5;

varying float dist;

void vertex() {
	dist = length((MODEL_MATRIX * vec4(VERTEX, 1.0)).xz - CAMERA_POSITION_WORLD.xz);
}

void fragment() {
	ALBEDO = pow(COLOR.rgb, vec3(2.2));   // vertex colours are sRGB
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
	FOG = vec4(haze_color, mix(haze_near, haze_far, smoothstep(600.0, 2200.0, dist)));
}
