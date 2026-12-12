"""The eight preset faces of the male body: shape keys Face1..Face8.

Called by build_characters.build() after split_body (faces_<gender>.build(k, meshes, G)).
Every face is ONE displacement field in rest-pose world space (z up, the face looks
along -y). The same field moves Body_Head, Eyes, Brows and every Hair_* mesh, so
brows, beard and hair follow the face. Each mesh gets all eight keys (zero where
nothing moves), so the game can drive them by name.

Rules the field keeps (checked by check()):
  * 0 on the neck cut (the seam with Body_Torso), fading in smoothly above it;
  * the cranium above the brow ridge and the back of the head move <= 3 mm, so the
    helmets and hats cut from the original surface still fit;
  * each eyeball moves as a rigid whole (shift, tilt, scale) together with the skin
    around it, and the lids close/open by rotating about the eyeball centre, which
    keeps them at the same distance from the eyeball (no poke-through, no gap);
  * smooth falloffs only (gaussians, smoothsteps), symmetric left/right.

The features are a handful of anatomical controls (face width, jaw, chin, lower-face
length, cheekbones, nasal bridge/hump/tip/width, brow ridge, lips, eye spacing,
height, slant, depth and lids); the faces are original combinations of them.
"""
import numpy as np

# feature amplitudes in metres (angles in radians, head* and earS/browT are fractions); unset ones are 0
FACES = {
    # 1  Han swordsman, early 30s: heart-shaped face, high smooth forehead, pointed chin,
    #    low straight bridge, upswept almond eyes with a light fold, fine straight brows
    'Face1': dict(headW=-0.03, headH=0.02, crown=0.006, faceW=-0.006, jawW=-0.003, chinF=0.003,
                  chinD=0.003, chinW=0.003, cheek=0.002, midF=0.002, nasion=-0.006, bridge=-0.003,
                  tipF=-0.006, noseUp=0.006, noseW=0.0, brow=-0.004, glab=-0.003, lipF=0.0, mouthW=0.0, eyeX=-0.001,
                  tilt=0.16, lidU=0.14, lidL=0.05, epi=0.10, eyeS=0.0, browT=-0.25, browA=0.10, earS=-0.05),
    # 2  Mongolic steppe rider: broad short head, very wide high cheekbones, flat midface and
    #    low bridge, small narrow monolid eyes, wide jaw, thick brows
    'Face2': dict(headW=0.07, headH=-0.04, headD=-0.02, crown=-0.004, faceW=0.012, jawW=0.012, jawLine=0.006,
                  faceL=-0.007, chinF=-0.002, chinW=0.006, cheek=0.007, cheekW=0.010, cheekHigh=0.003, midF=0.006,
                  nasion=-0.009, bridge=-0.008, tipF=-0.006, noseW=0.006, brow=-0.004, glab=-0.004,
                  lidU=0.22, lidL=0.14, epi=0.14, tilt=0.14, eyeX=0.003, eyeY=-0.002, eyeS=-0.08, lipF=0.002,
                  mouthW=0.002, ear=0.004, browT=0.0),
    # 3  northern frontier captain, 40s: tall rectangular head, massive square jaw with a cleft
    #    chin, heavy low brow over hooded eyes, broad straight nose, thin wide mouth
    'Face3': dict(headH=0.03, headW=0.01, fslope=0.004, faceL=0.010, faceW=0.004, jawW=0.016, jawLine=0.012,
                  chinF=0.007, chinW=0.010, chinD=0.004, cleft=0.003, cheek=0.004, cheekW=0.004, nasion=-0.002,
                  bridge=0.002, noseW=0.005, tipD=0.003, brow=0.008, glab=0.004, eyeY=0.002, eyeS=-0.03,
                  lidU=0.16, lidL=0.04, epi=0.06, tilt=0.02, lipF=-0.003, mouthW=0.005, cheekHollow=0.004,
                  browT=0.20, browA=-0.15, browZ=-0.002),
    # 4  southern river boxer: round short head, low forehead, broad flat nose, full lips,
    #    big wide-set eyes, soft rounded jaw, ears that stand out
    'Face4': dict(headW=0.04, headH=-0.05, headD=0.03, crown=-0.006, faceW=0.010, faceL=-0.009, jawW=0.004,
                  chinF=-0.005, chinW=0.004, chinD=-0.002, cheek=0.006, midF=0.003, nasion=-0.008, bridge=-0.007,
                  tipF=-0.005, tipD=-0.003, noseW=0.009, brow=-0.002, eyeX=0.005, eyeS=0.07, lidU=0.04, epi=0.10,
                  tilt=0.03, lipF=0.007, mouthW=0.005, ear=0.007, earS=0.08, browT=0.05, browA=-0.05),
    # 5  Goguryeo mountain archer: long narrow head, tall forehead, very high flat cheekbones,
    #    tapered jaw, long narrow straight nose, slanted single-lid eyes, thin mouth
    'Face5': dict(headW=-0.04, headH=0.05, crown=0.006, faceW=-0.004, faceL=0.010, jawW=0.0, chinF=0.003,
                  chinD=0.005, chinW=0.005, cheek=0.005, cheekHigh=0.002, cheekW=0.008, cheekHollow=0.006, midF=0.003,
                  nasion=-0.007, bridge=-0.001, noseW=-0.001, tipF=-0.006, noseUp=0.006, brow=-0.004, glab=-0.003,
                  lidU=0.20, lidL=0.08, epi=0.14, tilt=0.22, eyeS=-0.05, lipF=-0.003, mouthW=0.0,
                  browT=-0.20, browA=0.15, browZ=0.002),
    # 6  Turkic caravan blade: diamond face widest at the cheekbones, broad strong jaw, sloped
    #    forehead, hooked nose with a hump, mid-deep eyes, flat straight brows
    'Face6': dict(headD=0.03, fslope=0.008, occ=0.006, faceW=0.008, jawW=0.010, jawLine=0.008, chinF=0.004,
                  chinW=0.004, cheek=0.009, cheekW=0.009, cheekHigh=0.003, cheekHollow=0.006, nasion=-0.002,
                  bridge=0.004, hump=0.006, tipD=0.004, tipF=0.002, noseW=0.002, brow=0.005, glab=0.002,
                  lidU=0.10, epi=0.06, tilt=0.10, eyeY=0.002, eyeX=0.001, lipF=0.002, browT=0.10, browA=-0.25),
    # 7  Sogdian merchant-guard: long oval head, big aquiline nose, large deep-set eyes under
    #    thick arched brows, full lips, narrow chin
    'Face7': dict(headH=0.03, headW=-0.02, headD=0.03, fslope=0.006, faceW=-0.004, faceL=0.007, jawW=-0.004,
                  chinF=0.003, chinD=0.003, chinW=-0.003, cheek=-0.002, cheekHollow=0.006, nasion=0.004,
                  bridge=0.009, hump=0.009, tipF=0.006, tipD=0.009, noseW=0.003, brow=0.007, glab=0.005,
                  eyeY=0.004, eyeS=0.04, lidU=0.10, lidL=0.0, tilt=-0.04, lipF=0.006, mouthW=0.002,
                  browT=0.15, browA=-0.10, browZ=0.001),
    # 8  western knight: tall long head, deep-set eyes under a prominent brow ridge, high long
    #    straight nose, hollow cheeks, jutting square cleft chin, big ears
    'Face8': dict(headH=0.06, headW=-0.04, headD=0.04, crown=0.004, occ=0.006, faceW=-0.007, faceL=0.012, jawW=0.008,
                  jawLine=0.010, chinF=0.012, chinW=0.008, chinD=0.006, cleft=0.004, cheek=-0.003, cheekHollow=0.009,
                  nasion=0.004, bridge=0.005, tipF=0.001, noseUp=0.006, noseW=-0.002, brow=0.011, glab=0.005,
                  eyeY=0.006, eyeX=-0.003, eyeS=-0.03, lidU=0.06, tilt=-0.08, lipF=-0.005, mouthW=0.002,
                  ear=0.003, earS=0.10, browT=0.10, browA=-0.20, browZ=-0.002),
}

