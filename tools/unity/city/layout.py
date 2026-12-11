"""Lays the new Constantinople out on the plan the game already has.

    python3 tools/unity/city/layout.py lots     # before the kit is built
    python3 tools/unity/city/layout.py place    # after it

The city's plan (streets, wall line, gates, where people stand) comes from
the world the Godot client exports (unity/Assets/StreamingAssets/world/
world.json).  Every building of the old city inside the walls is replaced
by a new model that fits the same place:

  lots   one house per old house, each with its own seed and a style its
         neighbours do not have -> tools/unity/city/lots.json
  place  merges the kit's manifest pieces -> tools/unity/city/out/city2.json,
         writes the placements -> StreamingAssets/world/city2.json, and
         checks that nobody is walled in.
"""
import json, math, os, sys, glob, random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WORLD = os.path.join(ROOT, 'unity', 'Assets', 'StreamingAssets', 'world')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
OLD = json.load(open(os.path.join(ROOT, 'pc', 'assets', 'architecture', 'architecture.json')))
CITY_X = 1125.0                                   # everything east of this is Constantinople

# what a small plot can carry (h_byz, h_konak, h_shop, h_tower, h_court, h_dome, h_work, h_spolia)
SMALL = [0, 1, 2, 5, 7]
ONE = {'grand_mosque': 'great_church', 'small_mosque': 'chapel', 'bazaar': 'market_hall', 'han': 'caravanserai',
       'hammam': 'baths', 'round_tower': 'watch_tower', 'palace_gate': 'palace_gate', 'obelisk': 'monument',
       'cesme': 'fountain', 'great_gate': 'great_gate'}
MANY = {'land_wall': ['wall_0', 'wall_1', 'wall_3', 'wall_0', 'wall_2', 'wall_1', 'wall_3'],
        'tower_sq': ['tower_sq_0', 'tower_sq_1', 'tower_sq_2'],
        'tower_oct': ['tower_oct_0', 'tower_oct_1', 'tower_oct_2'],
        'outer_wall': ['outer_wall_0', 'outer_wall_1'],
        'outer_tower': ['outer_tower_0', 'outer_tower_1'],
        'side_gate': ['side_gate_0', 'side_gate_1', 'side_gate_2'],
        'shop_row': ['arcade_0', 'arcade_1', 'arcade_2', 'arcade_3'],
        'bazaar_stall': ['stall_0', 'stall_1', 'stall_2', 'stall_3'],
        'graves': ['graves_0', 'graves_1'],
        'oil_lamp': ['lamp_0', 'lamp_1', 'lamp_0', 'lamp_2'],
        'cypress': ['cypress_0', 'cypress_1', 'cypress_2', 'cypress_0', 'pine_0', 'cypress_1', 'cypress_2', 'cypress_0',
                    'cypress_1', 'pine_1']}


def city_models():
    w = json.load(open(os.path.join(WORLD, 'world.json')))
    out = []
    for m in w['models']:
        name = os.path.splitext(os.path.basename(m['m']))[0]
        if m['p'][0] > CITY_X and m['m'].startswith('architecture/'):
            out.append((name, m))
    return w, out


def houses(models):
    """(index into models, old name) of every house, in the plan's order."""
    return [(i, n) for i, (n, m) in enumerate(models) if n.startswith('konak_')]


def lots():
    w, models = city_models()
    hs = houses(models)
    r = random.Random(1453)
    styles, used = [], [0] * 8
    for k, (i, name) in enumerate(hs):
        sx, _, sz = OLD[name]['size']
        W, D = round(sx - 0.5, 2), round(sz - 0.5, 2)
        p = models[i][1]['p']
        near = sorted(range(k), key=lambda j: (models[hs[j][0]][1]['p'][0] - p[0]) ** 2 + (models[hs[j][0]][1]['p'][2] - p[2]) ** 2)[:4]
        taken = {styles[j] for j in near}
        can = [s for s in (SMALL if W < 9.6 else range(8)) if s not in taken] or list(SMALL)
        low = min(used[s] for s in can)
        s = r.choice([s for s in can if used[s] <= low + 1])
        styles.append(s)
        used[s] += 1
    data = {'houses': [{'seed': k + 1, 'w': round(OLD[n]['size'][0] - 0.5, 2), 'd': round(OLD[n]['size'][2] - 0.5, 2),
                        'style': styles[k]} for k, (i, n) in enumerate(hs)]}
    json.dump(data, open(os.path.join(HERE, 'lots.json'), 'w'))
    print('lots: %d houses, styles used %s' % (len(hs), used))


