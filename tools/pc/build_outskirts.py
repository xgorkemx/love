"""Project-original models for the land outside Dunhuang Gate: the bandit camp,
the desert ruins and the oasis, the mountain shrine, the river village, the
waystation, beacon towers and road furniture, and the boss arenas (standing
stones, bones, broken columns, the colossus amphitheatre).

Same pipeline as build_architecture.py (whose builder, roofs and exporter it
reuses): real-world UVs, material slots named after the PBR sets or flat
colours, box colliders written to architecture.json.

Run: blender -b --factory-startup --python tools/pc/build_outskirts.py [-- names]
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as A
from build_architecture import B, roof, beam, platform

A.FLAT.update({            # linear colours (glTF base colours are linear)
    'bone': ((0.71, 0.6, 0.39), 0.7, 0.0), 'hide': ((0.26, 0.15, 0.06), 0.9, 0.0),
    'thatch': ((0.48, 0.32, 0.09), 0.95, 0.0), 'palmleaf': ((0.06, 0.13, 0.015), 0.7, 0.0),
    'palmbark': ((0.13, 0.07, 0.03), 0.95, 0.0), 'crop': ((0.07, 0.17, 0.015), 0.85, 0.0),
    'wheat': ((0.42, 0.3, 0.08), 0.9, 0.0), 'date': ((0.17, 0.02, 0.004), 0.5, 0.0),
    'moon': ((0.53, 0.7, 1.0), 0.3, 0.0), 'water': ((0.03, 0.08, 0.09), 0.1, 0.0),
    'ash': ((0.02, 0.017, 0.015), 0.95, 0.0), 'rust': ((0.1, 0.03, 0.01), 0.8, 0.6),
    'web': ((0.5, 0.5, 0.45), 0.6, 0.0), 'moss': ((0.05, 0.075, 0.02), 0.95, 0.0),
})


def tilt(b, x=0, y=0, z=0, rz=0, rx=0, ry=0):
    """Like b.at, with extra rotations about x and y (applied after rz)."""
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(ry, 4, 'Y')
    return B._At(b, M)


def lump(b, cx, cy, z0, rx, ry, h, m, n=7, rng=None, taper=0.7, jag=0.25, rings=1):
    """An irregular stone: stacked jittered rings, narrowing to the top, with a
    ridged cap."""
    rng = rng or random.Random(1)
    base = [1.0 + rng.uniform(-jag, jag) for _ in range(n)]
    lean = (rng.uniform(-0.1, 0.1) * rx, rng.uniform(-0.1, 0.1) * ry)
    hh = h * (1.0 + rng.uniform(-0.12, 0.08))
    levels = []
    for r in range(rings + 1):
        t = r / rings
        sc = 1.0 + (taper - 1.0) * t ** 1.3
        ring = []
        for i in range(n):
            a = i / n * 2 * math.pi
            k = base[i] * sc * (1.0 + (rng.uniform(-jag, jag) * 0.5 if r > 0 else 0.0))
            ring.append((cx + math.cos(a) * rx * k + lean[0] * t, cy + math.sin(a) * ry * k + lean[1] * t,
                         z0 + hh * t + (rng.uniform(-0.06, 0.06) * hh if 0 < r else 0.0)))
        levels.append(ring)
    for lo, hi in zip(levels, levels[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.face([lo[i], lo[j], hi[j], hi[i]], m)
    hi = levels[-1]
    top = (sum(p[0] for p in hi) / n, sum(p[1] for p in hi) / n, max(p[2] for p in hi) + h * 0.06)
    for i in range(n):
        j = (i + 1) % n
        b.face([hi[i], hi[j], top], m)


def solid_cyl(b, cx, cy, z0, r0, r1, h, m, n=12):
    """b.cyl closed at the bottom too, so its faces turn the right way out."""
    b.cyl(cx, cy, z0, r0, r1, h, m, n)
    b.face([(cx + math.cos(-i / n * 2 * math.pi) * r0, cy + math.sin(-i / n * 2 * math.pi) * r0, z0) for i in range(n)], m)


def arc(b, pts, w, m):
    """A bent bar along a polyline of points."""
    for i in range(len(pts) - 1):
        beam(b, pts[i], pts[i + 1], w, w, m)


def jag_wall(b, L, t, h0, h1, m='rammed', seed=1, breach=None, step=0.8):
    """A ruined earthen wall along x (centred), its top broken into steps."""
    rng = random.Random(seed)
    n = max(2, int(L / step))
    for i in range(n):
        x = -L / 2 + (i + 0.5) * L / n
        if breach and breach[0] <= x <= breach[1]:
            h = rng.uniform(0.3, 0.9)
        else:
            h = rng.uniform(h0, h1) * (0.75 + 0.25 * math.sin(i * 0.7 + seed))
        inset = rng.uniform(0.0, 0.18)
        b.box(x, rng.uniform(-0.06, 0.06), -0.6, L / n + 0.02, t - inset, h + 0.6, m)
    # the lower courses: a sandstone footing and a line of beam holes
    b.box(0, 0, -0.6, L + 0.2, t + 0.3, 0.9, 'sandstone')
    for i in range(int(L / 1.6)):
        x = -L / 2 + 0.8 + i * 1.6
        b.box(x, -t / 2 - 0.01, 1.5, 0.22, 0.05, 0.22, 'black')


# ------------------------------------------------------------------ bandit camp
def tent(b):
    """A ridge tent of oiled hide on poles, front flaps tied back, with pegs."""
    W, D, H = 3.4, 4.4, 2.4
    for s in (-1, 1):
        b.face([(s * W / 2, -D / 2, 0.05), (s * W / 2, D / 2, 0.05), (0, D / 2, H), (0, -D / 2, H)], 'hide')
        b.face([(0, -D / 2, H), (0, D / 2, H), (s * W / 2, D / 2, 0.05), (s * W / 2, -D / 2, 0.05)], 'hide')
    b.face([(-W / 2, D / 2, 0.05), (W / 2, D / 2, 0.05), (0, D / 2, H)], 'hide')
    b.face([(0, D / 2, H), (W / 2, D / 2, 0.05), (-W / 2, D / 2, 0.05)], 'hide')
    # flaps folded back on either side of the open front
    for s in (-1, 1):
        b.face([(0, -D / 2, H), (s * W * 0.5, -D / 2 - 0.4, 0.3), (s * W * 0.28, -D / 2 - 0.2, 0.2)], 'clothb')
        b.face([(s * W * 0.28, -D / 2 - 0.2, 0.2), (s * W * 0.5, -D / 2 - 0.4, 0.3), (0, -D / 2, H)], 'clothb')
    b.face([(-W / 2 + 0.3, D / 2 - 0.05, 0.06), (W / 2 - 0.3, D / 2 - 0.05, 0.06), (W / 2 - 0.3, -D / 2 + 0.2, 0.06), (-W / 2 + 0.3, -D / 2 + 0.2, 0.06)], 'black')
    for y in (-D / 2 - 0.05, D / 2 + 0.05):
        b.cyl(0, y, 0, 0.06, 0.05, H + 0.35, 'darkwood', 6)
    beam(b, (0, -D / 2 - 0.1, H + 0.02), (0, D / 2 + 0.1, H + 0.02), 0.05, 0.05, 'darkwood')
    for y in (-D / 2 - 0.05, D / 2 + 0.05):                       # guy ropes to pegs
        for s in (-1, 1):
            beam(b, (0, y, H + 0.3), (s * 0.6, y + (-1.3 if y < 0 else 1.3), 0.0), 0.012, 0.012, 'leather')
            b.cyl(s * 0.6, y + (-1.3 if y < 0 else 1.3), -0.1, 0.04, 0.03, 0.3, 'darkwood', 5)
    # a bedroll and a pack inside the door
    b.box(-0.6, 0.6, 0.06, 0.7, 1.8, 0.18, 'cloth')
    b.box(0.7, 1.4, 0.06, 0.5, 0.4, 0.5, 'leather')
    b.collider(0, 0, 0, W, D, H)


def tent_big(b):
    """The chief's round tent: felt walls, a red cone roof, a banner pole."""
    R, Hw, Hr = 3.6, 1.9, 2.0
    n = 16
    for i in range(n):
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        if i in (11, 12):                 # the door faces -y
            continue
        p = [(math.cos(a0) * R, math.sin(a0) * R, 0), (math.cos(a1) * R, math.sin(a1) * R, 0),
             (math.cos(a1) * R, math.sin(a1) * R, Hw), (math.cos(a0) * R, math.sin(a0) * R, Hw)]
        b.face(p, 'hide')
        b.face(p[::-1], 'hide')
    for i in range(n):                    # roof cone with an overhang
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        p = [(math.cos(a0) * (R + 0.4), math.sin(a0) * (R + 0.4), Hw - 0.15), (math.cos(a1) * (R + 0.4), math.sin(a1) * (R + 0.4), Hw - 0.15), (0, 0, Hw + Hr)]
        b.face(p, 'cloth')
        b.face(p[::-1], 'cloth')
    for i in range(n):                    # a binding band round the walls
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        if i in (11, 12):
            continue
        beam(b, (math.cos(a0) * (R + 0.03), math.sin(a0) * (R + 0.03), 1.2), (math.cos(a1) * (R + 0.03), math.sin(a1) * (R + 0.03), 1.2), 0.04, 0.06, 'clothb')
    # door frame
    a = 11.5 / n * 2 * math.pi
    dx, dy = math.cos(a) * R, math.sin(a) * R
    for s in (-0.65, 0.65):
        b.box(dx + s * math.cos(a + math.pi / 2), dy + s * math.sin(a + math.pi / 2), 0, 0.14, 0.14, Hw, 'darkwood')
    b.box(0, 0, 0.02, R * 1.6, R * 1.6, 0.04, 'cloth')                   # rug
    b.cyl(0, 0, 0, 0.09, 0.07, Hw + Hr + 3.2, 'darkwood', 6)            # banner pole
    b.face([(0, 0, Hw + Hr + 3.0), (0, 0, Hw + Hr + 1.4), (1.5, 0, Hw + Hr + 1.6), (1.6, 0, Hw + Hr + 3.0)], 'black')
    b.face([(1.6, 0, Hw + Hr + 3.0), (1.5, 0, Hw + Hr + 1.6), (0, 0, Hw + Hr + 1.4), (0, 0, Hw + Hr + 3.0)], 'black')
    b.cyl(0, 0, Hw + Hr + 3.2, 0.12, 0.0, 0.4, 'iron', 6)
    b.collider(0, 0.6, 0, R * 1.6, R * 1.3, Hw + 1.0)


def palisade(b):
    """An 8 m run of sharpened stakes lashed to two rails."""
    rng = random.Random(4)
    L = 8.0
    n = 16
    for i in range(n):
        x = -L / 2 + (i + 0.5) * L / n
        h = rng.uniform(2.6, 3.2)
        with tilt(b, x, 0, -0.4, 0, rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04)):
            b.cyl(0, 0, 0, 0.16, 0.15, h, 'darkwood', 7)
            b.cyl(0, 0, h, 0.15, 0.0, 0.55, 'darkwood', 7)
    for z in (0.9, 2.1):
        b.box(0, 0.2, z, L, 0.12, 0.16, 'planks')
    for x in (-L / 2 + 1.0, L / 2 - 1.0):                 # props behind
        beam(b, (x, 0.2, 2.0), (x, 1.6, -0.2), 0.07, 0.07, 'darkwood')
    b.collider(0, 0, -0.4, L, 0.7, 3.4)


