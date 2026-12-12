"""Sculpted hairstyles and facial hair of the male body (Hair_<Name>), built procedurally in Blender.

Called from faces_male.build() before the face keys are made, so every style takes the
Face1..Face8 keys like the kit's Hair_* meshes (the face field moves them with the head, so
the moustache and goatee follow the lips and chin of each face).

The technique is the one of hair_female.py (the generators are adapted here, with the male
proportions, so the female file stays independent): many tapered, flattened clumps (5-6
sides, a slight twist, an inward curl at cut ends, length and shade variety) over a thin
inner layer, so no scalp shows and no hard edge or cap band is ever seen:

  drape()   a groomed field of strands from a whorl / gathering point on the scalp: each
            strand hugs the skull to the hairline (tied-up hair: the clumps taper onto the
            skin and are tucked under it, so the hairline is soft) or is released under the
            skull and falls behind the shoulders, or in front of them (face-side locks)
  tube()    a grooved tube along a path (buns coiled as a spiral, the root of a tail)
  bundle()  a tail of separate clumps that spread and part toward the end
  face_clump()  a clump growing out of the skin of the face along a direction field
                (moustache, goatee), lying on the skin

The hairline is a smooth closed curve around the head (about 5.5 cm above the brows at the
centre, mildly receding at the temples, a sideburn in front of the ear, over the ear, down
to the nape), measured from the eye centre, so it fits the male head.

UVs follow the male T_HairSculpt texture (faces_male._hair_material): u picks one of NB
brightness bands per clump (fine strands inside the band), v runs 0 at the root to 1 at the
tip. Materials: M_HairSculpt (tinted by the game with the hair colour), M_Orn_Gold,
M_Orn_Jade, M_Orn_Ribbon (ornaments; the game should leave M_Orn_* untinted). Weights: Head,
fading to neck_01 and spine_03 down the back for long hair.
"""
import math
import os
import numpy as np

STYLES = ['Hair_Topknot', 'Hair_LowPonytail', 'Hair_SlickedKnot', 'Hair_CrownBun', 'Hair_LongFlowing',
          'Hair_MoustacheGoatee']
NB = 16                     # brightness bands of the hair texture (u)
UP = np.array([0.0, 0.0, 1.0])


def _n(v):
    v = np.asarray(v, float)
    l = np.linalg.norm(v)
    return v / l if l > 1e-12 else v


def _ss(a, b, t):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _world(o):
    a = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get('co', a)
    M = np.array(o.matrix_world)
    return a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def _uv(band, f, t):
    """u inside brightness band `band` (f 0..1 across the clump), v = t (root 0 .. tip 1)."""
    return ((int(band) % NB + 0.15 + 0.7 * (f % 1.0)) / NB, float(min(max(t, 0.0), 1.0)))


class Mesh:
    """A growing vertex / face / uv / material-index list."""

    def __init__(self):
        self.V, self.F, self.UV, self.M = [], [], [], []

    def add(self, p, uv=(0.0, 0.0)):
        self.V.append(tuple(float(c) for c in p))
        self.UV.append(uv)
        return len(self.V) - 1

    def face(self, idx, mat=0):
        if len(set(idx)) >= 3:
            self.F.append(tuple(idx))
            self.M.append(mat)


class Scene:
    """Collision surfaces and the hair region of the base male head."""

    # the hairline: height above the eye centre by azimuth around the head (0 = front, pi = back):
    # forehead (about 5.5 cm above the brows), a mild recession at the temples, the sideburn in
    # front of the ear, over the ear, behind it, the nape
    HAIRLINE = [(0.0, 0.069), (0.30, 0.068), (0.50, 0.066), (0.66, 0.055), (0.86, 0.034), (1.05, 0.014),
                (1.22, -0.002), (1.36, -0.012), (1.47, 0.010), (1.58, 0.029), (1.76, 0.033), (1.95, 0.026),
                (2.12, 0.000), (2.40, -0.052), (2.80, -0.094), (math.pi, -0.106)]

    def __init__(self, by, ec):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        self.V = Vector
        h = by['Body_Head']
        H = _world(h)
        self.H = H
        polys = [tuple(p.vertices) for p in h.data.polygons]
        self.head = BVHTree.FromPolygons([Vector(v) for v in H], polys)
        V, P = list(H), list(polys)
        t = by.get('Body_Torso')
        if t is not None:
            T = _world(t)
            off = len(V)
            V += list(T)
            P += [tuple(i + off for i in p.vertices) for p in t.data.polygons]
        self.body = BVHTree.FromPolygons([Vector(v) for v in V], P)
        ref = by.get('Hair_SimpleParted')                # the kit's short male cap (a reference only)
        self.cap = None
        if ref is not None:
            R = _world(ref)
            self.cap = BVHTree.FromPolygons([Vector(v) for v in R], [tuple(p.vertices) for p in ref.data.polygons])
        self.ec = np.asarray(ec, float)
        self.ez = float(ec[2])
        # the cranium centre: halfway between forehead and occiput, a little above the eyes
        zc = self.ez + 0.04
        f = self.head.ray_cast(Vector((0.0, -0.5, zc)), Vector((0.0, 1.0, 0.0)))[0]
        b = self.head.ray_cast(Vector((0.0, 0.5, zc)), Vector((0.0, -1.0, 0.0)))[0]
        yc = 0.5 * (f.y + b.y) if f is not None and b is not None else ec[1] + 0.072
        self.C = np.array([0.0, yc, self.ez + 0.012])
        self.top = float(H[:, 2].max())
        self.front_y = f.y if f is not None else -0.09
        # face profile on the midline (front surface y by height): nose, lips, chin
        prof = []
        for z in np.arange(self.ez - 0.02, self.ez - 0.15, -0.002):
            r = self.head.ray_cast(Vector((0.0, -0.5, z)), Vector((0.0, 1.0, 0.0)))[0]
            prof.append((z, r.y if r is not None else 0.0))
        prof = np.array(prof)
        i = int(np.argmin(prof[:, 1]))
        self.nose = np.array([0.0, prof[i, 1], prof[i, 0]])
        # the chin: the lowest height where the front surface is still the face (well forward)
        face = prof[(prof[:, 0] < self.nose[2] - 0.04) & (prof[:, 1] < self.nose[1] + 0.06)]
        self.chin_bottom = float(face[:, 0].min()) if len(face) else self.nose[2] - 0.078
        # the chin prominence (2 cm above the chin bottom) and the lower lip (4 cm under the nose tip)
        zc = self.chin_bottom + 0.020
        self.chin = np.array([0.0, float(np.interp(-zc, -prof[:, 0], prof[:, 1])), zc])
        zl = self.nose[2] - 0.040
        self.lip_low = np.array([0.0, float(np.interp(-zl, -prof[:, 0], prof[:, 1])), zl])

    def nearest(self, p, tree=None):
        loc, nrm, _, _ = (tree or self.body).find_nearest(self.V(p))
        loc, nrm = np.array(loc), np.array(nrm)
        if np.dot(nrm, p - loc) < 0 and np.dot(nrm, loc - self.C) < 0:
            nrm = -nrm
        return loc, nrm

    def surface(self, d):
        """The outermost head point along direction d from the head centre."""
        o = self.C + d * 0.4
        loc, nrm, _, _ = self.head.ray_cast(self.V(o), self.V(-d))
        if loc is None:
            return self.C + d * 0.1, d
        return np.array(loc), np.array(nrm)

    def hairline_z(self, x, y):
        a = abs(math.atan2(x, -(y - self.C[1])))
        H = self.HAIRLINE
        for (a0, z0), (a1, z1) in zip(H[:-1], H[1:]):
            if a <= a1:
                t = (a - a0) / (a1 - a0)
                t = t * t * (3 - 2 * t)
                return self.ez + z0 + (z1 - z0) * t + self.wobble(a)
        return self.ez + H[-1][1] + self.wobble(a)

    @staticmethod
    def wobble(a):
        return 0.0016 * math.sin(a * 11 + 0.7) + 0.0009 * math.sin(a * 27 + 2.1)

    def in_hair(self, q, n=None):
        return q[2] > self.hairline_z(q[0], q[1])