def inside(col, lx, lz):
    """Is the point (model space, Godot axes) inside that collider's footprint?"""
    cx, _, cz = col['pos']
    sx, _, sz = col['size']
    a = col.get('yaw', 0.0)
    dx, dz = lx - cx, lz - cz
    ux = dx * math.cos(a) - dz * math.sin(a)
    uz = dx * math.sin(a) + dz * math.cos(a)
    return abs(ux) < sx / 2 and abs(uz) < sz / 2 and col['pos'][1] - col['size'][1] / 2 < 1.6


def place():
    w, models = city_models()
    man = {}
    for f in sorted(glob.glob(os.path.join(OUT, 'manifest_*.json'))):
        man.update(json.load(open(f)))
    hs = {i: k for k, (i, n) in enumerate(houses(models))}
    count, placed, skip, missing = {}, [], set(), set()
    for i, (name, m) in enumerate(models):
        if i in hs:
            new = 'h_%02d' % hs[i]
        elif name in ONE:
            new = ONE[name]
        elif name in MANY:
            k = count.get(name, 0)
            count[name] = k + 1
            new = MANY[name][k % len(MANY[name])]
        else:
            continue
        if new not in man:
            missing.add(new)
            continue
        skip.add(m['m'])
        placed.append({'m': 'city2/%s.glb' % new, 'p': m['p'], 'q': m['q'], 's': m.get('s', [1, 1, 1])})
    json.dump({k: {'size': v['size'], 'colliders': v['colliders'], 'lights': v.get('lights', []), 'ao': v.get('ao'),
                   'tris': v['tris']} for k, v in sorted(man.items())},
              open(os.path.join(OUT, 'city2.json'), 'w'), separators=(',', ':'))
    json.dump({'east_of': CITY_X, 'replaces': sorted(skip), 'models': placed},
              open(os.path.join(WORLD, 'city2.json'), 'w'), separators=(',', ':'))
    for f in glob.glob(os.path.join(OUT, 'manifest_*.json')):
        os.remove(f)
    # nobody may end up inside a wall: the people, the teleport gate, its keeper
    spots = [(p.get('name') or p.get('label') or 'npc', p['p'][0], p['p'][2]) for p in w['people'] if p['p'][0] > CITY_X]
    for c in w['teleport']['cities'].values():
        spots.append(('teleport gate', c['gate'][0], c['gate'][1]))
        spots.append((c.get('npc_name', 'keeper'), c['npc'][0], c['npc'][1]))
    bad = 0
    for e in placed:
        name = os.path.splitext(os.path.basename(e['m']))[0]
        qx, qy, qz, qw = e['q']
        yaw = math.atan2(2 * (qw * qy + qx * qz), 1 - 2 * (qy * qy + qx * qx))       # about Godot's y
        for label, x, z in spots:
            dx, dz = x - e['p'][0], z - e['p'][2]
            lx = dx * math.cos(yaw) - dz * math.sin(yaw)
            lz = dx * math.sin(yaw) + dz * math.cos(yaw)
            for col in man[name]['colliders']:
                if inside(col, lx, lz):
                    bad += 1
                    print('BLOCKED %s at (%.1f, %.1f) by %s' % (label, x, z, name))
                    break
    tris = sum(man[os.path.splitext(os.path.basename(e['m']))[0]]['tris'] for e in placed)
    fails = sorted(k for k, v in man.items() if not v['qa']['pass'])
    print('placed %d models (%d kinds), %d triangles; missing %s; blocked spots %d; QA failures %s'
          % (len(placed), len({e['m'] for e in placed}), tris, sorted(missing), bad, fails))


if __name__ == '__main__':
    {'lots': lots, 'place': place}[sys.argv[1] if len(sys.argv) > 1 else 'lots']()