HEAD_MESHES = ('Body_Head', 'Eyes', 'Brows')


def _ss(a, b, t):
    t = np.clip((t - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _g(p, c, s):
    """Anisotropic gaussian bump at c with sigmas s (p: n x 3)."""
    d = (p - np.asarray(c)) / np.asarray(s)
    return np.exp(-0.5 * (d * d).sum(1))


class Landmarks:
    """Rest-pose landmarks measured on the meshes (metres, world space)."""

    def __init__(self, k, meshes):
        eyes = meshes['Eyes']
        e = _world(eyes)
        q = e[e[:, 0] > 0]
        c = (q.max(0) + q.min(0)) / 2
        self.ex, self.ey, self.ez = abs(c[0]), c[1], c[2]
        self.er = float(np.linalg.norm(q - c, axis=1).max())
        h = _world(meshes['Body_Head'])
        mid = h[(np.abs(h[:, 0]) < 0.004) & (h[:, 2] < self.ez - 0.02) & (h[:, 2] > self.ez - 0.08)]
        tip = mid[np.argmin(mid[:, 1])]
        self.ny, self.nz = tip[1], tip[2]               # nose tip
        self.neck = k.Nc                                # the neck cut (seam with Body_Torso)
        b = _world(meshes['Brows'])
        b = b[b[:, 2] > self.ez + 0.009]
        A = np.c_[np.ones(len(b)), (np.abs(b[:, 0]) - 0.035) ** 2]
        self.bz0, self.bz2 = np.linalg.lstsq(A, b[:, 2], rcond=None)[0]   # brow centre line z(|x|)


def _world(o):
    m = np.array(o.matrix_world)
    co = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    return co @ m[:3, :3].T + m[:3, 3]


def global_field(P, L, f):
    """The face field without the eye block (n x 3 displacements of rest points P)."""
    a = lambda n: f.get(n, 0.0)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    sx = np.where(x >= 0, 1.0, -1.0)
    ex, ey, ez, er = L.ex, L.ey, L.ez, L.er
    ny, nz = L.ny, L.nz
    D = np.zeros_like(P)
    # masks: neck (0 on the cut), cranium (0 above the brow ridge), back of the head
    mN = _ss(L.neck, L.neck + 0.05, z)
    mC = 1.0 - _ss(ez + 0.022, ez + 0.042, z)
    mF = 1.0 - _ss(0.0, 0.045, y)
    # reference heights below the eyes (this body: eye centre 1.699, nose tip 1.657, mouth 1.622, chin 1.59)
    zm, zc = nz - 0.035, nz - 0.067
    yf = ny + 0.03                                       # the front plane of the lips / chin

    # face width: cheeks and jaw outwards
    D[:, 0] += a('faceW') * np.tanh(x / 0.03) * np.exp(-0.5 * ((z - (nz - 0.02)) / 0.045) ** 2)
    # jaw angle width (gonion) and the lower jaw line
    gon = _g(np.c_[ax, y, z], (0.058, -0.005, zc + 0.012), (0.02, 0.03, 0.022))
    D[:, 0] += a('jawW') * sx * gon
    D[:, 2] -= 0.4 * a('jawW') * gon
    jl = _g(np.c_[ax, y, z], (0.042, yf + 0.03, zc + 0.004), (0.018, 0.03, 0.016))
    D[:, 0] += a('jawLine') * sx * jl
    D[:, 2] -= 0.5 * a('jawLine') * jl
    # chin: forward, down, broader
    ch = _g(P, (0, yf + 0.005, zc + 0.002), (0.022, 0.03, 0.018))
    D[:, 1] -= a('chinF') * ch
    D[:, 2] -= a('chinD') * ch
    D[:, 0] += a('chinW') * (x / 0.02) * _g(P, (0, yf + 0.01, zc), (0.03, 0.035, 0.02))
    # lower face length: mouth, chin and jaw move down, the midface stretches
    lf = (1.0 - _ss(zm - 0.005, ez - 0.015, z)) * (1.0 - _ss(0.01, 0.05, y))
    D[:, 2] -= a('faceL') * lf
    # cheekbones (zygomatic): out and forward; a higher variant; hollow below them
    zy = _g(np.c_[ax, y, z], (0.053, ey + 0.005, ez - 0.026), (0.016, 0.02, 0.013))
    D[:, 0] += 0.8 * a('cheek') * sx * zy
    D[:, 1] -= 0.6 * a('cheek') * zy
    zh = _g(np.c_[ax, y, z], (0.058, ey + 0.012, ez - 0.016), (0.013, 0.02, 0.011))
    D[:, 0] += a('cheekHigh') * sx * zh
    cw = np.tanh(x / 0.04) * np.exp(-0.5 * ((z - (ez - 0.025)) / 0.03) ** 2)
    D[:, 0] += a('cheekW') * cw                          # zygomatic width: the midface broadens smoothly
    mf = _g(np.c_[ax, y, z], (0.03, ny + 0.035, nz + 0.004), (0.014, 0.02, 0.014))
    D[:, 1] -= a('midF') * mf                            # flat, forward midface beside the nose
    hol = _g(np.c_[ax, y, z], (0.047, ey + 0.0, zm + 0.008), (0.014, 0.02, 0.014))
    D[:, 0] -= 0.7 * a('cheekHollow') * sx * hol
    D[:, 1] += 0.5 * a('cheekHollow') * hol
    # nose: bridge height, nasion depth, hump, tip projection / droop, alar width
    br = _g(P, (0, ny, nz + 0.027), (0.012, 0.04, 0.013))
    D[:, 1] -= a('bridge') * br
    na = _g(P, (0, ny, ez), (0.010, 0.04, 0.008))
    D[:, 1] -= a('nasion') * na
    hu = _g(P, (0, ny, nz + 0.018), (0.007, 0.04, 0.006))
    D[:, 1] -= a('hump') * hu
    tp = _g(P, (0, ny + 0.004, nz - 0.002), (0.011, 0.016, 0.009))
    D[:, 1] -= a('tipF') * tp
    D[:, 2] -= a('tipD') * tp
    nu = _g(P, (0, ny + 0.012, nz - 0.004), (0.02, 0.03, 0.012))
    D[:, 2] += a('noseUp') * nu                          # a shorter nose: tip, wings and columella rise
    al = _g(np.c_[ax, y, z], (0.016, ny + 0.016, nz - 0.008), (0.009, 0.014, 0.009))
    D[:, 0] += a('noseW') * sx * al
    # brow ridge and glabella
    bw = _g(np.c_[ax, y, z], (0.028, ey - 0.025, ez + 0.014), (0.026, 0.02, 0.008))
    D[:, 1] -= a('brow') * bw
    D[:, 2] -= 0.25 * a('brow') * bw
    gl = _g(P, (0, ey - 0.028, ez + 0.01), (0.012, 0.02, 0.009))
    D[:, 1] -= a('glab') * gl
    # lips: fullness, mouth width
    lp = _g(P, (0, yf - 0.002, zm), (0.022, 0.014, 0.009))
    D[:, 1] -= a('lipF') * lp
    mw = _g(np.c_[ax, y, z], (0.022, yf + 0.008, zm), (0.008, 0.015, 0.008))
    D[:, 0] += a('mouthW') * sx * mw
    # cleft chin: a soft vertical dent in the middle of the chin
    D[:, 1] += a('cleft') * _g(P, (0, yf + 0.002, zc + 0.006), (0.0045, 0.03, 0.009))
    D *= (mN * mC * mF)[:, None]
    # ears: stand out and grow about their own centre
    ec = np.c_[sx * 0.088, np.full_like(x, 0.025), np.full_like(x, ez - 0.008)]
    ea = _g(np.c_[ax, y, z], (0.088, 0.025, ez - 0.008), (0.014, 0.018, 0.024))
    D[:, 0] += a('ear') * sx * ea * mN
    D += (a('earS') * ea * mN)[:, None] * (P - ec)
    # ---- the whole head: proportions about a centre between the ears, forehead height and
    # slope, the back of the skull; faded out over the neck so the cut never moves
    mH = _ss(L.neck, L.neck + 0.075, z)
    C = np.array([0.0, 0.005, ez - 0.01])
    S = np.array([a('headW'), a('headD'), a('headH')])
    D += mH[:, None] * (P - C) * S
    D[:, 2] += a('crown') * _ss(ez + 0.005, ez + 0.10, z) * mH
    D[:, 1] += a('fslope') * _ss(ez + 0.02, ez + 0.09, z) * (1.0 - _ss(-0.03, 0.05, y))
    D[:, 1] += a('occ') * _g(P, (0, 0.085, ez + 0.025), (0.07, 0.04, 0.05)) * mH
    # Body_Head also holds the tops of the shoulders (seams with Body_UpperArms): only the
    # head and the neck move
    D *= (1.0 - _ss(0.095, 0.13, ax) * (1.0 - _ss(L.neck + 0.06, L.neck + 0.10, z)))[:, None]
    return D


EYE_KEYS = ('eyeX', 'eyeY', 'eyeZ', 'tilt', 'eyeS', 'lidU', 'lidL', 'epi')


def field(P, L, f, eyeball=False, brows=False):
    """Displacement (n x 3) of rest points P for the face parameters f. eyeball: P are
    eyeball vertices (they take the rigid transform of their eye, the lids do not rotate)."""
    a = lambda n: f.get(n, 0.0)
    x = P[:, 0]
    ax = np.abs(x)
    sx = np.where(x >= 0, 1.0, -1.0)
    ex, ey, ez, er = L.ex, L.ey, L.ez, L.er
    D = global_field(P, L, f)
    # ---- the eyes: a rigid transform per eye, the skin around it follows; lids rotate
    c = np.c_[sx * ex, np.full_like(x, ey), np.full_like(x, ez)]
    r = P - c
    dist = np.linalg.norm(r, axis=1)
    if eyeball:
        Pl = P
    else:
        # lid closure: rotation about the horizontal axis through the eyeball centre,
        # so the lid keeps its distance from the eyeball
        # (this body: the lid margins and lashes lie within 5 mm of the eyeball, the brows
        # 9 mm or more above its centre; only the lids and lashes turn)
        near = 1.0 - _ss(er + 0.0045, er + 0.008, dist)
        up = _ss(-0.003, 0.004, r[:, 2])
        near *= up * (1.0 - _ss(0.005, 0.0075, r[:, 2])) + (1 - up) * (1.0 - _ss(0.009, 0.013, -r[:, 2]))
        inner = 1.0 - _ss(-0.008, 0.008, ax - ex)        # inner corner (epicanthic fold)
        th = near * (up * (a('lidU') + a('epi') * inner) - (1 - up) * a('lidL'))
        cs, sn = np.cos(th), np.sin(th)
        ry = r[:, 1] * cs - r[:, 2] * sn
        rz = r[:, 2] * cs + r[:, 1] * sn
        Pl = c + np.c_[r[:, 0], ry, rz]
    # the eye's own transform: the global field at its centre + spacing / depth / height
    t = global_field(np.array([[ex, ey, ez]]), L, f)[0]
    t = np.c_[sx * (t[0] + a('eyeX')), np.full_like(x, t[1] + a('eyeY')), np.full_like(x, t[2] + a('eyeZ'))]
    al = a('tilt') * sx                                   # outer corner up
    s = 1.0 + a('eyeS')
    rl = Pl - c
    rx2 = (rl[:, 0] * np.cos(al) - rl[:, 2] * np.sin(al)) * s
    rz2 = (rl[:, 0] * np.sin(al) + rl[:, 2] * np.cos(al)) * s
    rigid = c + t + np.c_[rx2, rl[:, 1] * s, rz2]
    w = np.ones((len(P), 1)) if eyeball else (1.0 - _ss(er + 0.005, er + 0.016, dist))[:, None]
    out = w * rigid + (1 - w) * (Pl + D)
    if brows is not False:
        # the brow hair itself (not the lashes below it): thicker / thinner about its centre
        # line, outer ends up or down, the whole brow up or down
        zc = L.bz0 + L.bz2 * (ax - 0.035) ** 2
        m = brows if isinstance(brows, np.ndarray) else _ss(ez + 0.006, ez + 0.009, P[:, 2])
        dz = a('browT') * (P[:, 2] - zc) + a('browA') * (ax - 0.03) + a('browZ')
        out[:, 2] += m * dz
    return out - P


# per-face skin paint (on a copy of the body texture, head region only) and eye colour
SKIN = {
    'Face1': dict(stubble=0.10, lips=(1.06, 0.92, 0.90), browPaint=0.15, eye=(0.26, 0.15, 0.08)),
    'Face2': dict(stubble=0.25, lips=(1.0, 0.90, 0.86), browPaint=0.45, cheekFlush=0.10, eye=(0.20, 0.12, 0.07)),
    'Face3': dict(stubble=0.55, lips=(0.95, 0.86, 0.84), browPaint=0.40, lines=0.55,
                  scar=((0.030, -0.074, 1.672), (0.052, -0.050, 1.632)), eye=(0.30, 0.19, 0.10)),
    'Face4': dict(stubble=0.15, lips=(0.92, 0.78, 0.76), browPaint=0.20, eye=(0.22, 0.13, 0.07)),
    'Face5': dict(stubble=0.05, lips=(1.04, 0.90, 0.88), browPaint=0.10, eye=(0.24, 0.14, 0.08)),
    'Face6': dict(stubble=0.45, lips=(0.98, 0.86, 0.82), browPaint=0.35, lines=0.25, eye=(0.50, 0.34, 0.12)),
    'Face7': dict(stubble=0.70, lips=(0.96, 0.80, 0.78), browPaint=0.60, lines=0.15, eye=(0.38, 0.36, 0.16)),
    'Face8': dict(stubble=0.35, lips=(1.02, 0.86, 0.84), browPaint=0.25, lines=0.35,
                  scar=((-0.038, -0.088, 1.728), (-0.030, -0.080, 1.700)), eye=(0.30, 0.42, 0.55)),
}


def targets(meshes):
    return [o for o in meshes if o.type == 'MESH' and (o.name in HEAD_MESHES or o.name.startswith('Hair_'))]


def _seg(P, a, b):
    """Distance of points P to the segment a-b."""
    a, b = np.asarray(a), np.asarray(b)
    t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * (b - a)), axis=1)


