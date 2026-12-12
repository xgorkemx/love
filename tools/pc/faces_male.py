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

# feature amplitudes in metres (angles in radians, head* and earS/browT are fractions); unset ones are 0.
# One elegant style for all eight (idealised wuxia-portrait heroes): a slim long oval face, a
# slender tapering jaw, a small refined chin, a narrow straight nose with a fine bridge and a
# small tip, a small well-cut mouth, almond eyes with lifted outer corners, thin clean brows.
STYLE = dict(headW=-0.015, faceW=-0.003, jawW=-0.004, chinW=0.0, chinF=0.002, chinD=0.001,
             cheekHollow=0.002, nasion=-0.002, bridge=0.001, noseW=-0.003, tipF=-0.004, noseUp=0.006,
             brow=-0.002, glab=-0.002, lipF=-0.001, mouthW=-0.001, tilt=0.10, lidU=0.05, eyeS=0.0,
             browT=-0.35, browTaper=-0.35, earS=-0.05)


def _face(**kw):
    f = dict(STYLE)
    f.update(kw)
    return f


FACES = {
    # 1  young Han swordsman (20s): the classic hero, long oval face, double-lidded upswept
    #    almond eyes, thin sharp rising brows, straight fine nose
    'Face1': _face(headH=0.02, faceL=0.003, tilt=0.16, lidU=0.02, browA=0.20, browT=-0.40, browZ=0.001, chinF=0.003),
    # 2  steppe rider (20s): broader slim jaw and cheekbones, small wide-set monolid eyes,
    #    low bridge, thick straight brows, fuller lips
    'Face2': _face(headW=0.0, faceW=0.002, cheek=0.005, cheekW=0.007, jawW=0.002, jawLine=0.004, chinW=0.002, faceL=-0.003,
                   nasion=-0.005, bridge=-0.002, lidU=0.17, lidL=0.07, epi=0.12, tilt=0.13, eyeS=-0.06, eyeX=0.003,
                   browA=0.0, browT=-0.15, brow=0.0, lipF=0.002),
    # 3  the elder sword master (late 40s): long lean face, hollow cheeks, heavy calm lids,
    #    thin level brows, thin lips (thin moustache and goatee are a hair piece)
    'Face3': _face(headH=0.02, faceL=0.007, cheekHollow=0.007, cheek=0.002, lidU=0.15, lidL=0.03, tilt=0.05,
                   eyeY=0.0015, bridge=0.003, browA=0.0, browT=-0.30, brow=0.002, glab=0.001, chinD=0.003, lipF=-0.003),
    # 4  young scholar (about 20): the softest face, large bright double-lidded eyes, thin
    #    arched brows set high, small full lips, short chin
    'Face4': _face(faceL=-0.004, eyeS=0.07, eyeX=-0.001, lidU=-0.03, tilt=0.07, browA=-0.15, browZ=0.002, browT=-0.40,
                   lipF=0.004, mouthW=-0.002, chinF=0.0, chinD=0.0, cheek=0.002, cheekHollow=0.0),
    # 5  mountain archer (20s): the narrowest face, close-set narrow monolid eyes strongly
    #    lifted, very thin straight sharp brows, thin lips
    'Face5': _face(headW=-0.035, headH=0.02, faceL=0.004, cheekHigh=0.003, lidU=0.15, lidL=0.06, epi=0.10, tilt=0.22,
                   eyeS=-0.04, eyeX=-0.002, browA=0.25, browT=-0.45, lipF=-0.002),
    # 6  caravan blade (30s): broader squarer slim jaw, deeper eyes, thick level brows, a hint
    #    of a hump on the nose, fuller lips, fine stubble (texture)
    'Face6': _face(headW=0.0, jawW=0.004, jawLine=0.006, chinW=0.003, eyeY=0.002, bridge=0.003, hump=0.002, lidU=0.08,
                   tilt=0.07, browA=0.0, browT=-0.10, brow=0.003, glab=0.0, lipF=0.002),
    # 7  Sogdian noble lancer (20s): long face, high straight nose, large double-lidded eyes
    #    under soft full arches, full lips
    'Face7': _face(headH=0.02, faceL=0.004, nasion=0.003, bridge=0.005, eyeS=0.05, lidU=0.0, tilt=0.05,
                   eyeY=0.0015, browA=-0.10, browT=-0.20, brow=0.002, glab=0.001, lipF=0.003, mouthW=0.0),
    # 8  western knight (30s): slim long face, high bridge, deep-set eyes under a firm brow,
    #    straight brows, thin lips, firm squarer chin with a faint cleft
    'Face8': _face(headH=0.03, headD=0.02, faceL=0.005, nasion=0.004, bridge=0.006, eyeY=0.004, eyeS=-0.02, tilt=-0.02,
                   lidU=0.06, brow=0.005, glab=0.003, jawW=0.001, jawLine=0.005, chinF=0.004, chinW=0.004, cleft=0.0015,
                   browA=-0.05, browT=-0.25, lipF=-0.002),
}
# slightly larger, more open eyes on every face (the lash line reads lighter)
for _f in FACES.values():
    _f['eyeS'] = _f.get('eyeS', 0.0) + 0.04
    _f['lidU'] = _f.get('lidU', 0.0) - 0.02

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
        thick = np.maximum(a('browT') + a('browTaper') * _ss(0.028, 0.06, ax), -0.8)   # thinner toward the tail
        dz = thick * (P[:, 2] - zc) + a('browA') * (ax - 0.03) + a('browZ')
        out[:, 2] += m * dz
    return out - P


