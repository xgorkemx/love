"""Pack a character body (.gltf + .bin from build_characters.py) smaller, within core glTF 2.0:
  - skin weights as normalized unsigned bytes (glTF allows them; 4 bytes a vertex, not 16),
    rounded so each vertex's four still add up to exactly 1;
  - face shape keys (morph targets): displacements under EPS (0.2 mm on the face itself:
    Body_Head, Eyes, Brows; 1 mm on what rides on it: hair, hats, collars) are dropped, and
    every target is stored sparse (only the moving vertices) when that is smaller;
  - the buffer is written again without the gaps.
Usage: python3 pack_gltf.py body_female.gltf [more.gltf ...]   (rewrites them in place)"""
import json
import os
import sys

import numpy as np

CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
FACE_PARTS = ('Body_Head', 'Eyes', 'Brows')
EPS_FACE, EPS_RIDER = 0.0002, 0.001


def pack(path):
    d = json.load(open(path))
    binp = os.path.join(os.path.dirname(path), d['buffers'][0]['uri'])
    raw = open(binp, 'rb').read()
    acc, bv = d['accessors'], d['bufferViews']

    def view_bytes(i):
        v = bv[i]
        o = v.get('byteOffset', 0)
        return raw[o:o + v['byteLength']], v.get('byteStride')

    def read(a):
        A = acc[a]
        n, c, t = A['count'], NC[A['type']], CT[A['componentType']]
        out = np.zeros((n, c), t)
        if 'bufferView' in A:
            buf, stride = view_bytes(A['bufferView'])
            assert not stride or stride == c * np.dtype(t).itemsize, 'interleaved data is not handled'
            out = np.frombuffer(buf, t, n * c, A.get('byteOffset', 0)).reshape(n, c).copy()
        if 'sparse' in A:
            s = A['sparse']
            ib, _ = view_bytes(s['indices']['bufferView'])
            vb, _ = view_bytes(s['values']['bufferView'])
            idx = np.frombuffer(ib, CT[s['indices']['componentType']], s['count'], s['indices'].get('byteOffset', 0))
            out[idx] = np.frombuffer(vb, t, s['count'] * c, s['values'].get('byteOffset', 0)).reshape(-1, c)
        return out

    new = bytearray()
    views = []

    def add(data, target=None):
        while len(new) % 4:
            new.append(0)
        v = {'buffer': 0, 'byteOffset': len(new), 'byteLength': len(data)}
        if target:
            v['target'] = target
        new.extend(data)
        views.append(v)
        return len(views) - 1

    # which accessors are what
    eps_of, weights = {}, set()
    for node in d['nodes']:
        if 'mesh' not in node:
            continue
        eps = EPS_FACE if node['name'] in FACE_PARTS else EPS_RIDER
        for p in d['meshes'][node['mesh']]['primitives']:
            for k, a in p['attributes'].items():
                if k.startswith('WEIGHTS_'):
                    weights.add(a)
            for t in p.get('targets', []):
                for a in t.values():
                    eps_of[a] = min(eps_of.get(a, 1.0), eps)
    before = len(raw)
    old_views = {}
    for i, A in enumerate(acc):
        if i in weights and A['componentType'] == 5126:
            w = read(i).astype(np.float64)
            s = w.sum(1, keepdims=True)
            w = np.where(s > 0, w / np.where(s > 0, s, 1), w) * 255.0
            q = np.floor(w).astype(np.int32)
            # hand the rounding remainder to the largest fractions, so each row sums to 255
            short = np.where(s[:, 0] > 0, 255 - q.sum(1), 0)
            order = np.argsort(-(w - q), axis=1)
            for r in range(4):
                q[np.arange(len(q)), order[:, r]] += (short > r)
            A.pop('sparse', None)
            A['componentType'] = 5121
            A['normalized'] = True
            A['bufferView'] = add(q.astype(np.uint8).tobytes(), 34962)
            A.pop('byteOffset', None)
            A.pop('min', None)
            A.pop('max', None)
        elif i in eps_of and A['componentType'] == 5126:
            x = read(i).astype(np.float32)
            n = len(x)
            keep = np.abs(x).max(1) > eps_of[i]
            x[~keep] = 0.0
            idx = np.nonzero(keep)[0]
            if len(idx) == 0:
                idx = np.array([0])
            it, isz = (np.uint16, 5123) if n < 65536 else (np.uint32, 5125)
            A.pop('sparse', None)
            A.pop('bufferView', None)
            A.pop('byteOffset', None)
            if len(idx) * (12 + np.dtype(it).itemsize) < n * 12:
                A['sparse'] = {'count': int(len(idx)),
                               'indices': {'bufferView': add(idx.astype(it).tobytes()), 'componentType': isz},
                               'values': {'bufferView': add(x[idx].tobytes())}}
            else:
                A['bufferView'] = add(x.tobytes(), 34962)
            A['min'] = [float(v) for v in x.min(0)]
            A['max'] = [float(v) for v in x.max(0)]
        else:
            # everything else as it was: copy its view once
            for key in ('bufferView',):
                if key in A:
                    ov = A[key]
                    if ov not in old_views:
                        buf, _ = view_bytes(ov)
                        old_views[ov] = add(buf, bv[ov].get('target'))
                        if bv[ov].get('byteStride'):
                            views[old_views[ov]]['byteStride'] = bv[ov]['byteStride']
                    A[key] = old_views[ov]
            if 'sparse' in A:
                for part in ('indices', 'values'):
                    ov = A['sparse'][part]['bufferView']
                    if ov not in old_views:
                        buf, _ = view_bytes(ov)
                        old_views[ov] = add(buf)
                    A['sparse'][part]['bufferView'] = old_views[ov]
    for im in d.get('images', []):
        if 'bufferView' in im:
            ov = im['bufferView']
            if ov not in old_views:
                buf, _ = view_bytes(ov)
                old_views[ov] = add(buf)
            im['bufferView'] = old_views[ov]
    while len(new) % 4:
        new.append(0)
    d['bufferViews'] = views
    d['buffers'][0]['byteLength'] = len(new)
    open(binp, 'wb').write(bytes(new))
    with open(path, 'w') as f:
        json.dump(d, f, separators=(',', ':'))
    print('PACK %s: %.1f MB -> %.1f MB' % (os.path.basename(binp), before / 1e6, len(new) / 1e6))
    return len(new)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        pack(p)