def watchtower_wood(b):
    """A timber lookout: four splayed legs with braces, a railed platform, a
    plank roof and a ladder."""
    P, top = 3.2, 6.4
    feet = [(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)]
    heads = [(-P / 2, -P / 2), (P / 2, -P / 2), (P / 2, P / 2), (-P / 2, P / 2)]
    for (fx, fy), (hx, hy) in zip(feet, heads):
        beam(b, (fx, fy, -0.4), (hx, hy, top + 2.6), 0.13, 0.13, 'darkwood')
    for i in range(4):
        j = (i + 1) % 4
        f0, f1, h0, h1 = feet[i], feet[j], heads[i], heads[j]
        m0 = (f0[0] * 0.55 + h0[0] * 0.45, f0[1] * 0.55 + h0[1] * 0.45)
        m1 = (f1[0] * 0.55 + h1[0] * 0.45, f1[1] * 0.55 + h1[1] * 0.45)
        beam(b, (f0[0] * 0.9, f0[1] * 0.9, 0.4), (m1[0], m1[1], top * 0.5), 0.06, 0.06, 'planks')
        beam(b, (f1[0] * 0.9, f1[1] * 0.9, 0.4), (m0[0], m0[1], top * 0.5), 0.06, 0.06, 'planks')
        beam(b, (m0[0], m0[1], top * 0.5), (m1[0], m1[1], top * 0.5), 0.07, 0.07, 'darkwood')
    b.box(0, 0, top, P + 0.6, P + 0.6, 0.22, 'planks')
    for i in range(4):
        with b.at(0, 0, top + 0.22, i * math.pi / 2):
            b.box(0, -P / 2 - 0.25, 0.95, P + 0.6, 0.1, 0.1, 'darkwood')
            for k in range(5):
                b.box(-P / 2 + k * P / 4, -P / 2 - 0.25, 0, 0.08, 0.08, 1.0, 'darkwood')
    for s in (-1, 1):                                       # plank roof
        with tilt(b, s * 1.0, 0, top + 3.05, 0, 0, s * -0.45):
            b.box(0, 0, 0, 2.4, P + 1.2, 0.1, 'planks')
    for x in (-0.35, 0.35):                                 # ladder up the front
        beam(b, (x, -3.0, -0.2), (x, -P / 2 - 0.1, top + 0.2), 0.05, 0.05, 'darkwood')
    for k in range(14):
        t = (k + 0.5) / 14
        y = -3.0 + (3.0 - P / 2 - 0.1) * t
        b.box(0, y, -0.2 + (top + 0.4) * t, 0.75, 0.06, 0.06, 'darkwood')
    b.cyl(1.0, 0.8, top + 0.22, 0.12, 0.12, 0.9, 'iron', 6)         # a brazier pole
    b.cyl(1.0, 0.8, top + 1.12, 0.35, 0.25, 0.3, 'iron', 8)
    b.collider(0, 0, -0.4, 4.6, 4.6, 2.0)
    b.collider(0, 0, -0.4, P, P, top + 3.5)


def campfire(b):
    """A stone ring with crossed logs over glowing coals, and two log seats."""
    rng = random.Random(7)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        lump(b, math.cos(a) * 1.0, math.sin(a) * 1.0, -0.1, 0.24, 0.2, 0.38, 'granite', 6, rng)
    b.cyl(0, 0, -0.05, 0.85, 0.85, 0.08, 'ash', 12)
    for i in range(5):
        b.cyl(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 0.0, 0.16, 0.08, 0.14, 'ember', 6)
    for i in range(5):
        a = i / 5 * 2 * math.pi + 0.3
        beam(b, (math.cos(a) * 0.75, math.sin(a) * 0.75, 0.05), (math.cos(a) * 0.08, math.sin(a) * 0.08, 0.75), 0.07, 0.07, 'darkwood')
    for s in (-1, 1):                                    # seats
        with b.at(s * 2.4, 0.4 * s, 0, s * 0.3 + math.pi / 2):
            beam(b, (-1.1, 0, 0.22), (1.1, 0, 0.22), 0.2, 0.2, 'darkwood')
    beam(b, (-0.9, -0.2, 1.4), (0.9, 0.2, 1.4), 0.03, 0.03, 'iron')    # a spit on forks
    for x in (-0.9, 0.9):
        beam(b, (x, x * 0.22, 0.0), (x, x * 0.22, 1.45), 0.04, 0.04, 'darkwood')
    b.cyl(0, 0, 1.05, 0.22, 0.26, 0.34, 'iron', 8)                    # the pot


def cart_wreck(b):
    """A plundered caravan cart: tipped on its side, a wheel off, crates and
    silk bolts spilled in the dust."""
    with tilt(b, 0, 0, 0.9, 0.12, 0, 1.15):
        b.box(0, 0, 0, 1.8, 4.0, 0.14, 'planks')
        for s in (-1, 1):
            b.box(s * 0.9, 0, 0, 0.1, 4.0, 0.6, 'planks')
        b.box(0, 2.0, 0, 1.8, 0.1, 0.6, 'planks')
        beam(b, (-0.4, -2.0, -0.1), (-0.3, -4.3, -0.1), 0.06, 0.06, 'darkwood')
        beam(b, (0.4, -2.0, -0.1), (0.3, -4.3, -0.1), 0.06, 0.06, 'darkwood')
    # a wheel still on the axle (upright, in the air) and one lying
    def wheel(cx, cy, cz, rot, flat):
        n = 14
        r = 0.75
        with tilt(b, cx, cy, cz, rot, math.pi / 2 if not flat else 0, 0):
            for i in range(n):
                a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
                beam(b, (math.cos(a0) * r, math.sin(a0) * r, 0), (math.cos(a1) * r, math.sin(a1) * r, 0), 0.07, 0.06, 'darkwood')
            for i in range(7):
                a = i / 7 * 2 * math.pi
                beam(b, (0, 0, 0), (math.cos(a) * r, math.sin(a) * r, 0), 0.03, 0.03, 'darkwood')
            b.cyl(0, 0, -0.12, 0.13, 0.13, 0.24, 'iron', 8)
    wheel(0.2, 0.8, 1.9, 0, False)
    wheel(-2.0, -0.6, 0.08, 0.4, True)
    rng = random.Random(9)
    for (x, y, rz) in ((1.6, 1.4, 0.3), (2.2, -0.4, 0.9), (1.1, -1.6, 0.1), (2.6, 0.9, 1.4)):
        with b.at(x, y, 0, rz):
            b.box(0, 0, 0, 0.8, 0.8, 0.7, 'planks')
            b.box(0, 0, 0.7, 0.85, 0.85, 0.05, 'darkwood')
    with tilt(b, 2.0, 0.4, 0.15, 0.6, 0, 0.6):                      # a smashed crate
        b.box(0, 0, 0, 0.8, 0.8, 0.06, 'planks')
    for i in range(4):                                             # spilled silk
        with b.at(1.4 + i * 0.5, -0.8 + rng.uniform(-0.6, 0.6), 0, rng.uniform(0, 3)):
            beam(b, (-0.5, 0, 0.13), (0.5, 0, 0.13), 0.13, 0.13, ['silkblue', 'silkviolet', 'silkgold', 'silkwhite'][i])
    b.cyl(-1.2, 1.4, 0, 0.35, 0.3, 0.7, 'jade', 10)                # a cracked jar
    b.collider(0.2, 0, 0, 2.6, 4.4, 2.6)


def weapon_rack(b):
    """A bandits' rack of spears and a target dummy."""
    for x in (-1.0, 1.0):
        b.cyl(x, 0, 0, 0.07, 0.07, 1.7, 'darkwood', 6)
    b.box(0, 0, 1.4, 2.3, 0.1, 0.1, 'darkwood')
    b.box(0, 0, 0.4, 2.3, 0.1, 0.1, 'darkwood')
    for i in range(5):
        x = -0.8 + i * 0.4
        with tilt(b, x, 0.12, 0, 0, -0.15, 0):
            b.cyl(0, 0, 0, 0.025, 0.025, 2.4, 'darkwood', 5)
            b.cyl(0, 0, 2.4, 0.05, 0.0, 0.3, 'steel', 4)
    with b.at(2.2, 0.4, 0):                                       # straw dummy on a post
        b.cyl(0, 0, 0, 0.07, 0.07, 1.9, 'darkwood', 6)
        b.box(0, 0, 1.45, 0.9, 0.08, 0.08, 'darkwood')
        b.cyl(0, 0, 0.9, 0.25, 0.22, 0.75, 'thatch', 8)
        b.cyl(0, 0, 1.7, 0.16, 0.14, 0.3, 'thatch', 8)
        b.cyl(0, -0.02, 1.1, 0.16, 0.16, 0.02, 'red', 10)
    b.collider(0.5, 0, 0, 3.4, 0.6, 1.8)


# ------------------------------------------------------------------ desert ruins and oasis
def ruin_wall(b):
    """A 12 m stretch of ruined rammed-earth wall with a breach."""
    jag_wall(b, 12.0, 1.6, 2.2, 5.2, seed=3, breach=(1.2, 3.4))
    rng = random.Random(5)
    for i in range(6):                                  # rubble at the breach
        lump(b, rng.uniform(1.0, 3.6), rng.uniform(-1.6, 1.6), -0.1, rng.uniform(0.3, 0.6), rng.uniform(0.3, 0.5), rng.uniform(0.3, 0.6), 'rammed', 6, rng)
    b.collider(-3.3, 0, -0.6, 5.4, 1.6, 5.0)
    b.collider(4.8, 0, -0.6, 2.4, 1.6, 5.0)


def ruin_corner(b):
    """A ruined wall corner with a collapsed bastion."""
    with b.at(-3.0, 0, 0):
        jag_wall(b, 8.0, 1.6, 2.5, 6.0, seed=11)
    with b.at(0.2, 3.8, 0, math.pi / 2):
        jag_wall(b, 7.4, 1.6, 1.8, 5.5, seed=12)
    rng = random.Random(13)
    lump(b, 0.5, -0.4, -0.5, 2.0, 2.0, 4.0, 'rammed', 9, rng, taper=0.55, jag=0.2, rings=3)    # the bastion's stump
    for i in range(8):
        lump(b, rng.uniform(-1, 3.5), rng.uniform(-3.5, -1.0), -0.1, rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.6), rng.uniform(0.3, 0.8), 'rammed', 6, rng)
    b.collider(-3.0, 0, -0.6, 8.0, 1.6, 5.5)
    b.collider(0.2, 3.8, -0.6, 1.6, 7.4, 5.0)
    b.collider(0.5, -0.4, -0.6, 3.6, 3.6, 4.0)


def ruin_gate(b):
    """The broken gate of the old fortress: two eroded towers either side of a
    passage, the fallen lintel across it."""
    for s, h in ((-1, 10.5), (1, 7.8)):
        with b.at(s * 5.6, 0, 0):
            for k in range(6):                                  # tapering courses
                t = k / 6
                w = 6.4 - t * 1.6
                b.box(0, 0, -0.6 + (h + 0.6) * t, w, w, (h + 0.6) / 6 + 0.02, 'rammed')
            rng = random.Random(20 + s)
            for i in range(7):                                  # a broken top
                b.box(rng.uniform(-1.8, 1.8), rng.uniform(-1.8, 1.8), h, rng.uniform(0.8, 1.6), rng.uniform(0.8, 1.6), rng.uniform(0.3, 1.4), 'rammed')
            for z in (3.0, 6.0):
                b.box(0, -3.1 + z * 0.13, z, 0.5, 0.1, 0.9, 'black')      # arrow slits
            b.collider(0, 0, -0.6, 6.4, 6.4, h + 0.6)
    b.box(0, 0, -0.6, 4.8, 6.0, 0.7, 'sandstone')                 # threshold
    with tilt(b, 0.6, -2.6, 0.5, 0.25, 0.0, 0.18):                 # the fallen lintel
        b.box(0, 0, 0, 7.0, 1.2, 1.0, 'sandstone')
    rng = random.Random(22)
    for i in range(10):
        lump(b, rng.uniform(-2, 2), rng.uniform(-4, 3), -0.1, rng.uniform(0.25, 0.6), rng.uniform(0.25, 0.5), rng.uniform(0.25, 0.6), 'rammed', 6, rng)
    b.collider(0.6, -2.6, 0, 6.6, 1.4, 1.4)