# per-face skin paint (on a copy of the body texture, head region only) and eye colour
SKIN = {
    'Face1': dict(smooth=0.6, lips=(1.05, 0.93, 0.92), browPaint=0.12, eye=(0.20, 0.12, 0.07)),
    'Face2': dict(smooth=0.6, lips=(1.03, 0.92, 0.90), browPaint=0.20, cheekFlush=0.06, eye=(0.18, 0.11, 0.06)),
    'Face3': dict(smooth=0.5, lips=(0.99, 0.90, 0.88), browPaint=0.15, lines=0.15, eye=(0.22, 0.13, 0.07)),
    'Face4': dict(smooth=0.7, lips=(1.10, 0.92, 0.92), browPaint=0.10, warm=(1.0, 0.955, 0.87), cheekFlush=0.08, eye=(0.20, 0.12, 0.07)),
    'Face5': dict(smooth=0.6, lips=(1.04, 0.93, 0.92), browPaint=0.12, eye=(0.18, 0.11, 0.06)),
    'Face6': dict(smooth=0.5, stubble=0.15, lips=(1.02, 0.91, 0.89), browPaint=0.15, eye=(0.40, 0.27, 0.10)),
    'Face7': dict(smooth=0.6, lips=(1.03, 0.89, 0.88), browPaint=0.15, eye=(0.32, 0.30, 0.14)),
    'Face8': dict(smooth=0.6, lips=(1.07, 0.91, 0.90), browPaint=0.12, warm=(1.0, 0.955, 0.87), cheekFlush=0.07, eye=(0.30, 0.42, 0.55)),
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


def _box(a, r):
    """Box blur of an H x W x C image (radius r pixels)."""
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode='edge'), axis=ax, dtype=np.float64)
        n = a.shape[ax]
        a = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(0, n), axis=ax)) / (2 * r + 1)).astype(np.float32)
    return a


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
    # a smooth, even complexion: a soft blur of the texture, blended in on the head
    img3 = src[:, :3].reshape(H, W, 3)
    blur = img3
    for _ in range(3):
        blur = _box(blur, 5)
    blur = blur.reshape(-1, 3)[idx]
    nose = np.exp(-0.5 * ((x / 0.016) ** 2 + ((z - (nz + 0.004)) / 0.014) ** 2)) * (1 - _ss(-0.07, -0.05, y))
    chk = (np.abs(ax - 0.045) < 0.01) & (np.abs(z - (ez - 0.03)) < 0.01) & (y < -0.04)
    cheek_tone = src[idx[chk], :3].mean(0)
    names = {}
    for n, (name, sk) in enumerate(SKIN.items(), 1):
        c = src[idx, :3].copy()
        sm = sk.get('smooth', 0.0)
        c = c * (1 - sm) + blur * sm
        dark = sk.get('stubble', 0) * 0.42 * beard * (0.55 + 0.45 * grain)
        dark += sk.get('browPaint', 0) * 0.5 * brow * (0.6 + 0.4 * grain)
        dark += sk.get('lines', 0) * np.clip(0.12 * flines + 0.25 * crow + 0.3 * naso, 0, 1)
        c *= (1 - np.clip(dark, 0, 0.8))[:, None]
        c = c * (1 - lipm[:, None]) + c * np.array(sk.get('lips', (1, 1, 1)), np.float32) * lipm[:, None]
        # the nose tip and wings take the tone of the cheeks (no red tip)
        c = c * (1 - 0.85 * nose[:, None]) + cheek_tone * 0.85 * nose[:, None] * (c.mean(1, keepdims=True) / cheek_tone.mean())
        # a little warmth on the face (fading out down the neck to the seam) and a soft cheek flush
        wm = _ss(L.neck + 0.02, L.neck + 0.07, z)[:, None]
        c = c * (1 - wm) + c * np.array(sk.get('warm', (1.0, 0.985, 0.95)), np.float32) * wm
        fl = np.exp(-0.5 * (((ax - 0.048) / 0.017) ** 2 + ((z - (ez - 0.024)) / 0.014) ** 2)) * front
        c = c * (1 + sk.get('cheekFlush', 0.05) * fl[:, None] * np.array([0.6, -0.1, -0.2], np.float32))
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
    the per-face skin and eye textures next to the body's textures. Returns the new objects it
    made (the sculpted hair meshes); build_characters adds them to its export list."""
    import os
    by = {o.name: o for o in meshes if o.type == 'MESH'}
    # the sculpted hair pieces first, so they take the keys like the other head pieces
    hair = build_hair(k, by, G)
    meshes = list(meshes) + hair
    by.update({o.name: o for o in hair})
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
    return hair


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


# ------------------------------------------------------------------ sculpted hair
# Solid, stylised hair pieces (a shell on the cranium with combed strand grooves, plus swept
# tubes for buns, tails and locks), one mesh per style, rigid on the head bone like the kit's
# Hair_* meshes; they take the FaceN keys like the other head pieces.
HAIR_STYLES = ['Hair_Topknot', 'Hair_LowPonytail', 'Hair_SlickedKnot', 'Hair_CrownBun', 'Hair_WarriorCut',
               'Hair_LongFlowing', 'Hair_MoustacheGoatee']


def _frames(pts):
    """Tangents and a parallel-transported normal / binormal along a polyline."""
    T = np.gradient(pts, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    ref = np.array([1.0, 0.0, 0.0]) if abs(T[0, 0]) < 0.9 else np.array([0.0, 0.0, 1.0])
    N = np.zeros_like(pts)
    n = ref - T[0] * (ref @ T[0])
    n /= np.linalg.norm(n)
    for i in range(len(pts)):
        n = n - T[i] * (n @ T[i])
        n /= np.linalg.norm(n) + 1e-12
        N[i] = n
    return T, N, np.cross(T, N)


def _sweep(G, pts, radii, ratio=1.0, k=8, amp=0.10, seg=24, mat=0, side=None, closed=False):
    """A tube along pts (n x 3) with radius radii (n), flattened by ratio along the binormal,
    with k strand grooves around it. side: a world direction the flat side faces."""
    pts = np.asarray(pts, float)
    T, N, B = _frames(pts)
    if side is not None:
        s = np.asarray(side, float)
        N = s - T * (T @ s)[:, None]
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        B = np.cross(T, N)
    th = np.arange(seg) / seg * 2 * np.pi
    prof = 1.0 + amp * np.cos(k * th) - amp * 0.3 * np.cos(2 * k * th)
    rings = []
    for i in range(len(pts)):
        r = radii[i] * prof
        ring = pts[i] + (np.cos(th) * r)[:, None] * B[i] * 1.0 + (np.sin(th) * r * ratio)[:, None] * N[i]
        rings.append(ring)
    V = np.array(rings).reshape(-1, 3)
    F = []
    n = len(pts)
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        a, b = i * seg, ((i + 1) % n) * seg
        for j in range(seg):
            F.append((a + j, a + (j + 1) % seg, b + (j + 1) % seg, b + j))
    UV = np.c_[np.tile(np.arange(seg) / seg, n), np.repeat(np.linspace(0, 1, n) * np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() * 6, seg)]
    caps = [] if closed else [0, n - 1]
    return V, F, UV, caps, seg, mat


def _spline(ctrl, n=40):
    """Catmull-Rom through control points."""
    c = np.asarray(ctrl, float)
    c = np.vstack([c[0] * 2 - c[1], c, c[-1] * 2 - c[-2]])
    out = []
    for i in range(1, len(c) - 2):
        p0, p1, p2, p3 = c[i - 1], c[i], c[i + 1], c[i + 2]
        for t in np.linspace(0, 1, max(2, n // (len(c) - 3)), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(c[-2])
    return np.array(out)


class _Body:
    """BVH of the whole rest body, to keep tails and locks off the skin."""

    def __init__(self, by):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        V, F, off = [], [], 0
        for n, o in by.items():
            if n.startswith('Body_'):
                P = _world(o)
                V += [Vector(p) for p in P]
                F += [[off + i for i in p.vertices] for p in o.data.polygons]
                off += len(P)
        self.bvh = BVHTree.FromPolygons(V, F)

    def keep_out(self, pts, radii, gap=0.003, iters=3):
        from mathutils import Vector
        pts = np.array(pts, float)
        for _ in range(iters):
            for i, p in enumerate(pts):
                loc, nor, _, d = self.bvh.find_nearest(Vector(p))
                if loc is None:
                    continue
                v = Vector(p) - loc
                sd = d if v.dot(nor) >= 0 else -d
                need = radii[i] + gap
                if sd < need:
                    pts[i] = np.array(loc + nor * need)
            # keep the strand smooth after the pushes
            pts[1:-1] = 0.25 * pts[:-2] + 0.5 * pts[1:-1] + 0.25 * pts[2:]
        return pts

    def snap(self, pts, off):
        from mathutils import Vector
        out = []
        for p in pts:
            loc, nor, _, d = self.bvh.find_nearest(Vector(p))
            out.append(np.array(loc + nor * off))
        return np.array(out)


SWEPT_FRONT = 0.070    # the hairline 'front' of the swept-back (tied-up) styles


def _hairline(L, P, front=0.048, nape=0.075):
    """Height of the hairline around the head at each point's azimuth (0 = forehead)."""
    th = np.degrees(np.abs(np.arctan2(P[:, 0], -(P[:, 1] - 0.01))))
    ez = L.ez
    f = front - 0.006
    tab_a = [0, 15, 30, 45, 60, 75, 90, 108, 125, 145, 180]
    if front >= SWEPT_FRONT - 0.01:     # hair combed back: a natural, high, gently rounded hairline (no fringe)
        tab_z = [ez + f, ez + f - 0.003, ez + f - 0.010, ez + f - 0.019, ez + 0.032, ez + 0.019, ez + 0.010,
                 ez + 0.003, ez - 0.03, L.neck + nape + 0.012, L.neck + nape]
        return np.interp(th, tab_a, tab_z)
    tab_z = [ez + f - 0.011, ez + f - 0.005, ez + f + 0.004, ez + f + 0.003, ez + 0.030, ez + 0.019, ez + 0.010, ez + 0.003, ez - 0.03,
             L.neck + nape + 0.012, L.neck + nape]
    return np.interp(th, tab_a, tab_z)


