"""The eight preset faces of the female body: shape keys Face1..Face8.

Called by build_characters.build() after split_body(): build(k, meshes, G).
Every face is ONE displacement field d(p) in rest-pose world space (metres,
+x = the character's left, -y = forward, +z = up). The same field moves
Body_Head, Brows and every Hair_* mesh, so brows and hair follow the face; each
eyeball (Eyes) moves rigidly with the field at its centre, and the lids of
Body_Head are re-seated on the moved eyeball (they keep their distance to the
eye centre), so they neither open a gap nor let the eyeball poke through.

Every face gets a key on every head piece (zero where nothing moves) so the game
can drive them by name. The field is

  * exactly 0 on and just above the neck cut (seam with Body_Torso),
  * faded out above the brow ridge and over the back of the head (helmets,
    hats and hoods are cut from the original cranium),
  * built from smooth gaussian bumps, mirrored left/right.

Landmarks are measured from the meshes themselves (eye centres from Eyes, the
nose tip from Body_Head), the rest are offsets from them taken off the CC0
Universal Base Characters female head.

Run check(...) (or build with FACES_QA=1) for the numbers: max |d| on the
seam, on the cranium and overall, and the eyeball-vs-lid check.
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
FACES = [
    # Face1  Han, refined oval: slim V chin, low smooth bridge, almond eyes lifted at the outer
    #        corners, light epicanthic fold, small full mouth
    dict(face_w=-0.02, vline=0.18, chin_y=0.002, chin_w=-0.25, cheek_y=0.004,
         mid_y=0.004, bridge=-0.007, tip_y=-0.006, tip_z=0.002, nose_w=0.0012, brow_y=-0.003,
         lip_u=0.002, lip_l=0.0025, mouth_w=-0.15, slant=0.16, hood=0.0025, lower=0.0008, epi=0.0025, eye_len=0.08, brow_arch=0.0015),
    # Face2  Tang court beauty: round full face, soft jaw, short nose, small round chin,
    #        gentle wide-set round eyes, full lips
    dict(face_w=0.10, vline=0.02, chin_y=-0.004, chin_z=-0.008, chin_w=0.15, cheek_x=0.002, cheek_y=0.008,
         mid_y=0.005, bridge=-0.007, tip_y=-0.008, tip_z=0.003, nose_w=0.0018, brow_z=0.0015,
         lip_u=0.003, lip_l=0.004, mouth_w=-0.15, eye_x=0.002, eye_z=-0.002, hood=0.0015, lower=-0.0008, epi=0.0015, eye_len=-0.05),
    # Face3  Mongolic steppe: broad face, high wide cheekbones, flat low bridge, narrow hooded
    #        eyes with a strong epicanthic fold, firm wide jaw
    dict(face_w=0.12, jaw_w=0.004, chin_w=0.15, cheek_x=0.010, cheek_y=0.010, cheek_z=0.005,
         mid_y=0.006, bridge=-0.010, tip_y=-0.007, nose_w=0.0022, brow_y=-0.005,
         lip_u=0.0005, lip_l=0.001, eye_x=0.0015, eye_z=0.001, slant=0.20, hood=0.0036, lower=0.0018, epi=0.0022, eye_len=-0.06, brow_arch=-0.002),
    # Face4  Southern (Lingnan) coast: heart face, short lower face, broad low nose, round open
    #        eyes, full wide mouth
    dict(face_w=0.04, vline=0.12, chin_y=-0.002, chin_z=-0.008, chin_w=-0.15, cheek_x=0.006, cheek_y=0.005,
         bridge=-0.008, tip_y=-0.004, tip_z=0.004, nose_w=0.006,
         lip_u=0.005, lip_l=0.0055, mouth_w=0.12, eye_z=-0.001, slant=-0.05, hood=0.0004, lower=-0.0014, eye_len=-0.03, brow_arch=0.001),
    # Face5  Tibetan highland: long face, strong square jaw and chin, strong high cheekbones,
    #        straight bridge, level hooded eyes
    dict(face_w=0.02, jaw_w=0.009, vline=-0.12, chin_y=0.008, chin_z=0.012, chin_w=0.40, cheek_x=0.009, cheek_y=0.007, cheek_z=0.005,
         bridge=-0.002, tip_z=-0.002, nose_w=0.0015, brow_z=0.001,
         lip_l=0.0015, eye_z=0.0015, slant=0.08, hood=0.003, lower=0.001, epi=0.002, brow_arch=-0.0015),
    # Face6  Central Asian (Turkic oasis): angular wide jaw, wide cheekbones, medium bridge, long
    #        almond eyes with a slight fold, defined chin
    dict(face_w=0.05, jaw_w=0.007, vline=-0.10, chin_y=0.005, chin_w=0.20, cheek_x=0.008, cheek_y=0.003, cheek_z=0.004,
         tip_y=0.002, nose_w=0.0005, brow_y=0.0015,
         lip_u=0.001, lip_l=0.0015, eye_x=0.001, slant=0.13, hood=0.0018, lower=0.0006, epi=0.0012, eye_len=0.12, brow_arch=0.0005),
    # Face7  Persian / Sogdian: high aquiline nose with a long tip, large open almond eyes,
    #        arched brows, oval face with a defined chin, very full lips
    dict(face_w=-0.03, vline=0.06, chin_y=0.006, chin_z=0.006, chin_w=-0.15, cheek_y=0.004, cheek_z=0.002,
         bridge=0.005, hump=0.0035, tip_y=0.007, tip_z=-0.005, nose_w=-0.0006, brow_y=0.003, brow_z=0.004,
         lip_u=0.005, lip_l=0.0055, mouth_w=0.06, eye_z=0.001, slant=0.05, hood=-0.0018, lower=-0.0015, epi=-0.0008, eye_len=0.18, brow_arch=0.003),
    # Face8  Western (Frankish / Byzantine provinces): narrow face, square jaw, chin forward,
    #        high narrow nose with an up-turned tip, deep-set eyes under a firmer brow, thin lips
    dict(face_w=-0.10, jaw_w=0.008, vline=-0.10, chin_y=0.009, chin_z=0.004, chin_w=0.12, cheek_x=-0.003, cheek_y=-0.003,
         mid_y=-0.004, bridge=0.006, tip_y=0.001, tip_z=0.005, nose_w=-0.0018, brow_y=0.0065, brow_z=-0.0015,
         lip_u=-0.0015, lip_l=-0.001, mouth_w=0.03, eye_x=-0.001, eye_z=0.0005, slant=-0.05, hood=-0.0006, lower=-0.0006, epi=-0.0015, brow_arch=-0.001),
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
        self.cheek = np.array([0.054, ey + 0.002, ez - 0.028])
        self.mid = np.array([0.0, ty + 0.03, ez - 0.036])
        self.brow_top = ez + 0.040                          # above this: cranium (fades out)
        self.skin, self.brow_bind = H, None
        if 'Brows' in by:
            self.brow_bind = _bind(h, H, _world(by['Brows']))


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
    gk = _g(P, hd.cheek, (0.018, 0.022, 0.016))
    D[:, 0] += p('cheek_x') * _gx(P, hd.cheek, (0.018, 0.022, 0.016))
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
    # lips and mouth
    D[:, 1] -= p('lip_u') * _g(P, hd.lipu, (0.014, 0.008, 0.0045))
    D[:, 1] -= p('lip_l') * _g(P, hd.lipl, (0.013, 0.008, 0.0045))
    D[:, 0] += x * p('mouth_w') * _g(P, hd.mouth, (0.028, 0.02, 0.01))
    # eye sockets: the whole socket moves (the eyeballs move rigidly with the field at their centre)
    ge = _g(P, hd.ec, (0.017, 0.025, 0.015))
    D[:, 0] += p('eye_x') * _gx(P, hd.ec, (0.017, 0.025, 0.015))
    D[:, 2] += p('eye_z') * ge
    # masks: 0 at the neck seam, fade above the brow ridge and over the back of the head
    M = smooth(hd.seam + 0.006, hd.seam + 0.06, z) * smooth(hd.brow_top + 0.012, hd.brow_top - 0.008, z) * front
    return D * M[:, None]


def lids(P, D, f, hd):
    """Shape the lid opening by sliding skin over the eyeball, then re-seat
    every vertex near an eye at its old distance from the moved eye centre."""
    out = P + D
    p = lambda n: f.get(n, 0.0)
    R = hd.er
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
        ws = (1.0 - smooth(R + 0.006, R + 0.014, r0)) * side
        n = np.linalg.norm(q, axis=1)
        n[n < 1e-9] = 1e-9
        seated = q * (r0 / n)[:, None]
        q = q + (seated - q) * ws[:, None]
        new = c2 + q
        sel = (w > 0) | (ws > 0) | (np.abs(a) > 0)
        out[sel] = new[sel]
    return out - P


def full(P, f, hd):
    """The whole displacement field (gaussian bumps + lid shaping) at world points P."""
    return lids(P, field(P, f, hd), f, hd)


def displacement(o, f, hd):
    """World-space displacement of every vertex of mesh object o for face parameters f."""
    P = _world(o)
    if o.name == 'Eyes':
        D = np.zeros_like(P)
        for s in (1.0, -1.0):
            c = hd.ec * np.array([s, 1, 1])
            D[(P[:, 0] * s) > 0] = field(c[None, :], f, hd)[0]
        return P, D
    if o.name == 'Brows' and hd.skin is not None:
        # the brows lie on the skin: each brow vertex takes the field of the skin point under it
        # (interpolated over the nearest Body_Head polygon), so the skin never comes through them
        idx, wts = hd.brow_bind
        DH = full(hd.skin, f, hd)
        D = np.einsum('nk,nkj->nj', wts, DH[idx])
        return P, D
    D = full(P, f, hd)           # the lid shaping is part of the field: brows and hair get it too
    return P, D


def head_pieces(meshes):
    by = {o.name: o for o in meshes}
    names = ['Body_Head', 'Eyes', 'Brows'] + sorted(n for n in by if n.startswith('Hair_'))
    return by, [by[n] for n in names if n in by]


def build(k, meshes, G=None):
    by, objs = head_pieces(meshes)
    hd = Head(k, by)
    for o in objs:
        if not o.data.shape_keys:
            o.shape_key_add(name='Basis', from_mix=False)
        Minv = np.array(o.matrix_world.inverted())[:3, :3]
        for name, f in zip(NAMES, FACES):
            P, D = displacement(o, f, hd)
            kb = o.data.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name, from_mix=False)
            n = len(o.data.vertices)
            base = np.empty(n * 3)
            o.data.vertices.foreach_get('co', base)
            kb.data.foreach_set('co', (base.reshape(n, 3) + D @ Minv.T).ravel())
            kb.value = 0.0
    if os.environ.get('FACES_QA') == '1':
        check(meshes, hd)
    return hd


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
        for o in objs:
            if o.name in ('Body_Head', 'Eyes'):
                continue
            Q, DQ = displacement(o, f, hd)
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