def _texels(o, W, H):
    """Rest position of every texel the mesh covers in its UV map: (pixel index, world position)."""
    me = o.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tl = np.empty(nt * 3, int); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
    uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    P = _world(o)
    idx, pos = [], []
    for t in tl:
        q = uv[t] * (W, H) - 0.5
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
        xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, W - 1) + 1), np.arange(max(y0, 0), min(y1, H - 1) + 1))
        xs, ys = xs.ravel(), ys.ravel()
        T = np.array([[q[0, 0] - q[2, 0], q[1, 0] - q[2, 0]], [q[0, 1] - q[2, 1], q[1, 1] - q[2, 1]]])
        if abs(np.linalg.det(T)) < 1e-9:
            continue
        l12 = np.linalg.solve(T, np.vstack([xs - q[2, 0], ys - q[2, 1]]))
        l3 = 1 - l12.sum(0)
        ok = (l12[0] > -0.02) & (l12[1] > -0.02) & (l3 > -0.02)      # a little bleed over the seams
        if not ok.any():
            continue
        p = P[lv[t]]
        pos.append(l12[0, ok, None] * p[0] + l12[1, ok, None] * p[1] + l3[ok, None] * p[2])
        idx.append(ys[ok] * W + xs[ok])
    idx, pos = np.concatenate(idx), np.concatenate(pos)
    _, u = np.unique(idx, return_index=True)
    return idx[u], pos[u]


