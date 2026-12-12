"""Sculpted hairstyles of the female body (Hair_<Name>), built procedurally in Blender.

Called from faces_female.build() before the face keys are made, so every style takes the
Face1..Face8 keys like the kit's Hair_* meshes (and is hidden under helmets the same way:
the game hides every Hair_* mesh when a head piece is worn).

Style: stylised game-portrait hair built from clumps - many tapered, flattened clumps (5
sides, 6-12 segments, slight twist, an inward curl at cut ends, length and shade variety)
over a thin inner layer so no scalp shows. Every style is assembled from these generators:

  drape()   a groomed field of strands from a whorl / gathering point on the scalp: each
            strand hugs the skull to the hairline (an up-do; the clumps taper onto the skin,
            so the hairline is soft) or is released under the skull and falls - behind the
            shoulders onto the back, or (side locks) in front; the strands give the inner
            layer (a quad grid kept 3.5 mm under the clumps) and two overlapping layers of
            clumps, whose widths follow the local strand spacing
  tube()    a grooved tube along a path (ponytail, locks, buns coiled as a spiral, the
            three strands of a braid, hair loops of a chignon), tapering into a clumped tip
  strip()   a thin flat ribbon along a path
  bead() / pin()   ornaments (hairpins, beads, a flower, rings)

Materials: M_HairSculpt (the hair: a grey strand texture the game tints with the hair
colour, like the kit's hair), M_Orn_Gold, M_Orn_Jade, M_Orn_Ribbon (ornaments; the game
should leave M_Orn_* untinted). Weights: Head, fading to neck_01 and spine_03 down the
back for long hair, so hanging hair follows the upper body.

STYLES lists the names in the order the game should append them to its female hair list.
"""
import math
import os
import numpy as np

STYLES = ['Hair_Chignon', 'Hair_TwinBuns', 'Hair_StraightBangs', 'Hair_HighPonytail',
          'Hair_SideSwept', 'Hair_HalfUp', 'Hair_SideBraid']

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
    """Collision surfaces and the hair region of the base head."""

    def __init__(self, by, hd):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        self.hd = hd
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
        ref = by.get('Hair_Buns')                       # the kit's pulled-back cap: our hairline
        self.cap = None
        if ref is not None:
            R = _world(ref)
            self.cap = BVHTree.FromPolygons([Vector(v) for v in R], [tuple(p.vertices) for p in ref.data.polygons])
        self.C = np.array([0.0, hd.ec[1] + 0.065, hd.ec[2] + 0.01])
        self.top = float(H[:, 2].max())
        self.ez = float(hd.ec[2])
        self.V = Vector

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
            return self.C + d * 0.09, d
        return np.array(loc), np.array(nrm)

    # the hairline: height above the eye line by azimuth around the head (0 = front, pi = back);
    # a smooth closed curve: forehead, temples, sideburn, over the ear, behind it, the nape
    HAIRLINE = [(0.0, 0.064), (0.40, 0.058), (0.78, 0.038), (1.02, 0.012), (1.17, -0.006), (1.32, 0.012),
                (1.62, 0.016), (1.95, -0.008), (2.30, -0.052), (2.75, -0.078), (math.pi, -0.084)]

    def hairline_z(self, x, y):
        a = abs(math.atan2(x, -(y - self.C[1])))
        H = self.HAIRLINE
        for (a0, z0), (a1, z1) in zip(H[:-1], H[1:]):
            if a <= a1:
                t = (a - a0) / (a1 - a0)
                t = t * t * (3 - 2 * t)
                return self.ez + z0 + (z1 - z0) * t
        return self.ez + H[-1][1]

    def in_hair(self, q, n=None):
        return q[2] > self.hairline_z(q[0], q[1])


# ------------------------------------------------------------------ strands
def strand(sc, start, d0, *, plane=None, stick=False, grav=0.0, margin=0.010, h=0.004, max_len=0.6,
           stop=None, drift=None):
    """Walk one strand from start (on the scalp) in direction d0. stick: hug the skull at
    margin (an up-do); else fall under gravity and slide off head and shoulders.
    Returns (points, reason) with reason 'hairline', 'stop' or 'len'."""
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
    return 0.06


def front_y(sc, x, z):
    loc, _, _, _ = sc.body.ray_cast(sc.V((x, -0.6, z)), sc.V((0.0, 1.0, 0.0)))
    return loc[1] if loc is not None else -0.05


def hang_strand(sc, dp, e, *, margin=0.010, stop=None, updo=False, max_len=1.0, front_max=0.95, a0=0.06):
    """One strand in the plane of the whorl direction dp and the azimuth direction e: it hugs
    the skull (phase 1: the outermost head surface along each direction of the plane, offset by
    margin) until it reaches the hairline (an up-do), a stop rule (a cut), or the underside of
    the skull, where it is released and falls (phase 2): side and back strands slide behind the
    shoulders onto the back, strands from the face side fall in front of the shoulders.
    Returns (points, reason, class, release length)."""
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
                return np.array(pts or [q])[:1], 'hairline', 'cap', 0.0   # never reaches the hair: no strand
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
        if abs(p[0]) < 0.064 and p[1] < -0.03 and sc.ez - 0.08 < p[2] < sc.ez + 0.026:
            return np.array(pts), 'stop', 'cap', s          # never over the eyes and face
        if not updo and (nrm[2] < -0.25 or loc[2] < 1.575):
            break
    else:
        return np.array(pts), 'len', 'cap', s
    it = 0
    rel = s
    th = math.atan2(p[0], -(p[1] - sc.C[1]))
    cls = 'front' if abs(th) < front_max else 'back'
    x0, y0, z0 = p
    if cls == 'back':
        xt0 = math.copysign(0.11 * max(0.0, (math.pi - abs(th)) / (math.pi - front_max)) ** 0.85, p[0])
    while s < max_len and it < 800:
        it += 1
        z = p[2] - 0.006
        w = _ss(0.0, 0.17, z0 - z)
        if cls == 'back':
            xt = xt0 * (0.72 + 0.28 * _ss(1.12, 1.36, z))
            x = x0 + (xt - x0) * w
            yt = back_y(sc, x, z) + 0.016 if z < 1.53 else max(y0, sc.C[1] + 0.05)   # tucked behind the ear
            y = y0 + (max(yt, y0) - y0) * w
            if z < 1.53:
                y = max(y, back_y(sc, x, z) + 0.013)
        else:
            x, y = p[0], p[1]
            q = np.array([x, y, z])
            loc, nrm = sc.nearest(q, sc.head)
            if np.dot(q - loc, nrm) < 0.007:
                q = loc + nrm * 0.007
                x, y = q[0], q[1]
            if z < 1.50:
                y = min(y, front_y(sc, x, z) - 0.012)
        q = np.array([x, y, z])
        s += np.linalg.norm(q - p)
        p = q
        pts.append(p.copy())
        if stop is not None and stop(p, s):
            return np.array(pts), 'stop', cls, rel
    return np.array(pts), 'len', cls, rel