def ruin_stupa(b):
    """A ruined desert stupa: a stepped earthen base, a drum, a broken dome."""
    rng = random.Random(30)
    for k, (w, h) in enumerate(((11.0, 1.2), (9.0, 1.2), (7.2, 1.0))):
        z = -0.6 + sum(hh for _, hh in ((11.0, 1.2), (9.0, 1.2), (7.2, 1.0))[:k])
        b.box(0, 0, z, w, w, h + (0.6 if k == 0 else 0.0), 'rammed')
        for i in range(int(w * 1.2)):                            # eroded edges
            a = rng.uniform(0, 2 * math.pi)
            b.box(math.cos(a) * w / 2, math.sin(a) * w / 2, z + h - 0.3, rng.uniform(0.6, 1.4), rng.uniform(0.6, 1.4), 0.5, 'rammed')
    z = 2.8
    b.cyl(0, 0, z, 3.0, 2.9, 1.8, 'rammed', 18)
    z += 1.8
    n = 7
    for k in range(n):                                          # dome rings, the last ones broken
        a0, a1 = k / n * math.pi / 2, (k + 1) / n * math.pi / 2
        r0, r1 = 3.0 * math.cos(a0), 3.0 * math.cos(a1)
        if k >= 5:
            for i in range(18):
                if rng.random() < 0.55:
                    continue
                ang = i / 18 * 2 * math.pi
                b.box(math.cos(ang) * r0 * 0.85, math.sin(ang) * r0 * 0.85, z + 3.0 * math.sin(a0), 1.0, 1.0, rng.uniform(0.3, 0.9), 'rammed')
            continue
        b.cyl(0, 0, z + 3.0 * math.sin(a0), r0, r1, 3.0 * (math.sin(a1) - math.sin(a0)), 'rammed', 18)
    for i in range(3):                                          # a niche on each side
        with b.at(0, 0, 2.9, i * math.pi / 2 + math.pi / 4):
            b.box(0, -2.95, 0.2, 0.9, 0.12, 1.3, 'black')
    for i in range(9):
        lump(b, rng.uniform(-6.5, 6.5), rng.choice((-6.2, 6.2)) + rng.uniform(-0.6, 0.6), -0.1, rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.6), rng.uniform(0.3, 0.7), 'rammed', 6, rng)
    b.collider(0, 0, -0.6, 11.0, 11.0, 2.0)
    b.collider(0, 0, 1.4, 7.2, 7.2, 2.0)
    b.collider(0, 0, 2.8, 6.0, 6.0, 6.0)


def column_broken(b):
    """A fluted sandstone column on its plinth, snapped off at an angle."""
    b.box(0, 0, -0.5, 1.6, 1.6, 0.9, 'sandstone')
    b.box(0, 0, 0.4, 1.3, 1.3, 0.25, 'sandstone')
    n = 12
    r = 0.52
    h0, h1 = 3.6, 4.6
    for i in range(n):
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        z0 = h0 + (h1 - h0) * (0.5 + 0.5 * math.cos(a0))
        z1 = h0 + (h1 - h0) * (0.5 + 0.5 * math.cos(a1))
        p = [(math.cos(a0) * r, math.sin(a0) * r, 0.65), (math.cos(a1) * r, math.sin(a1) * r, 0.65),
             (math.cos(a1) * r * 0.94, math.sin(a1) * r * 0.94, z1), (math.cos(a0) * r * 0.94, math.sin(a0) * r * 0.94, z0)]
        b.face(p, 'sandstone')
    b.face([(math.cos(i / n * 2 * math.pi) * r * 0.94, math.sin(i / n * 2 * math.pi) * r * 0.94,
             h0 + (h1 - h0) * (0.5 + 0.5 * math.cos(i / n * 2 * math.pi))) for i in range(n)], 'sandstone')
    for i in range(0, n, 2):                                       # flutes
        a = i / n * 2 * math.pi
        b.box(math.cos(a) * r * 0.97, math.sin(a) * r * 0.97, 0.7, 0.07, 0.07, h0 - 0.2, 'sandstone')
    rng = random.Random(40)
    for i in range(4):
        lump(b, rng.uniform(0.9, 2.0), rng.uniform(-1.2, 1.2), -0.1, 0.3, 0.25, 0.3, 'sandstone', 6, rng)
    b.collider(0, 0, -0.5, 1.6, 1.6, 4.8)


def column_fallen(b):
    """A column lying in pieces beside its stump."""
    b.box(0, 0, -0.5, 1.6, 1.6, 0.9, 'sandstone')
    b.cyl(0, 0, 0.4, 0.52, 0.5, 1.1, 'sandstone', 12)
    for k, (x, rz) in enumerate(((1.9, 0.08), (3.4, -0.1), (4.9, 0.2))):
        with tilt(b, x, 0.3 * k, 0.48, rz, 0, math.pi / 2):
            b.cyl(0, 0, -0.65, 0.5, 0.5, 1.3, 'sandstone', 12)
    with tilt(b, 6.2, 0.9, 0.35, 0.5, 0, 0):                        # the capital
        b.box(0, 0, 0, 1.2, 1.2, 0.45, 'sandstone')
        b.box(0, 0, 0.45, 1.5, 0.7, 0.25, 'sandstone')
    b.collider(0, 0, -0.5, 1.6, 1.6, 1.9)
    b.collider(3.6, 0.5, 0, 5.4, 1.2, 1.0)


def palm(b):
    """A date palm: a ringed, gently curving trunk, a crown of drooping fronds
    and hanging dates."""
    rng = random.Random(50)
    segs = 10
    H = 7.5
    pts = []
    for k in range(segs + 1):
        t = k / segs
        pts.append((0.6 * t * t, 0.2 * t * t, H * t))
    for k in range(segs):
        (x0, y0, z0), (x1, y1, z1) = pts[k], pts[k + 1]
        r0 = 0.28 - 0.08 * k / segs
        r1 = 0.28 - 0.08 * (k + 1) / segs
        b.cyl(x0, y0, z0, r0 + 0.04, r1, z1 - z0, 'palmbark', 8)
    tx, ty, tz = pts[-1]
    for i in range(11):
        a = i / 11 * 2 * math.pi + rng.uniform(-0.15, 0.15)
        L = rng.uniform(3.0, 3.8)
        droop = rng.uniform(0.6, 1.2)
        d = (math.cos(a), math.sin(a))
        side = (-d[1], d[0])
        spine = []
        for k in range(6):
            t = k / 5
            spine.append((tx + d[0] * L * t, ty + d[1] * L * t, tz + 0.4 + 0.9 * t - droop * 2.2 * t * t))
        for k in range(5):
            p0, p1 = spine[k], spine[k + 1]
            w0 = 0.65 * math.sin(math.pi * (k / 5) * 0.9 + 0.15)
            w1 = 0.65 * math.sin(math.pi * ((k + 1) / 5) * 0.9 + 0.15)
            q = [(p0[0] - side[0] * w0, p0[1] - side[1] * w0, p0[2] - 0.15), (p1[0] - side[0] * w1, p1[1] - side[1] * w1, p1[2] - 0.15),
                 p1, p0]
            r = [p0, p1, (p1[0] + side[0] * w1, p1[1] + side[1] * w1, p1[2] - 0.15), (p0[0] + side[0] * w0, p0[1] + side[1] * w0, p0[2] - 0.15)]
            for poly in (q, r):
                b.face(poly, 'palmleaf')
                b.face(poly[::-1], 'palmleaf')
        arc(b, spine, 0.025, 'palmbark')
    for i in range(4):                                         # date clusters
        a = i / 4 * 2 * math.pi + 0.4
        b.cyl(tx + math.cos(a) * 0.35, ty + math.sin(a) * 0.35, tz - 0.9, 0.2, 0.12, 0.7, 'date', 6)
    b.collider(0, 0, 0, 0.6, 0.6, 4.0)


def oasis_well(b):
    """A stone well-head with a sweep (a counterweighted pole) and troughs."""
    b.cyl(0, 0, -0.2, 1.0, 1.0, 1.0, 'sandstone', 14)
    b.cyl(0, 0, 0.75, 0.75, 0.75, 0.06, 'water', 14)
    b.cyl(2.2, 0, -0.2, 0.14, 0.14, 2.6, 'darkwood', 6)
    beam(b, (4.2, 0, 1.6), (-0.4, 0, 3.6), 0.07, 0.07, 'darkwood')
    lump(b, 4.4, 0, 1.0, 0.35, 0.3, 0.5, 'granite', 6)
    beam(b, (-0.3, 0, 3.6), (-0.3, 0, 1.2), 0.012, 0.012, 'leather')
    b.cyl(-0.3, 0, 0.95, 0.2, 0.22, 0.3, 'darkwood', 8)
    for s in (-1, 1):
        with b.at(0, s * 2.0, 0, 0):
            b.box(0, 0, -0.2, 2.4, 0.7, 0.6, 'sandstone')
            b.box(0, 0, 0.32, 2.1, 0.45, 0.05, 'water')
    b.collider(0, 0, -0.2, 2.0, 2.0, 1.1)
    b.collider(0, 2.0, -0.2, 2.4, 0.7, 0.6)
    b.collider(0, -2.0, -0.2, 2.4, 0.7, 0.6)


# ------------------------------------------------------------------ road furniture
def beacon_tower(b):
    """A Han-style beacon: a tapering rammed-earth tower with a parapet, a
    ramp of steps, a fire basket and a stacked woodpile."""
    n = 8
    H = 10.0
    for k in range(n):
        t = k / n
        w = 6.0 - t * 1.8
        b.box(0, 0, -0.6 + (H + 0.6) * t, w, w, (H + 0.6) / n + 0.02, 'rammed')
        b.box(0, 0, -0.6 + (H + 0.6) * t, w + 0.06, w + 0.06, 0.08, 'darkwood')    # timber lacing courses
    w = 4.2
    for i in range(4):                                          # parapet with crenels
        with b.at(0, 0, H, i * math.pi / 2):
            for k in range(4):
                b.box(-w / 2 + 0.45 + k * (w - 0.9) / 3, -w / 2 + 0.25, 0, 0.7, 0.5, 1.1, 'rammed')
            b.box(0, -w / 2 + 0.25, 0, w, 0.5, 0.5, 'rammed')
    b.cyl(0, 0, H, 0.6, 0.85, 0.9, 'iron', 10)                  # fire basket
    b.cyl(0, 0, H + 0.85, 0.7, 0.7, 0.12, 'ash', 10)
    for i in range(12):                                         # a ramp of steps up one side
        b.box(3.6, 3.0 - i * 0.55, -0.6, 1.3, 0.56, 0.6 + i * 0.85, 'rammed')
    for i in range(5):                                          # the reed bundles for the signal fires
        with tilt(b, -3.6 - (i % 2) * 0.6, -1.6 + i * 0.8, 0.5, 0, 0, math.pi / 2):
            b.cyl(0, 0, -1.0, 0.35, 0.35, 2.0, 'thatch', 8)
    b.collider(0, 0, -0.6, 6.0, 6.0, H + 1.6)
    b.collider(3.6, -0.0, -0.6, 1.3, 6.6, 4.0)


def milestone(b):
    """A carved stone waymark on a plinth."""
    b.box(0, 0, -0.4, 1.0, 0.7, 0.6, 'granite')
    b.box(0, 0, 0.2, 0.55, 0.28, 1.3, 'granite')
    b.box(0, 0, 1.5, 0.62, 0.34, 0.12, 'granite')
    b.cyl(0, 0, 1.62, 0.24, 0.06, 0.32, 'granite', 8)
    for z in (0.5, 0.8, 1.1):
        b.box(0, -0.145, z, 0.3, 0.02, 0.12, 'black')
    b.box(0, -0.145, 1.3, 0.36, 0.02, 0.06, 'red')
    b.collider(0, 0, -0.4, 0.8, 0.5, 1.9)


def signpost(b):
    """A post with three painted arrow boards."""
    b.cyl(0, 0, -0.3, 0.1, 0.09, 3.2, 'darkwood', 6)
    b.cyl(0, 0, 2.9, 0.16, 0.0, 0.3, 'darkwood', 6)
    for k, (z, rz) in enumerate(((2.5, 0.0), (2.0, 2.0), (1.5, 4.0))):
        with b.at(0, 0, z, rz):
            b.box(0.75, 0, 0, 1.3, 0.06, 0.3, 'planks')
            b.face([(1.4, -0.031, 0.0), (1.4, -0.031, 0.3), (1.65, -0.031, 0.15)], 'planks')
            b.face([(1.4, 0.031, 0.3), (1.4, 0.031, 0.0), (1.65, 0.031, 0.15)], 'planks')
            b.box(0.7, -0.032, 0.1, 0.8, 0.01, 0.1, 'red')
    lump(b, 0, 0, -0.2, 0.45, 0.4, 0.3, 'granite', 6)
    b.collider(0, 0, -0.3, 0.3, 0.3, 3.0)