def _shell(G, L, head, flow, t0, t1, grooves=40, amp=0.0008, front=0.048, nape=0.075, cuts=3):
    """The cranium shell: Body_Head faces above the hairline, pushed out (t0 at the hairline
    rising by t1 on the crown) with grooves combed along `flow` ('up' to the crown, 'back' to
    a point at height flow_z behind the head)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(head.data)
    mw = head.matrix_world
    bm.transform(mw)
    hl = lambda p: _hairline(L, np.array([p]), front, nape)[0]
    ear = np.array([0.088, 0.025, L.ez - 0.008])
    kill = []
    for f in bm.faces:
        c = np.array(f.calc_center_median())
        if c[2] < hl(c) - 0.02 or np.linalg.norm(np.abs(c) * [1, 0, 0] + c * [0, 1, 1] - ear) < 0.026 or abs(c[0]) > 0.12:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True, smooth=1.0)
    # a clean hairline: cut the fine faces again along the line
    kill = []
    for f in bm.faces:
        c = np.array(f.calc_center_median())
        if cuts and c[2] < hl(c) - 0.002:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # put the boundary exactly on the hairline curve, back on the skin: a clean, soft edge
    from mathutils.bvhtree import BVHTree
    hb = bmesh.new(); hb.from_mesh(head.data); hb.transform(mw)
    hbvh = BVHTree.FromBMesh(hb)
    for _ in range(2):
        for v in [v for v in bm.verts if v.is_boundary]:
            p = np.array(v.co[:])
            p[2] = hl(p) if abs(p[0]) < 0.11 and p[2] > L.ez - 0.02 else p[2]
            loc = hbvh.find_nearest(mathvec(p))[0]
            if loc is not None:
                v.co = loc
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    hb.free()
    inner = [v for v in bm.verts if not v.is_boundary]
    bm.normal_update()
    P = np.array([v.co[:] for v in bm.verts])
    Nn = np.array([v.normal[:] for v in bm.verts])
    h = _hairline(L, P, front, nape)
    rise = _ss(-0.002, 0.02, P[:, 2] - h)
    top = _ss(L.ez + 0.03, L.ez + 0.11, P[:, 2])
    if flow == 'up':
        coord = np.arctan2(P[:, 0], -(P[:, 1] - 0.0))
    else:
        coord = np.arctan2(P[:, 0], P[:, 2] - flow)
    g = 0.5 + 0.5 * np.cos(grooves * coord)
    de = np.linalg.norm(np.abs(P) * [1, 0, 0] + P * [0, 1, 1] - ear, axis=1)
    rise = rise * _ss(0.026, 0.042, de)     # thin out round the ear opening (no ring round the ear)
    t = (t0 + t1 * top) * rise + 0.0003 + amp * (g - 0.5) * 2 * rise
    for v, d, n_ in zip(bm.verts, t, Nn):
        v.co += mathvec(n_ * d)
    for _ in range(1):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # a thin inner wall so the shell is closed and reads solid from below
    V = np.array([v.co[:] for v in bm.verts])
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    uv = np.c_[(coord / (2 * np.pi)) % 1.0, np.full(len(P), 0.5)]
    bm.free()
    return V, F, uv


def mathvec(a):
    from mathutils import Vector
    return Vector(a)


def _ring(c, R, r, axis='z', seg=32, k=0, amp=0.0):
    """A torus (hair band / ribbon) of radius R around centre c."""
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    if axis == 'z':
        pts = np.c_[c[0] + R * np.cos(a), c[1] + R * np.sin(a), np.full(seg, c[2])]
    else:   # around the y axis (a band around a tail running down the back)
        pts = np.c_[c[0] + R * np.cos(a), np.full(seg, c[1]), c[2] + R * np.sin(a)]
    return pts, np.full(seg, r)



# ---- clump hair: many tapered, flattened strands grown over the scalp along a combed field
NB = 16     # brightness bands in the hair texture (u); each clump picks one, so strands read apart


def _strand(path, w0, thin, ratio=0.38, sides=4, twist=0.0, band=0, mat=0, wprof=None, pw=1.6, r0=0.5, flat0=1.0):
    """A clump along path (n x 3): a flattened tube (sides 4-6) of half-width w0*wprof, thin along
    `thin` (n x 3, e.g. the scalp normal), twisted by `twist` radians root to tip. UV: u inside the
    clump's brightness band, v root (0) to tip (1)."""
    path = np.asarray(path, float)
    n = len(path)
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    th = np.asarray(thin, float)
    th = th - T * np.sum(T * th, axis=1, keepdims=True)
    th /= np.linalg.norm(th, axis=1, keepdims=True) + 1e-12
    wd = np.cross(T, th)
    t = np.linspace(0, 1, n)
    if wprof is None:
        wprof = (r0 + (1 - r0) * _ss(0, 0.3, t)) * (1 - 0.93 * t ** pw)
    w = w0 * np.asarray(wprof)
    a0 = np.arange(sides) / sides * 2 * np.pi
    V, UV = [], []
    for i in range(n):
        a = a0 + twist * t[i]
        rt = ratio * (flat0 + (1 - flat0) * _ss(0, 0.25, t[i]))
        V.append(path[i] + w[i] * (np.cos(a)[:, None] * wd[i] + rt * np.sin(a)[:, None] * th[i]))
        UV.append(np.c_[(band + 0.15 + 0.7 * np.arange(sides) / sides) / NB, np.full(sides, t[i])])
    F = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j)
         for i in range(n - 1) for j in range(sides)]
    return np.vstack(V), F, np.vstack(UV), [], sides, mat