def drape(sc, mesh, pole, *, nb=120, clump=5, azim=None, stick_fn=None, margin=0.010,
          max_len=None, stop=None, depth=0.0026, taper_hairline=True, rim=0.006, seed=1, mat=0,
          a0=0.06, front_max=0.95, clumps=True, inner=0.0035, layers=2, wscale=1.5):
    """A sheet of nb strands around a whorl / gathering point 'pole' (a direction from the head
    centre). azim(beta) -> True to grow that strand; stick_fn(beta) -> an up-do strand (ends at
    the hairline); max_len(beta); stop(beta) -> stop(p, s)."""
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
                                       max_len=max_len(b) if max_len else 0.6, front_max=front_max, a0=a0)
        tapered = why == 'hairline'
        if tapered and taper_hairline and len(P) > 3:
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            S = np.concatenate([[0.0], np.cumsum(seg)])
            L = S[-1]
            for j, (pp, ss) in enumerate(zip(P, S)):
                loc, nr = sc.nearest(pp, sc.head)
                front = max(0.0, -(pp[1] - sc.C[1])) / max(np.linalg.norm(pp[:2] - sc.C[:2]), 1e-6)
                tl = 0.04 + 0.05 * front                 # a long, gentle rise from the forehead hairline
                m = -0.0015 + (margin + 0.0015) * _ss(L, L - tl, ss) ** 1.3   # tucked under the skin at the edge
                P[j] = loc + nr * m
        if tapered:
            # an up-do strand: the same number of rows whatever its length, so the rows of
            # neighbouring strands all end together on the hairline (a clean soft edge)
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1) if len(P) > 1 else np.zeros(0)
            S = np.concatenate([[0.0], np.cumsum(seg)])
            L = S[-1]
            t = np.linspace(0.0, 1.0, TROWS) ** 0.9 * L
            R = np.stack([np.interp(t, S, P[:, k]) for k in range(3)], 1) if L > 0 else np.repeat(P[:1], TROWS, 0)
        else:
            R, L = _resample(P, ROWS)
        strands.append((R, L, tapered, cls, rel))
    # clump grooves: ridge profile per strand, random lift per clump
    nclump = nb // clump
    lift = rng.uniform(0.0, 1.0, nclump + 1)
    prof = [math.sin(math.pi * (k + 0.5) / clump) ** 0.7 for k in range(clump)]
    ids = {}
    NRM = {}
    # normals and positions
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
            if clumps and not tapered and s > L - (0.05 if L < 0.3 else 0.13) and j > 0:
                continue                                  # the clump tips carry the cut ends
            k = i % clump
            c = i // clump
            fade = _ss(0.0, 0.03, s) * (1.0 if not tapered else _ss(L, L - 0.012, s))
            g = depth * (prof[k] - 1.0 + 0.45 * lift[c]) * fade
            if clumps:
                g = -inner * (1.0 if not tapered else _ss(L, L - 0.03, s))
            q = p + nrm * g
            ids[(i, j)] = mesh.add(q, ((i % clump + 0.5) / clump + c, s * 5.0))
        # blunt cut folded back in: two extra rows
        if not clumps and not tapered and rim > 0 and n >= 2:
            p = R[-1]
            ts = _n(R[-1] - R[-2])
            inward = _n(np.array([0.0, sc.C[1], p[2]]) - p)
            inward = _n(inward - ts * np.dot(inward, ts))
            k = i % clump
            g = depth * (prof[k] - 1.0 + 0.45 * lift[i // clump])
            ids[(i, n)] = mesh.add(p + inward * (rim * 0.55 - g) - ts * 0.0015, ((i % clump + 0.5) / clump + i // clump, L * 5 + 0.1))
            ids[(i, n + 1)] = mesh.add(p + inward * rim - ts * rim, ((i % clump + 0.5) / clump + i // clump, L * 5 + 0.2))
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
    if clumps:
        _clumps(mesh, strands, NRM, nb, rng, mat, layers=layers, wscale=wscale)
    return strands


def _arc(P):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(seg)])


def clump_tube(mesh, P, N, width, thick, *, sides=5, twist=0.0, curl=0.0, mat=0, uoff=0.0, root=0.5, tipexp=2.2):
    """One stylised hair clump: a flattened tube along P (outward normals N), its width and
    thickness tapering to a soft point at the tip; slight twist and an inward curl at the end."""
    P = np.asarray(P, float)
    m = len(P)
    if m < 2:
        return
    S = _arc(P)
    L = S[-1]
    if L < 0.004:
        return
    T = np.array([_n(P[min(i + 1, m - 1)] - P[max(i - 1, 0)]) for i in range(m)])
    rings = []
    for i in range(m):
        t = S[i] / L
        nn = _n(N[i] - T[i] * np.dot(N[i], T[i]))
        bb = np.cross(T[i], nn)
        prof = (root + (1 - root) * _ss(0.0, 0.25, t)) * (1.0 - t ** tipexp)
        w, th = width * prof, thick * prof
        a0 = twist * t
        c = P[i] + nn * (th * 0.5) - nn * curl * t ** 3
        if i == m - 1:
            rings.append([mesh.add(c, (uoff + 0.5, S[i] * 5.0))])
            continue
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + a0
            ring.append(mesh.add(c + bb * (w * 0.5 * math.cos(a)) + nn * (th * 0.5 * math.sin(a)), (uoff + k / sides, S[i] * 5.0)))
        rings.append(ring)
    for i in range(m - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(sides):
            if len(r1) == 1:
                mesh.face((r0[k], r0[(k + 1) % sides], r1[0]), mat)
            else:
                mesh.face((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]), mat)
    c = mesh.add(P[0] - T[0] * 0.001, (uoff, 0.0))
    for k in range(sides):
        mesh.face((rings[0][(k + 1) % sides], rings[0][k], c), mat)


def _resample_n(P, N, m):
    S = _arc(P)
    t = np.linspace(0, S[-1], m)
    Q = np.stack([np.interp(t, S, P[:, k]) for k in range(3)], 1)
    M = np.stack([np.interp(t, S, N[:, k]) for k in range(3)], 1)
    return Q, M


def hanging_pre(L, rel, tapered):
    return (not tapered) and L > rel + 0.10


def _clumps(mesh, strands, NRM, nb, rng, mat, layers=2, wscale=1.0):
    """The outer layer: one clump along every other strand of the sheet, a second layer
    between them; widths from the local strand spacing so neighbouring clumps overlap."""
    for layer in range(layers):
        for i in range(layer, nb, 2):
            a = strands[i]
            b = strands[(i + 1) % nb]
            if a is None:
                continue
            R, L, tapered = a[0], a[1], a[2]
            front_lock = len(a) > 3 and a[3] == 'front' and not tapered and L > (a[4] if len(a) > 4 else L) + 0.10
            if front_lock and layer == 1:
                continue                                  # locks in front of the shoulder: fewer, fuller
            N = np.array(NRM[i])
            if layer == 1 and b is not None and len(b[0]) == len(R) and b[2] == tapered:
                R = 0.5 * (R + b[0])
                N = np.array([_n(x) for x in 0.5 * (N + np.array(NRM[(i + 1) % nb]))])
            if len(R) < 2 or L < 0.01:
                continue
            rel = a[4] if len(a) > 4 else L
            m = int(min(max(L / 0.026 + 4, 6), 14))
            Q, M = _resample_n(R, N, m)
            if not tapered:                              # cut ends: length variety, the ends separate
                f = rng.uniform(0.72, 1.0) if L < 0.25 else (rng.uniform(0.9, 1.0) if front_lock else rng.uniform(0.66, 1.0))
                S = _arc(Q)
                keep = S <= S[-1] * f + 1e-9
                Q, M = _resample_n(Q[keep] if keep.sum() >= 2 else Q, M[keep] if keep.sum() >= 2 else M, m)
            if hanging_pre(L, rel, tapered):            # smooth kinks from the body push-off: no odd angles
                Sq = _arc(Q)
                wgt = np.array([_ss(rel, rel + 0.05, x) for x in Sq])
                for _ in range(8):
                    Qs = Q.copy()
                    Qs[1:-1] = 0.5 * Q[1:-1] + 0.25 * (Q[:-2] + Q[2:])
                    Qs[-1] = Q[-1] + 0.5 * ((2 * Q[-2] - Q[-3]) - Q[-1]) if len(Q) > 2 else Q[-1]
                    Q = Q + (Qs - Q) * wgt[:, None]
            # local spacing to the neighbour strands, at mid length
            j = len(a[0]) // 2
            sp = []
            for o in (-2, 2):
                nbs = strands[(i + o) % nb]
                if nbs is not None and len(nbs[0]) > j:
                    sp.append(np.linalg.norm(nbs[0][j] - a[0][j]) / 2)
            spacing = min(sp) if sp else 0.006
            # irregular: broad merged locks, ordinary clumps, thin strands, a few loose ones
            kind = rng.uniform()
            hanging = (not tapered) and L > rel + 0.10
            if hanging:                                  # long hanging hair: only full locks, merged tips
                kind = rng.uniform(0.0, 0.45)
                kind = kind if kind < 0.22 else 0.6
            mult, extra, wob = 1.0, 0.0, (0.006 if tapered else 0.002)
            if kind < 0.22:
                mult = rng.uniform(1.9, 2.8) if not tapered else rng.uniform(1.4, 1.8)   # a broad lock
            elif kind < 0.45:
                mult = rng.uniform(0.35, 0.6)                # a thin strand
                extra = rng.uniform(0.0, 0.002)
            elif kind > 0.965:
                mult, extra, wob = 0.3, rng.uniform(0.004, 0.009), 0.008   # loose, breaks the outline
            w = float(np.clip(spacing * 2.3 * wscale * mult, 0.003, 0.032))
            lift = 0.0028 * layer + rng.uniform(0.0, 0.0015) + extra
            Hh = np.array([_ss(rel, rel + 0.08, x) for x in _arc(Q)])
            S = _arc(Q)
            T = np.array([_n(Q[min(k + 1, m - 1)] - Q[max(k - 1, 0)]) for k in range(len(Q))])
            B = np.cross(T, M)
            t = S / max(S[-1], 1e-9)
            # jittered direction (a sideways bow) and, where the hair hangs, a gentle S-curve
            bow = rng.uniform(-1, 1) * wob * np.sin(np.pi * t)
            hang = np.array([_ss(rel, rel + 0.06, x) for x in S])
            amp = 0.006 if (len(a) > 3 and a[3] == 'front') else 0.010
            sc_ = amp * np.sin(2 * np.pi * (S - rel) / 0.26 + rng.uniform(0, 2 * np.pi)) * hang
            if tapered:
                # an up-do clump roots just under the skin at the hairline (tucked under the scalp, so
                # the overlapping clumps meet the skin in one soft continuous edge) and sweeps back,
                # narrowing toward the gathering point
                th = w * 0.36
                Te = _n(Q[-1] - Q[-2])
                Q = np.vstack([Q, Q[-1] + Te * 0.006])
                M = np.vstack([M, M[-1]])
                B = np.vstack([B, B[-1]])
                bow = np.append(bow, bow[-1])
                S = _arc(Q)
                edge = np.array([_ss(S[-2], S[-2] - 0.05, x) for x in S])
                sink = np.array([_ss(S[-2] - 0.04, S[-2] - 0.01, x) for x in S]) * (th * 0.95 + 0.0035)
                Q = Q + M * (lift * edge - sink)[:, None] + B * (bow * edge)[:, None]
                clump_tube(mesh, Q[::-1], M[::-1], w, th, sides=5, twist=rng.uniform(-0.8, 0.8), curl=0.0, mat=mat,
                           uoff=rng.uniform(0, 8), root=1.0, tipexp=1.4)
            else:
                Q = Q + M * (lift + 0.004 * layer * Hh)[:, None] + B * (bow + sc_)[:, None]
                hg = float(hang[-1])
                if hg > 0.5:                              # hanging locks: rounder, not planks
                    w = min(w, 0.02 + 0.006 * rng.uniform())
                    w = max(w, rng.uniform(0.012, 0.018))  # full, not stringy
                    if front_lock:
                        w = max(w, rng.uniform(0.018, 0.024))
                th = w * (0.42 + 0.38 * hg)
                clump_tube(mesh, Q, M, w, th, sides=6 if hg > 0.5 else 5, twist=rng.uniform(-0.8, 0.8),
                           curl=rng.uniform(0.003, 0.008), mat=mat, uoff=rng.uniform(0, 8), root=0.6,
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
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    S = np.concatenate([[0.0], np.cumsum(seg)])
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
            if clumped_tip > 0:               # clumps pinch into separate points toward the tip
                g *= 1.0 - clumped_tip * _ss(0.7, 1.0, t) * (1.0 - prof[k % per])
            v = p + r * g * (math.cos(a) * N[i] + flat * math.sin(a) * B[i])
            ring.append(mesh.add(v, (k / per, S[i] * 5.0)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(K):
            mesh.face((rings[i][k], rings[i][(k + 1) % K], rings[i + 1][(k + 1) % K], rings[i + 1][k]), mat)
    for end, ring, sgn in ((cap0, rings[0], -1), (tip, rings[-1], 1)):
        if end:
            p = P[0] if sgn < 0 else P[-1]
            c = mesh.add(p + (T[0] if sgn < 0 else T[-1]) * sgn * 0.002, (0.5, 0.0))
            for k in range(K):
                f = (ring[k], ring[(k + 1) % K], c) if sgn > 0 else (ring[(k + 1) % K], ring[k], c)
                mesh.face(f, mat)
    return rings


def bundle(mesh, P, radius, n, seed=1, mat=0, spread=0.35, wave=0.008):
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
        w = float(np.clip(R.max() * rng.uniform(0.45, 0.95), 0.005, 0.026))
        clump_tube(mesh, Q, M, w, w * 0.45, sides=5, twist=rng.uniform(-1, 1), curl=0.0, mat=mat,
                   uoff=rng.uniform(0, 8), root=0.9, tipexp=2.6)


def head_path(sc, pts, off):
    """A path over the scalp through (azimuth, z) points: each is projected on the head and
    pushed out by off(t)."""
    P, Nn = [], []
    for i, (a, z) in enumerate(pts):
        d = _n(np.array([math.sin(a) * 0.085, -math.cos(a) * 0.085, z - sc.C[2]]))
        p, nr = sc.surface(d)
        nr = _n(nr) if np.dot(nr, d) > 0 else _n(-np.array(nr))
        t = i / max(len(pts) - 1, 1)
        P.append(p + nr * off(t))
        Nn.append(nr)
    return np.array(P), np.array(Nn)


def fringe(sc, mesh, locks, seed=1, mat=0, m=12):
    """Bangs as pointed, overlapping clumps lying close over the forehead.
    locks: (a_root, z_root, a_tip, z_tip, width)."""
    rng = np.random.default_rng(seed)
    for k, (a0, z0, a1, z1, w) in enumerate(locks):
        tt = np.linspace(0, 1, m)
        pts = [(a0 + (a1 - a0) * x ** 1.3, z0 + (z1 - z0) * x) for x in tt]
        lift = rng.uniform(0.006, 0.010) + 0.0025 * (k % 2)
        P, Nn = head_path(sc, pts, lambda t: lift * (1.0 - 0.45 * t ** 2))
        clump_tube(mesh, P, Nn, w, w * 0.32, sides=5, twist=rng.uniform(-0.5, 0.5), curl=0.0015, mat=mat,
                   uoff=rng.uniform(0, 8), root=0.85, tipexp=1.35)


def strip(mesh, P, width, thick=0.0012, mat=2, side=None, twist=0.0):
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


def pin(mesh, a, b, r=0.0014, mat=1):
    P = [np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t for t in np.linspace(0, 1, 6)]
    tube(mesh, P, lambda t: r * (1.0 - 0.6 * t), clumps=8, per=1, depth=0.0, mat=mat)


def ring_torus(mesh, c, axis, R, r, mat=1, seg=20):
    axis = _n(axis)
    u = _n(np.cross(axis, [0.0, 1.0, 0.0] if abs(axis[1]) < 0.9 else [1.0, 0.0, 0.0]))
    v = np.cross(axis, u)
    P = [np.asarray(c) + R * (math.cos(a) * u + math.sin(a) * v) for a in np.linspace(0, 2 * math.pi, seg + 1)]
    tube(mesh, P, lambda t: r, clumps=8, per=1, depth=0.0, cap0=False, tip=False, mat=mat)


def flower(mesh, c, normal, r=0.011, petals=5, mat=1, centre_mat=1):
    normal = _n(normal)
    u = _n(np.cross(normal, [0.0, 0.0, 1.0] if abs(normal[2]) < 0.9 else [1.0, 0.0, 0.0]))
    v = np.cross(normal, u)
    for k in range(petals):
        a = 2 * math.pi * k / petals
        d = math.cos(a) * u + math.sin(a) * v
        rot = np.stack([d, np.cross(normal, d), normal], 1)
        bead(mesh, np.asarray(c) + d * r * 0.55, r * 0.55, mat, scale=(1.0, 0.6, 0.28), rot=rot, seg=8)
    bead(mesh, np.asarray(c) + normal * 0.002, r * 0.28, centre_mat, seg=8)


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
    """A path hanging straight down from start (drifting dx, dy per metre), kept off the head
    and, below the neck, off the back (back=True) or the chest."""
    p = np.array(start, float)
    P = [p.copy()]
    s = 0.0
    it = 0
    while s < length and it < 400:
        it += 1
        q = p + np.array([dx * h, dy * h, -h])
        loc, nrm = sc.nearest(q, sc.head)
        if np.dot(q - loc, nrm) < margin and q[2] > 1.47:
            q = loc + nrm * margin
        if q[2] < 1.52:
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


# ------------------------------------------------------------------ the seven styles
def _sph(sc, x, y, z):
    """Direction from the head centre to a point given relative to the head centre."""
    return _n(np.array([x, y, z]))


def _gather(sc, mesh, pole, depth=0.0024, nb=96, margin=0.014, seed=1):
    """An up-do cap: every strand from the gathering point to the hairline, hugging the skull."""
    return drape(sc, mesh, pole, nb=nb, stick_fn=lambda b: True, margin=margin, depth=depth, seed=seed, a0=0.12)


def wisps(sc, m, seed=5, n=2, long=0.06):
    """A few short loose wisps at each temple and in front of each ear."""
    rng = np.random.default_rng(seed)
    ey, ez = sc.hd.ec[1], sc.ez
    for sx in (-1, 1):
        for k in range(n + 1):
            if k < n:
                st = np.array([sx * (0.060 + 0.004 * k), ey + 0.016 + 0.008 * k, ez + 0.036 - 0.006 * k])
            else:
                st = np.array([sx * 0.071, ey + 0.05, ez + 0.012])
            L = long * rng.uniform(0.7, 1.2)
            P = hang(sc, st, L, dx=sx * rng.uniform(0.05, 0.2), dy=rng.uniform(-0.3, 0.0), h=0.005, margin=0.004)
            if len(P) < 3:
                continue
            t = np.linspace(0, 1, len(P))
            P[:, 0] += sx * 0.004 * np.sin(np.pi * t * 1.5)
            N = np.array([_n(np.array([q[0], q[1] - sc.C[1], 0.0])) for q in P])
            clump_tube(m, P, N, rng.uniform(0.003, 0.0045), 0.0018, sides=4, twist=rng.uniform(-1, 1), curl=0.002,
                       uoff=rng.uniform(0, 8), root=0.5, tipexp=1.5)


def _behind(beta, gather=0.6):
    """Drift for hanging hair at the sides and back: slide back behind the shoulders."""
    side = abs(math.sin(beta))
    back = -math.cos(beta)
    def f(p, s):
        d = np.zeros(3)
        if p[2] < 1.53:
            d[1] += gather * 0.35 * max(side, 0.0) * _ss(1.53, 1.45, p[2]) * (1.0 if p[1] < 0.15 else 0.0)
            if abs(p[0]) > 0.105:
                d[0] -= math.copysign(0.25, p[0])
        return d
    return f


def style_chignon(sc, m):
    """Tang court chignon: hair swept up from every side to a tall double loop on the crown,
    held by two gold hairpins and a jade flower with three hanging beads."""
    top = sc.top
    g = np.array([0.0, sc.C[1] + 0.02, top - 0.012])
    _gather(sc, m, g - sc.C, seed=11)
    # base coil
    tube(m, coil(g + np.array([0, 0, -0.004]), [0, 0.25, 1], 0.026, 0.012, 1.6, 0.03, n=70), lambda t: 0.013 * (1 - 0.35 * t) + 0.004,
         clumps=8, per=4, depth=0.30, seed=12, cap0=True)
    # two tall loops leaning back, side by side
    for sx in (-1, 1):
        base = g + np.array([sx * 0.014, 0.018, 0.012])
        P = []
        for t in np.linspace(0, 1, 46):
            a = 2 * math.pi * t
            P.append(base + np.array([sx * (0.026 * math.sin(a)) + sx * 0.016 * math.sin(a / 2), 0.034 * (1 - math.cos(a)) * 0.5 + 0.014 * math.sin(a), 0.058 * math.sin(a / 2) ** 1.3]))
        tube(m, P, lambda t: 0.0165 - 0.003 * math.sin(math.pi * t), clumps=7, per=4, depth=0.32, twist=4.0, seed=13 + sx)
    # hairpins and the flower
    for sx in (-1, 1):
        a = g + np.array([sx * 0.05, -0.02, 0.012])
        b = g + np.array([-sx * 0.03, 0.05, 0.03])
        pin(m, a, b, mat=1)
        bead(m, a, 0.0045, mat=1)
    wisps(sc, m, seed=14)
    fc = g + np.array([0.034, -0.016, 0.018])
    flower(m, fc, _n([0.7, -0.6, 0.35]), r=0.013, mat=2, centre_mat=1)
    for k in range(3):
        p0 = fc + np.array([0.004 + 0.004 * k, -0.002, -0.006])
        P = [p0 + np.array([0.004 * t, 0, -0.05 * t - 0.01 * k * t]) for t in np.linspace(0, 1, 5)]
        tube(m, P, lambda t: 0.0007, clumps=6, per=1, depth=0.0, mat=1)
        bead(m, P[-1], 0.0028, mat=2)


def style_twinbuns(sc, m):
    """Two coiled buns high on the head, each ringed in gold, with jade beads hanging behind."""
    top = sc.top
    _gather(sc, m, np.array([0.0, 0.02, 1.0]), seed=21)
    wisps(sc, m, seed=24)
    for sx in (-1, 1):
        ax = _n([sx * 0.58, -0.10, 0.80])
        p, _ = sc.surface(ax)
        c = p + ax * 0.004
        tube(m, coil(c, ax, 0.029, 0.007, 2.4, 0.036, n=110, start=0.3 * sx), lambda t: 0.016 * (1 - 0.35 * t) + 0.003,
             clumps=8, per=4, depth=0.30, seed=22 + sx)
        ring_torus(m, c + ax * 0.002, ax, 0.044, 0.0026, mat=1)
        # a short string of jade beads hanging behind each bun
        p0 = c + ax * 0.006 + np.array([0.0, 0.03, -0.006])
        P = [p0 + np.array([0.0, 0.004 * t, -0.035 * t]) for t in np.linspace(0, 1, 5)]
        tube(m, P, lambda t: 0.0007, clumps=6, per=1, depth=0.0, mat=1)
        for q in (P[2], P[-1]):
            bead(m, q, 0.0032, mat=2)


def style_straightbangs(sc, m):
    """Very long straight hair from a crown whorl, blunt bangs to the brows and chin-length
    side locks framing the face (the classic straight 'princess' cut)."""
    ez = sc.ez
    pole = _sph(sc, 0.0, 0.025, 1.0)

    def max_len(b):
        return 0.95

    def stop(b):
        a = abs(math.atan2(math.sin(b), math.cos(b)))
        if a < 0.62:          # bangs: cut straight at the brows
            return lambda p, s: p[2] < ez + 0.028 and p[1] < -0.04
        if a < 1.05:          # side locks: cut at the jaw line
            return lambda p, s: p[2] < 1.535
        return lambda p, s: p[2] < 1.02 + 0.03 * math.cos(b) or (p[1] < 0.0 and p[2] < 1.33 - 0.03 * math.sin(3 * b))
    def stick(b):
        return abs(math.atan2(math.sin(b), math.cos(b))) < 0.62
    drape(sc, m, pole, nb=100, clump=5, margin=0.014, max_len=max_len, stop=stop, stick_fn=stick, depth=0.0028, seed=31,
          a0=0.05, layers=3, front_max=1.3)
    # the bangs: pointed overlapping clumps over the forehead, longer toward the temples
    rng = np.random.default_rng(33)
    locks = []
    for k, a in enumerate(np.linspace(-0.66, 0.66, 17)):
        a = a + rng.uniform(-0.03, 0.03)
        zt = ez + 0.027 - 0.022 * (abs(a) / 0.66) ** 2 + rng.uniform(-0.005, 0.004)
        locks.append((a * 0.8, ez + 0.098 - 0.02 * abs(a), a * 1.04 + rng.uniform(-0.05, 0.05), zt, rng.uniform(0.012, 0.021)))
    locks.sort(key=lambda l: l[4])                  # broad locks first, thin ones on top
    fringe(sc, m, locks, seed=34)


def style_highponytail(sc, m):
    """Hair gathered to a high ponytail at the back of the crown, tied with a long ribbon."""
    top = sc.top
    g = np.array([0.0, sc.C[1] + 0.062, top - 0.028])
    _gather(sc, m, g - sc.C, seed=41)
    st = g + np.array([0.0, 0.010, 0.010])
    P = [st + np.array([0, 0.014 * t, 0.048 * t]) for t in np.linspace(0, 1, 6)]
    rest = fall(sc, P[-1], _n([0.0, 0.6, 0.8]), 0.46, grav=0.085, margin=0.03)
    P = np.vstack([P[:-1], rest])
    bundle(m, P, lambda t: 0.011 + 0.017 * math.sin(math.pi * min(t * 1.6, 1.0) * 0.5) * (1 - t) ** 0.45,
           72, seed=42, spread=0.6)
    tube(m, P[: max(3, len(P) // 3)], lambda t: 0.012 + 0.006 * t, clumps=8, per=4, depth=0.3, seed=43)
    wisps(sc, m, seed=44)
    # the tie: a band and two long ribbon tails
    ring_torus(m, st + np.array([0, 0.008, 0.018]), _n([0, 0.4, 0.9]), 0.0165, 0.0045, mat=3)
    for sx in (-1, 1):
        a = st + np.array([sx * 0.012, 0.02, 0.012])
        Q = fall(sc, a, _n([sx * 0.35, 0.7, -0.2]), 0.19 + 0.04 * (sx > 0), grav=0.14, margin=0.018)
        if len(Q) > 2:
            tt = np.linspace(0, 1, len(Q))
            Q[:, 0] += sx * 0.012 * np.sin(np.pi * tt) * tt
            Q[:, 1] += 0.008 * np.sin(1.5 * np.pi * tt)
            strip(m, Q, lambda t: 0.018 * (1 - 0.25 * t), mat=3, side=np.array([1.0, 0.0, 0.0]), twist=sx * 2.2)


def style_sideswept(sc, m):
    """Long hair parted high on the left, swept across the forehead and falling past the
    shoulders, with a face-framing lock on each side."""
    ez = sc.ez
    pole = _sph(sc, 0.38, -0.12, 1.0)

    def stop(b):
        def f(p, s):
            if p[1] < -0.045 and p[2] < ez + 0.03 + 0.25 * max(0.0, p[0]) and p[0] > -0.05:
                return True                       # the sweep stays above the eyes
            return p[2] < 1.13
        return f
    drape(sc, m, pole, nb=100, clump=5, margin=0.014, max_len=lambda b: 0.8, stop=stop, depth=0.0028, seed=51, a0=0.05,
          front_max=0.0, layers=3)
    # the swept fringe: pointed clumps from the part, across the forehead, to the left temple
    rng = np.random.default_rng(53)
    locks = []
    for k in range(12):
        a0 = 0.55 - 0.05 * k + rng.uniform(-0.03, 0.03)
        a1 = -0.62 - 0.035 * k + rng.uniform(-0.06, 0.06)
        z1 = ez + 0.045 - 0.0028 * k + rng.uniform(-0.006, 0.006)
        locks.append((a0, ez + 0.105 - 0.002 * k, a1, z1, rng.uniform(0.012, 0.022)))
    fringe(sc, m, locks, seed=54, m=16)
    for sx, ln in ((-1, 0.24), (1, 0.17)):
        st = np.array([sx * 0.068, sc.hd.ec[1] + 0.03, ez + 0.035])
        P = fall(sc, st, _n([sx * 0.2, -0.2, -1.0]), ln, grav=0.2, margin=0.007, h=0.005)
        if len(P) > 3:
            tt = np.linspace(0, 1, len(P))
            P[:, 0] += sx * 0.004 * np.sin(2 * math.pi * tt) * tt
            P[:, 1] -= 0.004 * np.sin(math.pi * tt)
            tube(m, P, lambda t: 0.0075 * (1 - 0.65 * t ** 1.5), clumps=5, per=4, depth=0.30, twist=3.0, flat=0.6, seed=52 + sx,
                 clumped_tip=0.6)


def style_halfup(sc, m):
    """Half-up: the top hair gathered back into a small crown bun with a jade pin, the rest
    falling long and straight down the back."""
    ez = sc.ez
    pole = _sph(sc, 0.0, 0.32, 1.0)

    def stop(b):
        a = abs(math.atan2(math.sin(b), math.cos(b)))
        if a < 0.9:           # front: no fringe, the hair is combed back from the hairline
            return lambda p, s: p[2] < ez + 0.04 and p[1] < -0.02
        return lambda p, s: p[2] < 1.10 + 0.03 * math.cos(b) or (p[1] < 0.0 and p[2] < 1.33 - 0.03 * math.sin(3 * b))

    def stick(b):
        return abs(math.atan2(math.sin(b), math.cos(b))) < 0.9
    drape(sc, m, pole, nb=100, clump=5, margin=0.014, max_len=lambda b: 0.85, stop=stop, stick_fn=stick, depth=0.0028, seed=61, a0=0.06,
          front_max=1.3, layers=3)
    c = sc.C + _n(pole) * 0.0 + np.array([0.0, 0.04, sc.top - sc.C[2] - 0.006])
    tube(m, coil(c, [0, 0.55, 0.85], 0.017, 0.005, 1.8, 0.02, n=60), lambda t: 0.009 * (1 - 0.4 * t) + 0.002,
         clumps=7, per=4, depth=0.30, seed=62)
    a = c + np.array([-0.045, 0.012, 0.008])
    b = c + np.array([0.04, 0.0, 0.02])
    pin(m, a, b, r=0.0016, mat=1)
    bead(m, b, 0.0055, mat=2, scale=(1, 1, 1.3))
    wisps(sc, m, seed=64, n=1)
    for sx in (-1, 1):                       # fine locks left loose in front of the ears
        st = np.array([sx * 0.064, sc.hd.ec[1] + 0.03, ez + 0.03])
        P = fall(sc, st, _n([sx * 0.15, -0.1, -1.0]), 0.15, grav=0.2, margin=0.006, h=0.005)
        if len(P) > 3:
            tube(m, P, lambda t: 0.005 * (1 - 0.6 * t ** 1.5), clumps=4, per=4, depth=0.3, twist=4.0, flat=0.6, seed=63 + sx,
                 clumped_tip=0.6)


def style_sidebraid(sc, m):
    """Hair gathered low behind the right ear into one thick braid over the right shoulder,
    tied with a ribbon and ending in a loose tuft."""
    # the gathering point low at the back right: its antipode lies on the face, so every strand
    # from it crosses the hairline (the whole scalp is covered)
    dp = _n([-0.42, 0.85, -0.30])
    g, gn = sc.surface(dp)
    g = g + gn * 0.006
    _gather(sc, m, dp, seed=71)
    ctrl = [g + np.array([-0.006, -0.004, -0.01]), np.array([-0.078, 0.02, 1.53]), np.array([-0.095, -0.03, 1.455]),
            np.array([-0.098, -0.09, 1.39]), np.array([-0.096, -0.11, 1.30]), np.array([-0.092, -0.105, 1.20])]
    path = []
    pts = np.array(ctrl)
    for i in range(len(pts) - 1):                          # Catmull-Rom through the control points
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in np.linspace(0, 1, 10, endpoint=False):
            path.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    path.append(pts[-1])
    path = np.array(path)
    for i, q in enumerate(path):                           # keep it off the neck, shoulder and chest
        loc, nrm = sc.nearest(q)
        if np.dot(q - loc, nrm) < 0.016:
            path[i] = loc + nrm * 0.016
    if len(path) < 6:
        return
    T, N, B = _frames(path)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    S = np.concatenate([[0.0], np.cumsum(seg)])
    L = S[-1]
    end = L - 0.06
    w = 2 * math.pi / 0.045
    for k in range(3):
        P = []
        for i in range(len(path)):
            if S[i] > end:
                break
            ph = w * S[i] + 2 * math.pi * k / 3
            amp = 0.0085 * (1 - 0.35 * S[i] / L)
            P.append(path[i] + B[i] * amp * math.sin(ph) + N[i] * amp * 0.5 * math.sin(2 * ph))
        P = np.array(P)
        # densify along the braid so the lobes stay round
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q += [a + (b - a) * t for t in (0.5, 1.0)]
        tube(m, np.array(Q), lambda t: 0.0105 * (1 - 0.3 * t), clumps=5, per=4, depth=0.30, twist=2.0, flat=0.85, seed=72 + k)
    i0 = int(np.searchsorted(S, end))
    tail = path[max(i0 - 2, 0):]
    tube(m, tail, lambda t: 0.009 + 0.004 * math.sin(math.pi * t) * (1 - t), clumps=6, per=4, depth=0.32, seed=75, clumped_tip=0.9)
    ring_torus(m, path[i0], T[i0], 0.0095, 0.0035, mat=3)
    for sx in (-1, 1):
        Q = fall(sc, path[i0] + N[i0] * 0.008 * sx, _n(T[i0] + N[i0] * 0.4 * sx), 0.09, grav=0.2, margin=0.012, h=0.005)
        if len(Q) > 2:
            strip(m, Q, lambda t: 0.011 * (1 - 0.3 * t), mat=3)


BUILDERS = {'Hair_Chignon': style_chignon, 'Hair_TwinBuns': style_twinbuns, 'Hair_StraightBangs': style_straightbangs,
            'Hair_HighPonytail': style_highponytail, 'Hair_SideSwept': style_sideswept, 'Hair_HalfUp': style_halfup,
            'Hair_SideBraid': style_sidebraid}


# ------------------------------------------------------------------ Blender objects
def _strand_png(path):
    """Grey strand texture (fine lighter / darker strands along v), mean 0.59 (about 0.31 in
    linear light, like the man's T_HairSculptM and close to the kit's hair textures), the
    texture colour the game's hair tint is worked out against (Unity: Looks.hairOwn)."""
    import bpy
    W = H = 128
    rng = np.random.default_rng(5)
    u = np.arange(W) / W
    col = 0.45 + 0.06 * np.sin(2 * math.pi * u * 7 + 1.3) + 0.05 * np.sin(2 * math.pi * u * 19) + rng.normal(0, 0.035, W)
    col = np.convolve(np.r_[col[-2:], col, col[:2]], np.ones(3) / 3, 'valid')[1:-1]
    img = np.tile(col[None, :], (H, 1))
    img = img * (1 + 0.04 * np.sin(2 * math.pi * np.arange(H)[:, None] / H))
    arr = np.ones((H, W, 4), np.float32)
    img = img * (0.59 / img.mean())
    arr[..., :3] = np.clip(img, 0, 1)[..., None]
    im = bpy.data.images.new('T_HairSculpt', W, H, alpha=False)
    im.pixels.foreach_set(arr.ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    return im


def _materials(G, tex_dir):
    import bpy
    mk = G['material'] if G and 'material' in G else None
    os.makedirs(tex_dir, exist_ok=True)
    tp = os.path.join(tex_dir, 'T_HairSculpt.png')
    _strand_png(tp)

    def make(name, col, rough, metal=0.0, tex=None):
        if mk is not None:
            m = mk(name, col, rough, metal, tex=tex)
        else:
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (*col, 1)
            b.inputs['Roughness'].default_value = rough
            b.inputs['Metallic'].default_value = metal
            if tex:
                n = m.node_tree.nodes.new('ShaderNodeTexImage')
                n.image = bpy.data.images.load(tex, check_existing=True)
                m.node_tree.links.new(n.outputs['Color'], b.inputs['Base Color'])
        m.diffuse_color = (*col, 1)
        m.use_backface_culling = False
        return m
    return [make('M_HairSculpt', (0.45, 0.45, 0.45), 0.42, tex=tp),
            make('M_Orn_Gold', (0.83, 0.62, 0.26), 0.3, 0.9),
            make('M_Orn_Jade', (0.36, 0.62, 0.48), 0.18),
            make('M_Orn_Ribbon', (0.62, 0.08, 0.10), 0.5)]


def _object(name, mesh, mats, arm, G):
    import bpy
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
        o.parent = arm
        gs = {b: o.vertex_groups.new(name=b) for b in ('Head', 'neck_01', 'spine_03')}
        Z = np.array([v[2] for v in mesh.V])
        wh = np.clip((Z - 1.44) / 0.07, 0, 1)
        wn = np.clip(1 - wh, 0, 1) * np.clip((Z - 1.33) / 0.08, 0, 1)
        ws = np.clip(1 - wh - wn, 0, 1)
        for g, W in ((gs['Head'], wh), (gs['neck_01'], wn), (gs['spine_03'], ws)):
            for i, w in enumerate(W):
                if w > 1e-4:
                    g.add([i], float(w), 'REPLACE')
        mod = o.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
    return o


def build(k, by, hd, G=None, names=None):
    """Make the Hair_<Name> objects; returns them."""
    sc = Scene(by, hd)
    tex = os.path.join(G['OUT'], 'textures') if G and G.get('OUT') else os.environ.get('FACES_TEX_OUT', '/tmp')
    mats = _materials(G, tex)
    arm = k.arm if k is not None else None
    if arm is None:
        import bpy
        arm = bpy.data.objects.get('Armature')
    out = []
    for name in names or STYLES:
        m = Mesh()
        BUILDERS[name](sc, m)
        out.append(_object(name, m, mats, arm, G))
    return out