def waystation(b):
    """A walled roadside post-house: a gate, a stable lean-to and a well in a
    rammed-earth enclosure (the inn itself is placed beside it)."""
    W, D = 22.0, 16.0
    for (x0, y0, x1, y1) in ((-W / 2, D / 2, W / 2, D / 2), (-W / 2, -D / 2, -W / 2, D / 2), (W / 2, -D / 2, W / 2, D / 2),
                             (-W / 2, -D / 2, -2.6, -D / 2), (2.6, -D / 2, W / 2, -D / 2)):
        A._wall_run(b, x0, y0, x1, y1, 2.8)
    for s in (-1, 1):                                           # gate posts and a tiled gate roof
        b.box(s * 2.6, -D / 2, -0.5, 0.8, 1.2, 4.2, 'rammed')
    roof(b, 6.0, 1.6, 3.7, 0.9, 'roofgrey', over=0.6, lift=0.3, ornaments=False, thick=0.15)
    b.box(0, -D / 2 - 0.7, 3.0, 2.0, 0.1, 0.6, 'black')
    b.box(0, -D / 2 - 0.75, 3.05, 1.8, 0.1, 0.5, 'gold')
    # stable along the back wall
    with b.at(-2.0, D / 2 - 2.2, 0):
        for x in (-6.0, -2.0, 2.0, 6.0):
            b.cyl(x, -1.6, 0, 0.12, 0.12, 2.6, 'darkwood', 6)
        with tilt(b, 0, -0.2, 2.9, 0, -0.22, 0):
            b.box(0, 0, 0, 13.0, 4.0, 0.12, 'planks')
        b.box(0, -0.6, 0, 11.0, 0.5, 0.6, 'planks')             # trough
        b.box(0, -0.6, 0.55, 10.8, 0.4, 0.04, 'thatch')
        for x in (-4.5, 4.5):
            b.cyl(x, 0.6, 0, 0.6, 0.5, 1.1, 'thatch', 10)
    b.cyl(6.0, 1.0, -0.2, 0.9, 0.9, 0.9, 'granite', 12)        # well
    b.cyl(6.0, 1.0, 0.68, 0.7, 0.7, 0.04, 'water', 12)
    b.collider(6.0, 1.0, -0.2, 1.8, 1.8, 1.0)
    b.collider(-2.0, D / 2 - 2.8, 0, 11.0, 0.6, 0.8)
    for s in (-1, 1):
        b.collider(s * 2.6, -D / 2, -0.5, 0.8, 1.2, 4.2)


# ------------------------------------------------------------------ mountain shrine
def shrine_ruin(b):
    """A ruined mountain shrine: its stone terrace and steps, red columns (some
    snapped), the back wall, and the roof slumped onto one side."""
    W, D, P = 12.0, 9.0, 1.2
    platform(b, W + 3, D + 3, P)
    hs = [4.6, 4.6, 2.1, 4.6, 1.2, 4.6, 3.1, 4.6]
    k = 0
    for s in (-1, 1):
        for i in range(4):
            x = -W / 2 + W * i / 3
            h = hs[k]
            k += 1
            b.cyl(x, s * D / 2, P, 0.32, 0.3, h, 'lacquer', 10)
            b.cyl(x, s * D / 2, P - 0.01, 0.46, 0.42, 0.3, 'granite', 10)
    b.box(0, D / 2 - 0.2, P, W - 0.6, 0.4, 4.2, 'plaster', top=True)
    b.box(-W / 2 + 0.2, 1.2, P, 0.4, D - 2.4, 4.2, 'plaster')
    b.box(W / 2 - 0.2, 2.4, P, 0.4, D - 4.8, 2.6, 'plaster')
    with tilt(b, -1.6, 0.4, P + 2.2, 0.05, 0.22, -0.42):         # the slumped roof
        roof(b, W - 1.0, D - 1.0, 0.0, 2.0, 'rooftiles', over=1.4, lift=0.6, ornaments=False)
    b.box(0, D / 2 - 0.6, P, 1.6, 1.0, 1.2, 'granite')          # the altar with an offering bowl
    b.cyl(0, D / 2 - 0.6, P + 1.2, 0.3, 0.38, 0.2, 'gold', 10)
    rng = random.Random(60)
    for i in range(10):
        lump(b, rng.uniform(2, 7), rng.uniform(-6, -3), P - 0.1 if rng.random() < 0.4 else -0.1, rng.uniform(0.25, 0.5), 0.3, 0.3, 'rooftiles', 5, rng)
    b.collider(0, D / 2 - 0.2, P, W, 0.6, 4.2)
    b.collider(-W / 2 + 0.2, 1.2, P, 0.6, D - 2.4, 4.2)


def pagoda_ruin(b):
    """A five-storey pagoda with its top storeys fallen and a tree in the gap."""
    platform(b, 11, 11, 1.0)
    z = 1.0
    w = 6.8
    rng = random.Random(61)
    for k in range(3):
        h = 3.4 if k == 0 else 2.7
        b.box(0, 0, z, w, w, h, 'plaster', top=False)
        for s in range(4):
            with b.at(0, 0, z, s * math.pi / 2):
                b.box(0, -w / 2 - 0.02, 0.2 if k == 0 else 0.8, 1.2, 0.1, 2.2 if k == 0 else 1.2, 'black')
                for c in (-1, 1):
                    b.box(c * w / 2, -w / 2, 0, 0.32, 0.32, h, 'lacquer')
        if k < 2:
            roof(b, w, w, z + h + 0.15, 0.9, 'rooftiles', over=1.3, lift=0.6, ornaments=False)
        z += h + 0.7
        w *= 0.86
    b.box(0, 0, z - 0.7, w, w, 0.9, 'plaster', top=False)
    for i in range(9):                                        # the broken top storey
        a = rng.uniform(0, 2 * math.pi)
        b.box(math.cos(a) * w * 0.4, math.sin(a) * w * 0.4, z - 0.7, rng.uniform(0.6, 1.3), rng.uniform(0.4, 0.9), rng.uniform(0.3, 1.1), 'wallstone')
    with tilt(b, 4.6, -3.2, 0.2, 0.7, 0.3, 0.2):                # a fallen eave on the ground
        roof(b, 4.5, 1.8, 0.0, 0.5, 'rooftiles', over=0.6, lift=0.3, ornaments=False)
    b.collider(0, 0, 1.0, 6.8, 6.8, z)


def stone_lantern(b):
    """A mountain path's stone lantern."""
    b.box(0, 0, -0.3, 0.9, 0.9, 0.5, 'granite')
    b.cyl(0, 0, 0.2, 0.18, 0.15, 1.0, 'granite', 8)
    b.box(0, 0, 1.2, 0.7, 0.7, 0.15, 'granite')
    b.box(0, 0, 1.35, 0.5, 0.5, 0.45, 'granite')
    b.box(0, -0.26, 1.45, 0.24, 0.04, 0.26, 'paper')
    b.box(0, 0.26, 1.45, 0.24, 0.04, 0.26, 'paper')
    b.cyl(0, 0, 1.8, 0.6, 0.1, 0.45, 'granite', 4)
    b.cyl(0, 0, 2.25, 0.08, 0.04, 0.18, 'granite', 6)
    b.collider(0, 0, -0.3, 0.8, 0.8, 2.4)


def hut(b):
    """A woodcutter's hut of stacked logs with a plank roof and a stone chimney."""
    W, D, H = 5.6, 4.4, 2.4
    for k in range(9):
        z = k * H / 9
        for s in (-1, 1):
            beam(b, (-W / 2 - 0.3, s * D / 2, z + 0.13), (W / 2 + 0.3, s * D / 2, z + 0.13), 0.14, 0.14, 'darkwood')
            beam(b, (s * W / 2, -D / 2 - 0.3, z + 0.13 + 0.12), (s * W / 2, D / 2 + 0.3, z + 0.13 + 0.12), 0.14, 0.14, 'darkwood')
    b.box(0, 0, 0, W - 0.1, D - 0.1, H, 'planks')
    b.box(0.8, -D / 2 - 0.12, 0, 1.0, 0.06, 1.9, 'black')
    b.box(-1.4, -D / 2 - 0.12, 1.0, 0.8, 0.06, 0.6, 'black')
    for s in (-1, 1):                                        # gables and roof
        b.face([(-W / 2, s * D / 2, H), (W / 2, s * D / 2, H), (0, s * D / 2, H + 1.6)][::s], 'planks')
        with tilt(b, s * W / 4, 0, H + 0.85, 0, 0, s * -0.52):
            b.box(0, 0, 0, W / 2 + 1.0, D + 1.2, 0.12, 'planks')
    b.box(W / 2 + 0.4, 1.0, 0, 0.9, 0.9, H + 2.2, 'wallstone')
    b.collider(0, 0, 0, W + 0.6, D + 0.6, H + 1.6)


def log_pile(b):
    """Stacked logs under a little roof, a chopping block with an axe."""
    for row in range(4):
        n = 6 - row
        for i in range(n):
            y = -n * 0.17 + i * 0.34 + 0.17
            with tilt(b, 0, y, 0.17 + row * 0.3, 0, 0, math.pi / 2):
                b.cyl(0, 0, -1.4, 0.17, 0.17, 2.8, 'darkwood', 8)
    for x in (-1.3, 1.3):
        b.box(x, 0, 0, 0.12, 2.4, 0.12, 'darkwood')
    b.cyl(2.3, 0.4, 0, 0.35, 0.35, 0.6, 'darkwood', 10)
    with tilt(b, 2.3, 0.4, 0.6, 0.6, 0.5, 0):
        b.cyl(0, 0, 0, 0.03, 0.03, 0.8, 'darkwood', 5)
        b.box(0, 0.06, 0.7, 0.04, 0.25, 0.14, 'steel')
    b.collider(0, 0, 0, 2.8, 2.2, 1.3)


# ------------------------------------------------------------------ river village
def watermill(b):
    """A timber mill house on stone footings with an undershot wheel."""
    W, D, H = 6.6, 5.4, 3.0
    b.box(0, 0, -1.2, W + 0.4, D + 0.4, 1.5, 'wallstone')
    b.box(0, 0, 0.3, W, D, H, 'plaster', top=False)
    for s in (-1, 1):
        for i in range(4):
            b.box(-W / 2 + W * i / 3, s * (D / 2 + 0.04), 0.3, 0.24, 0.24, H, 'darkwood')
    b.box(-0.8, -D / 2 - 0.06, 0.3, 1.2, 0.1, 2.2, 'black')
    roof(b, W, D, 0.3 + H + 0.1, 1.9, 'roofgrey', over=0.9, lift=0.35, ornaments=False)
    with tilt(b, W / 2 + 0.9, 0, 1.1, 0, 0, math.pi / 2):        # the wheel
        n = 16
        r = 2.0
        for ring in (-0.5, 0.5):
            for i in range(n):
                a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
                beam(b, (math.cos(a0) * r, math.sin(a0) * r, ring), (math.cos(a1) * r, math.sin(a1) * r, ring), 0.06, 0.06, 'darkwood')
        for i in range(n):
            a = i / n * 2 * math.pi
            beam(b, (math.cos(a) * (r - 0.1), math.sin(a) * (r - 0.1), -0.55), (math.cos(a) * (r - 0.1), math.sin(a) * (r - 0.1), 0.55), 0.04, 0.25, 'planks')
            if i % 4 == 0:
                beam(b, (0, 0, 0), (math.cos(a) * r, math.sin(a) * r, 0), 0.05, 0.05, 'darkwood')
        b.cyl(0, 0, -0.9, 0.15, 0.15, 1.8, 'iron', 8)
    b.collider(0, 0, -1.2, W + 0.4, D + 0.4, H + 3.4)


def pier(b):
    """A plank jetty on posts, running out along -y."""
    L, Wd = 14.0, 2.6
    b.box(0, -L / 2, 0.0, Wd, L, 0.16, 'planks')
    for k in range(6):
        y = -k * L / 5
        for s in (-1, 1):
            b.cyl(s * (Wd / 2 - 0.1), y, -3.0, 0.13, 0.13, 3.5, 'darkwood', 6)
    for s in (-1, 1):
        b.box(s * (Wd / 2 + 0.05), -L / 2, -0.25, 0.15, L, 0.25, 'darkwood')
    b.cyl(Wd / 2 - 0.2, -L + 0.4, 0.16, 0.12, 0.12, 0.7, 'darkwood', 6)
    b.collider(0, -L / 2, -0.4, Wd, L, 0.56)


