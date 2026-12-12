"""Lays the new Dunhuang out on the plan the game already has.

    python3 tools/unity/dunhuang/layout.py lots     # before the houses are built
    python3 tools/unity/dunhuang/layout.py place    # after (any part of) the kit is built

The plan (streets, canal, walls, where people stand) comes from the world
the Godot client exports (unity/Assets/StreamingAssets/world/world.json).
Dunhuang is everything with |x| < 150 and |z| < 150 (Godot axes).

  lots   one lot per old house / house_tall: a seed, the footprint (old size
         less 0.5 m), whether it was a tall house, and a style (0..7) that
         none of its nearest neighbours has -> tools/unity/dunhuang/lots.json
  place  merges the kit's manifest pieces (out/manifest_*.json) into
         out/manifest.json and out/city1.json, writes the placements to
         StreamingAssets/world/city1.json, adds the models and water of every
         tools/unity/dunhuang/extras*.json, and checks that nobody is walled
         in and that the two main streets stay open.

An old model is replaced only by a model that exists (in the manifest and as
out/<name>.glb).  A path goes into "replaces" only if every model with that
path inside the box gets a replacement; otherwise none of them is replaced
(Unity leaves out replaced paths as a whole).  A house lot whose own model is
not built yet borrows another built lot of the same old kind (same size), so
the town can be seen before every style exists; place prints how many.
"""
import json, math, os, sys, glob, random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WORLD = os.path.join(ROOT, 'unity', 'Assets', 'StreamingAssets', 'world')
OUT = os.path.join(HERE, 'out')
OLD = json.load(open(os.path.join(ROOT, 'pc', 'assets', 'architecture', 'architecture.json')))
BOX = [-150.0, 150.0, -150.0, 150.0]
NSTYLES = 8

ONE = {'temple_jade': 'temple_jade', 'drum_tower': 'drum_tower', 'caravanserai': 'caravanserai', 'temple': 'temple',
       'palace': 'palace', 'hall': 'hall', 'herb_shop': 'herb_shop', 'jewel_shop': 'jewel_shop',
       'weapon_shop': 'weapon_shop', 'tailor_shop': 'tailor_shop', 'stage_dais': 'plaza'}
MANY = {'city_wall': ['wall_%d' % i for i in range(4)],
        'wall_tower': ['wtower_%d' % i for i in range(3)],
        'gate_tower': ['gate_0', 'gate_1'],
        'pagoda': ['pagoda_0', 'pagoda_1'],
        'pavilion': ['pavilion_0', 'pavilion_1'],
        'paifang': ['paifang_0', 'paifang_1'],
        'shop_row': ['shoprow_%d' % i for i in range(4)],
        'market_stall': ['stall_%d' % i for i in range(6)],
        'inn': ['inn_0', 'inn_1'],
        'lantern_post': ['lamp_%d' % i for i in range(3)],
        'banner': ['banner_%d' % i for i in range(4)],
        'crates': ['goods_%d' % i for i in range(4)],
        'well': ['well_%d' % i for i in range(3)],
        'canal_wall': ['canal_0', 'canal_1'],
        'canal_bridge': ['bridge_0']}
HOUSES = ('house', 'house_tall')


def inbox(x, z):
    return BOX[0] < x < BOX[1] and BOX[2] < z < BOX[3]


def city_models():
    w = json.load(open(os.path.join(WORLD, 'world.json')))
    out = []
    for m in w['models']:
        if m['m'].startswith('architecture/') and inbox(m['p'][0], m['p'][2]):
            out.append((os.path.splitext(os.path.basename(m['m']))[0], m))
    return w, out


def houses(models):
    """(index into models, old name) of every house plot, in the plan's order."""
    return [(i, n) for i, (n, m) in enumerate(models) if n in HOUSES]