# ------------------------------------------------------------------ strands
def strand(sc, start, d0, *, plane=None, stick=False, grav=0.0, margin=0.010, h=0.004, max_len=0.6,
           stop=None, drift=None):
    """Walk one strand from start in direction d0: hug the skull at margin (stick) or fall under
    gravity and slide off head and shoulders. Returns (points, reason)."""
    p = np.array(start, float)
    d = _n(d0)
    pts = [p.copy()]
    s = 0.0
    reason = 'len'
    it = 0
    while s < max_len and it < int(max_len / h * 2) + 10:
        it += 1
        d = d - UP * grav
        if drift is not None:
            d = d + drift(p, s)
        if plane is not None:
            d = d - plane * np.dot(d, plane)
        d = _n(d)
        q = p + d * h
        loc, nrm = sc.nearest(q)
        m = margin(q, s) if callable(margin) else margin
        sd = np.dot(q - loc, nrm)
        if stick or sd < m:
            q = loc + nrm * m
        if stick and not sc.in_hair(loc, nrm):
            reason = 'hairline'
            break
        s += np.linalg.norm(q - p)
        d = _n(q - p)
        p = q
        pts.append(p.copy())
        if stop is not None and stop(p, s):
            reason = 'stop'
            break
    return np.array(pts), reason


def _resample(P, rows):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    S = np.concatenate([[0.0], np.cumsum(seg)])
    L = S[-1]
    out = []
    for r in rows:
        if r >= L:
            break
        out.append([np.interp(r, S, P[:, k]) for k in range(3)])
    out.append(P[-1])
    return np.array(out), L


ROWS = np.concatenate([np.arange(0.0, 0.16, 0.008), np.arange(0.16, 1.2, 0.022)])
TROWS = 20


def back_y(sc, x, z):
    """The body's back surface (largest y) at (x, z), by a ray from behind."""
    for xx in (x, x * 0.8, x * 0.6):
        loc, _, _, _ = sc.body.ray_cast(sc.V((xx, 0.6, z)), sc.V((0.0, -1.0, 0.0)))
        if loc is not None:
            return loc[1]
    return 0.07


def front_y(sc, x, z):
    loc, _, _, _ = sc.body.ray_cast(sc.V((x, -0.6, z)), sc.V((0.0, 1.0, 0.0)))
    return loc[1] if loc is not None else -0.05


def hang_strand(sc, dp, e, *, margin=0.010, stop=None, updo=False, max_len=1.0, front_max=0.95, a0=0.06,
                spread=0.12):
    """One strand in the plane of the whorl direction dp and the azimuth direction e: it hugs
    the skull (the outermost head surface along each direction of the plane, offset by margin)
    until it reaches the hairline (an up-do), a stop rule (a cut), or the underside of the
    skull, where it is released and falls: side and back strands slide behind the shoulders
    onto the back, strands from the face side fall in front of the shoulders.
    Returns (points, reason, class, release length)."""
    ez = sc.ez
    pts = []
    s = 0.0
    p = None
    al = a0
    entered = False
    while al < math.pi * 0.98:
        d = math.cos(al) * dp + math.sin(al) * e
        loc, nrm = sc.surface(d)
        if np.dot(nrm, d) < 0:
            nrm = -nrm
        q = loc + nrm * margin
        if updo and sc.in_hair(loc):
            entered = True
        if updo and not sc.in_hair(loc) and not entered:
            if s > 0.03 or p is None and al > a0 + 0.3:
                return np.array(pts or [q])[:1], 'hairline', 'cap', 0.0
        elif updo and not sc.in_hair(loc):
            if p is not None:                            # the exact crossing of the hairline
                lo, hi = al - 0.02, al
                for _ in range(8):
                    mid = 0.5 * (lo + hi)
                    l2, n2 = sc.surface(math.cos(mid) * dp + math.sin(mid) * e)
                    lo, hi = (mid, hi) if sc.in_hair(l2) else (lo, mid)
                l2, n2 = sc.surface(math.cos(lo) * dp + math.sin(lo) * e)
                if np.dot(n2, d) < 0:
                    n2 = -n2
                q2 = l2 + n2 * margin
                if np.linalg.norm(q2 - p) > 1e-5:
                    s += np.linalg.norm(q2 - p)
                    pts.append(q2)
            return np.array(pts or [q]), 'hairline', 'cap', s
        if p is not None:
            s += np.linalg.norm(q - p)
        p = q
        pts.append(p.copy())
        al += 0.02
        if stop is not None and stop(p, s):
            return np.array(pts), 'stop', 'cap', s
        if abs(p[0]) < 0.068 and p[1] < -0.03 and ez - 0.085 < p[2] < ez + 0.03:
            return np.array(pts), 'stop', 'cap', s          # never over the eyes and face
        if not updo and (nrm[2] < -0.25 or loc[2] < ez - 0.083):
            break
    else:
        return np.array(pts), 'len', 'cap', s
    it = 0
    rel = s
    th = math.atan2(p[0], -(p[1] - sc.C[1]))
    cls = 'front' if abs(th) < front_max else 'back'
    x0, y0, z0 = p
    if cls == 'back':
        xt0 = math.copysign(spread * max(0.0, (math.pi - abs(th)) / (math.pi - front_max)) ** 0.85, p[0])
    while s < max_len and it < 800:
        it += 1
        z = p[2] - 0.006
        w = _ss(0.0, 0.17, z0 - z)
        if cls == 'back':
            xt = xt0 * (0.72 + 0.28 * _ss(ez - 0.54, ez - 0.30, z))
            x = x0 + (xt - x0) * w
            yt = back_y(sc, x, z) + 0.017 if z < ez - 0.13 else max(y0, sc.C[1] + 0.055)   # tucked behind the ear
            y = y0 + (max(yt, y0) - y0) * w
            if z < ez - 0.13:
                y = max(y, back_y(sc, x, z) + 0.014)
        else:
            x, y = p[0], p[1]
            q = np.array([x, y, z])
            loc, nrm = sc.nearest(q, sc.head)
            if np.dot(q - loc, nrm) < 0.007:
                q = loc + nrm * 0.007
                x, y = q[0], q[1]
            if z < ez - 0.16:
                y = min(y, front_y(sc, x, z) - 0.013)
        q = np.array([x, y, z])
        s += np.linalg.norm(q - p)
        p = q
        pts.append(p.copy())
        if stop is not None and stop(p, s):
            return np.array(pts), 'stop', cls, rel
    return np.array(pts), 'len', cls, rel