def boat(b):
    """A river sampan: a plank hull and a woven bamboo canopy."""
    L, W = 6.4, 1.6
    pts = []
    for k in range(9):
        t = k / 8
        y = -L / 2 + L * t
        w = W / 2 * math.sin(math.pi * (0.1 + 0.8 * t)) ** 0.6
        z = 0.15 * (2 * t - 1) ** 2 * 3
        pts.append((y, w, z))
    for k in range(8):
        (y0, w0, z0), (y1, w1, z1) = pts[k], pts[k + 1]
        for s in (-1, 1):
            b.face([(s * w0, y0, z0 + 0.65), (s * w1, y1, z1 + 0.65), (s * w1 * 0.55, y1, z1), (s * w0 * 0.55, y0, z0)][::s], 'darkwood')
        b.face([(-w0 * 0.55, y0, z0), (w0 * 0.55, y0, z0), (w1 * 0.55, y1, z1), (-w1 * 0.55, y1, z1)][::-1], 'darkwood')
        b.face([(-w0, y0, z0 + 0.4), (w0, y0, z0 + 0.4), (w1, y1, z1 + 0.4), (-w1, y1, z1 + 0.4)], 'planks')
    n = 8
    for i in range(n):                                         # canopy
        a0, a1 = i / n * math.pi, (i + 1) / n * math.pi
        p = [(math.cos(a0) * 0.75, -0.9, 0.55 + math.sin(a0) * 0.85), (math.cos(a1) * 0.75, -0.9, 0.55 + math.sin(a1) * 0.85),
             (math.cos(a1) * 0.75, 1.1, 0.55 + math.sin(a1) * 0.85), (math.cos(a0) * 0.75, 1.1, 0.55 + math.sin(a0) * 0.85)]
        b.face(p, 'thatch')
        b.face(p[::-1], 'thatch')
    beam(b, (0, 2.6, 0.9), (0.2, 5.2, 0.4), 0.03, 0.03, 'darkwood')   # the sculling oar


def field(b):
    """A 16 x 11 m plot of ridged earth with rows of young millet."""
    W, D = 16.0, 11.0
    rows = 12
    b.box(0, 0, -0.3, W, D, 0.32, 'dryground')
    for r in range(rows):
        y = -D / 2 + (r + 0.5) * D / rows
        b.box(0, y, 0.0, W - 0.6, 0.38, 0.14, 'dryground')
        n = int(W / 0.7)
        for i in range(n):
            x = -W / 2 + 0.5 + i * (W - 1.0) / (n - 1)
            h = 0.35 + 0.18 * math.sin(i * 1.7 + r * 0.9)
            b.cyl(x, y, 0.12, 0.17, 0.04, h, 'crop', 5)
    for x in (-W / 2, W / 2):                                   # low earth banks
        b.box(x, 0, -0.3, 0.6, D, 0.5, 'dryground')


def field_wheat(b):
    """A plot of ripe wheat, partly reaped, with sheaves stooked in the stubble."""
    W, D = 16.0, 11.0
    b.box(0, 0, -0.3, W, D, 0.32, 'dryground')
    rows = 13
    rng = random.Random(77)
    for r in range(rows):
        y = -D / 2 + (r + 0.5) * D / rows
        b.box(0, y, 0.0, W - 0.6, 0.4, 0.1, 'dryground')
        end = W / 2 - 0.5 if r < 8 else -1.5
        x = -W / 2 + 0.5
        while x < end:
            h = rng.uniform(0.8, 1.05)
            b.cyl(x, y + rng.uniform(-0.08, 0.08), 0.05, 0.07, 0.2, h * rng.uniform(0.85, 1.1), 'wheat', 5)
            x += rng.uniform(0.42, 0.55)
    for (x, y) in ((1.5, 3.6), (4.0, 4.4), (6.0, 3.2)):           # stooks in the stubble
        for i in range(6):
            a = i / 6 * 2 * math.pi
            with tilt(b, x + math.cos(a) * 0.2, y + math.sin(a) * 0.2, 0, a, 0.22, 0):
                b.cyl(0, 0, 0, 0.17, 0.11, 1.15, 'wheat', 6)
    for x in (-W / 2, W / 2):
        b.box(x, 0, -0.3, 0.6, D, 0.5, 'dryground')


def fence(b):
    """A 6 m split-rail fence."""
    for x in (-3.0, 0.0, 3.0):
        b.cyl(x, 0, -0.3, 0.08, 0.07, 1.5, 'darkwood', 6)
    for z in (0.45, 0.95):
        beam(b, (-3.1, 0, z), (3.1, 0, z + 0.04), 0.05, 0.04, 'darkwood')
    b.collider(0, 0, -0.3, 6.2, 0.25, 1.4)


def haystack(b):
    """A domed haystack on a pole."""
    for k in range(5):
        a0, a1 = k / 5 * math.pi / 2, (k + 1) / 5 * math.pi / 2
        b.cyl(0, 0, 2.4 * math.sin(a0), 1.6 * math.cos(a0) + 0.1, 1.6 * math.cos(a1) + 0.1, 2.4 * (math.sin(a1) - math.sin(a0)), 'thatch', 12)
    b.cyl(0, 0, 2.3, 0.06, 0.04, 1.0, 'darkwood', 5)
    b.collider(0, 0, 0, 2.8, 2.8, 2.5)


# ------------------------------------------------------------------ boss arenas
def standing_stone(b):
    """A tall rough monolith of dark stone, leaning a little."""
    rng = random.Random(70)
    with tilt(b, 0, 0, -0.6, 0, 0.05, 0.04):
        lump(b, 0, 0, 0, 1.0, 0.65, 5.4, 'granite', 9, rng, taper=0.6, jag=0.16, rings=4)
    b.collider(0, 0, -0.6, 1.8, 1.2, 5.6)


def standing_stone_lintel(b):
    """Two uprights carrying a lintel stone (a trilithon)."""
    rng = random.Random(71)
    for s in (-1, 1):
        lump(b, s * 1.6, 0, -0.6, 0.85, 0.6, 5.0, 'granite', 8, rng, taper=0.75, jag=0.12, rings=4)
    lump(b, 0, 0, 4.2, 3.0, 0.7, 0.9, 'granite', 10, rng, taper=0.85, jag=0.08, rings=2)
    for s in (-1, 1):
        b.collider(s * 1.6, 0, -0.6, 1.5, 1.2, 4.8)


def moon_altar(b):
    """A low round dais of three stone rings with an altar block that carries a
    silver crescent moon."""
    for k, (r, h) in enumerate(((5.6, 0.18), (4.4, 0.36), (3.2, 0.52))):
        solid_cyl(b, 0, 0, -0.5, r, r, h + 0.5, 'granite', 32)
    for i in range(12):                                        # rune stones round the rim
        a = i / 12 * 2 * math.pi
        b.box(math.cos(a) * 5.0, math.sin(a) * 5.0, 0.18, 0.35, 0.35, 0.08, 'moon')
    b.box(0, 0, 0.5, 1.6, 1.0, 1.0, 'granite')
    b.box(0, 0, 1.5, 1.9, 1.3, 0.18, 'granite')
    pts = []
    for i in range(13):                                        # a crescent of two arcs
        a = math.pi * 0.1 + i / 12 * math.pi * 1.8
        pts.append((math.cos(a) * 0.9, 0, 2.6 + math.sin(a) * 0.9))
    arc(b, pts, 0.09, 'silver')
    pts2 = []
    for i in range(9):
        a = math.pi * 0.3 + i / 8 * math.pi * 1.4
        pts2.append((math.cos(a) * 0.62 + 0.2, 0, 2.6 + math.sin(a) * 0.62))
    arc(b, pts2, 0.06, 'silver')
    b.cyl(0, 0, 1.68, 0.12, 0.12, 0.3, 'silver', 6)
    b.collider(0, 0, 0.0, 1.9, 1.3, 2.4)


def ribcage(b):
    """The bleached ribcage of a giant beast: a spine and curved ribs."""
    rng = random.Random(80)
    spine = [(0, -4.0 + k * 0.8, 1.6 + 0.6 * math.sin(k / 10 * math.pi) - (0.0 if k < 9 else 0.4)) for k in range(11)]
    arc(b, spine, 0.16, 'bone')
    for k, (x, y, z) in enumerate(spine):
        b.cyl(x, y, z - 0.1, 0.24, 0.2, 0.25, 'bone', 6)
    for k in range(1, 9):
        y0 = spine[k][1]
        z0 = spine[k][2]
        L = 2.6 * math.sin(k / 9 * math.pi) + 0.9
        for s in (-1, 1):
            if k == 6 and s > 0:                       # one rib broken off
                pts = [(0, y0, z0)] + [(s * L * math.sin(t / 3 * 1.2), y0 + 0.25 * t, z0 + L * 0.3 * math.cos(t / 3 * 1.4) - 0.1 * t) for t in range(1, 3)]
                arc(b, pts, 0.07, 'bone')
                with tilt(b, s * (L + 0.4), y0 + 0.4, 0.05, rng.uniform(0, 1), 0, math.pi / 2):
                    b.cyl(0, 0, -0.9, 0.07, 0.06, 1.8, 'bone', 5)
                continue
            pts = []
            for t in range(7):
                a = t / 6 * 2.2
                pts.append((s * L * math.sin(a * 0.8), y0 + 0.3 * t / 6, z0 + L * 0.55 * math.cos(a) - 0.25 * t))
            arc(b, pts, 0.08, 'bone')
    for i in range(6):
        with tilt(b, rng.uniform(-3, 3), rng.uniform(-5, 5), 0.06, rng.uniform(0, 6), 0, math.pi / 2):
            b.cyl(0, 0, -0.5, 0.07, 0.06, 1.0, 'bone', 5)


def skull_tusk(b):
    """The skull of a monstrous boar, half sunk in the earth, its tusks curling
    up from the jaw."""
    rng = random.Random(81)
    with tilt(b, 0, 0.3, -0.5, 0, -math.pi / 2 + 0.15, 0):           # the cranium, lying along -y
        lump(b, 0, 0, 0, 1.2, 1.0, 3.6, 'bone', 10, rng, taper=0.45, jag=0.06, rings=4)
    b.box(0, 0.9, 0.9, 1.4, 1.2, 0.35, 'bone')                         # brow ridge
    for s in (-1, 1):
        with tilt(b, s * 0.68, -0.4, 0.55, 0, math.pi / 2, 0):
            b.cyl(0, 0, -0.1, 0.27, 0.27, 0.2, 'black', 8)               # eye sockets
        b.box(s * 0.25, -3.0, 0.0, 0.22, 0.05, 0.3, 'black')            # nostrils
        pts = []
        for t in range(10):
            a = t / 9
            pts.append((s * (0.55 + 1.0 * math.sin(a * 1.7)), -2.2 - 1.0 * math.sin(a * 1.5), -0.2 + 2.2 * a ** 1.2))
        for i in range(len(pts) - 1):
            w = 0.24 * (1 - i / 10) + 0.04
            beam(b, pts[i], pts[i + 1], w, w, 'bone')
    for i in range(5):
        with tilt(b, rng.uniform(-2.5, 2.5), rng.uniform(1, 3.5), 0.06, rng.uniform(0, 6), 0, math.pi / 2):
            b.cyl(0, 0, -0.6, 0.09, 0.08, 1.2, 'bone', 5)
    b.collider(0, -0.8, -0.4, 2.4, 4.4, 1.8)


def bones(b):
    """A litter of bones and small skulls."""
    rng = random.Random(90)
    for i in range(18):
        with tilt(b, rng.uniform(-3, 3), rng.uniform(-3, 3), 0.05, rng.uniform(0, 6), 0, math.pi / 2):
            L = rng.uniform(0.4, 1.3)
            b.cyl(0, 0, -L / 2, 0.05, 0.04, L, 'bone', 5)
            b.cyl(0, 0, L / 2 - 0.05, 0.08, 0.08, 0.1, 'bone', 5)
    for i in range(4):
        x, y = rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)
        with b.at(x, y, 0, rng.uniform(0, 6)):
            b.box(0, 0, 0, 0.36, 0.5, 0.32, 'bone')
            b.box(0, -0.32, 0, 0.26, 0.2, 0.2, 'bone')
            b.box(0, -0.26, 0.16, 0.3, 0.02, 0.09, 'black')


