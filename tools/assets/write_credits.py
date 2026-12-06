#!/usr/bin/env python3
"""Write public/assets/environment/CREDITS.md and copy the packs' licence
files into public/assets/environment/licenses/.

    python3 tools/assets/write_credits.py

Run after fetch_models.py / process_models.py / architecture.py.
"""
import json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENV = os.path.join(ROOT, 'public', 'assets', 'environment')
RAW = os.path.join(ROOT, 'tools', '.cache', 'raw')

src = json.load(open(os.path.join(HERE, 'sources.json')))
man = json.load(open(os.path.join(ENV, 'manifest.json')))['models']
mat = json.load(open(os.path.join(ENV, 'materials', 'polyhaven', 'credits.json')))

LIC = {
    'kenney-castle-kit': 'License.txt',
    'kenney-fantasy-town-kit': 'License.txt',
    'kaykit-medieval-hexagon': 'KayKit_Medieval_Hexagon_Pack_1.0_FREE/License.txt',
}
os.makedirs(os.path.join(ENV, 'licenses'), exist_ok=True)
for pid, rel in LIC.items():
    p = os.path.join(RAW, pid, rel)
    if os.path.exists(p):
        shutil.copy(p, os.path.join(ENV, 'licenses', pid + '.txt'))

L = []
w = L.append
w('# Environment asset credits\n')
w('Every third-party file under `public/assets/environment/` is listed here with its source and licence. '
  'Only free licences that allow commercial use are used: all third-party assets are **CC0 1.0** (public domain dedication). '
  'No paid content and no CC BY-NC content is included. Attribution is not required by CC0 but is given here anyway.\n')
w('Regenerate with `python3 tools/assets/write_credits.py`.\n')
w('## Packs\n')
w('| Pack | Author | Licence | Source |')
w('|---|---|---|---|')
for pid, p in src['packs'].items():
    w('| %s | %s | %s | %s |' % (p['title'], p['author'], p['license'], p['url']))
w('| Project architecture (tools/blender/architecture.py) | Jade Caravan Online | project-original | built procedurally in Blender 4.2 |')
w('')
w('Licence texts shipped with the packs: `licenses/`.\n')
for cat in ('castles', 'buildings', 'props'):
    rows = sorted((m for m in man.values() if m['category'] == cat), key=lambda m: m['id'])
    w('## %s (%d models)\n' % (cat.capitalize(), len(rows)))
    w('| File | Source asset | Author / pack | Licence | Triangles (LOD0 / LOD1) |')
    w('|---|---|---|---|---|')
    for m in rows:
        if m['license'] == 'project-original':
            srcs, who = 'procedural (`%s`)' % m['source'], 'Jade Caravan Online'
        else:
            srcs = '[%s](%s)' % (m['sourceFile'], m['source'])
            who = '%s, %s' % (m['author'], m['pack'])
        w('| `%s` | %s | %s | %s | %d / %d |' % (m['file'], srcs, who, m['license'], m['tris'][0], m['tris'][1]))
    w('')
w('## Materials (materials/polyhaven)\n')
w('| Surface | Poly Haven asset | Licence |')
w('|---|---|---|')
for k, url in mat['materials'].items():
    w('| %s | %s | CC0-1.0 |' % (k, url))
w('| sky HDRI | %s | CC0-1.0 |' % mat['hdri'])
w('')
w('## Libraries considered but not used\n')
w('- **Sketchfab**, **Blend Swap**: downloads need a signed-in account, which this build pipeline does not have; no model was taken from them. '
  'If models are added from Sketchfab later, check each model\'s licence individually, credit CC BY authors here, and never use CC BY-NC models.')
w('- **Quaternius**: the packs are served through Google Drive / poly.pizza, which this pipeline could not reach.')
w('- **ambientCG**, **cgbookcase** (CC0 textures): the Poly Haven texture set already covers every surface the game uses.')
w('- **KayKit** paid EXTRA / SOURCE editions: not used; only the free edition is downloaded.')
open(os.path.join(ENV, 'CREDITS.md'), 'w').write('\n'.join(L) + '\n')
print('wrote', os.path.join(ENV, 'CREDITS.md'))