def lots():
    w, models = city_models()
    hs = houses(models)
    r = random.Random(868)                       # Dunhuang's garrison year
    styles, used = [], [0] * NSTYLES
    for k, (i, name) in enumerate(hs):
        p = models[i][1]['p']
        near = sorted(range(k), key=lambda j: (models[hs[j][0]][1]['p'][0] - p[0]) ** 2 + (models[hs[j][0]][1]['p'][2] - p[2]) ** 2)[:5]
        taken = {styles[j] for j in near}
        can = [s for s in range(NSTYLES) if s not in taken] or list(range(NSTYLES))
        low = min(used[s] for s in can)
        s = r.choice([s for s in can if used[s] <= low + 1])
        styles.append(s)
        used[s] += 1
    data = {'houses': [{'seed': 101 + k * 37, 'w': round(OLD[n]['size'][0] - 0.5, 2), 'd': round(OLD[n]['size'][2] - 0.5, 2),
                        'tall': n == 'house_tall', 'style': styles[k], 'old': n} for k, (i, n) in enumerate(hs)]}
    json.dump(data, open(os.path.join(HERE, 'lots.json'), 'w'), indent=0)
    print('lots: %d houses (%d tall), styles used %s' % (len(hs), sum(1 for _, n in hs if n == 'house_tall'), used))


# ------------------------------------------------------------------ geometry
def yaw_of(q):
    qx, qy, qz, qw = q
    return math.atan2(2 * (qw * qy + qx * qz), 1 - 2 * (qy * qy + qx * qx))       # about Godot's y


def inside(col, lx, lz):
    """Is the point (model space, Godot axes) inside that collider's footprint
    (and low enough to stop someone walking)?"""
    cx, _, cz = col['pos']
    sx, _, sz = col['size']
    a = col.get('yaw', 0.0)
    dx, dz = lx - cx, lz - cz
    ux = dx * math.cos(a) - dz * math.sin(a)
    uz = dx * math.sin(a) + dz * math.cos(a)
    return abs(ux) < sx / 2 and abs(uz) < sz / 2 and col['pos'][1] - col['size'][1] / 2 < 1.6 \
        and col['pos'][1] + col['size'][1] / 2 > 0.15


def blocked(placed, x, z):
    """The first placement (p, q, s, colliders, label) whose colliders hold (x, z)."""
    for p, q, s, cols, label in placed:
        dx, dz = x - p[0], z - p[2]
        if dx * dx + dz * dz > 60 * 60:
            continue
        a = yaw_of(q)
        sc = s[0] if s else 1.0
        lx = (dx * math.cos(a) - dz * math.sin(a)) / sc
        lz = (dx * math.sin(a) + dz * math.cos(a)) / sc
        for c in cols:
            if inside(c, lx, lz):
                return label
    return None