def web_nest(b):
    """The Matriarch's lair: dead trunks strung with a great web, silk-wrapped
    cocoons hanging from it."""
    rng = random.Random(100)
    trunks = [(-4.2, 0.8, 6.0), (3.8, 1.2, 6.8), (0.4, 3.6, 5.4)]
    for (x, y, h) in trunks:
        with tilt(b, x, y, -0.4, rng.uniform(0, 6), rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)):
            b.cyl(0, 0, 0, 0.36, 0.2, h, 'darkwood', 8)
            for k in range(3):
                a = rng.uniform(0, 2 * math.pi)
                z = h * rng.uniform(0.5, 0.9)
                beam(b, (0, 0, z), (math.cos(a) * 1.6, math.sin(a) * 1.6, z + 1.0), 0.07, 0.07, 'darkwood')
        b.collider(x, y, -0.4, 0.8, 0.8, h)
    # the web: spokes between the trunks and spiral threads
    cx, cy, cz = 0.0, 1.8, 3.6
    spokes = []
    for i in range(12):
        a = i / 12 * 2 * math.pi
        p = (cx + math.cos(a) * 3.6, cy + math.sin(a) * 0.6, cz + math.sin(a) * 2.6)
        spokes.append(p)
        beam(b, (cx, cy, cz), p, 0.015, 0.015, 'web')
    for ring in range(1, 6):
        t = ring / 6
        for i in range(12):
            p0, p1 = spokes[i], spokes[(i + 1) % 12]
            q0 = (cx + (p0[0] - cx) * t, cy + (p0[1] - cy) * t, cz + (p0[2] - cz) * t)
            q1 = (cx + (p1[0] - cx) * t, cy + (p1[1] - cy) * t, cz + (p1[2] - cz) * t)
            beam(b, q0, q1, 0.012, 0.012, 'web')
    for (x, y, h) in trunks:                                    # anchor lines
        beam(b, (cx, cy, cz), (x, y, h * 0.8), 0.015, 0.015, 'web')
    for i in range(5):                                          # cocoons
        a = i / 5 * 2 * math.pi + 0.3
        x, y, z = cx + math.cos(a) * 2.0, cy + math.sin(a) * 0.4, cz + math.sin(a) * 1.5 - 0.5
        beam(b, (x, y, z + 0.9), (x, y, z + 0.4), 0.01, 0.01, 'web')
        for k, (r0, r1) in enumerate(((0.06, 0.24), (0.24, 0.34), (0.34, 0.3), (0.3, 0.12))):
            b.cyl(x, y, z - 0.7 + k * 0.28, r0, r1, 0.28, 'web', 8)


def arena_wall(b):
    """A 40-degree arc of a ruined amphitheatre (radius 30 m): stepped stone
    seating behind a tall outer wall, broken off unevenly."""
    R = 30.0
    rng = random.Random(110)
    n = 10
    span = math.radians(40)
    for i in range(n):
        a0 = -span / 2 + span * i / n
        a1 = -span / 2 + span * (i + 1) / n
        broken = rng.random()
        for k in range(4):                                  # seating tiers
            r0 = R + k * 1.4
            hz = 0.6 + k * 0.7
            if broken < 0.25 and k >= 2:
                continue
            am = (a0 + a1) / 2
            L = r0 * (a1 - a0) + 0.05
            with b.at(math.sin(am) * (r0 + 0.7), -math.cos(am) * (r0 + 0.7), 0, am):
                b.box(0, 0, -0.6, L, 1.4, hz + 0.6, 'sandstone')
        am = (a0 + a1) / 2
        hw = rng.uniform(3.2, 7.5) if broken > 0.25 else rng.uniform(1.0, 2.5)
        L = (R + 6.4) * (a1 - a0) + 0.05
        with b.at(math.sin(am) * (R + 6.4), -math.cos(am) * (R + 6.4), 0, am):
            b.box(0, 0, -0.6, L, 1.2, hw + 0.6, 'sandstone')
            if i % 3 == 1 and hw > 4:
                b.box(0, -0.62, 2.4, 1.2, 0.06, 2.0, 'black')      # arched openings
        if broken < 0.25:
            for j in range(3):
                lump(b, math.sin(am) * (R + rng.uniform(1, 5)), -math.cos(am) * (R + rng.uniform(1, 5)), -0.1, rng.uniform(0.4, 0.9), rng.uniform(0.4, 0.8), rng.uniform(0.4, 0.9), 'sandstone', 6, rng)
    for k in range(3):                                      # colliders along the arc
        am = -span / 2 + span * (k + 0.5) / 3
        with b.at(math.sin(am) * (R + 3.3), -math.cos(am) * (R + 3.3), 0, am):
            b.collider(0, 0, -0.6, (R + 3.3) * span / 3, 7.2, 3.0)


def statue_ruin(b):
    """The fallen colossus statue: a great helmeted head on its side, a hand
    and the broken legs still standing on their plinth."""
    b.box(0, 3.0, -0.5, 7.0, 4.6, 2.0, 'sandstone')                    # plinth
    for s in (-1, 1):                                                  # the legs, snapped at the knee
        b.box(s * 1.4, 3.2, 1.5, 1.6, 2.4, 0.9, 'sandstone')            # feet
        b.box(s * 1.4, 3.4, 2.4, 1.4, 1.4, 2.6 + (0.6 if s > 0 else 0.0), 'sandstone')
    rng = random.Random(121)
    with tilt(b, -2.2, -3.6, 1.7, 0.5, 0, math.pi / 2 - 0.2):            # the head, fallen on its side
        lump(b, 0, 0, -1.9, 1.9, 1.8, 3.9, 'sandstone', 12, rng, taper=0.5, jag=0.04, rings=5)     # helmet dome
        b.box(0, -1.55, -1.7, 2.4, 0.5, 2.0, 'sandstone')                 # face plate
        b.box(0, -1.82, -1.0, 2.0, 0.1, 0.32, 'black')                   # visor slit
        b.box(0, -1.85, -1.75, 0.5, 0.35, 1.2, 'sandstone')               # nose guard
        for k in range(7):                                               # a crest along the crown
            b.box(0, -1.2 + k * 0.45, 1.6 - abs(k - 3) * 0.18, 0.45, 0.42, 0.7, 'sandstone')
        for s in (-1, 1):
            b.box(s * 1.85, 0.1, -1.9, 0.35, 2.4, 2.0, 'sandstone')      # cheek guards
    with b.at(3.4, -3.0, 0, 0.8):                                      # a hand, palm up
        b.box(0, 0, -0.4, 2.2, 2.6, 1.1, 'sandstone')
        for i in range(4):
            with tilt(b, -0.75 + i * 0.5, -1.4, 0.5, 0, -0.6 - i * 0.12, 0):
                b.box(0, -0.6, -0.2, 0.42, 1.4, 0.42, 'sandstone')
        with tilt(b, 1.2, 0.2, 0.4, -0.6, 0, -0.5):
            b.box(0, 0, 0, 0.5, 1.2, 0.5, 'sandstone')
    rng = random.Random(120)
    for i in range(12):
        lump(b, rng.uniform(-6, 6), rng.uniform(-6, 6), -0.1, rng.uniform(0.3, 0.8), rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.8), 'sandstone', 6, rng)
    b.collider(0, 3.0, -0.5, 7.0, 4.6, 5.6)
    b.collider(-2.0, -3.4, -0.4, 4.0, 3.8, 3.6)
    b.collider(3.4, -3.0, -0.4, 2.6, 3.0, 1.4)


# ------------------------------------------------------------------ the heights and the passes
def _frustum(b, cx, cy, z0, w0, w1, h, m):
    """A square block narrowing from w0 at z0 to w1 at z0 + h (open below)."""
    with b.at(cx, cy, 0, math.pi / 4):
        b.cyl(0, 0, z0, w0 / math.sqrt(2), w1 / math.sqrt(2), h, m, 4)


def watchtower_ruin(b):
    """A ruined rammed-earth watchtower for the ridge crests: a tapering
    square tower with timber lacing, one corner fallen in, its broken top
    stepped and gnawed, a doorway high in one side and the slumped earth at
    its foot. The footing runs 8 m below the origin for sharp crests."""
    rng = random.Random(400)
    W0, H0 = 6.6, 5.2                               # the sound lower part
    taper = 0.075                                    # width lost per metre of height
    _frustum(b, 0, 0, -8.0, W0 + 8.0 * taper, W0 - H0 * taper, H0 + 8.0, 'rammed')
    for z in (1.2, 2.9, 4.4):                        # lacing courses of poplar poles
        w = W0 - z * taper + 0.08
        _frustum(b, 0, 0, z, w, w - 0.012, 0.12, 'darkwood')
    # the broken upper part: a 3 x 3 grid of stumps, the fallen corner low
    wt = W0 - H0 * taper
    cell = wt / 3
    tops = {}
    for i in range(3):
        for j in range(3):
            fallen = i == 2 and j == 0 or (i + j == 1 and rng.random() < 0.5)
            hi = rng.uniform(0.2, 0.9) if fallen else rng.uniform(1.6, 3.6) - (0.8 if (i, j) == (1, 1) else 0.0)
            tops[(i, j)] = hi
            x, y = -wt / 2 + cell * (i + 0.5), -wt / 2 + cell * (j + 0.5)
            _frustum(b, x, y, H0 - 0.05, cell + 0.02, cell - hi * taper * 0.66 + 0.02, hi + 0.05, 'rammed')
    # the doorway and beam holes, on the -y face (front)
    b.box(0.8, -(W0 - 3.2 * taper) / 2 - 0.02, 2.6, 1.1, 0.06, 1.8, 'black')
    for k in range(5):
        b.box(-2.2 + k * 1.1, -(W0 - 4.0 * taper) / 2 - 0.02, 3.95, 0.2, 0.06, 0.2, 'black')
    # the slumped earth under the fallen corner and stones about
    for k in range(7):
        a = rng.uniform(-0.6, 0.9)
        r = rng.uniform(3.4, 5.2)
        lump(b, math.cos(a) * r, -math.sin(a) * r * 0.9, -0.4, rng.uniform(0.6, 1.3), rng.uniform(0.5, 1.1), rng.uniform(0.4, 1.0), 'rammed', 7, rng)
    for k in range(3):
        b.box(rng.uniform(-3, 3), rng.uniform(3.3, 4.4), -0.15, rng.uniform(1.2, 2.2), 0.16, 0.16, 'darkwood')   # fallen poles
    b.collider(0, 0, -8.0, W0, W0, H0 + 8.0 + 1.6)


def _rammed_run(b, L, base, top_w, z_bot, heights, m='rammed', reeds=True):
    """A rammed-earth wall along x (centred): a battered section, its top
    broken into steps (one height per column), closed all round."""
    n = len(heights)
    def hw(z):
        return base / 2 - (base - top_w) / 2 * (z - z_bot) / (4.5 - z_bot)
    xs = [-L / 2 + L * i / n for i in range(n + 1)]
    for i in range(n):
        x0, x1, zt = xs[i], xs[i + 1], heights[i]
        w0, w1 = hw(z_bot), hw(zt)
        b.face([(x0, -w0, z_bot), (x1, -w0, z_bot), (x1, -w1, zt), (x0, -w1, zt)], m)      # front
        b.face([(x1, w0, z_bot), (x0, w0, z_bot), (x0, w1, zt), (x1, w1, zt)], m)          # back
        b.face([(x0, -w1, zt), (x1, -w1, zt), (x1, w1, zt), (x0, w1, zt)], m)              # top
        # risers where the next column stands lower (or the end)
        for (xe, other, sgn) in ((x0, heights[i - 1] if i > 0 else z_bot, -1), (x1, heights[i + 1] if i < n - 1 else z_bot, 1)):
            if other >= zt:
                continue
            wa, wb = hw(other), hw(zt)
            q = [(xe, -wa, other), (xe, wa, other), (xe, wb, zt), (xe, -wb, zt)]
            b.face(q if sgn > 0 else q[::-1], m)
    if reeds:                                          # the layers of reeds between the courses
        for z in (0.55, 1.5, 2.45, 3.4):
            for i in range(n):
                if heights[i] > z + 0.15:
                    w = hw(z) + 0.004
                    b.face([(xs[i], -w, z), (xs[i + 1], -w, z), (xs[i + 1], -w, z + 0.09), (xs[i], -w, z + 0.09)], 'thatch')
                    b.face([(xs[i + 1], w, z), (xs[i], w, z), (xs[i], w, z + 0.09), (xs[i + 1], w, z + 0.09)], 'thatch')


def frontier_wall(b):
    """8.6 m of the old frontier wall (placed every 8 m along a ridge, tilted
    with it): rammed earth with reed layers, about 3-4.4 m high, the top
    worn into steps. The footing reaches 4.5 m down for the uneven crest."""
    rng = random.Random(410)
    hs = [rng.uniform(3.0, 4.4) * (0.9 + 0.1 * math.sin(i * 1.3)) for i in range(9)]
    _rammed_run(b, 8.6, 2.8, 1.5, -4.5, hs)
    b.collider(0, 0, -4.5, 8.6, 2.4, 4.5 + 3.0)


