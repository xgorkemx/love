"""Item Mall pets from Mint's free CC0 library (https://mint.gg/free-3d-models,
CC0 1.0, no attribution required; recorded in pc/CREDITS.md and the "pets"
section of tools/pc/mint_sources.json).

Each pet is built exactly like a monster of rig_mint.py: build_creatures.py
makes the four-legged skeleton and the Idle / Walk / Run / Attack / Attack2 /
Attack3 / Hit / Death actions of its base species ("rig": wolf, cat or boar),
then rig_mint.swap() replaces the procedural body with the CC0 mesh (budget,
size, skeleton fitted to the mesh's legs and feet, automatic weights).
The result goes to pc/assets/pets/<name>.glb (PetModel scales it in game),
its textures cut to 512 px JPEG by shrink_glb.py (pets are small on screen).

Run: blender -b --factory-startup --python tools/pc/rig_pets.py [-- name ...]
"""
import os, sys, subprocess, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _load(modname):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, modname + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


rig = _load('rig_mint')
bc = _load('build_creatures')
PETS = rig.SRC['pets']

if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(PETS)
    bc.OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'pets')
    bc.PRE_EXPORT = rig.swap
    for n in want:
        p = PETS[n]
        base = p['rig']
        rig.SRC['models'][n] = p
        rig.SPEC[n] = dict(rig.SPEC[base], tris=7000)
        sp = dict(bc.SPECIES[base], kind=base, stride=float(p.get('stride', 1.0)))
        bc.build(n, sp)
        out = os.path.join(bc.OUT, n + '.glb')
        subprocess.run(['python3', os.path.join(HERE, 'shrink_glb.py'), out, out, '512'], check=True)
