shader_type spatial;
// Splat terrain: 8 PBR layers in texture arrays, weights from two control maps.
// Anti-tiling: two UV scales blended by distance and a low-frequency tint.

uniform sampler2DArray albedo_layers : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray normal_layers : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray arm_layers : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D control_a : filter_linear;
uniform sampler2D control_b : filter_linear;
uniform vec2 terrain_origin = vec2(-640.0);
uniform vec2 terrain_size = vec2(1280.0);
uniform float layer_scale[8];
// per-layer colour (linear multiplier): the photo grass is greened, so the
// land between the dunes and the pines reads as a meadow, not as sand
uniform vec3 layer_tint[8];
// Low graphics: one albedo fetch per layer, no normal / roughness maps and
// faint layers skipped (a quarter of the texture reads; integrated GPUs)
uniform bool lite = false;

varying vec3 wpos;
varying vec3 wnorm;
varying vec3 tint_v;   // vertex colour: the ravine darkens its rock
varying float warm_v;  // vertex alpha: 1 warm sandstone (the west), 0 cool grey rock (the ranges)

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnorm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	tint_v = COLOR.rgb;
	warm_v = COLOR.a;
	TANGENT = normalize(cross(NORMAL, vec3(0.0, 0.0, 1.0)));
	BINORMAL = normalize(cross(TANGENT, NORMAL));
}

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 cuv = (wpos.xz - terrain_origin) / terrain_size;
	vec4 wa = texture(control_a, cuv);
	vec4 wb = texture(control_b, cuv);
	float w[8] = float[8](wa.r, wa.g, wa.b, wa.a, wb.r, wb.g, wb.b, wb.a);
	// break up the straight weight transitions with noise
	float bn = vnoise(wpos.xz * 0.35) * 0.6 + vnoise(wpos.xz * 1.7) * 0.4;
	float total = 0.0;
	for (int k = 0; k < 8; k++) {
		w[k] = max(0.0, w[k] + (bn - 0.5) * 0.35 * w[k]);
		w[k] = pow(w[k], 1.6);
		total += w[k];
	}
	float dist = length(wpos - CAMERA_POSITION_WORLD);
	float far_mix = smoothstep(25.0, 90.0, dist);
	vec3 alb = vec3(0.0);
	vec3 nrm = vec3(0.0);
	vec3 arm = vec3(0.0);
	if (lite) {
		for (int k = 0; k < 8; k++) {
			float wk = w[k] / total;
			if (wk < 0.08) continue;
			alb += texture(albedo_layers, vec3(wpos.xz * layer_scale[k], float(k))).rgb * layer_tint[k] * wk;
		}
		nrm = vec3(0.5, 0.5, 1.0);
		arm = vec3(1.0, 0.85, 0.0);
	} else {
	for (int k = 0; k < 8; k++) {
		float wk = w[k] / total;
		if (wk < 0.02) continue;
		float s = layer_scale[k];
		vec2 uv = wpos.xz * s;
		vec3 a1 = texture(albedo_layers, vec3(uv, float(k))).rgb;
		vec3 a2 = texture(albedo_layers, vec3(uv * 0.23 + 0.37, float(k))).rgb;
		vec3 n1 = texture(normal_layers, vec3(uv, float(k))).rgb;
		vec3 r1 = texture(arm_layers, vec3(uv, float(k))).rgb;
		if (k == 3) {
			// rock is laid on from the sides as well (triplanar), so cliffs and
			// ledges show the stone's grain instead of streaks stretched down them
			vec3 bw = pow(abs(wnorm), vec3(4.0));
			bw /= bw.x + bw.y + bw.z;
			vec2 ux = wpos.zy * s * 1.4;
			vec2 uz = wpos.xy * s * 1.4;
			a1 = a1 * bw.y + texture(albedo_layers, vec3(ux, 3.0)).rgb * bw.x + texture(albedo_layers, vec3(uz, 3.0)).rgb * bw.z;
			a2 = a2 * bw.y + texture(albedo_layers, vec3(ux * 0.23 + 0.37, 3.0)).rgb * bw.x + texture(albedo_layers, vec3(uz * 0.23 + 0.37, 3.0)).rgb * bw.z;
			n1 = n1 * bw.y + texture(normal_layers, vec3(ux, 3.0)).rgb * bw.x + texture(normal_layers, vec3(uz, 3.0)).rgb * bw.z;
			r1 = r1 * bw.y + texture(arm_layers, vec3(ux, 3.0)).rgb * bw.x + texture(arm_layers, vec3(uz, 3.0)).rgb * bw.z;
			// strata: faint bands along the height
			a1 *= mix(0.8, 1.08, vnoise(vec2(wpos.y * 0.25, (wpos.x + wpos.z) * 0.004)));
		}
		vec3 c = mix(a1, mix(a1, a2, 0.5), far_mix) * layer_tint[k];
		if (k == 3) {
			// the ranges' rock: the sandstone greyed to cool ink tones away from the desert
			c = mix(vec3(dot(c, vec3(0.3, 0.59, 0.11))) * vec3(0.9, 0.98, 1.1), c * mix(vec3(1.0), vec3(1.08, 0.95, 0.82), warm_v), 0.25 + 0.75 * warm_v);
			// moss and grass on the ledges' tops
			c = mix(c, vec3(0.2, 0.28, 0.13), smoothstep(0.78, 0.93, wnorm.y) * 0.55 * (1.0 - warm_v * 0.6));
		}
		alb += c * wk;
		nrm += n1 * wk;
		arm += r1 * wk;
	}
	}
	float tint = vnoise(wpos.xz * 0.012) * 0.5 + vnoise(wpos.xz * 0.05) * 0.5;
	alb *= mix(0.74, 0.96, tint) * tint_v;
	ALBEDO = alb;
	NORMAL_MAP = nrm;
	NORMAL_MAP_DEPTH = 1.0;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.4;
	// dry dirt, stone and grass: never glossy (no glare off the roads)
	ROUGHNESS = clamp(arm.g, 0.88, 1.0);
	SPECULAR = 0.3;
	METALLIC = 0.0;
}
