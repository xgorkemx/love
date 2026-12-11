"""Builds the Unity client's Constantinople kit (Blender, headless).

    blender -b --factory-startup --python tools/unity/city/kit.py -- [names ...]
        [--out DIR] [--review DIR] [--fast] [--part i/n]

Writes <name>.glb and <name>_ao.jpg into tools/unity/city/out (sync_assets.sh
copies that into unity/Assets/Resources/G/city2) and
one manifest piece per run (manifest_<part>.json); tools/unity/city/layout.py
merges the pieces and places the models.  --fast skips the occlusion bake.
"""
import bpy, sys, os, json, math, random, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
import citylib as L
import houses

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')


def plan():
    """name -> (function, args): everything in the kit."""
    p = {}
    lots = json.load(open(os.path.join(HERE, 'lots.json')))
    for i, lot in enumerate(lots['houses']):
        p['h_%02d' % i] = (houses.house, (lot['seed'], lot['w'], lot['d'], lot['style']))
    import walls
    p.update(walls.plan())
    try:
        import landmarks
        p.update(landmarks.plan())
    except ImportError:
        pass
    return p


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out, review, fast, part, names = OUT, None, False, (0, 1), []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--out':
            out = argv[i + 1]; i += 1
        elif a == '--review':
            review = argv[i + 1]; i += 1
        elif a == '--fast':
            fast = True
        elif a == '--part':
            x, n = argv[i + 1].split('/'); part = (int(x), int(n)); i += 1
        else:
            names.append(a)
        i += 1
    todo = plan()
    keys = [k for k in todo if not names or k in names or any(k.startswith(n.rstrip('*')) for n in names if n.endswith('*'))]
    keys = keys[part[0]::part[1]]
    man = {}
    for k in keys:
        fn, args = todo[k]
        try:
            # the exact solver now and then leaves a stray face; a model that
            # fails its check is built again another way before it is baked
            ways = [(False, 0), (False, 1), (True, 0), (False, 2), (False, 3), (True, 1), (False, 0)]
            if os.environ.get('CITY_ONE'):
                ways = [(False, int(os.environ['CITY_ONE']))]
            for a, (L.TRI, L.SEED) in enumerate(ways):
                M = L.Model(k)
                fn(M, *args)
                e = M.finish(out, ao_res=0 if fast else getattr(fn, 'ao', 512), review=review, bevel=getattr(fn, 'bevel', 0.0),
                             final=a == len(ways) - 1)
                if not e.get('retry'):
                    break
                print('.. %s try %d: %s' % (k, a, str(e['qa']['errors'])[:160]), flush=True)
            e['way'] = a
            man[k] = e
            print('@@ %s tris=%d secs=%s qa=%s way=%d %s' % (k, e['tris'], e['secs'], e['qa']['pass'], a, e['qa']['errors']), flush=True)
        except Exception:
            print('@@ %s FAILED' % k, flush=True)
            traceback.print_exc()
    os.makedirs(out, exist_ok=True)
    json.dump({n: list(v) + [L.PATTERNS.get(n, 0)] for n, v in L.MATS.items()}, open(os.path.join(out, 'materials.json'), 'w'))
    with open(os.path.join(out, 'manifest_%d.json' % part[0]), 'w') as f:
        json.dump(man, f)


main()