def drape(sc, mesh, pole, *, nb=120, clump=5, azim=None, stick_fn=None, margin=0.010, max_len=None, stop=None,
          seed=1, mat=0, a0=0.06, front_max=0.95, inner=0.0035, layers=2, wscale=1.5, spread=0.12, lockw=1.0):
    """A sheet of nb strands around a whorl / gathering point 'pole' (a direction from the head
    centre): an inner layer (a quad grid kept `inner` under the clumps) and `layers` overlapping
    layers of clumps. stick_fn(beta) -> an up-do strand (ends at the hairline); max_len(beta);
    stop(beta) -> stop(p, s)."""
    rng = np.random.default_rng(seed)
    dp = _n(pole)
    fwd = np.array([0.0, -1.0, 0.0])
    e1 = _n(fwd - dp * np.dot(fwd, dp))
    e2 = np.cross(dp, e1)
    strands = []
    jit = rng.uniform(-0.3, 0.3, nb)
    for i in range(nb):
        b = 2 * math.pi * (i + jit[i]) / nb
        if azim is not None and not azim(b):
            strands.append(None)
            continue
        e = math.cos(b) * e1 + math.sin(b) * e2
        updo = stick_fn(b) if stick_fn else False
        P, why, cls, rel = hang_strand(sc, dp, e, margin=margin, stop=stop(b) if stop else None, updo=updo,
                                       max_len=max_len(b) if max_len else 0.6, front_max=front_max, a0=a0, spread=spread)
        tapered = why == 'hairline'
        if tapered and len(P) > 3:
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            S = np.concatenate([[0.0], np.cumsum(seg)])
            L = S[-1]
            for j, (pp, ss) in enumerate(zip(P, S)):
                loc, nr = sc.nearest(pp, sc.head)
                front = max(0.0, -(pp[1] - sc.C[1])) / max(np.linalg.norm(pp[:2] - sc.C[:2]), 1e-6)
                tl = 0.065 - 0.025 * front + 0.05 * front   # a long, gentle rise from the hairline (front and nape)
                m = -0.0015 + (margin + 0.0015) * _ss(L, L - tl, ss) ** 1.3   # tucked under the skin at the edge
                P[j] = loc + nr * m
        if tapered:
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1) if len(P) > 1 else np.zeros(0)
            S = np.concatenate([[0.0], np.cumsum(seg)])
            L = S[-1]
            t = np.linspace(0.0, 1.0, TROWS) ** 0.9 * L
            R = np.stack([np.interp(t, S, P[:, k]) for k in range(3)], 1) if L > 0 else np.repeat(P[:1], TROWS, 0)
        else:
            R, L = _resample(P, ROWS)
        strands.append((R, L, tapered, cls, rel))
    ids = {}
    NRM = {}
    for i, st in enumerate(strands):
        if st is None:
            continue
        R, L, tapered = st[:3]
        n = len(R)
        il, ir = (i - 1) % nb, (i + 1) % nb
        for j in range(n):
            p = R[j]
            ts = R[min(j + 1, n - 1)] - R[max(j - 1, 0)]
            nb_l = strands[il][0][min(j, len(strands[il][0]) - 1)] if strands[il] is not None else p
            nb_r = strands[ir][0][min(j, len(strands[ir][0]) - 1)] if strands[ir] is not None else p
            tb = nb_r - nb_l
            nrm = np.cross(tb, ts)
            if np.linalg.norm(nrm) < 1e-10:
                nrm = p - sc.C
            nrm = _n(nrm)
            ax = np.array([0.0, sc.C[1], min(p[2], sc.C[2])])
            if np.dot(nrm, p - ax) < 0:
                nrm = -nrm
            s = (L * (j / max(n - 1, 1)) ** 0.9) if tapered else (ROWS[j] if j < n - 1 else L)
            NRM.setdefault(i, []).append(nrm)
            if not tapered and s > L - (0.05 if L < 0.3 else 0.13) and j > 0:
                continue                                  # the clump tips carry the cut ends
            g = -inner * (1.0 if not tapered else _ss(L, L - 0.03, s))
            ids[(i, j)] = mesh.add(p + nrm * g, _uv(i // clump, (i % clump + 0.5) / clump, min(s * 3.0, 1.0)))
    for i in range(nb):
        a, b = i, (i + 1) % nb
        if strands[a] is None or strands[b] is None:
            continue
        sa, sb = strands[a], strands[b]
        j = 0
        while (a, j + 1) in ids and (b, j + 1) in ids:
            r = ROWS[j + 1] if j + 1 < len(ROWS) else 9.0
            if sa[3] != sb[3] and (r > sa[4] - 0.004 or r > sb[4] - 0.004) and j + 1 < min(len(sa[0]), len(sb[0])):
                break
            mesh.face((ids[(a, j)], ids[(b, j)], ids[(b, j + 1)], ids[(a, j + 1)]), mat)
            j += 1
    _clumps(sc, mesh, strands, NRM, nb, rng, mat, layers=layers, wscale=wscale, lockw=lockw)
    return strands


def _arc(P):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(seg)])


def clump_tube(mesh, P, N, width, thick, *, sides=5, twist=0.0, curl=0.0, mat=0, band=0, root=0.5, tipexp=2.2,
               ramp=0.25):
    """One stylised hair clump: a flattened tube along P (outward normals N), its width and
    thickness tapering to a soft point at the tip; slight twist and an inward curl at the end."""
    P = np.asarray(P, float)
    m = len(P)
    if m < 2:
        return
    S = _arc(P)
    L = S[-1]
    if L < 0.003:
        return
    T = np.array([_n(P[min(i + 1, m - 1)] - P[max(i - 1, 0)]) for i in range(m)])
    rings = []
    for i in range(m):
        t = S[i] / L
        nn = _n(N[i] - T[i] * np.dot(N[i], T[i]))
        bb = np.cross(T[i], nn)
        prof = (root + (1 - root) * _ss(0.0, ramp, t)) * (1.0 - t ** tipexp)
        w, th = width * prof, thick * prof
        a0 = twist * t
        c = P[i] + nn * (th * 0.5) - nn * curl * t ** 3
        if i == m - 1:
            rings.append([mesh.add(c, _uv(band, 0.5, 1.0))])
            continue
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + a0
            ring.append(mesh.add(c + bb * (w * 0.5 * math.cos(a)) + nn * (th * 0.5 * math.sin(a)), _uv(band, k / sides, t)))
        rings.append(ring)
    for i in range(m - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(sides):
            if len(r1) == 1:
                mesh.face((r0[k], r0[(k + 1) % sides], r1[0]), mat)
            else:
                mesh.face((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]), mat)
    c = mesh.add(P[0] - T[0] * 0.001, _uv(band, 0.5, 0.0))
    for k in range(sides):
        mesh.face((rings[0][(k + 1) % sides], rings[0][k], c), mat)


def _resample_n(P, N, m):
    S = _arc(P)
    t = np.linspace(0, S[-1], m)
    Q = np.stack([np.interp(t, S, P[:, k]) for k in range(3)], 1)
    M = np.stack([np.interp(t, S, N[:, k]) for k in range(3)], 1)
    return Q, M