class _Grower:
    """Grows clump paths: hugging the scalp (snapped to the head at an offset), then, below a
    release height, falling freely under a 'gravity' direction while kept off the body."""

    def __init__(self, head, body, L):
        import bmesh
        from mathutils.bvhtree import BVHTree
        bm = bmesh.new()
        bm.from_mesh(head.data)
        bm.transform(head.matrix_world)
        self.hb = BVHTree.FromBMesh(bm)
        bm.free()
        self.body = body
        self.L = L

    def near(self, p, bvh=None):
        loc, nor, _, _ = (bvh or self.hb).find_nearest(mathvec(p))
        return np.array(loc), np.array(nor)

    def grow(self, root, dirf, n, step, off, zfree=None, grav=(0, 0.35, -1), inertia=0.5, stop=None, curl=0.0, rng=None, fstep=None):
        """root: a point near the scalp; dirf(p) -> wanted direction on the scalp; off: n offsets
        above the skin; zfree: below this height the strand falls (gravity) instead of hugging;
        stop(p) -> True ends the scalp part (e.g. reaching a knot). Returns path, thin dirs."""
        g = np.asarray(grav, float)
        g /= np.linalg.norm(g)
        loc, nn = self.near(root)
        p = loc + nn * off[0]
        P, N = [p], [nn]
        d = None
        free = False
        ph = rng.random() * 6.3 if rng is not None else 0.0
        for i in range(1, n):
            if not free and zfree is not None and p[2] < zfree and d is not None and d[2] < 0.2:
                free = True
            if free:
                d = inertia * d + (1 - inertia) * g
                d /= np.linalg.norm(d)
                q = p + d * (fstep or step)
                if curl:
                    side = np.cross(d, [0, 0, 1.0])
                    side /= np.linalg.norm(side) + 1e-9
                    q = q + side * curl * np.sin(ph + i * 0.9) * (fstep or step)
                loc, nor, _, dist = self.body.bvh.find_nearest(mathvec(q))
                loc, nor = np.array(loc), np.array(nor)
                sd = dist if (q - loc) @ nor >= 0 else -dist
                if sd < off[i]:
                    q = loc + nor * off[i]
                rad = np.array([q[0], q[1] - 0.03, 0.0])
                tn = rad / (np.linalg.norm(rad) + 1e-9)
                d = (q - p) / (np.linalg.norm(q - p) + 1e-9)
                p = q
                P.append(p)
                N.append(tn)
                continue
            w = np.asarray(dirf(p), float)
            w = w - nn * (w @ nn)
            w /= np.linalg.norm(w) + 1e-12
            d = w if d is None else (0.35 * d + 0.65 * w) / np.linalg.norm(0.35 * d + 0.65 * w)
            q = p + d * step
            loc, nn = self.near(q)
            p_new = loc + nn * off[i]
            d = (p_new - p) / (np.linalg.norm(p_new - p) + 1e-9)
            p = p_new
            P.append(p)
            N.append(nn)
            if stop is not None and stop(p):
                break
        return np.array(P), np.array(N)


def _hairline_soft(L, P, front=0.048):
    """The hairline with a soft irregular wobble (a few mm) so no edge reads straight."""
    az = np.arctan2(P[:, 0], -(P[:, 1] - 0.01))
    return _hairline(L, P, front) + 0.0028 * np.sin(az * 13 + 0.7) + 0.0016 * np.sin(az * 29 + 2.1) - 0.004 * np.exp(-0.5 * (az / 0.12) ** 2)


def _roots(head, L, N, rng, front=0.048, keep=None, rmin=None, rowr=0.0065):
    """About N clump roots on the scalp (dart throwing on the head triangles above the soft
    hairline), plus a finer row along the hairline itself. Returns (points, is_hairline_row)."""
    P = _world(head)
    me = head.data
    me.calc_loop_triangles()
    tri = np.array([t.vertices[:] for t in me.loop_triangles])
    A, B, C = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    cen = (A + B + C) / 3
    ear = np.array([0.088, 0.025, L.ez - 0.008])
    ok = (cen[:, 2] > _hairline_soft(L, cen, front)) & (np.abs(cen[:, 0]) < 0.115) & (cen[:, 2] > L.neck + 0.05)
    ok &= np.linalg.norm(np.abs(cen) * [1, 0, 0] + cen * [0, 1, 1] - ear, axis=1) > 0.030
    if keep is not None:
        ok &= keep(cen)
    idx = np.nonzero(ok)[0]
    pr = area[idx] / area[idx].sum()
    m = N * 40
    ti = rng.choice(idx, m, p=pr)
    u, v = rng.random(m), rng.random(m)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    cand = A[ti] + u[:, None] * (B[ti] - A[ti]) + v[:, None] * (C[ti] - A[ti])
    cand = cand[cand[:, 2] > _hairline_soft(L, cand, front) + 0.002]
    r = rmin or np.sqrt(area[idx].sum() / N) * 0.85
    acc = []
    for c in cand:
        if not acc or np.min(np.linalg.norm(np.array(acc) - c, axis=1)) > r:
            acc.append(c)
    # the hairline row: thin clumps right at the (soft) line
    hl = _hairline_soft(L, cand, front)
    band = cand[(cand[:, 2] < hl + 0.006) & (cand[:, 1] < 0.03)]
    row = []
    for c in band:
        if not row or np.min(np.linalg.norm(np.array(row) - c, axis=1)) > rowr:
            row.append(c)
    pts = np.array(acc + row)
    return pts, np.r_[np.zeros(len(acc), bool), np.ones(len(row), bool)]


def _offsets(n, w0, ratio, lay, base=0.0012, lift=0.0, pw=1.6):
    t = np.linspace(0, 1, n)
    wprof = (0.5 + 0.5 * _ss(0, 0.22, t)) * (1 - 0.93 * t ** pw)
    return base + w0 * wprof * ratio + lay * _ss(0, 0.35, t) + lift * t ** 2