def frontier_wall_low(b):
    """A worn-down stretch of the frontier wall: 0.6-2 m of earth, a gap
    gnawed into it, fallen clods at its foot."""
    rng = random.Random(411)
    hs = [rng.uniform(1.1, 2.1) for i in range(9)]
    for i in (4, 5):
        hs[i] = rng.uniform(0.35, 0.6)
    _rammed_run(b, 8.6, 2.8, 1.5, -4.5, hs)
    for k in range(5):
        lump(b, rng.uniform(-3.5, 3.5), rng.choice((-1, 1)) * rng.uniform(1.6, 2.4), -0.3, rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.6), rng.uniform(0.3, 0.6), 'rammed', 6, rng)
    b.collider(-2.6, 0, -4.5, 3.4, 2.4, 4.5 + 1.2)
    b.collider(2.6, 0, -4.5, 3.4, 2.4, 4.5 + 1.2)


def _stone_roof(b, W, D, z, h, m='castle', rng=None):
    """A little roof carved from stone: a corbelled cornice of bracket
    blocks, then a hipped roof whose eaves overhang and lift at the corners,
    a thick fascia, and a ridge with curled ends."""
    o = 0.38                                           # eave overhang
    b.box(0, 0, z - 0.16, W, D, 0.16, m)               # the cornice slab under the eaves
    for s_ in (-1, 1):                                 # bracket blocks under the long eaves
        n = max(2, int(W / 0.42))
        for k in range(n):
            x = -W / 2 + 0.15 + k * (W - 0.3) / (n - 1)
            b.box(x, s_ * (D / 2 + 0.06), z - 0.31, 0.14, 0.12, 0.3, m)
    ex, ey, lift, th = W / 2 + o, D / 2 + o, 0.2, 0.14
    top_c = {(sx, sy): (sx * ex, sy * ey, z + th + lift) for sx in (-1, 1) for sy in (-1, 1)}
    bot_c = {(sx, sy): (sx * (ex - 0.03), sy * (ey - 0.03), z + lift * 0.8) for sx in (-1, 1) for sy in (-1, 1)}
    top_m = {('y', sy): (0, sy * ey, z + th) for sy in (-1, 1)}
    top_m.update({('x', sx): (sx * ex, 0, z + th + lift * 0.4) for sx in (-1, 1)})
    bot_m = {('y', sy): (0, sy * (ey - 0.03), z) for sy in (-1, 1)}
    bot_m.update({('x', sx): (sx * (ex - 0.03), 0, z + lift * 0.3) for sx in (-1, 1)})
    r = {sx: (sx * (W / 2 - 0.2), 0, z + h) for sx in (-1, 1)}
    C = (0.0, 0.0, z + h * 0.25)

    def oface(pts):                                    # wound to face away from C
        n = [0.0, 0.0, 0.0]
        for i in range(len(pts)):
            a_, b_ = pts[i], pts[(i + 1) % len(pts)]
            n[0] += (a_[1] - b_[1]) * (a_[2] + b_[2]); n[1] += (a_[2] - b_[2]) * (a_[0] + b_[0]); n[2] += (a_[0] - b_[0]) * (a_[1] + b_[1])
        cen = [sum(q[k] for q in pts) / len(pts) for k in range(3)]
        b.face(pts if sum(n[k] * (cen[k] - C[k]) for k in range(3)) > 0 else pts[::-1], m)
    # the roof planes (front/back are -y/+y, ends are -x/+x)
    for sy in (-1, 1):
        cA, cB, mm = top_c[(-1, sy)], top_c[(1, sy)], top_m[('y', sy)]
        oface([cA, mm, r[-1]]); oface([mm, cB, r[1]]); oface([mm, r[1], r[-1]])
    for sx in (-1, 1):
        cA, cB, mm = top_c[(sx, -1)], top_c[(sx, 1)], top_m[('x', sx)]
        oface([cA, mm, r[sx]]); oface([mm, cB, r[sx]])
    # the fascia and the soffit, closing the overhang down to the cornice
    ring_t = [top_c[(-1, -1)], top_m[('y', -1)], top_c[(1, -1)], top_m[('x', 1)], top_c[(1, 1)], top_m[('y', 1)], top_c[(-1, 1)], top_m[('x', -1)]]
    ring_b = [bot_c[(-1, -1)], bot_m[('y', -1)], bot_c[(1, -1)], bot_m[('x', 1)], bot_c[(1, 1)], bot_m[('y', 1)], bot_c[(-1, 1)], bot_m[('x', -1)]]
    ring_i = [(-W / 2, -D / 2, z), (0, -D / 2, z), (W / 2, -D / 2, z), (W / 2, 0, z), (W / 2, D / 2, z), (0, D / 2, z), (-W / 2, D / 2, z), (-W / 2, 0, z)]
    for i in range(8):
        j = (i + 1) % 8
        oface([ring_b[i], ring_b[j], ring_t[j], ring_t[i]])
        oface([ring_i[i], ring_i[j], ring_b[j]]); oface([ring_i[i], ring_b[j], ring_b[i]])
    b.box(0, 0, z + h - 0.08, W - 0.35, 0.26, 0.24, m)     # the ridge
    for sx in (-1, 1):                                       # its ends curl up
        b.box(sx * (W / 2 - 0.1), 0, z + h - 0.08, 0.24, 0.32, 0.5, m)


def moss(b, rng, spots, m='moss'):
    """Thin cushions of moss on the tops of stones: (x, y, z_top, rx, ry)."""
    for (x, y, z, rx, ry) in spots:
        lump(b, x, y, z - 0.03, rx, ry, rng.uniform(0.07, 0.12), m, 6, rng, taper=0.75, jag=0.3)


def stone_gate(b):
    """A weathered stone gateway at the foot of a mountain path: three bays
    of square pillars braced by drum stones, moulded lintels, a tablet for
    the path's name and small carved stone roofs, moss in the joints."""
    rng = random.Random(420)
    xs = (-3.7, -1.6, 1.6, 3.7)
    for k, x in enumerate(xs):
        tall = 5.2 if k in (1, 2) else 4.0
        b.box(x, 0, -0.5, 0.9, 1.0, 0.75, 'wallstone')                  # plinth
        b.box(x, 0, 0.25, 0.56, 0.56, 0.2, 'castle')                     # a moulded collar
        b.box(x, 0, 0.45, 0.5, 0.5, tall - 0.47, 'castle')
        if k in (1, 2):
            for s in (-1, 1):                                            # drum stones both ways
                b.box(x, s * 0.75, -0.5, 0.5, 0.9, 1.0, 'wallstone')
                with b.at(x, s * 0.82, 0.95, 0):
                    with tilt(b, 0, 0, 0, 0, 0, math.pi / 2):
                        solid_cyl(b, 0, 0, -0.22, 0.42, 0.42, 0.44, 'castle', 12)
        b.collider(x, 0, -0.5, 0.9, 1.0, tall + 0.5)
    for (x0, x1, z) in ((-1.6, 1.6, 5.2), (-3.7, -1.6, 4.0), (1.6, 3.7, 4.0)):
        cx, L = (x0 + x1) / 2, x1 - x0 + 0.7
        b.box(cx, 0, z - 1.45, L - 0.26, 0.42, 0.36, 'castle')            # lower lintel
        b.box(cx, 0, z - 1.55, L - 0.5, 0.34, 0.1, 'castle')             # its moulding
        b.box(cx, 0, z - 1.09, L - 0.5, 0.3, 0.6, 'castle')              # frieze panel
        b.box(cx, 0, z - 0.49, L - 0.1, 0.48, 0.09, 'castle')            # a step under the upper lintel
        b.box(cx, 0, z - 0.4, L, 0.56, 0.4, 'castle')                    # upper lintel
        with b.at(cx, 0, 0):
            _stone_roof(b, L - 0.25, 0.75, z + 0.16, 0.6)
    b.box(0, -0.16, 4.15, 1.4, 0.04, 0.62, 'black')                      # the name tablet
    for k in range(3):
        b.box(-0.4 + k * 0.4, -0.185, 4.27, 0.22, 0.02, 0.36, 'gold')
    spots = [(x, rng.uniform(-0.2, 0.2), 0.25, 0.36, 0.38) for x in xs]
    for (x0, x1, z) in ((-1.6, 1.6, 5.2), (-3.7, -1.6, 4.0), (1.6, 3.7, 4.0)):
        spots.append(((x0 + x1) / 2 + rng.uniform(-0.6, 0.6), 0.0, z - 1.09, 0.5, 0.14))   # on the lower lintels
    moss(b, rng, spots)
    for k in range(5):                                                   # fallen chips
        lump(b, rng.uniform(-4.5, 4.5), rng.uniform(-1.8, 1.8), -0.1, rng.uniform(0.15, 0.3), rng.uniform(0.15, 0.3), rng.uniform(0.1, 0.25), 'wallstone', 5, rng)


def stele(b):
    """A memorial stele by the path: a tall slab with a carved crown on a
    crouching stone tortoise, the inscription worn dark, moss on the shell."""
    rng = random.Random(430)
    b.box(0, 0, -0.4, 2.0, 2.8, 0.55, 'wallstone')                       # the base slab
    lump(b, 0, 0.1, 0.1, 0.9, 1.25, 0.75, 'castle', 10, rng, taper=0.75, jag=0.06, rings=2)    # the shell
    with tilt(b, 0, -1.3, 0.35, 0, 0.25, 0):
        lump(b, 0, 0, -0.15, 0.3, 0.32, 0.5, 'castle', 8, rng, taper=0.7, jag=0.05)            # the head
    for sx in (-1, 1):
        for sy in (-1, 1):
            lump(b, sx * 0.85, sy * 0.95, 0.1, 0.22, 0.25, 0.35, 'castle', 6, rng, taper=0.8, jag=0.1)
    b.box(0, 0, 0.6, 1.0, 0.34, 2.6, 'castle')                           # the slab
    b.box(0, 0, 3.2, 1.12, 0.42, 0.25, 'castle')                         # its crown
    lump(b, 0, 0, 3.45, 0.55, 0.2, 0.45, 'castle', 8, rng, taper=0.5, jag=0.04)
    for k in range(4):                                                   # columns of characters
        b.box(-0.3 + k * 0.2, -0.18, 0.95, 0.08, 0.02, 1.9, 'black')
    moss(b, rng, [(0.5, 0.7, 0.15, 0.4, 0.5), (-0.7, -0.9, 0.15, 0.3, 0.35), (0.3, 0.0, 3.45, 0.3, 0.12)])
    b.collider(0, 0, -0.4, 2.0, 2.8, 1.3)
    b.collider(0, 0, 0.6, 1.1, 0.45, 3.0)


def wayside_shrine(b):
    """A little stone shrine at a turn of the path: a niche under a carved
    roof, a small gilded figure inside, an offering bowl and incense."""
    b.box(0, 0, -0.3, 1.2, 1.0, 0.75, 'wallstone')
    b.box(0, 0.05, 0.45, 0.95, 0.75, 1.05, 'castle')
    b.box(0, -0.31, 0.55, 0.6, 0.04, 0.8, 'black')                       # the niche
    rng = random.Random(440)
    lump(b, 0, -0.18, 0.55, 0.16, 0.12, 0.5, 'gold', 7, rng, taper=0.45, jag=0.05)
    _stone_roof(b, 0.95, 0.75, 1.66, 0.45)
    moss(b, rng, [(0.35, -0.3, 0.45, 0.18, 0.12), (-0.4, 0.3, 0.45, 0.16, 0.12)])
    b.cyl(0, -0.62, 0.45, 0.13, 0.18, 0.1, 'clay', 8)
    for k in range(3):
        b.cyl(-0.06 + k * 0.06, -0.62, 0.52, 0.008, 0.008, 0.28, 'red', 4)
    b.collider(0, 0, -0.3, 1.2, 1.0, 2.4)


