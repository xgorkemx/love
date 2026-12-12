"""Builds the Unity client's Dunhuang kit (Blender, headless).

    blender -b --factory-startup --python tools/unity/dunhuang/kit.py -- [names ...]
        [--out DIR] [--review DIR] [--fast] [--part i/n]

Names may end in * (a prefix: h_*).  With no names everything in plan() is
built.  --fast skips the occlusion bake, --review DIR writes a review sheet
per model, --part i/n builds every n-th model starting at i.

Writes <name>.glb and <name>_ao.jpg into tools/unity/dunhuang/out, one
manifest piece per run (out/manifest_<part>.json) and out/materials.json;
`python3 tools/unity/dunhuang/layout.py place` merges the pieces into
out/city1.json and writes the placements (StreamingAssets/world/city1.json).

PLUGGING IN A MODULE (walls, landmarks, shops, furniture, ...): put a module
in this directory with a function plan() returning {model name: (function,
args tuple)}.  kit.py calls function(M, *args) with a fresh citylib.Model M
named after the model; the function builds into M (import tang for the
parts and materials, M.collide for colliders, M.light for lamps).  Optional
attributes on the function: .ao (bake resolution, default 512; 0 = none),
.bevel.  The modules are listed in MODULES below; a missing one is skipped.
A model that fails its QA is rebuilt another way (the exact solver's general
position shifts) before it is accepted with its errors.
"""
import bpy, sys, os, json, importlib, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
import tang                       # registers the t_ materials (and finds citylib)
import citylib as L

OUT = os.path.join(HERE, 'out')
MODULES = ['houses', 'shops', 'furniture', 'walls', 'landmarks']


def plan():
    """name -> (function, args): everything in the kit."""
    p = {}
    for name in MODULES:
        if not os.path.exists(os.path.join(HERE, name + '.py')):
            continue
        p.update(importlib.import_module(name).plan())
    return p


def extra():
    """Models built only when asked for by name (tests)."""
    import demo
    return demo.plan()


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
    if names:
        try:
            todo.update(extra())
        except ImportError:
            pass
    keys = [k for k in todo if not names or k in names or any(k.startswith(n.rstrip('*')) for n in names if n.endswith('*'))]
    keys = keys[part[0]::part[1]]
    man = {}
    for k in keys:
        fn, args = todo[k]
        try:
            ways = [(False, 0), (False, 1), (True, 0), (False, 2), (False, 3), (True, 1), (False, 0)]
            if os.environ.get('CITY_ONE'):
                ways = [(False, int(os.environ['CITY_ONE']))]
            for a, (L.TRI, L.SEED) in enumerate(ways):
                M = L.Model(k)
                fn(M, *args)
                e = M.finish(out, ao_res=0 if fast else getattr(fn, 'ao', 512), review=review,
                             bevel=getattr(fn, 'bevel', 0.0), final=a == len(ways) - 1)
                if not e.get('retry'):
                    break
                print('.. %s try %d: %s' % (k, a, str(e['qa']['errors'])[:160]), flush=True)
            e['way'] = a
            man[k] = e
            print('@@ %s tris=%d secs=%s qa=%s way=%d %s' % (k, e['tris'], e['secs'], e['qa']['pass'], a, e['qa']['errors']),
                  flush=True)
        except Exception:
            print('@@ %s FAILED' % k, flush=True)
            traceback.print_exc()
    os.makedirs(out, exist_ok=True)
    json.dump({n: list(v) + [L.PATTERNS.get(n, 0)] for n, v in L.MATS.items()}, open(os.path.join(out, 'materials.json'), 'w'))
    with open(os.path.join(out, 'manifest_%d.json' % part[0]), 'w') as f:
        json.dump(man, f)


main()
