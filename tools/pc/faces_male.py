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

# feature amplitudes in metres (angles in radians); unset ones are 0
FACES = {
    # 1  Han swordsman, early 30s: refined oval face, low-set straight bridge, upswept almond eyes
    'Face1': dict(faceW=-0.004, jawW=-0.006, chinW=-0.003, chinF=0.004, chinD=0.003, cheek=0.003, cheekHollow=0.0, midF=0.002,
                  nasion=-0.005, bridge=-0.002, tipF=-0.003, noseW=-0.002, faceL=0.003, cheekHigh=0.003, brow=-0.003, glab=-0.002, lipF=0.001, eyeX=-0.001,
                  tilt=0.10, lidU=0.12, lidL=0.04, epi=0.08, eyeS=-0.02),
    # 2  Mongolic steppe rider: broad flat face, wide high cheekbones, low bridge, narrow folded eyes
    'Face2': dict(faceW=0.010, jawW=0.008, faceL=-0.005, chinF=-0.002, chinW=0.004, cheek=0.008, cheekW=0.005,
                  cheekHigh=0.004, midF=0.004, nasion=-0.007, bridge=-0.006, tipF=-0.004, noseW=0.004, brow=-0.003,
                  glab=-0.003, lidU=0.16, lidL=0.10, epi=0.10, tilt=0.12, eyeX=0.002, eyeY=-0.002, eyeS=-0.04,
                  lipF=0.002, ear=0.003),
    # 3  northern frontier captain, 40s: long face, square heavy jaw, strong brow, hooded eyes
    'Face3': dict(faceL=0.008, jawW=0.010, jawLine=0.007, chinF=0.005, chinW=0.006, chinD=0.003, cheek=0.004,
                  cheekW=0.003, nasion=-0.002, noseW=0.003, tipD=0.002, brow=0.004, glab=0.002, eyeY=0.001,
                  lidU=0.12, lidL=0.05, epi=0.06, tilt=0.04, lipF=-0.002, mouthW=0.003, cheekHollow=0.004),
    # 4  southern river boxer: shorter rounder face, broad low nose, full lips, wide-set eyes
    'Face4': dict(faceW=0.007, faceL=-0.007, jawW=0.003, chinF=-0.003, chinW=0.003, cheek=0.004, midF=0.002,
                  nasion=-0.006, bridge=-0.005, tipF=-0.004, tipD=-0.002, noseW=0.008, brow=-0.001,
                  eyeX=0.004, eyeS=0.02, lidU=0.06, epi=0.10, tilt=0.02, lipF=0.004, mouthW=0.004, ear=0.003),
    # 5  Goguryeo mountain archer: long oval face, high flat cheekbones, narrow nose, single lids
    'Face5': dict(faceW=-0.003, faceL=0.008, jawW=-0.004, chinF=0.003, chinD=0.004, cheek=0.006, cheekHigh=0.006,
                  cheekW=0.006, chinW=0.002, cheekHollow=0.004, midF=0.002, nasion=-0.006, bridge=-0.001, noseW=-0.004,
                  tipF=-0.003, brow=-0.003, glab=-0.002, lidU=0.15, lidL=0.06, epi=0.10, tilt=0.16, eyeS=-0.04,
                  lipF=-0.002, mouthW=0.0),
    # 6  Turkic caravan blade: broad strong jaw, solid cheekbones, straight nose with a slight hump
    'Face6': dict(faceW=0.006, jawW=0.007, jawLine=0.005, chinF=0.003, chinW=0.003, cheek=0.006, cheekHigh=0.004, eyeY=0.0015, cheekW=0.004,
                  nasion=-0.001, bridge=0.002, hump=0.004, tipD=0.002, noseW=0.002, brow=0.003, glab=0.001,
                  lidU=0.08, epi=0.05, tilt=0.08, eyeX=0.001, lipF=0.002, cheekHollow=0.005),
    # 7  Sogdian merchant-guard: aquiline nose, large deep eyes under a strong brow, full lips
    'Face7': dict(faceW=-0.003, faceL=0.004, jawW=-0.002, chinF=0.003, chinD=0.002, cheek=-0.002,
                  nasion=0.003, bridge=0.006, hump=0.006, tipF=0.004, tipD=0.006, noseW=0.002, brow=0.006, glab=0.004,
                  eyeY=0.003, eyeS=0.04, lidU=-0.06, lidL=-0.04, tilt=-0.04, lipF=0.0035, mouthW=0.002,
                  cheekHollow=0.005),
    # 8  western knight: long narrow face, high straight nose, deep-set eyes, square jutting chin
    'Face8': dict(faceW=-0.006, faceL=0.009, jawW=0.006, jawLine=0.007, chinF=0.008, chinW=0.006, chinD=0.004,
                  cheek=-0.002, cheekHollow=0.006, nasion=0.005, bridge=0.008, tipF=0.006, noseW=-0.002,
                  brow=0.008, glab=0.006, eyeY=0.004, eyeX=-0.002, lidU=0.04, tilt=-0.06, lipF=-0.004),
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
    cw = _g(np.c_[ax, y, z], (0.068, ey + 0.035, ez - 0.024), (0.016, 0.03, 0.02))
    D[:, 0] += a('cheekW') * sx * cw                     # zygomatic arch width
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
    D *= (mN * mC * mF)[:, None]
    # ears stand out a little (lateral only, within the 3 mm of the side of the head)
    ea = _g(np.c_[ax, y, z], (0.088, 0.025, ez - 0.008), (0.012, 0.016, 0.02))
    D[:, 0] += a('ear') * sx * ea * mN * mC
    return D


EYE_KEYS = ('eyeX', 'eyeY', 'eyeZ', 'tilt', 'eyeS', 'lidU', 'lidL', 'epi')


def field(P, L, f, eyeball=False):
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
    return out - P


def targets(meshes):
    return [o for o in meshes if o.type == 'MESH' and (o.name in HEAD_MESHES or o.name.startswith('Hair_'))]


def build(k, meshes, G=None):
    """Add the shape keys Face1..Face8 to Body_Head, Eyes, Brows and every Hair_* mesh."""
    by = {o.name: o for o in meshes if o.type == 'MESH'}
    L = Landmarks(k, by)
    for o in targets(meshes):
        P = _world(o)
        mi = np.array(o.matrix_world.inverted())
        if o.data.shape_keys is None:
            o.shape_key_add(name='Basis', from_mix=False)
        base = np.empty(len(o.data.vertices) * 3)
        o.data.shape_keys.key_blocks[0].data.foreach_get('co', base)
        base = base.reshape(-1, 3)
        for name, f in FACES.items():
            d = field(P, L, f, eyeball=(o.name == 'Eyes'))
            if name in o.data.shape_keys.key_blocks:
                o.shape_key_remove(o.data.shape_keys.key_blocks[name])
            kb = o.shape_key_add(name=name, from_mix=False)
            kb.data.foreach_set('co', (base + d @ mi[:3, :3].T).ravel())
            kb.value = 0.0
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
