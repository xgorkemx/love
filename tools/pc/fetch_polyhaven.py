"""Fetch the Poly Haven (CC0) PBR textures and sky HDRI used by the PC client.

Writes pc/assets/materials/<id>/{diff,nor,arm}.jpg (2K, OpenGL normals) and
pc/assets/sky/<id>.hdr plus pc/assets/materials/CREDITS.json.
Run: python3 tools/pc/fetch_polyhaven.py
"""
import json, os, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ROOT, 'pc', 'assets', 'materials')
SKY = os.path.join(ROOT, 'pc', 'assets', 'sky')
API = 'https://api.polyhaven.com'
RES = '2k'
UA = {'User-Agent': 'jade-caravan-asset-fetch'}

MATERIALS = {
    # terrain layers
    'grass': 'leafy_grass', 'steppe': 'sparse_grass', 'dryground': 'dry_ground_01', 'sand': 'coast_sand_01',
    'rock': 'cliff_side', 'gravel': 'gravel_road', 'forest': 'forest_ground_04', 'mud': 'brown_mud_dry',
    # architecture
    'wallstone': 'japanese_stone_wall', 'sandstone': 'large_sandstone_blocks_01', 'plaster': 'plastered_wall_02',
    'rammed': 'rough_plaster_03', 'paving': 'monastery_stone_floor', 'granite': 'granite_tile',
    'rooftiles': 'clay_roof_tiles', 'roofgrey': 'grey_roof_tiles', 'lacquer': 'lacquered_cherry_wood',
    'darkwood': 'dark_wood', 'planks': 'old_wood_floor', 'castle': 'castle_wall_slates',
    # Constantinople and the ravine: banded brick walls, marble, dark canyon rock
    'brick': 'medieval_red_brick', 'marble': 'marble_01', 'darkrock': 'dark_rock',
}
HDRIS = {'day': 'kloofendal_48d_partly_cloudy_puresky'}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def download(url, path):
    if os.path.exists(path):
        return
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(path + '.part', 'wb') as f:
        f.write(r.read())
    os.replace(path + '.part', path)


def main():
    credits = {'source': 'https://polyhaven.com', 'license': 'CC0 1.0 (public domain)', 'materials': {}, 'hdri': {}}
    for mid, slug in MATERIALS.items():
        files = get_json(f'{API}/files/{slug}')
        d = os.path.join(OUT, mid)
        os.makedirs(d, exist_ok=True)
        for out, key in (('diff', 'Diffuse'), ('nor', 'nor_gl'), ('arm', 'arm')):
            download(files[key][RES]['jpg']['url'], os.path.join(d, out + '.jpg'))
        info = get_json(f'{API}/info/{slug}')
        credits['materials'][mid] = {'slug': slug, 'url': f'https://polyhaven.com/a/{slug}', 'authors': list(info.get('authors', {}))}
        print('MAT', mid, slug)
    os.makedirs(SKY, exist_ok=True)
    for hid, slug in HDRIS.items():
        files = get_json(f'{API}/files/{slug}')
        download(files['hdri'][RES]['hdr']['url'], os.path.join(SKY, hid + '.hdr'))
        credits['hdri'][hid] = {'slug': slug, 'url': f'https://polyhaven.com/a/{slug}'}
        print('HDRI', hid, slug)
    json.dump(credits, open(os.path.join(OUT, 'CREDITS.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
