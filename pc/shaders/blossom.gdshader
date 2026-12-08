shader_type spatial;
// Wild-flower blossoms: the head takes the instance's colour (custom data),
// the stem keeps its vertex green; both sides lit.
render_mode cull_disabled;

varying vec3 tint;

void vertex() {
	tint = pow(clamp(mix(COLOR.rgb, INSTANCE_CUSTOM.rgb, COLOR.a), 0.0, 1.0), vec3(2.2));   // sRGB in, linear out
	// a gentle sway of the heads
	float w = sin(TIME * 1.7 + (MODEL_MATRIX * vec4(VERTEX, 1.0)).x * 0.35 + float(INSTANCE_ID)) * 0.03;
	VERTEX.x += w * VERTEX.y * 2.5;
}

void fragment() {
	ALBEDO = tint;
	ROUGHNESS = 0.8;
	SPECULAR = 0.2;
	BACKLIGHT = tint * 0.3;
}