def _clumps(sc, mesh, strands, NRM, nb, rng, mat, layers=2, wscale=1.0, lockw=1.0):
    """The outer layers: one clump along every other strand of the sheet, the next layer
    between them; widths from the local strand spacing so neighbouring clumps overlap."""
    for layer in range(layers):
        for i in range(layer % 2, nb, 2):
            a = strands[i]
            b = strands[(i + 1) % nb]
            if a is None:
                continue
            R, L, tapered = a[0], a[1], a[2]
            rel = a[4] if len(a) > 4 else L
            front_lock = len(a) > 3 and a[3] == 'front' and not tapered and L > rel + 0.10
            if front_lock and layer >= 1 and layer != 2:
                continue                                  # locks in front of the shoulder: fewer, fuller
            N = np.array(NRM[i])
            if layer % 2 == 1 and b is not None and len(b[0]) == len(R) and b[2] == tapered:
                R = 0.5 * (R + b[0])
                N = np.array([_n(x) for x in 0.5 * (N + np.array(NRM[(i + 1) % nb]))])
            if len(R) < 2 or L < 0.01:
                continue
            m = int(min(max(L / 0.026 + 4, 6), 15))
            Q, M = _resample_n(R, N, m)
            if not tapered:                              # cut ends: length variety, the ends separate
                f = rng.uniform(0.72, 1.0) if L < 0.25 else (rng.uniform(0.9, 1.0) if front_lock else rng.uniform(0.68, 1.0))
                S = _arc(Q)
                keep = S <= S[-1] * f + 1e-9
                Q, M = _resample_n(Q[keep] if keep.sum() >= 2 else Q, M[keep] if keep.sum() >= 2 else M, m)
            hanging = (not tapered) and L > rel + 0.10
            if hanging:                                  # smooth kinks from the body push-off
                Sq = _arc(Q)
                wgt = np.array([_ss(rel, rel + 0.05, x) for x in Sq])
                for _ in range(8):
                    Qs = Q.copy()
                    Qs[1:-1] = 0.5 * Q[1:-1] + 0.25 * (Q[:-2] + Q[2:])
                    Qs[-1] = Q[-1] + 0.5 * ((2 * Q[-2] - Q[-3]) - Q[-1]) if len(Q) > 2 else Q[-1]
                    Q = Q + (Qs - Q) * wgt[:, None]
            j = len(a[0]) // 2
            sp = []
            for o in (-2, 2):
                nbs = strands[(i + o) % nb]
                if nbs is not None and len(nbs[0]) > j:
                    sp.append(np.linalg.norm(nbs[0][j] - a[0][j]) / 2)
            spacing = min(sp) if sp else 0.006
            kind = rng.uniform()
            if hanging:                                  # long hanging hair: only full locks
                kind = rng.uniform(0.0, 0.45)
                kind = kind if kind < 0.22 else 0.6
            mult, extra, wob = 1.0, 0.0, (0.006 if tapered else 0.002)
            if kind < 0.22:
                mult = rng.uniform(1.9, 2.8) if not tapered else rng.uniform(1.4, 1.8)   # a broad lock
            elif kind < 0.45:
                mult = rng.uniform(0.4, 0.65)              # a thin strand
                extra = rng.uniform(0.0, 0.0015)
            elif kind > 0.975 and not tapered:
                mult, extra, wob = 0.35, rng.uniform(0.003, 0.006), 0.006   # loose, breaks the outline
            w = float(np.clip(spacing * 2.3 * wscale * mult, 0.0035, 0.034))
            lift = 0.0026 * layer + rng.uniform(0.0, 0.0014) + extra
            S = _arc(Q)
            Hh = np.array([_ss(rel, rel + 0.08, x) for x in S])
            T = np.array([_n(Q[min(k + 1, m - 1)] - Q[max(k - 1, 0)]) for k in range(len(Q))])
            B = np.cross(T, M)
            t = S / max(S[-1], 1e-9)
            bow = rng.uniform(-1, 1) * wob * np.sin(np.pi * t)
            hang = np.array([_ss(rel, rel + 0.06, x) for x in S])
            amp = 0.006 if (len(a) > 3 and a[3] == 'front') else 0.010
            sc_ = amp * np.sin(2 * np.pi * (S - rel) / 0.26 + rng.uniform(0, 2 * np.pi)) * hang
            band = int(rng.integers(NB))
            if tapered:
                # an up-do clump roots just under the skin at the hairline (tucked under the
                # scalp, so the overlapping clumps meet the skin in one soft continuous edge)
                # and sweeps back, narrowing toward the gathering point
                th = w * 0.36
                Te = _n(Q[-1] - Q[-2])
                Q = np.vstack([Q, Q[-1] + Te * 0.006])
                M = np.vstack([M, M[-1]])
                B = np.vstack([B, B[-1]])
                bow = np.append(bow, bow[-1])
                S = _arc(Q)
                edge = np.array([_ss(S[-2], S[-2] - 0.05, x) for x in S])
                he = Q[-2]
                fr = _ss(-0.3, 0.6, -(he[1] - sc.C[1]) / max(np.linalg.norm(he[:2] - sc.C[:2]), 1e-6))   # 1 front, 0 back
                d0, d1 = 0.022 + 0.018 * fr, 0.003 + 0.007 * fr
                sink = np.array([_ss(S[-2] - d0, S[-2] - d1, x) for x in S]) * (th * 0.95 + 0.0035) * (0.75 + 0.25 * fr)
                Q = Q + M * (lift * edge - sink)[:, None] + B * (bow * edge)[:, None]
                clump_tube(mesh, Q[::-1], M[::-1], w, th, sides=5, twist=rng.uniform(-0.8, 0.8), curl=0.0, mat=mat,
                           band=band, root=1.0, tipexp=1.4)
            else:
                Q = Q + M * (lift + 0.004 * layer * Hh)[:, None] + B * (bow + sc_)[:, None]
                hg = float(hang[-1])
                if hg > 0.5:                              # hanging locks: rounder, full, not stringy
                    w = min(w, 0.022 + 0.006 * rng.uniform())
                    w = max(w, rng.uniform(0.014, 0.020))
                    if front_lock:
                        w = max(w, rng.uniform(0.022, 0.028) * lockw)
                        w = min(w, 0.042)
                th = w * (0.42 + 0.38 * hg)
                clump_tube(mesh, Q, M, w, th, sides=6 if hg > 0.5 else 5, twist=rng.uniform(-0.8, 0.8),
                           curl=rng.uniform(0.003, 0.008), mat=mat, band=band, root=0.6,
                           tipexp=2.4 if hg > 0.5 else 1.6)


# ------------------------------------------------------------------ tubes, ribbons, ornaments
def _frames(P):
    T = np.array([_n(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]) for i in range(len(P))])
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [_n(np.cross(T[0], ref))]
    for i in range(1, len(P)):
        n = N[-1] - T[i] * np.dot(N[-1], T[i])
        N.append(_n(n))
    N = np.array(N)
    B = np.cross(T, N)
    return T, N, B