def _base_image(nt, hint):
    """The image that drives the base colour of a material (else the first non-normal one named like hint)."""
    ims = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image]
    for n in ims:
        if any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links):
            return n.image
    return [n.image for n in ims if hint in n.image.name and 'Normal' not in n.image.name and 'Rough' not in n.image.name][0]


def paint_skin(L, by, outdir):
    """T_Face_M<n>.png (the body texture with the face painted for preset n) and T_Eye_M<n>.png."""
    import bpy
    import os
    os.makedirs(outdir, exist_ok=True)
    head = by['Body_Head']
    nt = head.material_slots[0].material.node_tree
    img = _base_image(nt, 'Dark')
    W, H = img.size
    src = np.array(img.pixels[:], np.float32).reshape(-1, 4)
    idx, P = _texels(head, W, H)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    ez, ny, nz, ex = L.ez, L.ny, L.nz, L.ex
    zm, zc, yf = nz - 0.035, nz - 0.067, ny + 0.03
    rng = np.random.default_rng(7)
    grain = rng.random(len(P)).astype(np.float32)
    front = 1.0 - _ss(-0.01, 0.03, y)
    lip = np.exp(-0.5 * ((x / 0.021) ** 2 + ((z - zm) / 0.0065) ** 2)) * (1 - _ss(yf + 0.012, yf + 0.025, y))
    lipm = _ss(0.35, 0.65, lip)
    ztop = nz - 0.004 - 0.024 * _ss(0.016, 0.042, ax) + 0.035 * _ss(0.052, 0.07, ax)   # moustache, cheek line, sideburn
    beard = (_ss(L.neck + 0.035, L.neck + 0.06, z) * (1 - _ss(ztop - 0.008, ztop, z)) * front
             * (1 - lipm) * (1 - _ss(0.062, 0.075, ax)))
    side = _ss(0.055, 0.065, ax) * _ss(-0.03, -0.005, y) * (1 - _ss(0.015, 0.03, y)) * (1 - _ss(ez - 0.01, ez + 0.01, z)) * _ss(zc, zc + 0.02, z)
    beard = np.maximum(beard, side)                                  # sideburns into the jaw shadow
    browc = L.bz0 + L.bz2 * (ax - 0.035) ** 2
    brow = np.exp(-0.5 * ((z - browc) / 0.0045) ** 2) * _ss(0.006, 0.012, ax) * (1 - _ss(0.055, 0.065, ax)) * (1 - _ss(-0.06, -0.04, y))
    fore = _ss(ez + 0.028, ez + 0.035, z) * (1 - _ss(ez + 0.07, ez + 0.08, z)) * (1 - _ss(0.035, 0.05, ax)) * (1 - _ss(-0.07, -0.05, y))
    flines = fore * np.exp(-0.5 * ((np.mod((z - ez) / 0.0095 + 0.15 * np.sin(x / 0.012), 1.0) - 0.5) / 0.07) ** 2) * (0.5 + 0.5 * np.cos(x / 0.03))
    crow = sum(np.exp(-0.5 * (_seg(np.c_[ax, y, z], (ex + 0.017, -0.06, ez + o_), (ex + 0.028, -0.045, ez + 1.6 * o_)) / 0.0007) ** 2)
               for o_ in (-0.004, 0.0, 0.004))
    naso = np.exp(-0.5 * (_seg(np.c_[ax, y, z], (0.020, ny + 0.02, nz - 0.002), (0.030, yf + 0.012, zm - 0.004)) / 0.0012) ** 2)
    names = {}
    for n, (name, sk) in enumerate(SKIN.items(), 1):
        c = src[idx, :3].copy()
        dark = sk.get('stubble', 0) * 0.42 * beard * (0.55 + 0.45 * grain)
        dark += sk.get('browPaint', 0) * 0.5 * brow * (0.6 + 0.4 * grain)
        dark += sk.get('lines', 0) * np.clip(0.12 * flines + 0.25 * crow + 0.3 * naso, 0, 1)
        c *= (1 - np.clip(dark, 0, 0.8))[:, None]
        c = c * (1 - lipm[:, None]) + c * np.array(sk.get('lips', (1, 1, 1)), np.float32) * lipm[:, None]
        if sk.get('cheekFlush'):
            fl = np.exp(-0.5 * (((ax - 0.05) / 0.015) ** 2 + ((z - (ez - 0.022)) / 0.012) ** 2)) * front
            c = c * (1 + sk['cheekFlush'] * fl[:, None] * np.array([0.6, -0.1, -0.2], np.float32))
        if sk.get('scar'):
            d = _seg(P, *sk['scar'])
            core, rim = np.exp(-0.5 * (d / 0.0007) ** 2), np.exp(-0.5 * (d / 0.0016) ** 2)
            c = c * (1 - 0.25 * rim[:, None]) + (0.30 * core)[:, None] * np.array([1.0, 0.72, 0.66], np.float32)
        out = src.copy()
        out[idx, :3] = np.clip(c, 0, 1)
        im = bpy.data.images.new('T_Face_M%d' % n, W, H)
        im.pixels.foreach_set(out.ravel())
        im.filepath_raw = os.path.join(outdir, 'T_Face_M%d.png' % n)
        im.file_format = 'PNG'
        im.save()
        bpy.data.images.remove(im)
        names[name] = 'T_Face_M%d.png' % n
    # eye colour: recolour the iris of the eye texture, keeping its light and dark detail
    en = by['Eyes'].material_slots[0].material.node_tree
    eimg = _base_image(en, 'Eye')
    ew, eh = eimg.size
    e = np.array(eimg.pixels[:], np.float32).reshape(-1, 4)
    mx, mn = e[:, :3].max(1), e[:, :3].min(1)
    sat = (mx - mn) / (mx + 1e-6)
    iris = _ss(0.25, 0.45, sat) * (1 - _ss(0.85, 0.95, mx))
    lum = e[:, :3] @ np.array([0.3, 0.55, 0.15], np.float32)
    ref = float(np.average(lum, weights=iris + 1e-6))
    for n, (name, sk) in enumerate(SKIN.items(), 1):
        o = e.copy()
        tgt = np.array(sk['eye'], np.float32) * (lum / ref)[:, None]
        o[:, :3] = e[:, :3] * (1 - iris[:, None]) + np.clip(tgt, 0, 1) * iris[:, None]
        im = bpy.data.images.new('T_Eye_M%d' % n, ew, eh)
        im.pixels.foreach_set(o.ravel())
        im.filepath_raw = os.path.join(outdir, 'T_Eye_M%d.png' % n)
        im.file_format = 'PNG'
        im.save()
        bpy.data.images.remove(im)
    return names


