"""Item Mall mounts (the Pet > Vehicle tab) from Mint's free CC0 library
(https://mint.gg/free-3d-models, CC0 1.0, no attribution required; recorded
in pc/CREDITS.md and the "mounts" section of tools/pc/mint_sources.json).

Built like the pets (rig_pets.py): build_creatures.py makes the four-legged
skeleton and the Idle / Walk / Run actions of the base species ("rig":
horse, cat or wolf; the horse rig walks four-beat and gallops), then
rig_mint.swap() puts the CC0 mesh on it (budget, size, skeleton fitted to the
mesh's legs and hooves, automatic weights).

For the rider, each model's saddle is measured on the finished mesh: the top
of the back a little behind the withers. It goes with the model's height
and length to pc/assets/mounts/mounts.json (Godot axes: +Z forward, +Y up,
metres at the model's own scale; Mount scales them like the model).

Output: pc/assets/mounts/<name>.glb, textures 1024 px JPEG (shrink_glb.py).

Run: blender -b --factory-startup --python tools/pc/rig_mounts.py [-- name ...]
"""
import os, sys, json, subprocess, importlib.util
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _load(modname):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, modname + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


rig = _load('rig_mint')
bc = _load('build_creatures')
MOUNTS = rig.SRC['mounts']
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'mounts')
INFO = os.path.join(OUT, 'mounts.json')
SEAT_BACK = 0.36      # share of the way from the withers (chest) back to the hips


def measure(name, arm, mo):
    """Height, length and the saddle point of the finished mesh."""
    vs = [mo.matrix_world @ v.co for v in mo.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    sp = arm.data.bones['spine']
    chest = arm.matrix_world @ sp.tail_local
    hip = arm.matrix_world @ sp.head_local
    seat_y = chest.y + (hip.y - chest.y) * SEAT_BACK
    band = max(0.04, (hi.y - lo.y) * 0.04)
    half = (hi.x - lo.x) * 0.12
    top = [v.z for v in vs if abs(v.y - seat_y) < band and abs(v.x) < half]
    seat_z = max(top) if top else hip.z
    # the back's width there (the rider's thighs go round it)
    ring = [abs(v.x) for v in vs if abs(v.y - seat_y) < band and v.z > seat_z - 0.35 * (seat_z - lo.z)]
    girth = max(ring) if ring else 0.2
    return {'h': round(hi.z - lo.z, 4), 'len': round(hi.y - lo.y, 4),
            'seat': [0.0, round(seat_z, 4), round(-seat_y, 4)], 'girth': round(girth, 4)}


if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(MOUNTS)
    os.makedirs(OUT, exist_ok=True)
    info = json.load(open(INFO)) if os.path.exists(INFO) else {}
    bc.OUT = OUT
    for n in want:
        p = MOUNTS[n]
        base = p['rig']
        rig.SRC['models'][n] = p
        rig.SPEC[n] = dict(rig.SPEC[base], tris=10000)
        sp = dict(bc.SPECIES[base], kind=base, stride=float(p.get('stride', 1.0)))

        def hook(name, arm, body):
            mo = rig.swap(name, arm, body)
            info[name] = measure(name, arm, mo)
            print('MOUNT', name, info[name])
            return mo
        bc.PRE_EXPORT = hook
        bc.build(n, sp)
        out = os.path.join(OUT, n + '.glb')
        subprocess.run(['python3', os.path.join(HERE, 'shrink_glb.py'), out, out, '1024'], check=True)
        json.dump(info, open(INFO, 'w'), indent=1, sort_keys=True)
