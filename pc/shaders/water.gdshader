shader_type spatial;
// River water: two scrolling normal maps, depth-tinted colour, fresnel and
// soft shore fade. The normal texture is a generated noise (no external asset).
render_mode blend_mix, cull_disabled, depth_draw_always, specular_schlick_ggx;

uniform sampler2D normal_a : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_b : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_linear;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform vec3 shallow : source_color = vec3(0.30, 0.42, 0.36);
uniform vec3 deep : source_color = vec3(0.06, 0.14, 0.16);
uniform vec2 flow = vec2(0.0, 0.035);
uniform float depth_scale = 1.4;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = wpos.xz;
	vec3 n1 = texture(normal_a, uv * 0.045 + TIME * flow).rgb;
	vec3 n2 = texture(normal_b, uv * 0.11 - TIME * flow.yx * 0.7).rgb;
	NORMAL_MAP = normalize(mix(n1, n2, 0.5));
	NORMAL_MAP_DEPTH = 0.6;
	float d = texture(depth_tex, SCREEN_UV).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	vp.xyz /= vp.w;
	float depth = clamp((VERTEX.z - vp.z) / depth_scale, 0.0, 1.0);
	vec2 refr = SCREEN_UV + (NORMAL_MAP.xy - 0.5) * 0.02 * depth;
	vec3 under = textureLod(screen_tex, refr, 1.0).rgb;
	vec3 col = mix(shallow, deep, smoothstep(0.0, 1.0, depth));
	ALBEDO = mix(under * shallow * 2.2, col, smoothstep(0.0, 0.7, depth));
	ROUGHNESS = 0.05;
	METALLIC = 0.0;
	SPECULAR = 0.6;
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALPHA = clamp(smoothstep(0.0, 0.12, depth) * (0.75 + fres * 0.25), 0.0, 1.0);
}