def _add_keys(o, disp):
    """disp: face name -> world displacement (n x 3); adds Basis and the keys."""
    mi = np.array(o.matrix_world.inverted())
    if o.data.shape_keys is None:
        o.shape_key_add(name='Basis', from_mix=False)
    base = np.empty(len(o.data.vertices) * 3)
    o.data.shape_keys.key_blocks[0].data.foreach_get('co', base)
    base = base.reshape(-1, 3)
    for name, d in disp.items():
        if name in o.data.shape_keys.key_blocks:
            o.shape_key_remove(o.data.shape_keys.key_blocks[name])
        kb = o.shape_key_add(name=name, from_mix=False)
        kb.data.foreach_set('co', (base + d @ mi[:3, :3].T).ravel())
        kb.value = 0.0


def _brow_hair(o, P, L):
    """1 on the brow-hair islands of the Brows mesh, 0 on the lashes (islands around the eyes)."""
    me = o.data
    ev = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get('vertices', ev)
    par = np.arange(len(P))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for a, b in ev.reshape(-1, 2):
        ra, rb = root(a), root(b)
        if ra != rb:
            par[ra] = rb
    r = np.array([root(i) for i in range(len(P))])
    out = np.zeros(len(P))
    for g in np.unique(r):
        sel = r == g
        out[sel] = 1.0 if P[sel, 2].mean() > L.ez + 0.008 else 0.0
    return out