def cliff_temple(b):
    """A small temple clinging to a cliff: a timber deck on long stilts and
    struts over the drop, a stone footing cut into the rock behind (+y), a
    hall with lacquered columns and a hip roof, a little open pavilion on
    the deck's corner, a rail along the edge and steps down at the -x end."""
    W, D = 11.0, 6.5
    rng = random.Random(450)
    # the footing in the rock: a rough terrace behind and under the back half
    b.box(0, D / 2 - 1.2, -9.0, W + 1.0, 3.6, 9.0, 'wallstone')
    b.box(0, -0.6, -0.35, W, D - 1.2, 0.35, 'planks')                  # the deck
    b.box(0, -D / 2 + 0.3, -0.55, W, 0.3, 0.25, 'darkwood')           # its edge beam
    for k in range(6):                                                 # stilts down the cliff and struts back
        x = -W / 2 + 0.5 + k * (W - 1.0) / 5
        b.cyl(x, -D / 2 + 0.45, -14.0, 0.17, 0.15, 13.7, 'darkwood', 6)
        beam(b, (x, -D / 2 + 0.45, -6.5), (x, D / 2 - 3.0, -2.0), 0.09, 0.09, 'darkwood')
        beam(b, (x, -D / 2 + 0.45, -0.6), (x, D / 2 - 3.0, -0.6), 0.1, 0.12, 'darkwood')
    # the rail
    for k in range(12):
        x = -W / 2 + 0.2 + k * (W - 0.4) / 11
        b.box(x, -D / 2 + 0.35, 0, 0.12, 0.12, 1.0, 'lacquer')
    b.box(0, -D / 2 + 0.35, 0.9, W - 0.2, 0.1, 0.1, 'lacquer')
    b.box(0, -D / 2 + 0.35, 0.45, W - 0.2, 0.06, 0.06, 'lacquer')
    # the hall at the back of the deck
    HW, HD = 6.4, 3.6
    with b.at(1.4, D / 2 - HD / 2 - 0.7, 0):
        b.box(0, 0, 0, HW + 0.6, HD + 0.6, 0.35, 'granite')
        for i in range(4):
            for s in (-1, 1):
                b.cyl(-HW / 2 + i * HW / 3, s * HD / 2, 0.35, 0.2, 0.18, 3.1, 'lacquer', 8)
        b.box(0, HD / 2 - 0.1, 0.35, HW, 0.2, 3.1, 'plaster')
        for s in (-1, 1):
            b.box(s * (HW / 2 - 0.1), 0, 0.35, 0.2, HD - 0.4, 3.1, 'plaster')
        A.lattice_wall(b, -HW / 2 + 0.2, HW / 2 - 0.2, -HD / 2 + 0.1, 0.35, 3.1, door=True)
        b.box(0, -HD / 2 - 0.05, 2.9, HW, 0.25, 0.4, 'lacquer')
        roof(b, HW, HD, 3.6, 1.9, 'rooftiles', over=1.1, lift=0.8)
        b.box(0, HD / 2 - 0.7, 0.35, 1.4, 0.8, 1.0, 'granite')          # the altar
        lump(b, 0, HD / 2 - 0.7, 1.35, 0.3, 0.25, 0.9, 'gold', 8, rng, taper=0.45, jag=0.04)
    # the little pavilion on the front corner
    with b.at(-W / 2 + 1.8, -D / 2 + 1.7, 0):
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.cyl(sx * 1.1, sy * 1.1, 0, 0.13, 0.12, 2.7, 'lacquer', 6)
        roof(b, 2.2, 2.2, 2.7, 1.5, 'roofjade', over=0.8, lift=0.7)
        b.box(0, 0, 0, 1.0, 1.0, 0.45, 'granite')
    # the steps down off the -x end
    for k in range(6):
        b.box(-W / 2 - 0.3 - k * 0.42, -0.6, -0.35 - (k + 1) * 0.25 - 1.0, 0.45, 2.0, 1.0 + 0.35 - 0.0, 'granite')
    b.collider(0, -0.6, -1.4, W, D - 1.2, 1.4)
    b.collider(1.4, D / 2 - HD / 2 - 0.7, 0.0, HW + 0.6, HD + 0.6, 3.4)
    b.collider(0, -D / 2 + 0.3, 0, W, 0.4, 1.0)
    b.collider(-W / 2 - 1.3, -0.6, -2.9, 2.6, 2.0, 2.0)


def plank_walk(b):
    """6 m of a plank walkway pinned to a cliff (the rock behind, +y): beams
    driven into holes in the face, planks on them, iron stanchions and a
    sagging chain along the outer edge."""
    L, Dp = 6.0, 1.3
    rng = random.Random(460)
    for k in range(4):                                                  # the beams, deep into the rock
        x = -L / 2 + 0.6 + k * (L - 1.2) / 3
        b.box(x, -Dp / 2 + 0.6, -0.42, 0.18, Dp + 1.4, 0.2, 'darkwood')
    for k in range(15):                                                 # loose planks, a little uneven
        x = -L / 2 + 0.2 + k * (L - 0.4) / 14
        b.box(x + rng.uniform(-0.02, 0.02), -Dp / 2 + rng.uniform(-0.05, 0.05), -0.22 + rng.uniform(-0.03, 0.02), 0.36, Dp, 0.07, 'planks')
    for k in range(4):
        x = -L / 2 + 0.6 + k * (L - 1.2) / 3
        b.cyl(x, -Dp + 0.08, -0.2, 0.03, 0.03, 1.0, 'iron', 5)
        if k < 3:
            x1 = x + (L - 1.2) / 3
            arc(b, [(x, -Dp + 0.08, 0.75), ((x + x1) / 2, -Dp + 0.08, 0.55), (x1, -Dp + 0.08, 0.75)], 0.015, 'iron')
    b.collider(0, -Dp / 2, -0.45, L, Dp, 0.3)


def post_inn(b):
    """The waystation's post-house: a two-storey timber inn on a stone plinth,
    weathered (grey tiles, dark timber, lime plaster gone ochre), with a
    gallery on brackets and a railing round the upper floor, two tiers of
    deep eaves on bracket sets, paper lanterns and a tall name board."""
    W, D = 14.0, 10.0
    b.box(0, 0, -0.6, W + 1.0, D + 1.0, 0.9, 'wallstone')          # plinth
    b.box(0, -D / 2 - 0.95, -0.6, 3.4, 0.9, 0.6, 'wallstone')
    z0, h0 = 0.3, 3.6
    # ground floor: dark posts, ochre plaster, lattice fronts
    b.box(0, 0, z0, W - 0.6, D - 0.6, h0, 'plaster_ochre', top=False)
    xs = [-W / 2 + i * W / 5 for i in range(6)]
    ys = [-D / 2 + i * D / 3 for i in range(4)]
    posts = [(x, y) for x in xs for y in (-D / 2, D / 2)] + [(x, y) for x in (-W / 2, W / 2) for y in ys[1:-1]]
    for (x, y) in posts:
        b.cyl(x, y, z0, 0.2, 0.18, h0 + 0.1, 'darkwood', 8)
        b.cyl(x, y, z0 - 0.02, 0.3, 0.26, 0.24, 'granite', 8)
    A.lattice_wall(b, -W / 2 + 0.4, W / 2 - 0.4, -D / 2 + 0.25, z0, h0 - 0.5, m='darkwood', door=True)
    A.lattice_wall(b, -W / 2 + 0.4, W / 2 - 0.4, D / 2 - 0.25, z0 + 0.8, h0 - 1.4, m='darkwood')
    b.box(0, -D / 2, z0 + h0, W + 0.3, 0.32, 0.32, 'darkwood')        # the head beams
    b.box(0, D / 2, z0 + h0, W + 0.3, 0.32, 0.32, 'darkwood')
    # brackets under the first eave and the gallery
    for (x, y) in posts:
        if abs(y) < D / 2 - 0.1:
            continue
        sy = 1 if y > 0 else -1
        b.box(x, y + sy * 0.35, z0 + h0 - 0.45, 0.22, 0.7, 0.18, 'darkwood')
        b.box(x, y + sy * 0.7, z0 + h0 - 0.27, 0.26, 0.5, 0.2, 'darkwood')
        b.box(x, y + sy * 0.95, z0 + h0 - 0.07, 0.3, 0.4, 0.2, 'darkwood')
    z1 = z0 + h0 + 0.32
    # the gallery floor runs round the upper storey, a railing on its edge
    b.box(0, 0, z1, W + 1.6, D + 1.6, 0.2, 'planks')
    Wu, Du, h1 = W - 3.0, D - 2.6, 3.0
    for (y, L, ax) in ((-(D / 2 + 0.75), W + 1.5, 'x'), ((D / 2 + 0.75), W + 1.5, 'x'), (-(W / 2 + 0.75), D + 1.5, 'y'), ((W / 2 + 0.75), D + 1.5, 'y')):
        n = int(L / 0.45)
        for i in range(n + 1):
            t = -L / 2 + i * L / n
            px, py = (t, y) if ax == 'x' else (y, t)
            b.box(px, py, z1 + 0.2, 0.07, 0.07, 0.9, 'darkwood')
        if ax == 'x':
            b.box(0, y, z1 + 1.08, L, 0.12, 0.1, 'darkwood')
            b.box(0, y, z1 + 0.55, L, 0.06, 0.06, 'darkwood')
        else:
            b.box(y, 0, z1 + 1.08, 0.12, L, 0.1, 'darkwood')
            b.box(y, 0, z1 + 0.55, 0.06, L, 0.06, 'darkwood')
    # the lower eave: a skirt roof round the gallery
    roof(b, W + 1.2, D + 1.2, z1 + 1.35, 0.5, 'roofgrey', over=1.0, lift=0.45, ornaments=False, thick=0.2)
    # the upper storey: planked, smaller, lattice windows
    zu = z1 + 0.2
    b.box(0, 0, zu, Wu, Du, h1 + 1.2, 'planks', top=False)
    for x in (-Wu / 2, -Wu / 6, Wu / 6, Wu / 2):
        for y in (-Du / 2, Du / 2):
            b.cyl(x, y, zu, 0.17, 0.15, h1 + 1.2, 'darkwood', 8)
    A.lattice_wall(b, -Wu / 2 + 0.35, Wu / 2 - 0.35, -Du / 2 - 0.06, zu + 1.9, h1 - 1.3, m='darkwood')
    A.lattice_wall(b, -Wu / 2 + 0.35, Wu / 2 - 0.35, Du / 2 + 0.06, zu + 1.9, h1 - 1.3, m='darkwood')
    zt = zu + h1 + 1.2
    for x in (-Wu / 2, -Wu / 6, Wu / 6, Wu / 2):                    # bracket sets under the top eave
        for sy in (-1, 1):
            y = sy * Du / 2
            b.box(x, y + sy * 0.3, zt - 0.42, 0.22, 0.6, 0.16, 'darkwood')
            b.box(x, y + sy * 0.6, zt - 0.26, 0.5, 0.4, 0.16, 'darkwood')
            b.box(x, y + sy * 0.85, zt - 0.1, 0.8, 0.3, 0.14, 'darkwood')
    roof(b, Wu, Du, zt + 0.05, 2.6, 'roofgrey', over=1.7, lift=0.95, ornaments=True, thick=0.24)
    # lanterns under the eaves, the name board, a hitching rail
    for k in range(4):
        b.cyl(-W / 2 + 2.0 + k * (W - 4.0) / 3, -D / 2 - 0.95, z1 - 0.9, 0.24, 0.24, 0.5, 'paper', 10)
    b.box(-W / 2 - 0.2, -D / 2 - 0.4, 0.6, 1.0, 0.16, 4.6, 'black')
    b.box(-W / 2 - 0.2, -D / 2 - 0.49, 0.8, 0.78, 0.04, 4.2, 'gold')
    for x in (W / 2 - 1.0, W / 2 + 2.5):
        b.cyl(x, -D / 2 - 2.4, -0.3, 0.1, 0.1, 1.4, 'darkwood', 6)
    b.box(W / 2 + 0.75, -D / 2 - 2.4, 0.95, 3.7, 0.12, 0.12, 'darkwood')
    b.collider(0, 0, -0.6, W + 1.0, D + 1.0, zt + 3.0)
    b.collider(0, -D / 2 - 0.95, -0.6, 3.4, 0.9, 0.6)


BUILD = {f.__name__: f for f in (
    tent, tent_big, palisade, watchtower_wood, campfire, cart_wreck, weapon_rack,
    ruin_wall, ruin_corner, ruin_gate, ruin_stupa, column_broken, column_fallen, palm, oasis_well,
    beacon_tower, milestone, signpost, waystation,
    shrine_ruin, pagoda_ruin, stone_lantern, hut, log_pile,
    watermill, pier, boat, field, field_wheat, fence, haystack,
    standing_stone, standing_stone_lintel, moon_altar, ribcage, skull_tusk, bones, web_nest, arena_wall, statue_ruin,
    watchtower_ruin, frontier_wall, frontier_wall_low, stone_gate, stele, wayside_shrine, cliff_temple, plank_walk, post_inn)}


if __name__ == '__main__':
    A.BUILD = BUILD
    A.SOURCE = 'tools/pc/build_outskirts.py'
    A.main()
