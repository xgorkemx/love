"""The eight preset faces of the female body: shape keys Face1..Face8, plus their skin and eye textures.

Called by build_characters.build() after split_body(): build(k, meshes, G).
Every face is ONE displacement field d(p) of the head skin, in rest-pose world space
(metres, +x = the character's left, -y = forward, +z = up):

  * face features (jaw, chin, cheekbones, nose, brows, lips, eye sockets) as smooth
    gaussian bumps mirrored left/right, faded out over the back of the head;
  * whole-head proportions (head width, back of the head, crown/forehead height, face
    length, ears), the cranium included;
  * lid shaping (slant, hood, lower lid, epicanthic cover, length, eye size): the lid skin
    slides over the eyeball and is re-seated at its old distance from the (moved, scaled)
    eye centre, so the lids neither gap nor let the eyeball through;
  * exactly 0 at and just above the neck cut (seam with Body_Torso): nothing below it moves.

Body_Head takes the field; each eyeball (Eyes) moves rigidly with the field at its centre
and is scaled by eye_s; the brows ride on the skin (nearest-polygon binding, height over
the skin kept) and the lash pieces of the Brows mesh ride on the lids (lash style per face).
Every other mesh that reaches above the neck cut - hair, helmets, hats, hoods, ornaments,
collars, the tops of chest garments - takes the skin displacement carried out to it
(gaussian-weighted over the nearest skin vertices), so it keeps fitting the new head.
Each of those meshes gets all eight keys under the same names; meshes the face never
reaches get none.

textures() writes T_FaceF<n>.jpg (the body texture with the face painted: lash line
softened or kept, lip tint, blush, lid shadow, freckles, beauty mark, Tang huadian) and
T_Eye_<colour>.png (iris colours) next to the body's textures; presets_female.json names
them per preset (faceTex, eyeTex).

Landmarks are measured from the meshes (eye centres from Eyes, nose tip from Body_Head);
the rest are offsets from them taken off the CC0 Universal Base Characters female head.
Run check(...) (or build with FACES_QA=1) for the numbers: max |d| on the seam, on the
cranium and overall, the smallest Jacobian determinant of the field, pieces sunk under the
skin, and the eyeball-vs-lid check.
"""
import math
import os
import numpy as np