def follow(o, kd, P, Dh, L, k=None):
    """Displacement of a mesh lying on the head (garment, brow hair): the skin displacement at
    the closest point of the Body_Head surface (interpolated over its triangle), so a helmet
    keeps its gap and brow hair stays on the skin. kd: (BVH tree, triangles) of Body_Head."""
    from mathutils import Vector
    from mathutils.interpolate import poly_3d_calc
    bvh, tris = kd
    Q = _world(o)
    out = {n: np.zeros_like(Q) for n in Dh}
    for i in np.nonzero(Q[:, 2] > L.neck - 0.01)[0]:
        loc, nor, ti, dist = bvh.find_nearest(Vector(Q[i]))
        if loc is None:
            continue
        t = tris[ti]
        w = np.array(poly_3d_calc([Vector(P[t[0]]), Vector(P[t[1]]), Vector(P[t[2]])], loc))
        for n in Dh:
            out[n][i] = w @ Dh[n][t]
    return out


def build(k, meshes, G=None):
    """Shape keys Face1..Face8 on Body_Head, Eyes, Brows and every Hair_* mesh (the face field),
    and on every garment that sits on the head (the skin displacement at its nearest points);
    the per-face skin and eye textures next to the body's textures."""
    import os
    by = {o.name: o for o in meshes if o.type == 'MESH'}
    L = Landmarks(k, by)
    head = by['Body_Head']
    Ph = _world(head)
    Dh = {n: field(Ph, L, f) for n, f in FACES.items()}
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    head.data.calc_loop_triangles()
    tris = np.empty(len(head.data.loop_triangles) * 3, int)
    head.data.loop_triangles.foreach_get('vertices', tris)
    tris = tris.reshape(-1, 3)
    kd = (BVHTree.FromPolygons([Vector(p) for p in Ph], tris.tolist()), tris)
    for o in targets(meshes):
        P = _world(o)
        if o.name == 'Brows':
            # the brow hair moves with the skin right under it (all its layers alike, so it
            # stays whole), plus its own shape; the lashes below it follow the lids (the field)
            m = _brow_hair(o, P, L)[:, None]
            skin = follow(o, kd, Ph, Dh, L)
            d = {}
            for n, f in FACES.items():
                plain = field(P, L, f)
                d[n] = (1 - m) * plain + m * skin[n] + (field(P, L, f, brows=m[:, 0]) - plain)
            _add_keys(o, d)
            continue
        _add_keys(o, {n: field(P, L, f, eyeball=(o.name == 'Eyes')) for n, f in FACES.items()})
    # garments on the head: hats, helmets, hoods, headbands follow the skin under them
    worn = []
    for o in meshes:
        if o.type != 'MESH' or o.name.startswith('Body_') or o in targets(meshes) or not len(o.data.vertices):
            continue
        Q = _world(o)
        if Q[:, 2].max() < L.neck + 0.03:
            continue
        d = follow(o, kd, Ph, Dh, L)
        if max(np.abs(v).max() for v in d.values()) < 2e-4:
            continue
        _add_keys(o, d)
        worn.append(o.name)
    print('FACES garments following the face:', worn)
    out = os.path.join((G or {}).get('OUT') or os.path.dirname(os.path.abspath(__file__)), 'textures')
    if os.environ.get('FACES_NO_TEX') != '1':
        paint_skin(L, by, out)
        print('FACES textures in', out)
    stats = check(k, by, L)
    print('FACES', len(FACES), 'keys on', [o.name for o in targets(meshes)])
    for n, s in stats.items():
        print('FACE', n, ' '.join('%s=%.2f' % kv for kv in s.items()))
    return stats


