shader_type canvas_item;
// Circular portrait mask with a soft vignette and a faint warm tint.
uniform float vignette = 0.55;
void fragment() {
	vec2 d = UV - 0.5;
	float r = length(d);
	vec4 c = texture(TEXTURE, UV);
	c.rgb *= 1.0 - smoothstep(0.25, 0.5, r) * vignette;
	c.a = 1.0 - smoothstep(0.49, 0.5, r);
	COLOR = c;
}