def _wrap_bun(c, R, n, rng, scale=(1, 1, 0.85), w0=0.006, ratio=0.45, sides=4, pts=10):
    """A rounded bun of n clumps wrapped round centre c (radius R)."""
    out = []
    for i in range(n):
        ax = rng.normal(size=3) * [1, 1, 0.35]
        ax /= np.linalg.norm(ax)
        e1 = np.cross(ax, [0.3, 0.2, 1.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ax, e1)
        a = rng.random() * 6.3 + np.linspace(0, 3.6 + rng.random() * 1.6, pts)
        rr = R * (0.88 + 0.22 * (i / n)) 
        p = c + rr * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2) * scale
        th = (p - c) / np.linalg.norm(p - c, axis=1, keepdims=True)
        t = np.linspace(0, 1, pts)
        wp = np.sin(np.pi * np.clip(t * 0.9 + 0.05, 0, 1)) ** 0.6
        out.append(_strand(p, w0, th, ratio, sides, rng.normal() * 0.4, int(rng.integers(NB)), 0, wp))
    return out


def build_hair(k, by, G=None):
    """All seven male hair meshes: Hair_WarriorCut from the clump generator below (make_hair),
    the others from hair_male.py (combed clumps over an inner layer, soft tucked hairline, the
    technique of hair_female.py). FACES_OLD_HAIR=1 builds all seven with make_hair (the earlier
    versions, kept for comparison)."""
    import os
    if os.environ.get('FACES_OLD_HAIR') == '1':
        return make_hair(k, by, G)
    import hair_male
    L = Landmarks(k, by)
    e = _world(by['Eyes'])
    q = e[e[:, 0] > 0]
    hm = _hair_material()
    objs = make_hair(k, by, G, names=('Hair_WarriorCut',))
    objs += hair_male.build(k, by, (q.max(0) + q.min(0)) / 2, L.neck, hm, G)
    order = {n: i for i, n in enumerate(HAIR_STYLES)}
    return sorted(objs, key=lambda o: order.get(o.name, 99))