# ------------------------------------------------------------------ the eight faces
# Parameters (metres unless marked); every one is 0 for the base head.
#   face_w    lateral scale of cheeks + jaw (fraction)     jaw_w   jaw-angle width (m, per side)
#   vline     narrowing of the lower jaw toward the chin   chin_y  chin forward (+) / back
#   chin_z    chin down (+ = longer lower face)            chin_w  chin width (fraction)
#   cheek_x/y/z  cheekbone out / forward / up               mid_y   whole midface forward (flatness)
#   bridge    nose bridge forward (+) / lower (-)           tip_y, tip_z  nose tip forward / up
#   hump      dorsal hump of the nose (aquiline)
#   nose_w    alae out (m per side)                         brow_y  brow ridge forward   brow_z  brows up
#   lip_u, lip_l  upper / lower lip forward (fullness)     mouth_w mouth width (fraction)
#   eye_x     eye socket out (spacing, m per side)          eye_z   eye socket up
#   slant     lid tilt, outer corner up (radians)           hood    upper lid down over the eyeball (m)
#   lower     lower lid up (m)                               epi     inner-corner (epicanthic) cover (m)
#   eye_len   lid opening longer (fraction)                 brow_arch  outer brow up (+) / flatter (-)
#   brow_in   inner brow ends up (m)
#   lash      lash line: 1 = the base's long winged lashes, 0 = short thin natural ones
#   eye_s     eyeball + lid opening scale (fraction)         brow_t  brow thickness (fraction)
#   lip_t     lip height (fraction)                          fore_y  forehead fullness (m)
#   skull_w   head width (fraction)   skull_l  back of the head longer (fraction)   crown  forehead/crown taller
#   face_len  face below the eyes longer (fraction)          ear_out, ear_s  ears out (m) / bigger (fraction)
FACES = [
    # One elegant, idealised wuxia-portrait style for all eight: oval to slim faces, a soft narrow
    # tapering jaw to a small rounded chin, a small straight refined nose with a fine bridge, a
    # small full mouth, large almond eyes lifted at the outer corners, long thin arched brows,
    # small ears. The eight differ in eye shape, nose, lips, jaw, brow and age (and above all hair).
    # Face1  Jade Swordswoman (Han, ~24): the classic long oval; long almond eyes with a clear
    #        lift, fine straight nose, small full mouth, long thin arched brows
    dict(brow_in=0.0045, lash=0.25, skull_w=-0.03, crown=0.03, face_len=0.04, face_w=-0.07, vline=0.06, chin_y=0.002, chin_w=0.10,
         cheek_y=0.002, bridge=0.002, tip_y=-0.002, tip_z=0.001, nose_w=-0.0026, lip_u=0.002, lip_l=0.0025, lip_t=0.12,
         mouth_w=-0.16, eye_s=0.10, slant=0.20, hood=0.0010, epi=0.0012, eye_len=0.14, brow_arch=0.0025,
         brow_t=-0.60, ear_s=-0.10),
    # Face2  Peony Blade Dancer (Tang court, ~19): the youngest; a softer, slightly shorter oval
    #        with gentle full cheeks, large bright eyes, small upturned nose, rosebud mouth (red
    #        lip and a forehead flower in the texture)
    dict(brow_in=0.0045, lash=0.45, skull_w=-0.01, face_len=-0.02, face_w=-0.03, vline=0.05, chin_y=0.0, chin_w=0.12,
         cheek_y=0.004, mid_y=0.002, bridge=0.0, tip_y=-0.003, tip_z=0.003, nose_w=-0.0023, lip_u=0.003, lip_l=0.004,
         lip_t=0.24, mouth_w=-0.22, eye_s=0.14, eye_z=-0.001, slant=0.12, hood=0.0004, lower=-0.0006, eye_len=0.04,
         brow_arch=0.0015, brow_t=-0.55, ear_s=-0.10),
    # Face3  Steppe Horsewoman (Mongolic, ~22): slim oval with high cheekbones, narrow single-lid
    #        almond eyes with a steep lift, low fine bridge, straight thin brows, calm level mouth
    dict(brow_in=0.0045, lash=0.0, skull_w=-0.01, face_w=-0.04, vline=0.05, chin_w=0.08, chin_y=0.002, cheek_x=0.003, cheek_y=0.005,
         cheek_z=0.004, mid_y=0.002, bridge=-0.004, tip_y=-0.003, nose_w=-0.0016, lip_u=0.001, lip_l=0.002, lip_t=0.05,
         mouth_w=-0.12, eye_s=0.04, eye_z=0.001, slant=0.24, hood=0.0022, lower=0.0006, epi=0.0020, eye_len=0.10,
         brow_arch=-0.0005, brow_t=-0.55, ear_s=-0.08),
    # Face4  Pearl Coast Acrobat (Lingnan, ~18): youthful heart-oval, high round forehead, big round
    #        open eyes, short nose with a lifted tip, small full lips, soft little chin
    dict(brow_in=0.0045, lash=0.15, skull_w=-0.01, crown=0.02, fore_y=0.003, face_len=-0.04, face_w=-0.04, vline=0.06, chin_y=0.0,
         chin_w=0.12, cheek_y=0.004, bridge=-0.002, tip_y=-0.004, tip_z=0.004, nose_w=-0.0018, lip_u=0.003, lip_l=0.004,
         lip_t=0.22, mouth_w=-0.18, eye_s=0.16, lower=-0.0012, slant=0.06, eye_len=-0.02, brow_arch=0.002,
         brow_t=-0.57, ear_s=-0.08),
    # Face5  Snowpeak Guardian (Tibetan highland, ~30): long slim face, a calm level gaze under
    #        slightly hooded lids, defined cheekbones, a firmer (still soft) jaw, straight brows
    dict(brow_in=0.0045, lash=0.0, skull_w=-0.04, skull_l=0.02, face_len=0.06, face_w=-0.08, vline=0.03, chin_y=0.004, chin_z=0.003,
         chin_w=0.10, cheek_x=0.002, cheek_y=0.004, cheek_z=0.005, bridge=0.0015, tip_z=0.0015, nose_w=-0.0030,
         lip_u=0.001, lip_l=0.002, lip_t=0.04, mouth_w=-0.10, eye_s=0.06, slant=0.10, hood=0.0018, epi=0.0010,
         eye_len=0.12, brow_arch=0.0005, brow_t=-0.47, ear_s=-0.08),
    # Face6  Oasis Archer (Turkic Central Asia, ~26): almond eyes long and lifted, a light lid fold,
    #        a straight slightly higher bridge, defined cheekbones, full lips, gently arched brows
    dict(brow_in=0.0045, lash=0.20, skull_w=-0.02, face_len=0.02, face_w=-0.06, vline=0.06, chin_y=0.003, chin_w=0.08, cheek_x=0.003,
         cheek_z=0.004, bridge=0.004, tip_y=0.001, tip_z=0.0025, nose_w=-0.0032, lip_u=0.003, lip_l=0.0035, lip_t=0.15, mouth_w=-0.12,
         eye_s=0.10, slant=0.16, hood=0.0006, epi=0.0006, eye_len=0.16, brow_arch=0.003, brow_t=-0.50, ear_s=-0.08),
    # Face7  Saffron Lancer (Persian / Sogdian, ~28): large open almond eyes lined with kohl, a high
    #        straight nose with a fine bridge, high arched brows, full lips (a classic red lip)
    dict(brow_in=0.0045, lash=0.80, skull_l=0.03, crown=0.02, face_len=0.03, face_w=-0.06, vline=0.06, chin_y=0.004, chin_w=0.06,
         bridge=0.007, hump=0.0015, tip_y=0.002, tip_z=0.001, nose_w=-0.0023, brow_y=0.002, brow_z=0.002,
         brow_arch=0.0035, brow_t=-0.43, lip_u=0.004, lip_l=0.005, lip_t=0.24, mouth_w=-0.08, eye_s=0.14,
         eye_len=0.16, hood=-0.0008, lower=-0.0008, slant=0.10, ear_s=-0.08),
    # Face8  Wandering Knight of the West (Frankish, ~32): slim long oval, a higher narrow bridge
    #        with a slightly lifted tip, eyes set a little deeper under a straighter brow, a firmer
    #        rounded chin, thinner lips, a few light freckles
    dict(brow_in=0.0045, lash=0.0, skull_w=-0.04, skull_l=0.02, crown=0.02, face_len=0.05, face_w=-0.08, vline=0.04, chin_y=0.005,
         chin_w=0.10, cheek_z=0.004, mid_y=-0.003, bridge=0.008, tip_y=0.001, tip_z=0.0055, nose_w=-0.0038, brow_y=0.004,
         lip_u=0.0, lip_l=0.001, lip_t=-0.05, mouth_w=-0.10, eye_s=0.06, slant=0.04, hood=-0.0004, eye_len=0.08,
         brow_arch=0.0015, brow_t=-0.50, ear_s=-0.08),
]

NAMES = ['Face%d' % (i + 1) for i in range(len(FACES))]


