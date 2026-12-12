shader_type spatial;
// The rock towers, cliffs and crags of Peaks (tools/pc/build_peaks.py): the
// terrain's own rock layer projected by world position from three sides (the
// models have no UVs), at two scales (7 m and 23 m, so no tile shows) and
// broken up by a 160 m sample of itself. On limestone the 7 m sides are turned
// a quarter, so the photograph's beds run down the walls as rain streaks, while
// the 23 m sample keeps them level (the horizontal joints). Tinted by the vertex colour:
//   rgb  multiplied in at twice its value (0.5 keeps the photograph)
//   a    0 = the warm rock as photographed, 0.5 = made grey (limestone),
//        1 = no rock at all, the colour itself (the pines and shrubs)
// The same rule is drawn by unity/Assets/Resources/Shaders/JadePeak.shader.
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D rock_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float normal_depth = 0.7;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

vec3 tri(sampler2D t, vec3 w, float sc, vec2 off, bool turn) {
	vec2 ux = (turn ? wpos.yz : wpos.zy) * sc + off;
	vec2 uz = (turn ? wpos.yx : wpos.xy) * sc + off;
	return texture(t, ux).rgb * w.x + texture(t, wpos.xz * sc + off).rgb * w.y + texture(t, uz).rgb * w.z;
}

void fragment() {
	vec3 w = pow(abs(wnrm), vec3(4.0));
	w /= (w.x + w.y + w.z);
	float k = clamp(COLOR.a * 2.0, 0.0, 1.0);
	bool turn = k > 0.5;
	vec3 a = mix(tri(rock_albedo, w, 1.0 / 7.0, vec2(0.0), turn), tri(rock_albedo, w, 1.0 / 23.0, vec2(0.31, 0.22), false), 0.4);
	float macro = 0.55 + 1.3 * dot(tri(rock_albedo, w, 1.0 / 160.0, vec2(0.17, 0.12), turn), vec3(0.3, 0.59, 0.11));
	float grey = dot(a, vec3(0.3, 0.59, 0.11));
	float leaf = step(0.75, COLOR.a);
	vec3 rock = mix(a, vec3(grey * 1.08), k) * COLOR.rgb * 2.0 * macro;
	ALBEDO = mix(rock, COLOR.rgb, leaf);
	// the rock's relief: the near sample's normal map leaning the surface
	vec3 n = tri(rock_normal, w, 1.0 / 7.0, vec2(0.0), turn) * 2.0 - 1.0;
	vec3 lean = vec3(n.x * (w.y + w.z), 0.0, n.y * (w.x + w.y));
	vec3 nn = normalize(wnrm + normal_depth * (1.0 - leaf) * (lean - wnrm * dot(lean, wnrm)));
	NORMAL = normalize((VIEW_MATRIX * vec4(nn, 0.0)).xyz);
	ROUGHNESS = mix(0.9, 0.8, leaf);
	SPECULAR = 0.3;
}
