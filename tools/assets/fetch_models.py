#!/usr/bin/env python3
"""Download the free (CC0) 3D model packs listed in tools/assets/sources.json
into tools/.cache/raw/ and unpack them there.

    python3 tools/assets/fetch_models.py

Supported sources:
  kenney     kenney.nl asset page -> /download-link/<id> (needs the page cookie)
  itch       the *free* upload of an itch.io page that offers its download
             without payment (name-your-price "No thanks, just take me to the
             downloads"). Paid uploads are never requested.
  polyhaven  api.polyhaven.com glTF at the configured resolution.
Then run tools/blender/process_models.py to build the game assets.
"""
import http.cookiejar, json, os, re, sys, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(ROOT, 'tools', '.cache', 'raw')
UA = 'jade-caravan-asset-fetch'


def opener():
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.addheaders = [('User-Agent', UA)]
    return op


def save(op, url, path, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with op.open(req, timeout=300) as r, open(path + '.part', 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(path + '.part', path)


def text(op, url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with op.open(req, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def fetch_kenney(pid, cfg, zpath):
    op = opener()
    page = text(op, 'https://kenney.nl/assets/' + cfg['slug'])
    m = re.search(r"data-download-id='([0-9a-f]+)'", page)
    if not m:
        raise RuntimeError('kenney: no download id on page')
    link = text(op, 'https://kenney.nl/download-link/' + m.group(1),
                headers={'Referer': 'https://kenney.nl/assets/' + cfg['slug']}).strip()
    url = json.loads(link).get('url') if link.startswith('{') else link
    save(op, url, zpath)


def fetch_itch(pid, cfg, zpath):
    op = opener()
    base = 'https://%s.itch.io/%s' % (cfg['user'], cfg['game'])
    page = text(op, base)
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    dl = json.loads(text(op, base + '/download_url', urllib.parse.urlencode({'csrf_token': csrf}).encode()))
    dpage = text(op, dl['url'])
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', dpage).group(1)
    uploads = re.findall(r'data-upload_id="(\d+)"[^>]*>.*?class="name" title="([^"]+)"', dpage, re.S)
    pick = [u for u, name in uploads if cfg['upload'].lower() in name.lower()]
    if not pick:
        raise RuntimeError('itch: no free upload matching %r (found %r)' % (cfg['upload'], uploads))
    res = json.loads(text(op, base + '/file/%s?source=game_download&after_download_lightbox=1' % pick[0],
                          urllib.parse.urlencode({'csrf_token': csrf}).encode(),
                          {'Referer': dl['url'], 'X-Requested-With': 'XMLHttpRequest'}))
    save(op, res['url'], zpath)


def fetch_polyhaven(slug, res, dest):
    op = opener()
    info = json.loads(text(op, 'https://api.polyhaven.com/files/' + slug))
    g = info['gltf'][res]['gltf']
    os.makedirs(dest, exist_ok=True)
    save(op, g['url'], os.path.join(dest, slug + '.gltf'))
    for rel, f in g['include'].items():
        p = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p):
            save(op, f['url'], p)


def main():
    src = json.load(open(os.path.join(HERE, 'sources.json')))
    os.makedirs(RAW, exist_ok=True)
    for pid, pack in src['packs'].items():
        cfg = pack['fetch']
        if cfg['type'] == 'polyhaven':
            for m in src['models']:
                if m['pack'] != pid:
                    continue
                dest = os.path.join(RAW, 'polyhaven', m['src'])
                if os.path.exists(os.path.join(dest, m['src'] + '.gltf')):
                    continue
                print('polyhaven', m['src'])
                fetch_polyhaven(m['src'], cfg.get('resolution', '1k'), dest)
            continue
        zpath = os.path.join(RAW, pid + '.zip')
        if not os.path.exists(zpath):
            print('download', pid)
            {'kenney': fetch_kenney, 'itch': fetch_itch}[cfg['type']](pid, cfg, zpath)
        out = os.path.join(RAW, pid)
        if not os.path.isdir(out):
            print('unpack', pid)
            with zipfile.ZipFile(zpath) as z:
                for n in z.namelist():
                    if n.startswith('/') or '..' in n.split('/'):
                        raise RuntimeError('unsafe zip entry ' + n)
                z.extractall(out)
    print('ok ->', RAW)


if __name__ == '__main__':
    sys.exit(main())