def place():
    w, models = city_models()
    # the manifest: earlier merges plus the new pieces
    mf = os.path.join(OUT, 'manifest.json')
    man = json.load(open(mf)) if os.path.exists(mf) else {}
    pieces = sorted(glob.glob(os.path.join(OUT, 'manifest_*.json')), key=os.path.getmtime)
    for f in pieces:
        try:
            man.update(json.load(open(f)))
        except ValueError:
            print('skipping unreadable', f)
    man = {k: v for k, v in man.items() if os.path.exists(os.path.join(OUT, k + '.glb'))}
    json.dump(man, open(mf, 'w'))
    for f in pieces:
        os.remove(f)
    have = set(man)
    lotdata = json.load(open(os.path.join(HERE, 'lots.json')))['houses'] if os.path.exists(os.path.join(HERE, 'lots.json')) else []
    hs = {i: k for k, (i, n) in enumerate(houses(models))}
    built_by_kind = {kd: ['h_%02d' % k for k, (i, n) in enumerate(houses(models)) if n == kd and 'h_%02d' % k in have]
                     for kd in HOUSES}
    # what each old model becomes
    want, count, borrowed = [], {}, 0
    rng = random.Random(7)
    for i, (name, m) in enumerate(models):
        new = None
        if i in hs:
            new = 'h_%02d' % hs[i]
            if new not in have and built_by_kind[name]:
                new = built_by_kind[name][hs[i] % len(built_by_kind[name])]
                borrowed += 1
        elif name in ONE:
            new = ONE[name]
        elif name in MANY:
            k = count.get(name, 0)
            count[name] = k + 1
            opts = [v for v in MANY[name] if v in have] or MANY[name]
            new = opts[(k + (k // len(opts))) % len(opts)] if len(opts) > 1 else opts[0]
        want.append(new)
    paths = {}
    for (name, m), new in zip(models, want):
        paths.setdefault(m['m'], []).append(new)
    ok_paths = {p for p, news in paths.items() if all(n is not None and n in have for n in news)}
    missing = sorted({n for p, news in paths.items() if p not in ok_paths for n in news if n is not None and n not in have})
    placed, out_models = [], []
    for (name, m), new in zip(models, want):
        if m['m'] in ok_paths:
            s = m.get('s', [1, 1, 1])
            out_models.append({'m': 'city1/%s.glb' % new, 'p': m['p'], 'q': m['q'], 's': s})
            placed.append((m['p'], m['q'], s, man[new]['colliders'], new))
        else:
            placed.append((m['p'], m['q'], m.get('s', [1, 1, 1]), OLD.get(name, {}).get('colliders', []), 'old ' + name))
    # extras from the other agents
    water = []
    for f in sorted(glob.glob(os.path.join(HERE, 'extras*.json'))):
        try:
            ex = json.load(open(f))
        except ValueError:
            print('skipping unreadable', f)
            continue
        water += ex.get('water', [])
        for e in ex.get('models', []):
            nm = os.path.splitext(os.path.basename(e['m']))[0]
            if e['m'].startswith('city1/') and nm not in have:
                print('extras: %s not built, left out' % nm)
                continue
            out_models.append(e)
            placed.append((e['p'], e['q'], e.get('s', [1, 1, 1]), man.get(nm, {}).get('colliders', []), nm))
    json.dump({k: {'size': v['size'], 'colliders': v['colliders'], 'lights': v.get('lights', []), 'ao': v.get('ao'),
                   'tris': v['tris']} for k, v in sorted(man.items())},
              open(os.path.join(OUT, 'city1.json'), 'w'), separators=(',', ':'))
    json.dump({'box': BOX, 'replaces': sorted(ok_paths), 'models': out_models, 'water': water},
              open(os.path.join(WORLD, 'city1.json'), 'w'), separators=(',', ':'))
    # nobody may end up inside a wall: the people, the teleport gate, its keeper, the player's start
    spots = [(p.get('name') or p.get('label') or 'npc', p['p'][0], p['p'][2]) for p in w['people'] if inbox(p['p'][0], p['p'][2])]
    c = w['teleport']['cities']['dunhuang']
    spots += [('teleport gate', c['gate'][0], c['gate'][1]), (c.get('npc_name', 'keeper'), c['npc'][0], c['npc'][1]),
              ('player start', w['player']['start'][0], w['player']['start'][2])]
    bad = 0
    for label, x, z in spots:
        b = blocked(placed, x, z)
        if b and not b.startswith('old '):
            bad += 1
            print('BLOCKED %s at (%.1f, %.1f) by %s' % (label, x, z, b))
    # the two main streets: what was free stays free
    old_plan = [(m['p'], m['q'], m.get('s', [1, 1, 1]), OLD.get(n, {}).get('colliders', []), n) for n, m in models]
    shut = 0
    for a in range(-128, 129, 2):
        for x, z in ((0.0, float(a)), (float(a), 0.0)):
            if blocked(old_plan, x, z):
                continue
            b = blocked(placed, x, z)
            if b:
                shut += 1
                print('STREET shut at (%.0f, %.0f) by %s' % (x, z, b))
    tris = sum(man[os.path.splitext(os.path.basename(e['m']))[0]]['tris'] for e in out_models
               if os.path.splitext(os.path.basename(e['m']))[0] in man)
    fails = sorted(k for k, v in man.items() if not v.get('qa', {}).get('pass', True))
    print('placed %d models (%d kinds, %d house lots borrowed), %d triangles; water %d; replaces %d paths; '
          'not yet built %s; blocked spots %d; street points shut %d; QA failures %s'
          % (len(out_models), len({e['m'] for e in out_models}), borrowed, tris, len(water), len(ok_paths), missing,
             bad, shut, fails))


if __name__ == '__main__':
    {'lots': lots, 'place': place}[sys.argv[1] if len(sys.argv) > 1 else 'lots']()
