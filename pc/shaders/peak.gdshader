shader_type spatial;
// The rock towers, cliffs and crags of Peaks (tools/pc/build_peaks.py): the
// terrain's own rock layer projected by world position from three sides (the
// models have no UVs), tinted by the vertex colour:
//   rgb  multiplied in at twice its value (0.5 keeps the photograph)
//   a    0 = the warm rock as photographed, 0.5 = made grey (limestone),
//        1 = no rock at all, the colour itself (the pines and shrubs)
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D rock_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile = 0.04;          // repeats per metre (a 25 m texture)
uniform float normal_depth = 0.8;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 w = pow(abs(wnrm), vec3(4.0));
	w /= (w.x + w.y + w.z);
	vec2 ux = wpos.zy * tile, uy = wpos.xz * tile, uz = wpos.xy * tile;
	vec3 a = texture(rock_albedo, ux).rgb * w.x + texture(rock_albedo, uy).rgb * w.y + texture(rock_albedo, uz).rgb * w.z;
	float grey = dot(a, vec3(0.3, 0.59, 0.11));
	float leaf = step(0.75, COLOR.a);
	vec3 rock = mix(a, vec3(grey * 1.08), clamp(COLOR.a * 2.0, 0.0, 1.0)) * COLOR.rgb * 2.0;
	ALBEDO = mix(rock, COLOR.rgb, leaf);
	// the rock's relief: the side map's normal leaning the surface (whiteout blend, view space)
	vec3 nx = texture(rock_normal, ux).rgb * 2.0 - 1.0;
	vec3 ny = texture(rock_normal, uy).rgb * 2.0 - 1.0;
	vec3 nz = texture(rock_normal, uz).rgb * 2.0 - 1.0;
	vec3 n = normalize(wnrm
		+ normal_depth * (1.0 - leaf) * (vec3(0.0, nx.y, nx.x) * w.x + vec3(ny.x, 0.0, ny.y) * w.y + vec3(nz.x, nz.y, 0.0) * w.z));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ROUGHNESS = mix(0.9, 0.8, leaf);
	SPECULAR = 0.3;
}