def make_hair(k, by, G=None, names=None):
    """Build the sculpted hair meshes (rest pose, world space). Returns the new objects.
    names: build only these styles (default all; build() uses it for Hair_WarriorCut only)."""
    want = lambda n: names is None or n in names
    import bpy
    import bmesh
    L = Landmarks(k, by)
    body = _Body(by)
    head = by['Body_Head']
    arm = head.parent if head.parent and head.parent.type == 'ARMATURE' else bpy.data.objects.get('Armature')
    T = max(_world(head)[:, 2])
    ez, ny, nz = L.ez, L.ny, L.nz
    zm, zc, yf = nz - 0.035, nz - 0.067, ny + 0.03
    hm = _hair_material()
    cm = bpy.data.materials.get('M_Silk') or _plain_mat('M_HairCloth', (0.7, 0.15, 0.12), 0.5)
    gm = bpy.data.materials.get('M_Jade') or _plain_mat('M_HairJade', (0.3, 0.7, 0.5), 0.2)
    pm = bpy.data.materials.get('M_Metal') or _plain_mat('M_HairGold', (0.8, 0.65, 0.3), 0.3, 0.9)

    def back(z, x=0.0, gap=0.0):
        """A point on the back surface of the body at height z (pushed out by gap)."""
        from mathutils import Vector
        hit = body.bvh.ray_cast(Vector((x, 0.5, z)), Vector((0, -1, 0)))
        y = hit[0].y if hit[0] is not None else 0.1
        return np.array([x, y + gap, z])

    def tail(ctrl, r0, r1, ratio=1.0, k_=10, amp=0.10, n=40, gap=0.004, side=None, mat=0, power=1.0):
        pts = _spline(ctrl, n)
        t = np.linspace(0, 1, len(pts)) ** power
        radii = r0 + (r1 - r0) * t
        radii[-1] = max(radii[-1] * 0.3, 0.0008)
        pts = body.keep_out(pts, radii * max(ratio, 0.5), gap)
        return _sweep(G, pts, radii, ratio, k_, amp, mat=mat, side=side)

    def lock(sx, z0, z1, r0=0.007, r1=0.002, out=0.0):
        """A side lock from the temple down in front of the ear."""
        c = [(sx * 0.064, -0.040, ez + 0.044), (sx * (0.078 + out), -0.026, ez + 0.006),
             (sx * (0.081 + out), -0.020, z0 + 0.5 * (z1 - z0) + 0.02), (sx * (0.080 + out), -0.022, z1)]
        return tail(c, r0 * 0.7, r1, ratio=0.8, k_=6, amp=0.15, side=(0.4 * sx, -1, 0), gap=0.002)

    styles = {}
    gr = _Grower(head, body, L)
    rng = np.random.default_rng(7)
    ear = np.array([0.088, 0.025, ez - 0.008])

    def under(flow, front=0.056, nape=0.075):
        """The thin inner layer under the clumps (no scalp shows), its edge set back behind the
        hairline so the clumps overlap it."""
        return _shell(G, L, head, flow, 0.0002, 0.0006, grooves=40, amp=0.0, front=front, nape=nape, cuts=0)   # skin-tight: never above the clumps

    def scalp(target, n=8, w0=0.0095, ratio=0.30, sides=4, lay=0.004, keep=None, N=120, front=0.048,
              zfree=None, grav=(0, 0.35, -1), nfree=0, fstep=0.016, stop_r=None, lift=0.0, length=None,
              curl=0.0, step_min=0.006, rowr=0.005, upfront=0.0, pw=1.6, swept=False):
        """Clumps from roots over the scalp. target(p) gives the combing direction (a function)
        or a point (combed to it). swept: combed back from the hairline (full roots on a clean
        curved line, tapering toward the knot) instead of a soft fringe of tips."""
        if swept:
            front = SWEPT_FRONT
        roots, row = _roots(head, L, N, rng, front, keep, rowr=rowr)
        out = []
        for r_, is_row in zip(roots, row):
            if callable(target):
                dirf = target
                dist = length or 0.09
                stop = None
            else:
                K = np.asarray(target, float)
                dirf = lambda p, K=K: (K - p) / np.linalg.norm(K - p) + upfront * np.array([0, 0.4, 1.0]) * (1 - _ss(-0.03, 0.03, p[1]))
                dist = np.linalg.norm(K - r_) * 1.2
                stop = (lambda p, K=K: np.linalg.norm(p - K) < stop_r) if stop_r else None
            az = abs(np.arctan2(r_[0], -(r_[1] - 0.01)))
            w = w0 * (rng.uniform(0.8, 1.3) if is_row else rng.uniform(0.75, 1.2)) * (0.7 if 0.8 < az < 1.9 and r_[2] < ez + 0.03 else 1.0)
            nn = n + nfree - (int(rng.integers(0, 3)) if n > 6 else 0)   # lengths vary a little
            # near the hairline the roots are staggered a few mm down and every clump starts as a
            # fine point, so the front edge is a soft zigzag of tips, never a straight line
            near = r_[2] < _hairline_soft(L, r_[None], front)[0] + 0.014
            if is_row or near:
                r_ = r_ + np.array([0.0, 0.0, -rng.uniform(0.0, 0.002 if swept else (0.011 if is_row else 0.006))])
                w *= rng.uniform(0.5, 0.85) if w0 > 0.0105 else 1.0      # broad styles: finer clumps at the front
            ly = (0.3 if is_row else rng.uniform(0.15, 1.0)) * lay * (1 + 2.0 * _ss(ez + 0.04, ez + 0.10, r_[2]))
            # clumps from the hairline lie flat (no tufts standing off the forehead)
            ly *= 0.25 + 0.75 * _ss(0.008, 0.035, r_[2] - _hairline_soft(L, r_[None], front)[0])
            off = _offsets(nn, w, ratio, ly, lift=lift, pw=pw)
            if swept:      # the roots come out of the skin flush (no lip that reads as a fringe edge)
                off = off * (0.45 + 0.55 * _ss(0, 0.2, np.linspace(0, 1, nn)))
            step = max(step_min, dist / (n - 1))
            path, th = gr.grow(r_, dirf, nn, step, off, zfree=zfree, grav=grav, stop=stop, curl=curl, rng=rng,
                               fstep=fstep if nfree else None)
            if nfree and len(path) < nn:
                pass
            if len(path) < 3:
                continue
            out.append(_strand(path, w, th, ratio, sides, rng.normal() * 0.12, int(rng.integers(NB)), 0, pw=pw,
                               r0=rng.uniform(0.45, 0.7) if swept else (rng.uniform(0.3, 0.6) if (is_row or near) else 0.4),
                               flat0=0.3 if swept else 1.0))
        return out

    def hang(starts, n, step, w0, grav, sides=4, ratio=0.4, off=0.006, curl=0.25, inertia=0.6, d0=None, pw=2.5):
        """Free clumps hanging from given start points (tails, locks)."""
        out = []
        for s in starts:
            o = np.full(n, off)
            P, N = [np.asarray(s, float)], [np.array([0, 1.0, 0])]
            d = np.asarray(d0 if d0 is not None else grav, float)
            d /= np.linalg.norm(d)
            g = np.asarray(grav, float) / np.linalg.norm(grav)
            ph = rng.random() * 6.3
            p = P[0]
            for i in range(1, n):
                d = inertia * d + (1 - inertia) * g
                d /= np.linalg.norm(d)
                side = np.cross(d, [0, 0, 1.0])
                side /= np.linalg.norm(side) + 1e-9
                q = p + d * step + side * curl * np.sin(ph + i * 0.8) * step
                loc, nor, _, dist = body.bvh.find_nearest(mathvec(q))
                loc, nor = np.array(loc), np.array(nor)
                sd = dist if (q - loc) @ nor >= 0 else -dist
                if sd < o[i]:
                    q = loc + nor * o[i]
                d = (q - p) / (np.linalg.norm(q - p) + 1e-9)
                p = q
                P.append(p)
                rad = np.array([p[0], p[1] - 0.03, 0.0])
                N.append(rad / (np.linalg.norm(rad) + 1e-9))
            N[0] = N[1]
            out.append(_strand(np.array(P), w0 * rng.uniform(0.8, 1.2), np.array(N), ratio, sides, rng.normal() * 0.6,
                               int(rng.integers(NB)), 0, pw=pw))
        return out

    def lockset(sx, z1, k_=4, w0=0.0045, front=True):
        """A face-framing lock: k_ clumps from the temple, curving down beside the cheek."""
        out = []
        for j in range(k_):
            jx = rng.normal() * 0.003
            c = _spline([(sx * (0.062 + 0.004 * j), -0.032 + 0.002 * j, ez + 0.046 - 0.002 * j),
                         (sx * (0.079 + abs(jx)), -0.024 + 0.003 * j, ez + 0.004),
                         (sx * (0.083 + jx), -0.024 + 0.003 * j, 0.5 * (ez + z1)),
                         (sx * (0.082 + jx + 0.004 * np.sin(j)), -0.028 + 0.004 * j, z1 - 0.01 * j)], 12)
            c = body.keep_out(c, np.full(len(c), w0 * 0.45 + 0.001), 0.002)
            th = np.tile([sx * 1.0, -0.35, 0.0], (len(c), 1))
            out.append(_strand(c, w0 * rng.uniform(0.85, 1.15), th, 0.45, 5, rng.normal() * 0.5, int(rng.integers(NB)), 0))
        return out

    def tail_cloth(s, sx, length=0.08):
        s = np.asarray(s, float)
        return tail([s, s + (sx * 0.006, 0.02, -0.03), s + (sx * 0.010, 0.03, -length)], 0.0065, 0.0055, ratio=0.15, k_=0,
                    amp=0.0, mat=1, side=(0, 1, 0), gap=0.006)

    if want('Hair_Topknot'):
        # 1  high topknot: everything combed up to a rounded wrapped bun with a cloth band, pin, tail
        K = np.array([0.0, 0.012, T + 0.004])
        Bc = K + (0, 0, 0.016)
        parts = [under('up', front=SWEPT_FRONT + 0.003)]
        parts += scalp(K, n=9, stop_r=0.013, lay=0.004, N=100, swept=True)
        parts += _wrap_bun(Bc, 0.019, 26, rng)
        parts.append(_sweep(G, *_ring(Bc + (0, 0, -0.012), 0.0175, 0.0042), k=0, amp=0, seg=12, mat=1, closed=True)[:6])
        parts.append(_sweep(G, np.array([Bc + (-0.034, 0, 0.004), Bc + (0.036, 0, 0.004)]), np.array([0.0016, 0.0016]), k=0, amp=0, seg=8, mat=3))
        parts.append(_sweep(G, np.array([Bc + (0.036, 0, 0.004), Bc + (0.040, 0, 0.004), Bc + (0.045, 0, 0.004)]), np.array([0.0035, 0.005, 0.001]), k=0, amp=0, seg=12, mat=2))
        parts += hang([Bc + (rng.normal() * 0.005, 0.014, -0.006 + rng.normal() * 0.003) for _ in range(14)], 14, 0.018, 0.0075,
                      (0, 0.25, -1), d0=(0, 1, -0.2), off=0.008)
        for sx in (-1, 1):   # the two ends of the cloth band
            parts.append(tail_cloth(Bc + (sx * 0.006, 0.016, -0.012), sx))
        styles['Hair_Topknot'] = parts

    if want('Hair_LowPonytail'):
        # 2  long low ponytail tied with a ribbon
        t0 = back(ez - 0.035, gap=0.010)
        parts = [under(ez - 0.04, front=SWEPT_FRONT + 0.003)]
        parts += scalp(t0 + (0, -0.006, 0), n=9, stop_r=0.012, lay=0.0035, upfront=1.5, N=100, swept=True)
        parts += hang([t0 + (rng.normal() * 0.007, 0.002, rng.normal() * 0.004) for _ in range(24)], 15, 0.019, 0.0115,
                      (0, 0.2, -1), d0=(0, 0.6, -1), off=0.007)
        parts.append(_sweep(G, *_ring(t0 + (0, 0.002, -0.010), 0.0135, 0.004, axis='y'), k=0, amp=0, seg=12, mat=1, closed=True)[:6])
        for sx in (-1, 1):
            parts.append(tail_cloth(t0 + (sx * 0.010, 0.014, -0.012), sx, 0.10))
        styles['Hair_LowPonytail'] = parts

    if want('Hair_SlickedKnot'):
        # 3  slicked back to a small knot held by a small metal crown and a jade pin (the master)
        kc = back(ez + 0.07, gap=0.004)
        parts = [under(ez + 0.02, front=SWEPT_FRONT + 0.003)]
        parts += scalp(kc + (0, -0.004, 0), n=9, stop_r=0.010, lay=0.0015, w0=0.008, N=140, upfront=1.5, swept=True)
        parts += _wrap_bun(kc + (0, 0.010, 0.002), 0.0115, 14, rng, scale=(1, 0.8, 1), w0=0.0045)
        parts.append(_sweep(G, *_ring(kc + (0, 0.010, 0.002), 0.0125, 0.0022, axis='y'), k=0, amp=0, seg=12, mat=3, closed=True)[:6])
        parts.append(_sweep(G, np.array([kc + (-0.026, 0.012, 0.004), kc + (0.028, 0.012, 0.004)]), np.array([0.0014, 0.0014]), k=0, amp=0, seg=8, mat=2))
        styles['Hair_SlickedKnot'] = parts

    if want('Hair_CrownBun'):
        # 4  half-up: the top combed to a crown bun with a hairpin, the rest falling to the shoulders
        bc = np.array([0.0, 0.045, T - 0.012])
        upper = lambda c: (c[:, 2] > ez + 0.062) | ((c[:, 1] < 0.0) & (c[:, 2] > ez + 0.03))
        parts = [under('up', front=SWEPT_FRONT + 0.003)]
        parts += scalp(bc, n=9, stop_r=0.012, lay=0.004, keep=upper, N=80, swept=True)
        parts += scalp(lambda p: np.array([np.sign(p[0]) * 0.25, 0.8, -0.6]), n=6, nfree=8, length=0.06, keep=lambda c: ~upper(c),
                       N=40, zfree=ez + 0.01, grav=(0, 0.8, -1), w0=0.016, ratio=0.42, lay=0.004, curl=0.15, step_min=0.012, fstep=0.026, rowr=0.009, pw=3.0)
        parts += _wrap_bun(bc + (0, 0, 0.008), 0.016, 20, rng)
        parts.append(_sweep(G, np.array([bc + (-0.045, 0.0, 0.012), bc + (0.05, 0.0, 0.012)]), np.array([0.0016, 0.0016]), k=0, amp=0, seg=8, mat=3))
        parts.append(_sweep(G, np.array([bc + (0.05, 0, 0.012), bc + (0.055, 0, 0.012), bc + (0.061, 0, 0.012)]), np.array([0.0035, 0.0055, 0.001]), k=0, amp=0, seg=12, mat=2))
        for sx in (-1, 1):
            parts += lockset(sx, zc - 0.005, 4, 0.008)
        styles['Hair_CrownBun'] = parts

    if want('Hair_WarriorCut'):
        # 5  short neat warrior cut: combed back, the tips lifting a little, short side locks
        parts = [under(ez - 0.01, front=0.050, nape=0.096)]   # the shell ends above the nape roots (no bare band)
        parts += scalp(lambda p: np.array([0.0, 0.18, ez + 0.06]) - p, n=8, length=0.075, lay=0.002, lift=0.0005, N=150, w0=0.0085)
        for sx in (-1, 1):
            parts += lockset(sx, ez - 0.045, 3, 0.0075)     # a short sideburn lock
        styles['Hair_WarriorCut'] = parts

    if want('Hair_LongFlowing'):
        # 6  long straight hair: a centre-parted fringe of a few wide overlapping clumps sweeping to
        #    the temples, the cap combed back to a loose gather low at the back, a full mane falling
        #    behind the shoulders (also from behind the ears), two wide tapered locks per side in front
        g0 = back(ez - 0.045, gap=0.012)
        parts = [under(ez - 0.06)]
        parts += scalp(g0 + (0, -0.006, 0), n=9, stop_r=0.022, lay=0.0022, upfront=1.5, N=105, w0=0.0095, ratio=0.28)
        for sx in (-1, 1):            # the parted fringe: wide clumps from the part line to the temples
            for j in range(6):
                r0 = np.array([sx * (0.004 + 0.003 * j), -0.072 + 0.010 * j, ez + 0.095 - 0.004 * j])
                tgt = np.array([sx * (0.060 + 0.006 * j), -0.055 + 0.012 * j, ez + 0.030 - 0.002 * j + rng.uniform(-0.004, 0.004)])
                nn = 9 + int(rng.integers(0, 3))
                w = 0.015 * rng.uniform(0.85, 1.15)
                off = _offsets(nn, w, 0.32, 0.0025 + 0.0006 * j, base=0.0035, pw=2.2)
                path, th = gr.grow(r0, lambda p, t=tgt: t - p, nn, np.linalg.norm(tgt - r0) * 1.15 / (nn - 1), off)
                parts.append(_strand(path, w, th, 0.32, 5, rng.normal() * 0.1, int(rng.integers(NB)), 0, pw=2.2, r0=0.6))
        # the mane: the back fall from the gather and from behind the ears, over the back of the shoulders
        parts += hang([g0 + (rng.uniform(-0.06, 0.06), 0.0, rng.uniform(-0.015, 0.01)) for _ in range(24)], 14, 0.024, 0.016,
                      (0, 0.45, -1), d0=(0, 0.7, -1), off=0.009, ratio=0.38, curl=0.12, pw=3.0)
        for sx in (-1, 1):
            for j in range(5):
                p0 = np.array([sx * (0.074 + 0.004 * rng.random()), 0.030 + 0.012 * j, ez - 0.005 - 0.004 * j])
                parts += hang([p0], 13, 0.025, 0.016, (sx * 0.15, 0.55, -1), d0=(sx * 0.3, 0.5, -1), off=0.010, ratio=0.38,
                              curl=0.1, pw=3.0)
            for j in range(2):        # two wide tapered locks in front of the ear
                s0 = (sx * (0.060 + 0.006 * j), -0.040 + 0.004 * j, ez + 0.040 - 0.004 * j)
                c = _spline([s0, (sx * (0.079 + 0.003 * j), -0.028 + 0.004 * j, ez - 0.004), (sx * (0.087 + 0.004 * j), -0.024, nz - 0.04),
                             (sx * (0.096 + 0.005 * j), -0.048 + 0.006 * j, 1.52), (sx * (0.102 + 0.006 * j), -0.070 + 0.008 * j, 1.45 - 0.012 * j)], 13)
                c = body.keep_out(c, np.full(len(c), 0.003), 0.003)
                th = np.c_[np.full(len(c), 0.35 * sx), np.full(len(c), -1.0), np.zeros(len(c))]
                parts.append(_strand(c, 0.022 * rng.uniform(0.9, 1.1), th, 0.3, 5, rng.normal() * 0.2, int(rng.integers(NB)), 0, pw=3.5))
        styles['Hair_LongFlowing'] = parts

    if want('Hair_MoustacheGoatee'):
        # 7  a thin long moustache and a small goatee (the master), lying on the skin
        parts = []
        for sx in (-1, 1):
            for j in range(3):
                r0 = np.array([sx * (0.004 + 0.002 * j), ny + 0.012, nz - 0.012 - 0.0015 * j])
                off = np.full(16, 0.0018)
                path, th = gr.grow(r0, lambda p, sx=sx: np.array([sx * 1.0, 0.25, -0.45 - 0.9 * _ss(0.020, 0.028, abs(p[0]))]),
                                   16, 0.0036, off)
                parts.append(_strand(path, 0.0026 * (1.1 - 0.15 * j), th, 0.6, 5, 0.0, int(rng.integers(NB)), 0,
                                     (0.6 + 0.4 * _ss(0, 0.2, np.linspace(0, 1, len(path)))) * (1 - 0.85 * np.linspace(0, 1, len(path)) ** 1.5)))
        for j in range(9):
            x0 = (j - 4) * 0.0028
            r0 = np.array([x0, yf, zm - 0.012 - 0.002 * (abs(j - 4) % 2)])
            off = np.r_[np.full(8, 0.0022), [0.003, 0.0045]]
            path, th = gr.grow(r0, lambda p, x0=x0: np.array([-x0 * 1.5, -0.25, -1.0]), 10, 0.0045, off)
            parts.append(_strand(path, 0.005 * (1.2 - 0.08 * abs(j - 4)), th, 0.5, 5, rng.normal() * 0.3, int(rng.integers(NB)), 0, pw=2.0))
        styles['Hair_MoustacheGoatee'] = parts


    for name, ps in styles.items():
        print('HAIR %s: %d pieces, under-layer %d faces, total %d faces' % (name, len(ps), len(ps[0][1]), sum(len(p[1]) for p in ps)))
    mats = [hm, cm, gm, pm]
    objs = []
    for name, ps in styles.items():
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new()
        for p in ps:
            V, F, UV = p[0], p[1], p[2]
            mat = p[5] if len(p) > 5 else 0
            vs = [bm.verts.new(v) for v in V]
            for ii, vv in enumerate(vs):
                vv.index = ii
            for f in F:
                try:
                    face = bm.faces.new([vs[i] for i in f])
                except ValueError:
                    continue
                face.material_index = mat
                face.smooth = True
                for l in face.loops:
                    l[uvl].uv = UV[l.vert.index]
            if len(p) > 3 and p[3]:
                seg = p[4]
                for ci in p[3]:
                    ring = vs[ci * seg:(ci + 1) * seg]
                    c = bm.verts.new(np.mean([v.co[:] for v in ring], axis=0))
                    for j in range(seg):
                        try:
                            face = bm.faces.new([ring[j], ring[(j + 1) % seg], c] if ci else [ring[(j + 1) % seg], ring[j], c])
                            face.material_index = mat
                            face.smooth = True
                        except ValueError:
                            pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        for m in mats:
            me.materials.append(m)
        Z = np.array([v.co.z for v in me.vertices]) if o.matrix_world.is_identity else _world(o)[:, 2]
        wh = _ss(L.neck - 0.02, L.neck + 0.045, Z)
        wn = (1 - wh) * _ss(1.40, L.neck - 0.02, Z)
        ws = 1 - wh - wn
        for bone, w in (('Head', wh), ('neck_01', wn), ('spine_03', ws)):
            if w.max() < 1e-4 or (bone != 'Head' and arm is not None and bone not in arm.data.bones):
                continue
            g_ = o.vertex_groups.new(name=bone)
            for i in np.nonzero(w > 1e-4)[0]:
                g_.add([int(i)], float(w[i]), 'REPLACE')
        if arm is not None:
            o.parent = arm
            o.matrix_parent_inverse = arm.matrix_world.inverted()
            o.modifiers.new('Armature', 'ARMATURE').object = arm
        objs.append(o)
    return objs