def smooth(a, b, t):
    """Vectorised smoothstep from a to b (a > b runs downward); exactly 0 / 1 outside."""
    t = np.clip((t - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Head:
    """Landmarks of the head in world space, measured from the meshes."""

    def __init__(self, k, by):
        e = by['Eyes']
        E = _world(e)
        R = E[E[:, 0] > 0]
        self.ec = (R.min(0) + R.max(0)) / 2                 # left eye centre (x > 0)
        self.er = float(np.linalg.norm(R - self.ec, axis=1).max())
        h = by['Body_Head']
        H = _world(h)
        self.seam = float(H[:, 2].min())                    # the neck cut (== k.Nc)
        m = (np.abs(H[:, 0]) < 0.006) & (H[:, 2] < self.ec[2]) & (H[:, 2] > self.ec[2] - 0.08)
        tip = H[m][np.argmin(H[m][:, 1])]
        self.tip = np.array([0.0, tip[1], tip[2]])
        self.top = float(H[:, 2].max())
        ex, ey, ez = self.ec
        ty, tz = self.tip[1], self.tip[2]
        # offsets measured on the base head (eye centre z 1.656, nose tip y -0.112 z 1.617)
        self.nasion = np.array([0.0, ty + 0.023, ez - 0.002])
        self.brow = np.array([0.031, ty + 0.021, ez + 0.024])
        self.alar = np.array([0.016, ty + 0.014, tz - 0.008])
        self.lipu = np.array([0.0, ty + 0.012, tz - 0.015])
        self.lipl = np.array([0.0, ty + 0.015, tz - 0.026])
        self.mouth = np.array([0.0, ty + 0.018, tz - 0.022])
        self.chin = np.array([0.0, ty + 0.022, tz - 0.042])
        self.gonion = np.array([0.050, ty + 0.085, tz - 0.050])
        self.cheek = np.array([0.054, ey + 0.002, ez - 0.033])
        self.mid = np.array([0.0, ty + 0.03, ez - 0.036])
        self.brow_top = ez + 0.040                          # above this: cranium (fades out)
        self.ear = np.array([0.074, ey + 0.062, ez - 0.012])
        self.centre = np.array([0.0, ey + 0.065, ez])
        self.skin, self.brow_bind, self._dcache, self._bcache = H, None, {}, {}
        self.head_obj = h
        if 'Brows' in by:
            B = _world(by['Brows'])
            self.brow_bind = _bind(h, H, B)
            # the middle line of each brow: mean height of the brow vertices at about the same x
            # a smooth cubic z(x) per side through the brow vertices
            self.brow_mid = np.zeros(len(B))
            # the lashes are their own pieces of the Brows mesh: the islands whose centre lies
            # close to an eye
            bo = by['Brows']
            par = list(range(len(B)))

            def root(i):
                while par[i] != i:
                    par[i] = par[par[i]]
                    i = par[i]
                return i
            for e in bo.data.edges:
                a_, b_ = root(e.vertices[0]), root(e.vertices[1])
                if a_ != b_:
                    par[a_] = b_
            isl = np.array([root(i) for i in range(len(B))])
            lash = np.zeros(len(B), bool)
            for r_ in np.unique(isl):
                m_ = isl == r_
                cen = B[m_].mean(0)
                if np.linalg.norm(np.array([abs(cen[0]), cen[1], cen[2]]) - self.ec) < self.er + 0.008:
                    lash |= m_
            self.lash = lash
            for sg in (1.0, -1.0):
                m = B[:, 0] * sg > 0
                cf = np.polyfit(np.abs(B[m & ~lash, 0]), B[m & ~lash, 2], 3)
                self.brow_mid[m] = np.polyval(cf, np.abs(B[m, 0]))
            self.brow_P = B
        from mathutils.kdtree import KDTree
        self.kd = KDTree(len(H))
        for i, v in enumerate(H):
            self.kd.insert(v, i)
        self.kd.balance()

    def skin_d(self, f):
        key = id(f)
        if key not in self._dcache:
            self._dcache[key] = full(self.skin, f, self)
        return self._dcache[key]

    def bind_smooth(self, o, P, k=24):
        """Vertices of o above the neck cut: the k nearest skin vertices and gaussian weights
        whose radius grows with the distance to the skin (so far parts move smoothly).
        Vertices at or below the neck cut get no weight (they never move)."""
        if o.name in self._bcache:
            return self._bcache[o.name]
        idx = np.zeros((len(P), k), int)
        wts = np.zeros((len(P), k))
        live = P[:, 2] > self.seam
        if not live.any():
            self._bcache[o.name] = (None, None)
            return None, None
        for i in np.nonzero(live)[0]:
            hits = self.kd.find_n(P[i], k)
            d0 = hits[0][2]
            sig = max(0.006, 0.6 * d0)
            for j, (co, vi, d) in enumerate(hits):
                idx[i, j] = vi
                wts[i, j] = math.exp(-0.5 * ((d - d0) / sig) ** 2)
            wts[i] /= wts[i].sum()
            # fade in above the neck cut so a piece crossing it does not tear
            wts[i] *= smooth(self.seam, self.seam + 0.01, np.array([P[i, 2]]))[0]
        self._bcache[o.name] = (idx, wts)
        return idx, wts


def _bind(h, H, Q):
    """For points Q: the vertices of the nearest polygon of mesh h (world coords H) and their
    interpolation weights (padded to 8 with weight 0)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    polys = [tuple(p.vertices) for p in h.data.polygons]
    bvh = BVHTree.FromPolygons([Vector(v) for v in H], polys)
    idx = np.zeros((len(Q), 8), int)
    wts = np.zeros((len(Q), 8))
    for i, q in enumerate(Q):
        loc, nor, fi, dist = bvh.find_nearest(Vector(q))
        vs = polys[fi]
        w = poly_3d_calc([Vector(H[v]) for v in vs], loc)
        idx[i, :len(vs)] = vs
        wts[i, :len(vs)] = w
    return idx, wts


def _world(o):
    n = len(o.data.vertices)
    co = np.empty(n * 3)
    o.data.vertices.foreach_get('co', co)
    co = co.reshape(n, 3)
    M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def _g1(P, c, s):
    d = (P - c) / np.asarray(s)
    return np.exp(-0.5 * (d * d).sum(1))


def _g(P, c, s):
    """Gaussian bump at c plus its mirror image at -x (smooth and symmetric across the midline)."""
    if c[0] == 0.0:
        return _g1(P, c, s)
    m = np.array([-c[0], c[1], c[2]])
    return _g1(P, c, s) + _g1(P, m, s)


def _gx(P, c, s):
    """Signed pair: +1 bump at c, -1 bump at its mirror (for outward x moves; 0 on the midline)."""
    m = np.array([-c[0], c[1], c[2]])
    return _g1(P, c, s) - _g1(P, m, s)


def field(P, f, hd):
    """The displacement of face parameters f at world points P (N x 3), before the lid re-seating."""
    D = np.zeros_like(P)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    p = lambda n: f.get(n, 0.0)
    ez, tz = hd.ec[2], hd.tip[2]
    front = smooth(0.05, 0.0, y)                             # nothing behind the ears
    # face width: cheeks and jaw scale out from the midline, strongest at mouth height
    wz = np.exp(-0.5 * ((z - (tz - 0.02)) / 0.035) ** 2)
    env = np.exp(-0.5 * (x / 0.075) ** 2)                     # x * env: 0 on the midline, fades past the cheeks
    D[:, 0] += x * env * p('face_w') * wz * front
    # jaw angle
    D[:, 0] += p('jaw_w') * _gx(P, hd.gonion, (0.026, 0.04, 0.028))
    # V line: the lower jaw narrows toward the chin
    wv = smooth(tz - 0.02, tz - 0.05, z) * smooth(0.03, -0.03, y)
    D[:, 0] -= x * env * p('vline') * wv
    # chin
    gc = _g(P, hd.chin, (0.02, 0.025, 0.018))
    D[:, 1] -= p('chin_y') * gc
    D[:, 2] -= p('chin_z') * _g(P, hd.chin, (0.03, 0.04, 0.03))
    D[:, 0] += x * p('chin_w') * gc
    # cheekbones
    gk = _g(P, hd.cheek, (0.022, 0.026, 0.017))
    D[:, 0] += p('cheek_x') * _gx(P, hd.cheek, (0.022, 0.026, 0.017))
    D[:, 1] -= p('cheek_y') * gk
    D[:, 2] += p('cheek_z') * gk
    # midface forward (flatter / fuller face front)
    D[:, 1] -= p('mid_y') * _g(P, hd.mid, (0.045, 0.03, 0.022))
    # nose
    D[:, 1] -= p('bridge') * _g(P, hd.nasion + np.array([0, -0.004, -0.012]), (0.007, 0.02, 0.016))
    # dorsal hump: an aquiline profile (+) or a straight / scooped one (-)
    D[:, 1] -= p('hump') * _g(P, np.array([0.0, hd.tip[1] + 0.011, hd.tip[2] + 0.017]), (0.006, 0.012, 0.008))
    gt = _g(P, hd.tip, (0.011, 0.012, 0.009))
    D[:, 1] -= p('tip_y') * gt
    D[:, 2] += p('tip_z') * gt
    D[:, 0] += p('nose_w') * _gx(P, hd.alar, (0.007, 0.012, 0.008))
    # brows: ridge forward, brows up (skin and Brows mesh together)
    gb = _g(P, hd.brow, (0.022, 0.016, 0.009))
    D[:, 1] -= p('brow_y') * gb
    D[:, 2] += p('brow_z') * _g(P, hd.brow, (0.022, 0.02, 0.007))
    # brow arch: the outer half of the brow up (+) or straighter / lower (-)
    D[:, 2] += p('brow_arch') * _g(P, hd.brow + np.array([0.012, 0.006, 0.002]), (0.011, 0.02, 0.007))
    # inner brow ends up (a softer, calmer brow line)
    D[:, 2] += p('brow_in') * _g(P, hd.brow + np.array([-0.013, -0.004, -0.002]), (0.008, 0.02, 0.006))
    # lips and mouth
    D[:, 1] -= p('lip_u') * _g(P, hd.lipu, (0.014, 0.008, 0.0045))
    D[:, 1] -= p('lip_l') * _g(P, hd.lipl, (0.013, 0.008, 0.0045))
    D[:, 0] += x * p('mouth_w') * _g(P, hd.mouth, (0.028, 0.02, 0.01))
    # eye sockets: the whole socket moves (the eyeballs move rigidly with the field at their centre)
    ge = _g(P, hd.ec, (0.017, 0.025, 0.015))
    D[:, 0] += p('eye_x') * _gx(P, hd.ec, (0.017, 0.025, 0.015))
    D[:, 2] += p('eye_z') * ge
    # lips: vertical thickness about the mouth line
    D[:, 2] += (z - hd.mouth[2]) * p('lip_t') * _g(P, hd.mouth, (0.02, 0.015, 0.009))
    # forehead fullness (rounder / flatter brow-to-hairline curve)
    D[:, 1] -= p('fore_y') * _g(P, np.array([0.0, hd.nasion[1] + 0.004, ez + 0.05]), (0.035, 0.03, 0.022))
    # face features: 0 at the neck seam, faded above the brow ridge and over the back of the head
    neck = smooth(hd.seam + 0.006, hd.seam + 0.06, z)
    M = neck * smooth(hd.brow_top + 0.012, hd.brow_top - 0.008, z) * front
    D *= M[:, None]
    # ---- whole-head proportions (cranium included; every head piece follows these)
    S = np.zeros_like(P)
    c = hd.centre
    up = smooth(hd.seam + 0.03, ez - 0.01, z)               # 0 at the neck, 1 from the eyes up
    S[:, 0] += x * p('skull_w') * up                         # head width
    back = smooth(c[1] - 0.02, c[1] + 0.05, y)
    S[:, 1] += (y - c[1]) * p('skull_l') * back * up         # longer / rounder back of the head
    S[:, 2] += (z - ez) * p('crown') * smooth(ez, ez + 0.05, z)   # taller / lower crown and forehead
    # face length: everything below the eyes moves down in proportion (chin most)
    S[:, 2] += (z - ez) * p('face_len') * smooth(ez + 0.005, ez - 0.02, z) * front
    # ears: out from the head and bigger / smaller
    ge = _g(P, hd.ear, (0.012, 0.02, 0.026))
    S[:, 0] += p('ear_out') * _gx(P, hd.ear, (0.012, 0.02, 0.026))
    em = np.abs(hd.ear) * np.array([1, 1, 1])
    rel = P - np.stack([np.sign(x) * em[0], np.full_like(x, em[1]), np.full_like(x, em[2])], 1)
    S += rel * (p('ear_s') * ge)[:, None]
    return D + S * neck[:, None]


def lids(P, D, f, hd):
    """Shape the lid opening by sliding skin over the eyeball, then re-seat
    every vertex near an eye at its old distance from the moved eye centre."""
    out = P + D
    p = lambda n: f.get(n, 0.0)
    R = hd.er
    es = 1.0 + p('eye_s')
    for s in (1.0, -1.0):
        c = hd.ec * np.array([s, 1, 1])
        c2 = c + field(c[None, :], f, hd)[0]
        r0 = np.linalg.norm(P - c, axis=1)
        side = smooth(0.001, 0.008, P[:, 0] * s)
        w = (1.0 - smooth(R + 0.003, R + 0.011, r0)) * side          # lid zone
        q = out - c2                                                 # relative to the moved centre
        lx = (P[:, 0] - c[0]) * s                                    # + toward the outer corner
        lz = P[:, 2] - c[2]
        # slant: turn the opening about the eye's forward axis, outer corner up
        a = s * p('slant') * (1.0 - smooth(R + 0.005, R + 0.016, r0)) * side
        ca, sa = np.cos(a), np.sin(a)
        qx, qz = q[:, 0] * ca - q[:, 2] * sa, q[:, 0] * sa + q[:, 2] * ca
        q[:, 0], q[:, 2] = qx, qz
        # hood: the upper lid comes down; lower: the lower lid comes up
        up = smooth(-0.003, 0.004, lz)
        lo = smooth(0.002, -0.005, lz)
        q[:, 2] -= p('hood') * w * up * np.exp(-0.5 * (lx / 0.013) ** 2)
        q[:, 2] += p('lower') * w * lo * np.exp(-0.5 * (lx / 0.012) ** 2)
        # epicanthic: skin of the inner corner slides out over the eye (and a little down)
        gi = w * np.exp(-0.5 * ((lx + 0.013) / 0.008) ** 2) * np.exp(-0.5 * (lz / 0.008) ** 2)
        q[:, 0] += s * p('epi') * gi
        q[:, 2] -= 0.4 * p('epi') * gi * up
        # longer / shorter opening
        q[:, 0] += s * lx * p('eye_len') * w * np.exp(-0.5 * (lz / 0.009) ** 2)
        # re-seat on the moved eyeball: keep the old distance to the centre
        ws = (1.0 - smooth(R + 0.006, R + 0.016, r0)) * side
        n = np.linalg.norm(q, axis=1)
        n[n < 1e-9] = 1e-9
        seated = q * (r0 * es / n)[:, None]          # eye_s: the eyeball is scaled, the lids with it
        q = q + (seated - q) * ws[:, None]
        new = c2 + q
        sel = (w > 0) | (ws > 0) | (np.abs(a) > 0)
        out[sel] = new[sel]
    return out - P


def full(P, f, hd):
    """The whole displacement field (gaussian bumps + lid shaping) at world points P."""
    return lids(P, field(P, f, hd), f, hd)


def by_head(hd):
    return hd.head_obj


def displacement(o, f, hd):
    """World-space displacement of every vertex of mesh object o for face parameters f."""
    P = _world(o)
    p = lambda n, d=0.0: f.get(n, d)
    if o.name == 'Body_Head':
        return P, full(P, f, hd)
    if o.name == 'Eyes':
        # each eyeball as a rigid whole: moved with the field at its centre, scaled by eye_s
        D = np.zeros_like(P)
        for s in (1.0, -1.0):
            c = hd.ec * np.array([s, 1, 1])
            m = (P[:, 0] * s) > 0
            D[m] = field(c[None, :], f, hd)[0] + (P[m] - c) * p('eye_s')
        return P, D
    DH = hd.skin_d(f)
    if o.name == 'Brows' and hd.brow_bind is not None:
        # the brows lie on the skin: each brow vertex takes the displacement of the skin point
        # under it (interpolated over the nearest Body_Head polygon); brow_t makes them
        # thicker / thinner about their own middle line
        idx, wts = hd.brow_bind
        D = np.einsum('nk,nkj->nj', wts, DH[idx])
        D[:, 2] += (P[:, 2] - hd.brow_mid) * p('brow_t') * (~hd.lash)
        # keep every brow vertex at its own height over the (moved) skin
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        polys = [tuple(q.vertices) for q in by_head(hd).data.polygons]
        b0 = BVHTree.FromPolygons([Vector(v) for v in hd.skin], polys)
        b1 = BVHTree.FromPolygons([Vector(v) for v in hd.skin + DH], polys)
        for i, (q0, q1) in enumerate(zip(P, P + D)):
            l0, n0, _, _ = b0.find_nearest(Vector(q0))
            l1, n1, _, _ = b1.find_nearest(Vector(q1))
            if l0 is None or l1 is None:
                continue
            h0 = (Vector(q0) - l0).dot(n0)
            D[i] = np.array(l1 + n1 * h0) - q0
        # the lashes (part of the Brows mesh, the dark wing on the upper lid) ride on the lids:
        # they take the lid field itself, after the lash style 'lash' (1 = the base's long winged
        # lash line, 0 = a short, thin natural one) is applied to their rest shape
        R = hd.er
        k = 0.02 + 0.98 * p('lash', 1.0)
        L = np.zeros_like(P)
        wl = np.zeros(len(P))
        for s in (1.0, -1.0):
            c = hd.ec * np.array([s, 1, 1])
            m = (P[:, 0] * s) > 0
            r0 = np.linalg.norm(P - c, axis=1)
            w = hd.lash * m
            q = P - c
            # shorten the wing: points past the outer corner pull back toward it
            w0 = np.array([s * 0.55 * R, 0.0, 0.0])
            lx = q[:, 0] * s - 0.55 * R
            past = smooth(0.0, 0.004, lx)
            q = q + ((q - w0) * (k - 1.0)) * past[:, None]
            # thinner: radial height over the lid surface scaled
            rb = R + 0.0006
            rn = np.linalg.norm(q, axis=1)
            rn[rn < 1e-9] = 1e-9
            q = q * ((rb + (r0 - rb) * (0.3 + 0.7 * k)) / rn)[:, None]
            L[m] = (c + q - P)[m]
            wl = np.maximum(wl, w)
        PL = P + L
        DL = full(PL, f, hd) + L
        D = D * (1 - wl[:, None]) + DL * wl[:, None]
        return P, D
    # everything else on the head (hair, helmets, hats, hoods, ornaments, collars): the skin
    # displacement carried out to the piece, smoothly averaged over the skin near each vertex
    idx, wts = hd.bind_smooth(o, P)
    D = np.einsum('nk,nkj->nj', wts, DH[idx]) if idx is not None else np.zeros_like(P)
    return P, D


def head_pieces(meshes):
    by = {o.name: o for o in meshes}
    names = ['Body_Head', 'Eyes', 'Brows'] + sorted(n for n in by if n.startswith('Hair_'))
    return by, [by[n] for n in names if n in by]


def riders(meshes, hd):
    """Every other mesh that reaches above the neck cut (helmets, hats, hoods, ornaments, collars...)."""
    out = []
    for o in meshes:
        if o.name.startswith('Body_') or o.name in ('Eyes', 'Brows') or o.name.startswith('Hair_'):
            continue
        P = _world(o)
        if len(P) and (P[:, 2] > hd.seam + 0.006).any():
            out.append(o)
    return out


def build(k, meshes, G=None):
    by, objs = head_pieces(meshes)
    hd = Head(k, by)
    # the sculpted hairstyles (hair_female.py) are made here, so they take the face keys too;
    # they are added to the caller's part list (build_characters.build's 'parts') so they are
    # exported with the body, and returned as well
    hair = []
    if os.environ.get('FACES_NO_HAIR') != '1':
        import hair_female
        hair = hair_female.build(k, by, hd, G)
        meshes = list(meshes) + hair
        by, objs = head_pieces(meshes)
        import sys
        parts = sys._getframe(1).f_locals.get('parts')
        if isinstance(parts, list):
            parts.extend(o for o in hair if o not in parts)
    extra = riders(meshes, hd)
    for o in objs + extra:
        disp = [displacement(o, f, hd)[1] for f in FACES]
        if o in extra and max(float(np.abs(d).max()) for d in disp) < 1e-6:
            continue                       # nothing of it moves with the face
        if not o.data.shape_keys:
            o.shape_key_add(name='Basis', from_mix=False)
        Minv = np.array(o.matrix_world.inverted())[:3, :3]
        n = len(o.data.vertices)
        base = np.empty(n * 3)
        o.data.vertices.foreach_get('co', base)
        for name, D in zip(NAMES, disp):
            kb = o.data.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name, from_mix=False)
            kb.data.foreach_set('co', (base.reshape(n, 3) + D @ Minv.T).ravel())
            kb.value = 0.0
    out = None
    if G is not None and G.get('OUT'):
        out = os.path.join(G['OUT'], 'textures')
    elif os.environ.get('FACES_TEX_OUT'):
        out = os.environ['FACES_TEX_OUT']
    if out:
        textures(hd, by, out)
    if os.environ.get('FACES_QA') == '1':
        check(meshes, hd)
    return hair


# ------------------------------------------------------------------ skin and eye textures
# Per face: how much of the base texture's winged eyeliner stays (liner 0..1), lip tint (multiplier, strength), cheek blush (multiplier, strength), lid shadow
# (multiplier, strength), extra freckles (count), a beauty mark, a Tang forehead flower (huadian)
# and the iris colour. Written as T_FaceF<n>.jpg (a copy of the body texture with the face
# painted) and T_Eye_<colour>.png next to the body's textures; presets_female.json names them.
LOOKS = [
    dict(liner=0.0, lip=((1.06, 0.74, 0.76), 0.50), blush=((1.04, 0.92, 0.92), 0.30), shadow=((0.96, 0.86, 0.86), 0.25), eye='DarkBrown'),
    dict(liner=0.15, lip=((1.12, 0.40, 0.42), 1.0), blush=((1.06, 0.88, 0.90), 0.40), shadow=((1.02, 0.86, 0.82), 0.30), huadian=True, eye='DarkBrown'),
    dict(liner=0.0, lip=((1.02, 0.80, 0.78), 0.40), blush=((1.05, 0.90, 0.88), 0.35), eye='Brown'),
    dict(liner=0.0, lip=((1.08, 0.74, 0.72), 0.55), blush=((1.05, 0.90, 0.90), 0.35), shadow=((0.98, 0.88, 0.84), 0.2), eye='DarkBrown'),
    dict(liner=0.0, lip=((1.00, 0.80, 0.78), 0.40), blush=((1.05, 0.90, 0.88), 0.30), eye='Amber'),
    dict(liner=0.0, lip=((1.04, 0.78, 0.76), 0.50), blush=((1.03, 0.93, 0.90), 0.25), shadow=((0.90, 0.82, 0.78), 0.30), eye='Hazel'),
    dict(liner=0.55, lip=((1.08, 0.38, 0.40), 1.0), blush=((1.03, 0.93, 0.92), 0.2), shadow=((0.84, 0.74, 0.74), 0.40), eye='Green'),
    dict(liner=0.0, lip=((1.04, 0.80, 0.80), 0.40), blush=((1.05, 0.90, 0.90), 0.35), freckles=70, eye='Blue'),
]
IRIS = {'Brown': None, 'DarkBrown': (0.28, 0.16, 0.09), 'Amber': (0.62, 0.40, 0.14), 'Hazel': (0.45, 0.40, 0.18),
        'Green': (0.30, 0.44, 0.26), 'Blue': (0.34, 0.48, 0.62)}
FACE_TEX = ['T_FaceF%d.jpg' % (i + 1) for i in range(len(FACES))]


def _img_of(o, key):
    import bpy
    for sl in o.material_slots:
        if sl.material and sl.material.use_nodes:
            for n in sl.material.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and key in n.image.name:
                    return n.image
    return None


def _pixels(img):
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def _save(name, arr, path, fmt):
    import bpy
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = fmt
    if fmt == 'JPEG':
        bpy.context.scene.render.image_settings.quality = 92
    im.save()
    bpy.data.images.remove(im)


def _position_map(h, H, W, Hh):
    """World position of every texel of Body_Head's UV islands (NaN elsewhere)."""
    me = h.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    pos = np.full((Hh, W, 3), np.nan, np.float32)
    for t in me.loop_triangles:
        U = np.array([uv[l].uv[:] for l in t.loops]) * np.array([W, Hh])
        X = H[list(t.vertices)]
        x0, y0 = np.floor(U.min(0)).astype(int)
        x1, y1 = np.ceil(U.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, W - 1), min(y1, Hh - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by_), (cx, cy) = U
        den = (by_ - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l1 = ((by_ - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= -0.01) & (l2 >= -0.01) & (l3 >= -0.01)
        if not ins.any():
            continue
        P = l1[ins, None] * X[0] + l2[ins, None] * X[1] + l3[ins, None] * X[2]
        pos[gy[ins].astype(int), gx[ins].astype(int)] = P
    return pos


def _main_blob(m, ok, thr=0.02, frac=0.3):
    """Keep only the big texture-space connected regions of mask m (over the texels ok): those
    with at least frac of the largest one's texels; zero the small ones."""
    Hh, W = ok.shape
    img = np.zeros((Hh, W))
    img[ok] = m
    on = img > thr
    lab = np.zeros((Hh, W), np.int32)
    sizes = [0]
    for sy, sx in zip(*np.nonzero(on)):
        if lab[sy, sx]:
            continue
        n = len(sizes)
        lab[sy, sx] = n
        stack, cnt = [(sy, sx)], 0
        while stack:
            y, x = stack.pop()
            cnt += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < Hh and 0 <= xx < W and on[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
        sizes.append(cnt)
    sizes = np.array(sizes)
    big = sizes >= frac * sizes.max()
    big[0] = False
    return m * big[lab[ok]]


def textures(hd, by, out):
    """Write the per-face skin textures and the iris colours (see LOOKS)."""
    os.makedirs(out, exist_ok=True)
    h = by['Body_Head']
    img = _img_of(h, 'BaseColor')
    if img is None:
        return
    base = _pixels(img)                          # rows bottom-up, as Blender stores them
    Hh, W = base.shape[:2]
    pos = _position_map(h, hd.skin, W, Hh)
    ok = ~np.isnan(pos[..., 0])
    Q = pos[ok].astype(np.float64)
    C0 = base[ok][:, :3].astype(np.float64)
    ratio = C0[:, 1] / np.maximum(C0[:, 0], 1e-4)
    skin_ratio = np.median(ratio[_g(Q, hd.cheek, (0.012, 0.02, 0.012)) > 0.5])
    lipness = smooth(skin_ratio - 0.035, skin_ratio - 0.09, ratio)
    # the lips: redder (lower green / red) than the skin, inside the mouth area; the nostrils,
    # just as red in the base texture, are cut off above the upper lip
    area = np.clip(_g(Q, hd.lipu, (0.021, 0.012, 0.006)) + _g(Q, hd.lipl, (0.021, 0.012, 0.0075)), 0, 1)
    lips = np.clip(1.8 * area * lipness, 0, 1)
    lips *= smooth(hd.lipu[2] + 0.0055, hd.lipu[2] + 0.0025, Q[:, 2])
    lips = _main_blob(lips, ok)                 # only the lips themselves (not the red nostril sill)
    cheeks = _g(Q, hd.cheek + np.array([-0.004, -0.012, -0.004]), (0.014, 0.025, 0.013)) * smooth(0.012, 0.024, np.abs(Q[:, 0]))
    R = hd.er
    shadow = np.zeros(len(Q))
    for s_ in (1.0, -1.0):
        c = hd.ec * np.array([s_, 1, 1])
        r = np.linalg.norm(Q - c, axis=1)
        shadow += smooth(R + 0.013, R + 0.004, r) * smooth(-0.001, 0.004, Q[:, 2] - c[2]) * (Q[:, 1] < c[1])
    # the base texture wears a heavy winged eyeliner: a clean version paints it over with the
    # skin around the eyes (80 %, so the lid keeps a soft lash shadow); the nose tip is toned
    # down to the cheek colour
    skin = np.median(C0[_g(Q, hd.cheek, (0.012, 0.02, 0.012)) > 0.5], axis=0)
    lum = C0.mean(1)
    liner = np.zeros(len(Q))
    for s_ in (1.0, -1.0):
        c = hd.ec * np.array([s_, 1, 1])
        r = np.linalg.norm(Q - c, axis=1)
        lx = (Q[:, 0] - c[0]) * s_
        zone = smooth(R + 0.024, R + 0.012, r) * (Q[:, 1] < c[1] + 0.004)
        dark = smooth(0.85, 0.55, lum / max(float(skin.mean()), 1e-4))
        liner = np.maximum(liner, zone * dark)
    near = np.zeros(len(Q), bool)
    for s_ in (1.0, -1.0):
        near |= np.linalg.norm(Q - hd.ec * np.array([s_, 1, 1]), axis=1) < R + 0.02
    pick = near & (liner < 0.05) & (lum > 0.8 * skin.mean())
    ref = skin * 0.95                                  # a touch darker than the cheek: the lid crease
    clean = C0 * (1 - 0.8 * liner[:, None]) + ref * (0.8 * liner[:, None])
    # the base's darker band under the eyes, evened out toward the cheek colour (all faces)
    under = np.zeros(len(Q))
    for s_ in (1.0, -1.0):
        c = hd.ec * np.array([s_, 1, 1])
        r = np.linalg.norm(Q - c, axis=1)
        under = np.maximum(under, smooth(R + 0.034, R + 0.020, r) * smooth(R + 0.0005, R + 0.004, r)
                           * smooth(0.003, -0.004, Q[:, 2] - c[2]) * (Q[:, 1] < c[1] + 0.006))
    dk = smooth(1.05, 0.85, lum / max(float(skin.mean()), 1e-4))
    a_u = (0.95 * under * dk)[:, None]
    C0 = C0 * (1 - a_u) + skin * a_u
    clean = clean * (1 - a_u) + skin * a_u
    # nose tip toward the skin colour (same brightness)
    nose = 0.9 * np.clip(1.3 * _g(Q, hd.tip + np.array([0, 0.004, 0.0]), (0.013, 0.025, 0.013)), 0, 1)
    tone = skin * (lum / max(float(skin.mean()), 1e-4))[:, None]
    C0n = C0 * (1 - nose[:, None]) + tone * nose[:, None]
    clean = clean * (1 - nose[:, None]) + tone * nose[:, None]
    rng = np.random.default_rng(7)
    for i, (L, name) in enumerate(zip(LOOKS, FACE_TEX)):
        a_ = L.get('liner', 1.0)
        C = C0n * a_ + clean * (1 - a_)
        for key, m in (('lip', lips), ('blush', cheeks), ('shadow', shadow)):
            if key in L:
                tint, a = L[key]
                C = C * (1 + (np.array(tint) - 1) * (a * m)[:, None])
        if L.get('huadian'):                     # Tang forehead flower: three small red petals
            ctr = np.array([0.0, hd.nasion[1] - 0.002, hd.ec[2] + 0.034])
            pet = sum(_g(Q, ctr + np.array([dx, 0, dz]), (0.0016, 0.01, 0.0024)) for dx, dz in ((0, 0.002), (-0.0024, -0.0012), (0.0024, -0.0012)))
            C = C * (1 - 0.8 * np.clip(pet, 0, 1)[:, None]) + np.array([0.55, 0.05, 0.06]) * 0.8 * np.clip(pet, 0, 1)[:, None]
        if L.get('mole'):
            m = _g1(Q, np.array([0.021, hd.lipu[1] + 0.012, hd.mouth[2] + 0.012]), (0.0011, 0.02, 0.0011))   # one side only
            C = C * (1 - 0.65 * m[:, None])
        if L.get('freckles'):
            region = (_g(Q, hd.cheek + np.array([-0.012, -0.01, 0.0]), (0.022, 0.04, 0.016)) + _g(Q, hd.tip + np.array([0, 0.01, 0.012]), (0.014, 0.03, 0.012))) > 0.35
            pts = Q[region][rng.choice(region.sum(), L['freckles'], replace=False)]
            f = np.zeros(len(Q))
            for q in pts:
                f = np.maximum(f, _g(Q, q, (0.0007, 0.0007, 0.0007)) * rng.uniform(0.2, 0.4))
            C = C * (1 - f[:, None] * np.array([0.25, 0.4, 0.5]))
        arr = base.copy()
        arr[ok, :3] = C
        _save(name, arr, os.path.join(out, name), 'JPEG')
    eye = _img_of(by['Eyes'], 'T_Eye_')
    if eye is not None:
        E = _pixels(eye)
        rgb = E[..., :3]
        mx, mn = rgb.max(-1), rgb.min(-1)
        sat = (mx - mn) / np.maximum(mx, 1e-4)
        iris = smooth(0.15, 0.35, sat) * smooth(0.95, 0.75, mx)
        lum = rgb.mean(-1) / max(float(rgb.mean(-1)[iris > 0.5].mean()) if (iris > 0.5).any() else 1.0, 1e-4)
        for nm, col in IRIS.items():
            if col is None:
                continue
            arr = E.copy()
            new = lum[..., None] * np.array(col)
            arr[..., :3] = rgb * (1 - iris[..., None]) + new * iris[..., None]
            _save('T_Eye_' + nm, arr, os.path.join(out, 'T_Eye_%s.png' % nm), 'PNG')


# ------------------------------------------------------------------ QA
def check(meshes, hd=None, k=None):
    """Print, per face: max |d| on the neck seam, on the cranium (above the brow ridge or
    behind the ears) and overall; the smallest Jacobian determinant of the head field (> 0:
    no folds); and the eyeball-vs-lid check (rays from the moved eye centre through every
    eyeball vertex: lid cover kept, smallest skin-to-eyeball gap, poke-through count)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    by, objs = head_pieces(meshes)
    hd = hd or Head(k, by)
    h = by['Body_Head']
    P = _world(h)
    seam = np.abs(P[:, 2] - hd.seam) < 1e-5
    cran = (P[:, 2] > hd.brow_top) | (P[:, 1] > 0.03)
    tris = [tuple(p.vertices) for p in h.data.polygons]
    eyes = _world(by['Eyes'])

    def eye_rays(H, ec_l, E):
        """Cast from 3 cm outside each front eyeball vertex in toward the eye centre; the first
        skin hit is the lid over that point (or nothing / the socket floor in the opening).
        covered: the lid lies on or just outside the eyeball (sr >= r - 0.3 mm);
        poke: the lid lies inside the eyeball (r - 4 mm < sr < r - 0.3 mm), i.e. eyeball pokes through;
        gap: the largest lid-to-eyeball distance among the covered rays (< 6 mm)."""
        bvh = BVHTree.FromPolygons([Vector(v) for v in H], tris)
        cover, gaps, poke = 0, [0.0], 0
        for s in (1.0, -1.0):
            c = ec_l * np.array([s, 1, 1])
            for v in E[(E[:, 0] * s) > 0]:
                d = v - c
                r = np.linalg.norm(d)
                d = d / r
                if d[1] > 0.2:               # back of the eyeball: inside the socket
                    continue
                hit = bvh.ray_cast(Vector(c + d * 0.03), Vector(-d), 0.03)
                if hit[0] is None:
                    continue
                sr = 0.03 - hit[3]
                if r - 0.0003 <= sr < r + 0.006:
                    cover += 1
                    gaps.append(sr - r)
                elif r - 0.004 < sr < r - 0.0003:
                    poke += 1
        return cover, max(gaps), poke

    base = eye_rays(P, hd.ec, eyes)
    rows = []
    print('FACEQA base: lid-covered eye rays %d, max lid gap %.2f mm, poke %d' % (base[0], base[1] * 1000, base[2]))
    for name, f in zip(NAMES, FACES):
        _, D = displacement(h, f, hd)
        dn = np.linalg.norm(D, axis=1)
        per = {o.name: float(np.linalg.norm(displacement(o, f, hd)[1], axis=1).max()) * 1000 for o in objs}
        allmax = max(per.values()) / 1000
        print('FACEQA %s per mesh max mm' % name, {kk: round(v, 2) for kk, v in per.items()})
        # Jacobian of the (smooth) field by central differences at the head vertices
        e = 1e-4
        J = np.zeros((len(P), 3, 3))
        for a in range(3):
            dv = np.zeros(3)
            dv[a] = e
            J[:, :, a] = (full(P + dv, f, hd) - full(P - dv, f, hd)) / (2 * e)
        dets = np.linalg.det(np.eye(3)[None] + J)
        inside = np.zeros(len(P), bool)
        for sg in (1.0, -1.0):
            inside |= np.linalg.norm(P - hd.ec * np.array([sg, 1, 1]), axis=1) < hd.er - 0.0005
        dets = np.where(inside, 9.0, dets)          # skin tucked behind the eyeballs is never seen
        det = dets.min()
        if det < 0.6:
            print('FACEQA %s low Jacobian at' % name, P[np.argmin(dets)].round(4))
        _, DE = displacement(by['Eyes'], f, hd)
        ec2 = hd.ec + field(hd.ec[None, :], f, hd)[0]
        er = eye_rays(P + D, ec2, eyes + DE)
        row = dict(face=name, seam=float(dn[seam].max()) * 1000, cranium=float(dn[cran].max()) * 1000,
                   head=float(dn.max()) * 1000, all=allmax * 1000, jac=float(det),
                   eye_move=float(np.linalg.norm(ec2 - hd.ec)) * 1000, cover=er[0], gap=er[1] * 1000, poke=er[2])
        bur = {}
        bvh0 = BVHTree.FromPolygons([Vector(v) for v in P], tris)
        bvh1 = BVHTree.FromPolygons([Vector(v) for v in P + D], tris)
        for o in objs + riders(meshes, hd):
            if o.name in ('Body_Head', 'Eyes'):
                continue
            Q, DQ = displacement(o, f, hd)
            near = np.array([bvh0.find_nearest(Vector(q), 0.03)[0] is not None for q in Q])
            Q, DQ = Q[near], DQ[near]
            n = 0
            for q0, q1 in zip(Q, Q + DQ):
                a0 = bvh0.find_nearest(Vector(q0), 0.01)
                if a0[0] is None or (Vector(q0) - a0[0]).dot(a0[1]) < 0:
                    continue                      # already under the skin in the base (or far away)
                a1 = bvh1.find_nearest(Vector(q1), 0.01)
                if a1[0] is not None and (Vector(q1) - a1[0]).dot(a1[1]) < -0.0003:
                    n += 1
            bur[o.name] = n
        row['buried'] = bur
        rows.append(row)
        print('FACEQA %(face)s seam %(seam).4f mm  cranium %(cranium).2f mm  head %(head).2f mm  all %(all).2f mm  '
              'minJdet %(jac).3f  buried %(buried)s  eye move %(eye_move).2f mm  lid-covered rays %(cover)d  max lid gap %(gap).2f mm  poke %(poke)d' % row)
    return rows