def check(k, by, L=None):
    """QA numbers per face (millimetres): seam, cranium, overall, and the lids against the eyeballs."""
    L = L or Landmarks(k, by)
    head = by['Body_Head']
    P = _world(head)
    seam = P[:, 2] <= L.neck + 1e-4
    others = set()
    for n, o in by.items():
        if n.startswith('Body_') and n != 'Body_Head':
            others |= set(map(tuple, np.round(_world(o), 5)))
    seam |= np.array([tuple(p) in others for p in np.round(P, 5)])
    cran = (np.abs(P[:, 0]) < 0.12) & (P[:, 2] > L.neck + 0.03) & ((P[:, 2] > L.ez + 0.03) | (P[:, 1] > 0.045))
    out = {}
    for name, f in FACES.items():
        d = field(P, L, f)
        n = np.linalg.norm(d, axis=1)
        s = {'seam': n[seam].max() * 1e3, 'cranium': n[cran].max() * 1e3, 'max': n.max() * 1e3,
             'face_p50': np.percentile(n[n > 1e-4], 50) * 1e3}
        # lids: skin within 7 mm of an eyeball keeps its distance to that (moved, scaled) eyeball
        sx = np.where(P[:, 0] >= 0, 1.0, -1.0)
        c = np.c_[sx * L.ex, np.full(len(P), L.ey), np.full(len(P), L.ez)]
        r0 = np.linalg.norm(P - c, axis=1) - L.er
        zone = r0 < 0.007
        ce = c + field(c, L, f, eyeball=True)
        r1 = np.linalg.norm(P + d - ce, axis=1) - L.er * (1 + f.get('eyeS', 0.0))
        s['lid_min_clear'] = r1[zone].min() * 1e3
        s['lid_rest_min'] = r0[zone].min() * 1e3
        s['lid_dclear'] = np.abs(r1 - r0)[zone].max() * 1e3
        out[name] = s
    return out