def _plain_mat(name, col, rough, metal=0.0):
    import bpy
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*col, 1)
    return m


def _hair_material():
    """White sculpted-hair material (the game tints it with the hair colour) with a fine strand
    texture; low roughness for a soft sheen."""
    import bpy
    import os
    m = bpy.data.materials.get('M_HairSculpt')
    if m:
        return m
    m = _plain_mat('M_HairSculpt', (1, 1, 1), 0.6)
    s = 512
    y, x = np.mgrid[0:s, 0:s] / s
    rng = np.random.default_rng(3)
    # u: NB bands of slightly different brightness (one per clump) with fine strands inside;
    # v: root (0) a touch darker, tip (1) a touch lighter
    bright = rng.uniform(0.74, 1.0, NB)[np.minimum((x * NB).astype(int), NB - 1)]
    ph = rng.random(256)[(x * 256).astype(int) % 256]
    v = bright * (0.9 + 0.07 * np.sin(x * 2 * np.pi * NB * 5 + ph * 6) + 0.03 * np.sin(x * 2 * np.pi * 173))
    v = v * (0.84 + 0.16 * _ss(0.0, 0.3, y)) * (1 + 0.06 * _ss(0.75, 1.0, y))
    v = np.clip(v * (0.59 / v.mean()), 0, 1)   # own colour ~0.31 linear grey, as Looks.HairTint expects
    # the man's strand texture has a name of its own: the woman's build writes T_HairSculpt.png
    # into the same textures folder (hair_female.py), and the two must not overwrite each other
    img = bpy.data.images.new('T_HairSculptM', s, s)
    px = np.dstack([v, v, v, np.ones_like(v)]).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    out = os.environ.get('CHAR_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pc', 'assets', 'characters')
    os.makedirs(os.path.join(out, 'textures'), exist_ok=True)
    img.filepath_raw = os.path.join(out, 'textures', 'T_HairSculptM.png')
    img.file_format = 'PNG'
    img.save()
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = img
    m.node_tree.links.new(n.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m
