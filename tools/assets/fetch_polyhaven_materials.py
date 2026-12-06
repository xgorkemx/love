#!/usr/bin/env python3
"""Download the Poly Haven (CC0) materials and sky HDRI the world uses and
re-encode them as compact WebP files in
public/assets/environment/materials/polyhaven/.

    python3 tools/assets/fetch_polyhaven_materials.py            # fetch what is missing
    python3 tools/assets/fetch_polyhaven_materials.py --force    # fetch everything again

Each material gets three maps, packed for the shaders:
  <id>_diff.webp  albedo (sRGB)
  <id>_nor.webp   OpenGL normal map (RG used, B rebuilt in the shader)
  <id>_arm.webp   R = ambient occlusion, G = roughness, B = metalness
A credits.json lists every source asset (all CC0, polyhaven.com).
"""
import io, json, os, sys, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'public', 'assets', 'environment', 'materials', 'polyhaven')
CACHE = os.path.join(ROOT, 'tools', '.cache', 'materials')
API = 'https://api.polyhaven.com'

# id -> Poly Haven slug. Terrain layers first (their order is the layer index).
TERRAIN = [
    ('grass', 'leafy_grass'),
    ('steppe', 'sparse_grass'),
    ('sand', 'sand_01'),
    ('rock', 'rock_face'),
    ('snow', 'snow_02'),
    ('mud', 'brown_mud_02'),
    ('forest', 'forest_leaves_02'),
    ('redsoil', 'red_laterite_soil_stones'),
]
SURFACES = [
    ('plaster', 'plastered_wall_02'),
    ('adobe', 'patterned_clay_plaster'),
    ('rammed', 'rough_plaster_03'),
    ('sandstone', 'large_sandstone_blocks_01'),
    ('castle', 'castle_wall_slates'),
    ('cobble', 'cobblestone_floor_01'),
    ('paving', 'red_sandstone_pavement'),
    ('planks', 'weathered_brown_planks'),
    ('darkplanks', 'dark_wooden_planks'),
    ('rooftiles', 'grey_roof_tiles'),
    ('slate', 'roof_slates_02'),
    ('bark', 'pine_bark'),
]
HDRI = ('sky', 'kloofendal_48d_partly_cloudy_puresky')
SIZE = 1024


def get(url):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, url.rsplit('/', 1)[-1])
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={'User-Agent': 'jade-caravan-asset-fetch'})
        with urllib.request.urlopen(req, timeout=120) as r, open(path + '.part', 'wb') as f:
            f.write(r.read())
        os.replace(path + '.part', path)
    return path


def files(slug):
    req = urllib.request.Request(f'{API}/files/{slug}', headers={'User-Agent': 'jade-caravan-asset-fetch'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


SCALES = {}


def info(slug):
    req = urllib.request.Request(f'{API}/info/{slug}', headers={'User-Agent': 'jade-caravan-asset-fetch'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def material(mid, slug, force):
    dims = info(slug).get('dimensions') or [2000, 2000]
    SCALES[mid] = round(dims[0] / 1000, 3)   # metres covered by one tile
    outs = [os.path.join(OUT, f'{mid}_{k}.webp') for k in ('diff', 'nor', 'arm')]
    if not force and all(os.path.exists(p) for p in outs):
        return
    f = files(slug)
    src = {k: get(f[key]['1k']['jpg']['url']) for k, key in (('diff', 'Diffuse'), ('nor', 'nor_gl'), ('arm', 'arm'))}
    for (k, path), out in zip(src.items(), outs):
        im = Image.open(path).convert('RGB')
        if im.size != (SIZE, SIZE):
            im = im.resize((SIZE, SIZE), Image.LANCZOS)
        im.save(out, 'WEBP', quality={'diff': 82, 'nor': 88, 'arm': 80}[k], method=6)
    print(f'  {mid:<11} <- {slug}')


def read_hdr(path):
    """Minimal Radiance .hdr reader (new-style RLE scanlines) -> float32 array (H, W, 3)."""
    import numpy as np
    data = open(path, 'rb').read()
    pos = data.index(b'\n\n') + 2
    end = data.index(b'\n', pos)
    _, h, _, w = data[pos:end].split()
    h, w = int(h), int(w)
    pos = end + 1
    out = np.zeros((h, w, 4), dtype=np.uint8)
    for y in range(h):
        assert data[pos] == 2 and data[pos + 1] == 2, 'only RLE HDR files are supported'
        pos += 4
        for c in range(4):
            x = 0
            while x < w:
                n = data[pos]; pos += 1
                if n > 128:
                    n -= 128
                    out[y, x:x + n, c] = data[pos]; pos += 1
                else:
                    out[y, x:x + n, c] = np.frombuffer(data, np.uint8, n, pos); pos += n
                x += n
    e = out[..., 3].astype(np.float32)
    f = np.where(e > 0, np.ldexp(1.0, (e - 136).astype(np.int32)), 0).astype(np.float32)
    return out[..., :3].astype(np.float32) * f[..., None]


HDR_MAX = 4.0   # values are clamped here; the shader clamps the sun further


def hdri(force):
    """Store the HDRI as a log-encoded PNG (served everywhere; decoded to float in pbr.js)."""
    import numpy as np
    out = os.path.join(OUT, f'{HDRI[0]}.png')
    if not force and os.path.exists(out):
        return
    f = files(HDRI[1])
    rgb = np.clip(read_hdr(get(f['hdri']['1k']['hdr']['url'])), 0, HDR_MAX)
    enc = np.log2(1 + rgb) / np.log2(1 + HDR_MAX)
    Image.fromarray((enc * 255 + 0.5).astype(np.uint8), 'RGB').save(out, optimize=True)
    print(f'  {HDRI[0]:<11} <- {HDRI[1]} (HDRI, log PNG)')


def main():
    force = '--force' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    print('Poly Haven assets ->', os.path.relpath(OUT, ROOT))
    for mid, slug in TERRAIN + SURFACES:
        material(mid, slug, force)
    hdri(force)
    credits = {
        'source': 'https://polyhaven.com',
        'license': 'CC0 1.0 (public domain)',
        'terrainLayers': [m for m, _ in TERRAIN],
        'materials': {m: f'https://polyhaven.com/a/{s}' for m, s in TERRAIN + SURFACES},
        'tileMetres': SCALES,
        'hdri': {HDRI[0]: f'https://polyhaven.com/a/{HDRI[1]}'},
        'hdriEncoding': {'file': f'{HDRI[0]}.png', 'max': HDR_MAX, 'decode': 'v = 2^(c * log2(1 + max)) - 1'},
    }
    with open(os.path.join(OUT, 'credits.json'), 'w') as fh:
        json.dump(credits, fh, indent=2)
    total = sum(os.path.getsize(os.path.join(OUT, n)) for n in os.listdir(OUT))
    print(f'done: {len(os.listdir(OUT))} files, {total / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
