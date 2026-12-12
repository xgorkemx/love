"""Builds the Unity client's Dunhuang kit (Blender, headless).

    bash /tmp/claude-0/s/271747327978/scratchpad/bl.sh -b --factory-startup \\
        --python tools/unity/dunhuang/kit.py -- [names ...] [--out DIR] [--review DIR] [--fast] [--part i/n]
    (the plain command is /opt/tools/blender-4.2.23-linux-x64/blender with the same arguments)

Names may end in * (a prefix: h_*).  With no names everything is built.
--fast skips the occlusion bake, --review DIR writes a review sheet per
model, --part i/n builds every n-th model starting at i, --list prints the
names and stops.

Writes <name>.glb and <name>_ao.jpg into tools/unity/dunhuang/out, one
manifest piece per run (out/manifest_<part>.json, merged by `python3
tools/unity/dunhuang/layout.py place` into out/manifest.json / city1.json)
and out/materials.json.

HOW MODULES PLUG IN
Every *.py in this directory except kit, layout, tang, demo and names
starting with '_' is imported.  A module contributes models through any of:
  BUILDERS = {'model_name': fn, 'other': (fn, (arg, ...)), ...}
      fn(M, *args) builds into M, a fresh citylib.Model named after the
      model (import tang: parts + t_ materials; M.collide for colliders,
      M.light for lamps; front of a model is -y).
  def plan(): return {'model_name': (fn, args), ...}      (same, as a function)
  def house_<k>(M, seed, W, D, tall): ...                  house style k
      The houses: lots.json (layout.py lots) gives every old house plot a
      seed, a footprint W x D and a style k; model h_NN is built by the
      house_<k> function of whichever module defines it.  Lots whose style
      has no function yet are skipped (layout.py leaves the old house).
Optional attributes on a builder function: .ao (bake resolution, default
512; 0 = none), .bevel.  A model failing its QA is rebuilt other ways
(other general-position shifts of the exact solver) before it is accepted
with its errors.
"""
import bpy, sys, os, re, json, glob, importlib, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
import tang                       # registers the t_ materials (and finds citylib)
import citylib as L

OUT = os.path.join(HERE, 'out')
SKIP = {'kit', 'layout', 'tang', 'demo'}


def modules():
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, '*.py'))):
        n = os.path.splitext(os.path.basename(f))[0]
        if n in SKIP or n.startswith('_'):
            continue
        try:
            out.append(importlib.import_module(n))
        except Exception:
            print('@@ module %s FAILED to import' % n, flush=True)
            traceback.print_exc()
    return out


def plan():
    """name -> (function, args): everything in the kit."""
    p, styles = {}, {}
    for mod in modules():
        for k, v in getattr(mod, 'BUILDERS', {}).items():
            p[k] = v if isinstance(v, tuple) else (v, ())
        if hasattr(mod, 'plan'):
            p.update(mod.plan())
        for a in dir(mod):
            m = re.match(r'house_(\d+)$', a)
            if m and callable(getattr(mod, a)):
                styles[int(m.group(1))] = getattr(mod, a)
    lf = os.path.join(HERE, 'lots.json')
    if os.path.exists(lf):
        for i, lot in enumerate(json.load(open(lf))['houses']):
            fn = styles.get(lot['style'])
            if fn:
                p['h_%02d' % i] = (house, (fn, lot['seed'], lot['w'], lot['d'], lot.get('tall', False)))
    return p


def house(M, fn, seed, W, D, tall):
    fn(M, seed, W, D, tall)


house.ao = 512


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out, review, fast, part, names, listing = OUT, None, False, (0, 1), [], False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--out':
            out = argv[i + 1]; i += 1
        elif a == '--review':
            review = argv[i + 1]; i += 1
        elif a == '--fast':
            fast = True
        elif a == '--list':
            listing = True
        elif a == '--part':
            x, n = argv[i + 1].split('/'); part = (int(x), int(n)); i += 1
        else:
            names.append(a)
        i += 1
    todo = plan()
    if names:
        try:
            import demo
            todo.update(demo.plan())
        except ImportError:
            pass
    keys = [k for k in todo if not names or k in names or any(k.startswith(n.rstrip('*')) for n in names if n.endswith('*'))]
    keys = keys[part[0]::part[1]]
    if listing:
        print('@@ list', ' '.join(keys))
        return
    man = {}
    for k in keys:
        fn, args = todo[k]
        try:
            ways = [(False, 0), (False, 1), (True, 0), (False, 2), (False, 3), (True, 1), (False, 0)]
            if os.environ.get('CITY_ONE'):
                ways = [(False, int(os.environ['CITY_ONE']))]
            ao = getattr(args[0], 'ao', 512) if fn is house else getattr(fn, 'ao', 512)
            for a, (L.TRI, L.SEED) in enumerate(ways):
                M = L.Model(k)
                fn(M, *args)
                e = M.finish(out, ao_res=0 if fast else ao, review=review,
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
            # leave nothing half made in the scene for the next model
            for ob in list(bpy.data.objects):
                bpy.data.objects.remove(ob)
    os.makedirs(out, exist_ok=True)
    json.dump({n: list(v) + [L.PATTERNS.get(n, 0)] for n, v in L.MATS.items()}, open(os.path.join(out, 'materials.json'), 'w'))
    tag = '%d_%d' % (part[0], os.getpid())
    with open(os.path.join(out, 'manifest_%s.json' % tag), 'w') as f:
        json.dump(man, f)


main()