def tube(mesh, P, radius, *, clumps=10, per=4, depth=0.28, twist=0.0, flat=1.0, cap0=True, tip=True, mat=0,
         seed=3, clumped_tip=0.0):
    """A grooved tube along path P (n x 3); radius(t) with t in 0..1 along the path."""
    P = np.asarray(P, float)
    rng = np.random.default_rng(seed)
    T, N, B = _frames(P)
    K = clumps * per
    prof = [math.sin(math.pi * (k + 0.5) / per) ** 0.7 for k in range(per)]
    lift = rng.uniform(0.0, 1.0, clumps)
    bands = rng.integers(0, NB, clumps)
    S = _arc(P)
    L = S[-1]
    rings = []
    for i, p in enumerate(P):
        t = S[i] / L if L > 0 else 0
        r = radius(t)
        ring = []
        for k in range(K):
            a = 2 * math.pi * k / K + twist * S[i]
            c = k // per
            g = 1.0 - depth * (1.0 - prof[k % per]) + 0.12 * depth * lift[c]
            if clumped_tip > 0:
                g *= 1.0 - clumped_tip * _ss(0.7, 1.0, t) * (1.0 - prof[k % per])
            v = p + r * g * (math.cos(a) * N[i] + flat * math.sin(a) * B[i])
            ring.append(mesh.add(v, _uv(bands[c], (k % per) / per, t)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(K):
            mesh.face((rings[i][k], rings[i][(k + 1) % K], rings[i + 1][(k + 1) % K], rings[i + 1][k]), mat)
    for end, ring, sgn in ((cap0, rings[0], -1), (tip, rings[-1], 1)):
        if end:
            p = P[0] if sgn < 0 else P[-1]
            c = mesh.add(p + (T[0] if sgn < 0 else T[-1]) * sgn * 0.002, _uv(0, 0.5, 0.0 if sgn < 0 else 1.0))
            for k in range(K):
                f = (ring[k], ring[(k + 1) % K], c) if sgn > 0 else (ring[(k + 1) % K], ring[k], c)
                mesh.face(f, mat)
    return rings


def bundle(mesh, P, radius, n, seed=1, mat=0, spread=0.35, wave=0.008, wmin=0.006, wmax=0.026):
    """A tail of n separate clumps around path P: radius(t) sets the cross-section; the clumps
    spread a little and separate into points toward the end."""
    P = np.asarray(P, float)
    S0 = _arc(P)
    tq = np.linspace(0, S0[-1], 26)
    P = np.stack([np.interp(tq, S0, P[:, k]) for k in range(3)], 1)
    rng = np.random.default_rng(seed)
    T, N, B = _frames(P)
    S = _arc(P)
    L = S[-1]
    t = S / L
    R = np.array([radius(x) for x in t])
    for k in range(n):
        th = rng.uniform(0, 2 * math.pi)
        rho = math.sqrt(rng.uniform(0.05, 1.0))
        ln = rng.uniform(0.78, 1.0)
        keep = t <= ln + 1e-9
        ph = rng.uniform(0, 2 * math.pi)
        dth = rng.uniform(-0.4, 0.4)
        off = []
        nrm = []
        for i in range(len(P)):
            a = th + dth * t[i]
            r = R[i] * rho * (1.0 + spread * _ss(0.55, 1.0, t[i]) * rng.uniform(0.6, 1.0))
            dvec = math.cos(a) * N[i] + math.sin(a) * B[i]
            off.append(P[i] + dvec * r + B[i] * wave * math.sin(2 * math.pi * S[i] / 0.22 + ph) * t[i])
            nrm.append(dvec)
        Q, M = np.array(off)[keep], np.array(nrm)[keep]
        if len(Q) < 3:
            continue
        w = float(np.clip(R.max() * rng.uniform(0.45, 0.95), wmin, wmax))
        clump_tube(mesh, Q, M, w, w * 0.45, sides=5, twist=rng.uniform(-1, 1), curl=0.0, mat=mat,
                   band=int(rng.integers(NB)), root=0.9, tipexp=2.6)


def strip(mesh, P, width, thick=0.0012, mat=3, side=None, twist=0.0):
    """A thin flat ribbon along P; side: the direction of its width (default the frame normal)."""
    P = np.asarray(P, float)
    T, N, B = _frames(P)
    rings = []
    for i, p in enumerate(P):
        w = width(i / (len(P) - 1)) if callable(width) else width
        sd = _n(side - T[i] * np.dot(side, T[i])) if side is not None else N[i]
        if twist:
            a_ = twist * i / (len(P) - 1)
            sd = _n(math.cos(a_) * sd + math.sin(a_) * np.cross(T[i], sd))
        nn = np.cross(T[i], sd)
        rings.append([mesh.add(p + sd * w * a + nn * thick * b, (0.5 + a, i * 0.1)) for a, b in ((-0.5, 1), (0.5, 1), (0.5, -1), (-0.5, -1))])
    for i in range(len(rings) - 1):
        for k in range(4):
            mesh.face((rings[i][k], rings[i][(k + 1) % 4], rings[i + 1][(k + 1) % 4], rings[i + 1][k]), mat)
    for r, rev in ((rings[0], True), (rings[-1], False)):
        mesh.face(tuple(reversed(r)) if rev else tuple(r), mat)


def bead(mesh, c, r, mat=1, scale=(1, 1, 1), rot=None, seg=10):
    c = np.asarray(c, float)
    rows = []
    for i in range(seg // 2 + 1):
        th = math.pi * i / (seg // 2)
        row = []
        for k in range(seg):
            ph = 2 * math.pi * k / seg
            v = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)]) * r * np.array(scale)
            if rot is not None:
                v = rot @ v
            row.append(mesh.add(c + v, (k / seg, i / seg)))
        rows.append(row)
    for i in range(len(rows) - 1):
        for k in range(seg):
            mesh.face((rows[i][k], rows[i + 1][k], rows[i + 1][(k + 1) % seg], rows[i][(k + 1) % seg]), mat)


def pin(mesh, a, b, r=0.0016, mat=1):
    P = [np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t for t in np.linspace(0, 1, 6)]
    tube(mesh, P, lambda t: r * (1.0 - 0.5 * t), clumps=8, per=1, depth=0.0, mat=mat)


def ring_torus(mesh, c, axis, R, r, mat=1, seg=20, flat=1.0):
    """A band around axis at c: a torus of radius R, tube radius r (flat < 1: a flat band)."""
    axis = _n(axis)
    u = _n(np.cross(axis, [0.0, 1.0, 0.0] if abs(axis[1]) < 0.9 else [1.0, 0.0, 0.0]))
    v = np.cross(axis, u)
    rings = []
    K = 8
    for a in np.linspace(0, 2 * math.pi, seg, endpoint=False):
        rd = math.cos(a) * u + math.sin(a) * v
        rings.append([mesh.add(np.asarray(c) + R * rd + r * (math.cos(b) * rd * flat + math.sin(b) * axis), (0.5, 0.5))
                      for b in np.linspace(0, 2 * math.pi, K, endpoint=False)])
    for i in range(seg):
        r0, r1 = rings[i], rings[(i + 1) % seg]
        for k in range(K):
            mesh.face((r0[k], r1[k], r1[(k + 1) % K], r0[(k + 1) % K]), mat)


def coil(c, axis, R0, R1, turns, rise, n=60, start=0.0):
    """A spiral path (a coiled bun) around axis at c."""
    axis = _n(axis)
    u = _n(np.cross(axis, [0.0, 1.0, 0.0] if abs(axis[1]) < 0.9 else [1.0, 0.0, 0.0]))
    v = np.cross(axis, u)
    P = []
    for t in np.linspace(0, 1, n):
        a = start + 2 * math.pi * turns * t
        R = R0 + (R1 - R0) * t
        P.append(np.asarray(c) + R * (math.cos(a) * u + math.sin(a) * v) + axis * rise * t)
    return np.array(P)


def hang(sc, start, length, dx=0.0, dy=0.0, h=0.006, margin=0.008, back=False):
    """A path hanging down from start (drifting dx, dy per metre), kept off the head and,
    below the neck, off the back (back=True) or the chest."""
    ez = sc.ez
    p = np.array(start, float)
    P = [p.copy()]
    s = 0.0
    it = 0
    while s < length and it < 400:
        it += 1
        q = p + np.array([dx * h, dy * h, -h])
        loc, nrm = sc.nearest(q, sc.head)
        if np.dot(q - loc, nrm) < margin and q[2] > ez - 0.19:
            q = loc + nrm * margin
        if q[2] < ez - 0.14:
            if back:
                q[1] = max(q[1], back_y(sc, q[0], q[2]) + margin)
            elif q[1] < 0.03:
                q[1] = min(q[1], front_y(sc, q[0], q[2]) - margin)
        s += np.linalg.norm(q - p)
        p = q
        P.append(p.copy())
    return np.array(P)


def fall(sc, start, d0, length, h=0.006, grav=0.18, margin=0.012, drift=None):
    """A path that falls from start under gravity and slides off the head and body."""
    P, _ = strand(sc, start, d0, grav=grav, margin=margin, h=h, max_len=length, drift=drift)
    return P


def _sph(x, y, z):
    return _n(np.array([x, y, z]))


def _gather(sc, mesh, pole, nb=110, margin=0.012, seed=1, layers=2, wscale=1.5):
    """Tied-up hair: every strand from the gathering point to the hairline, hugging the skull."""
    return drape(sc, mesh, pole, nb=nb, stick_fn=lambda b: True, margin=margin, seed=seed, a0=0.12,
                 layers=layers, wscale=wscale)


def wisps(sc, m, seed=5, n=1, long=0.05):
    """A few short loose wisps in front of each ear (breaks the clean edge of tied-up hair)."""
    rng = np.random.default_rng(seed)
    ez = sc.ez
    for sx in (-1, 1):
        for k in range(n):
            st = np.array([sx * (0.071 + 0.002 * k), -0.004 + 0.006 * k, ez + 0.012 - 0.004 * k])
            L = long * rng.uniform(0.7, 1.2)
            P = hang(sc, st, L, dx=sx * rng.uniform(0.05, 0.2), dy=rng.uniform(-0.3, 0.0), h=0.005, margin=0.003)
            if len(P) < 3:
                continue
            t = np.linspace(0, 1, len(P))
            P[:, 0] += sx * 0.003 * np.sin(np.pi * t * 1.5)
            N = np.array([_n(np.array([q[0], q[1] - sc.C[1], 0.0])) for q in P])
            clump_tube(m, P, N, rng.uniform(0.0035, 0.005), 0.002, sides=4, twist=rng.uniform(-1, 1), curl=0.002,
                       band=int(rng.integers(NB)), root=0.5, tipexp=1.5)


# ------------------------------------------------------------------ facial hair
def face_clump(sc, m, root, dirf, length, width, *, h=0.0016, off0=-0.0006, off1=0.0016, free=None, rng=None,
               thick=0.45, tipexp=1.7, curl=0.0, root_w=0.55):
    """A clump growing out of the face skin at root, along dirf(p) (projected on the skin),
    lying on it at off1 (rising from off0 under the skin at the root). free(p, d) -> a point
    the clump should leave the skin toward (the hanging tip of a goatee) or None."""
    p, n = sc.nearest(np.asarray(root, float), sc.head)
    P, N = [p + n * off0], [n]
    d = None
    s = 0.0
    loose = False
    for _ in range(int(length / h) + 1):           # fixed steps: the snap to the skin may shorten them
        w = _n(dirf(p))
        if not loose:
            w = _n(w - n * np.dot(w, n))
        d = w if d is None else _n(0.4 * d + 0.6 * w)
        q = p + d * h
        loc, nn = sc.nearest(q, sc.head)
        t = min(s / length, 1.0)
        o = off0 + (off1 - off0) * _ss(0.0, 0.2, t)
        if free is not None and not loose and free(q):
            loose = True
        if loose:
            sd = np.dot(q - loc, nn)
            if sd < o:
                q = loc + nn * o
            n = _n(nn * 0.5 + n * 0.5)
        else:
            q = loc + nn * o
            n = nn
        s += np.linalg.norm(q - p)
        p = q
        P.append(p.copy())
        N.append(n)
    P = np.array(P)
    if len(P) < 3:
        return
    band = int(rng.integers(NB)) if rng is not None else 0
    clump_tube(m, P, np.array(N), width, width * thick, sides=5, twist=(rng.uniform(-0.5, 0.5) if rng is not None else 0.0),
               curl=curl, band=band, root=root_w, tipexp=tipexp, ramp=0.2)


# ------------------------------------------------------------------ the styles
def _tied_ornament_tails(sc, m, c, sx_len=((-1, 0.10), (1, 0.12)), side=(1.0, 0.0, 0.0), w=0.016):
    for sx, ln in sx_len:
        a = c + np.array([sx * 0.010, 0.010, 0.0])
        Q = fall(sc, a, _n([sx * 0.3, 0.7, -0.4]), ln, grav=0.16, margin=0.016)
        if len(Q) > 2:
            tt = np.linspace(0, 1, len(Q))
            Q[:, 0] += sx * 0.008 * np.sin(np.pi * tt) * tt
            strip(m, Q, lambda t: w * (1 - 0.3 * t), mat=3, side=np.array(side), twist=sx * 1.6)


def style_topknot(sc, m):
    """Jade court swordsman: every side combed up and back to a high topknot on the crown,
    the knot coiled and bound with a red silk band, a gold pin through it with a jade bead,
    the two band ends hanging behind."""
    g = np.array([0.0, sc.C[1] + 0.008, sc.top - 0.010])
    _gather(sc, m, g - sc.C, seed=11)
    k = g + np.array([0.0, 0.0, 0.002])
    tube(m, coil(k, [0, 0.12, 1], 0.026, 0.009, 1.7, 0.040, n=80), lambda t: 0.0135 * (1 - 0.35 * t) + 0.004,
         clumps=8, per=4, depth=0.30, seed=12, cap0=True)
    tube(m, coil(k + np.array([0, 0.002, 0.030]), [0, 0.12, 1], 0.015, 0.004, 1.2, 0.016, n=40, start=1.0),
         lambda t: 0.0095 * (1 - 0.4 * t) + 0.002, clumps=7, per=4, depth=0.30, seed=13)
    ring_torus(m, k + np.array([0, 0.001, 0.010]), [0, 0.12, 1], 0.0255, 0.0055, mat=3, flat=0.6)
    a = k + np.array([-0.046, -0.004, 0.026])
    b = k + np.array([0.046, 0.004, 0.026])
    pin(m, a, b, r=0.0018, mat=1)
    bead(m, b + np.array([0.004, 0.0, 0.0]), 0.0052, mat=2, scale=(1.2, 1, 1))
    bead(m, a, 0.0032, mat=1)
    _tied_ornament_tails(sc, m, k + np.array([0, 0.016, 0.008]), ((-1, 0.09), (1, 0.11)), w=0.014)


def style_lowponytail(sc, m):
    """Steppe rider: everything combed back to a low tie at the nape, a thick tail of clumps
    hanging down the upper back, tied with a leather-red band and two short ribbon ends."""
    dp = _sph(0.0, 0.95, -0.30)
    g, gn = sc.surface(dp)
    _gather(sc, m, dp, seed=21)
    st = g + gn * 0.010
    P = hang(sc, st, 0.30, dy=0.25, h=0.006, margin=0.018, back=True)
    if len(P) > 4:
        bundle(m, P, lambda t: 0.013 + 0.010 * math.sin(math.pi * min(t * 1.8, 1.0) * 0.5) * (1 - t) ** 0.5,
               60, seed=22, spread=0.45, wmin=0.007)
        tube(m, P[: max(3, len(P) // 5)], lambda t: 0.013 + 0.003 * t, clumps=8, per=4, depth=0.3, seed=23)
        T, N, B = _frames(P)
        i = min(3, len(P) - 1)
        ring_torus(m, P[i], T[i], 0.0145, 0.0042, mat=3, flat=0.7)
        _tied_ornament_tails(sc, m, P[i] + np.array([0, 0.006, 0.0]), ((-1, 0.08), (1, 0.10)), w=0.012)


def style_slickedknot(sc, m):
    """Elder sword master: slicked straight back from the forehead to a small knot at the back
    of the crown, held by a small gold crown and a jade pin."""
    dp = _sph(0.0, 0.70, 0.62)
    g, gn = sc.surface(dp)
    _gather(sc, m, dp, seed=31, margin=0.010, wscale=1.4)
    k = g + gn * 0.006
    tube(m, coil(k, gn, 0.019, 0.006, 1.6, 0.026, n=60), lambda t: 0.0105 * (1 - 0.35 * t) + 0.003,
         clumps=7, per=4, depth=0.30, seed=32)
    # the little crown (guan): a gold ring around the knot base with a front plate
    ring_torus(m, k + gn * 0.008, gn, 0.0205, 0.0028, mat=1, flat=1.0)
    ring_torus(m, k + gn * 0.017, gn, 0.0185, 0.0022, mat=1, flat=1.0)
    side = _n(np.cross(gn, [1.0, 0.0, 0.0]))
    a = k + gn * 0.020 - np.array([0.036, 0.0, 0.0])
    b = k + gn * 0.020 + np.array([0.036, 0.0, 0.0])
    pin(m, a, b, r=0.0016, mat=2)
    bead(m, b, 0.0042, mat=2)
    bead(m, a, 0.0030, mat=1)


def style_crownbun(sc, m):
    """Lotus pavilion scholar (half-up): the top hair combed back from the forehead into a
    small bun on the crown with a jade hairpin, the rest falling straight past the shoulders
    down the back; a fine lock left loose in front of each ear."""
    ez = sc.ez
    pole = _sph(0.0, 0.30, 1.0)

    def stop(b):
        a = abs(math.atan2(math.sin(b), math.cos(b)))
        if a < 1.85:
            return lambda p, s: p[2] < ez + 0.04 and p[1] < -0.02
        return lambda p, s: p[2] < ez - 0.40 + 0.03 * math.cos(b) or (p[1] < 0.0 and p[2] < ez - 0.24)

    def stick(b):
        return abs(math.atan2(math.sin(b), math.cos(b))) < 1.85
    drape(sc, m, pole, nb=104, clump=5, margin=0.013, max_len=lambda b: 0.62, stop=stop, stick_fn=stick, seed=41,
          a0=0.06, front_max=0.0, layers=3)
    g, gn = sc.surface(pole)
    ax = _n(gn * 0.5 + _n(pole) * 0.5)
    c = g + ax * 0.004
    tube(m, coil(c, ax, 0.032, 0.012, 1.8, 0.048, n=90), lambda t: 0.0160 * (1 - 0.3 * t) + 0.005,
         clumps=9, per=4, depth=0.30, seed=42)
    tube(m, coil(c + ax * 0.036, ax, 0.019, 0.005, 1.3, 0.020, n=48, start=1.3), lambda t: 0.0115 * (1 - 0.4 * t) + 0.0025,
         clumps=7, per=4, depth=0.30, seed=44)
    ring_torus(m, c + ax * 0.010, ax, 0.031, 0.0032, mat=1)
    a = c + ax * 0.030 + np.array([-0.060, 0.004, 0.0])
    b = c + ax * 0.030 + np.array([0.058, -0.004, 0.0])
    pin(m, a, b, r=0.0017, mat=1)
    bead(m, b, 0.0058, mat=2, scale=(1, 1, 1.3))
    for k in range(2):
        q = b + np.array([0.002, -0.001, -0.008 - 0.012 * k])
        bead(m, q, 0.0026, mat=1 if k == 0 else 2)
    for sx in (-1, 1):                       # a loose lock in front of each ear
        st = np.array([sx * 0.069, -0.012, ez + 0.032])
        P = fall(sc, st, _n([sx * 0.15, -0.1, -1.0]), 0.17, grav=0.2, margin=0.006, h=0.005)
        if len(P) > 3:
            tube(m, P, lambda t: 0.0068 * (1 - 0.6 * t ** 1.5), clumps=4, per=4, depth=0.3, twist=4.0, flat=0.6,
                 seed=43 + sx, clumped_tip=0.6)


def style_longflowing(sc, m):
    """Caravan blade / Sogdian lancer: long, full hair from a crown whorl, combed back off the
    forehead (no fringe), falling well past the shoulders down the back, with full locks over
    the front of each shoulder."""
    ez = sc.ez
    pole = _sph(0.0, 0.10, 1.0)

    def stop(b):
        a = abs(math.atan2(math.sin(b), math.cos(b)))
        if a < 0.72:
            return lambda p, s: p[2] < ez + 0.04 and p[1] < -0.02
        return lambda p, s: p[2] < ez - 0.44 + 0.04 * math.cos(b) or (p[1] < 0.0 and p[2] < ez - 0.30 - 0.02 * math.sin(3 * b))

    def stick(b):
        return abs(math.atan2(math.sin(b), math.cos(b))) < 0.72
    drape(sc, m, pole, nb=112, clump=5, margin=0.015, max_len=lambda b: 0.75, stop=stop, stick_fn=stick, seed=51,
          a0=0.05, front_max=1.25, layers=3, wscale=1.6, spread=0.13, lockw=1.45)
    for sx in (-1, 1):                       # a full lock from each temple over the front of the shoulder
        st = np.array([sx * 0.066, -0.040, ez + 0.050])
        P = fall(sc, st, _n([sx * 0.35, 0.15, -1.0]), 0.30, grav=0.25, margin=0.010, h=0.005)
        if len(P) > 3:
            tt = np.linspace(0, 1, len(P))
            P[:, 0] += sx * 0.006 * np.sin(1.6 * math.pi * tt) * tt
            tube(m, P, lambda t: 0.0175 * (1 - 0.45 * t ** 1.6), clumps=6, per=4, depth=0.30, twist=2.0, flat=0.62,
                 seed=52 + sx, clumped_tip=0.45)


def style_moustachegoatee(sc, m):
    """Elder sword master: a full moustache from under the nose over the upper lip, drooping past
    the mouth corners, and a pointed goatee (a soul patch under the lower lip and a tuft from the
    chin to a soft point below it); overlapping clumps growing out of the skin and lying on it."""
    rng = np.random.default_rng(71)
    nose, chin = sc.nose, sc.chin
    zb = sc.chin_bottom
    zsub = nose[2] - 0.0165                        # just under the nose (the subnasale)
    zlip = sc.lip_low[2] + 0.006                   # the mouth line
    # moustache: four rows of roots on each side of the philtrum, combed out and down; the outer
    # clumps run past the mouth corners and droop toward the jaw
    for sx in (-1, 1):
        for row in range(4):
            nj = 8
            for j in range(nj):
                f = j / (nj - 1)
                xr = 0.0030 + 0.0165 * f + rng.uniform(-0.0007, 0.0007)
                zr = zsub - 0.0018 * row - 0.006 * f ** 1.6 + rng.uniform(-0.0007, 0.0007)
                root = np.array([sx * xr, nose[1] + 0.02, zr])
                xt = 0.017 + 0.011 * f + 0.0022 * row + rng.uniform(-0.0015, 0.0015)   # where this clump turns down

                def dirf(p, sx=sx, xt=xt):
                    ax = abs(p[0])
                    down = 0.45 + 2.4 * _ss(xt - 0.008, xt + 0.002, ax)        # droops past the mouth corner
                    return np.array([sx * (1.0 - 0.8 * _ss(xt - 0.004, xt + 0.004, ax)), 0.1, -down])
                ln = 0.016 + 0.017 * f ** 1.2 + 0.003 * (3 - row) * f + rng.uniform(-0.002, 0.003)
                w = 0.0110 - 0.0008 * row - 0.0018 * f + rng.uniform(-0.0010, 0.0010)   # about 1 cm clumps
                face_clump(sc, m, root, dirf, ln, w, off0=-0.0006, off1=0.0015 + 0.0009 * (3 - row), rng=rng,
                           thick=0.42, tipexp=1.5, curl=0.0006, root_w=0.75, h=0.0019)
    # goatee
    tip = np.array([0.0, chin[1] + 0.014, zb - 0.026])

    def free(q):
        return q[2] < zb + 0.006

    def gdir(p):
        if p[2] < zb + 0.006:
            return tip - p
        return np.array([-p[0] * 0.9, -0.12, -1.0])
    for k in range(52):
        u = rng.uniform(-1, 1)
        if k < 12:                                 # soul patch: just under the lower lip, narrowing down
            root = np.array([u * 0.0065, chin[1] - 0.01, zlip - 0.014 + rng.uniform(-0.0015, 0.0015)])
            ln = 0.021 + rng.uniform(0, 0.006)
            w = 0.0068 + rng.uniform(-0.0008, 0.0008)
        else:                                      # chin tuft to the point below the chin
            zr = chin[2] + 0.010 - rng.uniform(0, 0.024)
            root = np.array([u * 0.019 * (1 - 0.2 * _ss(chin[2] - 0.004, chin[2] - 0.016, zr)), chin[1] - 0.01, zr])
            ln = (root[2] - tip[2]) * 1.12 + 0.006 * (1 - abs(u)) + rng.uniform(0, 0.005)
            w = 0.0105 + rng.uniform(-0.0015, 0.0018)
        face_clump(sc, m, root, gdir, ln, w, off0=-0.0006, off1=0.0018 + 0.0009 * (k % 3), free=free, rng=rng,
                   thick=0.55, tipexp=1.5, h=0.0021, root_w=0.7)


BUILDERS = {'Hair_Topknot': style_topknot, 'Hair_LowPonytail': style_lowponytail, 'Hair_SlickedKnot': style_slickedknot,
            'Hair_CrownBun': style_crownbun, 'Hair_LongFlowing': style_longflowing,
            'Hair_MoustacheGoatee': style_moustachegoatee}


def _unbury(sc, m, deep=0.0006, clamp=0.0004):
    """The clump roots are tucked under the skin at the hairline (a soft edge): drop the faces
    that lie wholly under the head / body surface (never seen) and pull the remaining buried
    vertices up to `clamp` under the skin, so nothing sits deep inside the head (the face keys
    move skin and hair by the same field, so they stay together)."""
    V = np.array(m.V)
    d = np.zeros(len(V))
    loc = np.zeros_like(V)
    nrm = np.zeros_like(V)
    for i, q in enumerate(V):
        l, n_, _, dist = sc.body.find_nearest(sc.V(q))
        l, n_ = np.array(l), np.array(n_)
        d[i] = dist if np.dot(q - l, n_) >= 0 else -dist
        loc[i], nrm[i] = l, n_
    keep = [k for k, f in enumerate(m.F) if not all(d[i] < -deep for i in f)]
    used = sorted({i for k in keep for i in m.F[k]})
    remap = {o: n for n, o in enumerate(used)}
    out = Mesh()
    nb = 0
    for o in used:
        p = V[o]
        if d[o] < -clamp:
            p = loc[o] - nrm[o] * clamp
            nb += 1
        out.add(p, m.UV[o])
    for k in keep:
        out.face(tuple(remap[i] for i in m.F[k]), m.M[k])
    return out, nb


# ------------------------------------------------------------------ Blender objects
def _materials(G, hair_mat):
    import bpy
    mk = G['material'] if G and 'material' in G else None

    def make(name, col, rough, metal=0.0):
        m = bpy.data.materials.get(name)
        if m is not None:
            return m
        if mk is not None:
            m = mk(name, col, rough, metal)
        else:
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (*col, 1)
            b.inputs['Roughness'].default_value = rough
            b.inputs['Metallic'].default_value = metal
        m.diffuse_color = (*col, 1)
        return m
    hair_mat.use_backface_culling = False
    return [hair_mat,
            make('M_Orn_Gold', (0.83, 0.62, 0.26), 0.3, 0.9),
            make('M_Orn_Jade', (0.36, 0.62, 0.48), 0.18),
            make('M_Orn_Ribbon', (0.62, 0.08, 0.10), 0.5)]


def _object(name, mesh, mats, arm, neck):
    import bpy
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.V, [], mesh.F)
    me.update()
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            uv.data[li].uv = mesh.UV[vi]
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mesh.M)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if arm is not None:
        Z = np.array([v[2] for v in mesh.V])
        s = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
        wh = s(neck - 0.02, neck + 0.045, Z)
        wn = (1 - wh) * s(neck - 0.12, neck - 0.02, Z)
        ws = 1 - wh - wn
        for bone, W in (('Head', wh), ('neck_01', wn), ('spine_03', ws)):
            if W.max() < 1e-4 or (bone != 'Head' and bone not in arm.data.bones):
                continue
            g = o.vertex_groups.new(name=bone)
            for i in np.nonzero(W > 1e-4)[0]:
                g.add([int(i)], float(W[i]), 'REPLACE')
        o.parent = arm
        o.matrix_parent_inverse = arm.matrix_world.inverted()
        o.modifiers.new('Armature', 'ARMATURE').object = arm
    return o


def build(k, by, ec, neck, hair_mat, G=None, names=None):
    """Make the Hair_<Name> objects (rest pose, world space); returns them.
    ec: the left eye centre (x > 0); neck: the neck cut height; hair_mat: M_HairSculpt."""
    import bpy
    sc = Scene(by, ec)
    mats = _materials(G, hair_mat)
    head = by['Body_Head']
    arm = head.parent if head.parent and head.parent.type == 'ARMATURE' else bpy.data.objects.get('Armature')
    out = []
    for name in names or STYLES:
        m = Mesh()
        BUILDERS[name](sc, m)
        m, nb = _unbury(sc, m)
        print('HAIR %s: %d verts, %d faces (%d buried verts clamped)' % (name, len(m.V), len(m.F), nb))
        out.append(_object(name, m, mats, arm, neck))
    return out
