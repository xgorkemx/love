#!/usr/bin/env python3
"""Bake what the Unity client needs to know about the body models' shape.

The Unity client lays a necklace over whatever is worn on the chest, and the
player build cannot read the body meshes' vertices at run time. This reads
them from the glTF files and writes, per body and per chest-covering part,
two maps of the rest shape between the waist and the shoulder line, in the
body's own space (x to its left, y up, z to its front; metres):

  parts   the top surface in 1.5 cm cells: [cell x, cell z, highest y, ...]
  fronts  the front surface in 1 cm cells: [cell x, cell y, furthest z in mm, ...]

Both are sampled over the triangles, not only at the vertices, so a large
flat panel has no holes.

    python3 tools/unity/bake_body.py

Output: unity/Assets/StreamingAssets/world/body.json
"""
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "unity", "Assets", "Resources", "G", "characters")
OUT = os.path.join(ROOT, "unity", "Assets", "StreamingAssets", "world", "body.json")
CELL = 0.015
FRONT_CELL = 0.01
FRONT_HALF_WIDTH = 0.2
STEP = 0.004
SHOULDER = {"male": 1.555, "female": 1.495}


def positions(doc, blob, accessor):
    acc = doc["accessors"][accessor]
    view = doc["bufferViews"][acc["bufferView"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride", 12)
    out = []
    for i in range(acc["count"]):
        out.append(struct.unpack_from("<3f", blob, start + i * stride))
    return out


def indices(doc, blob, accessor):
    acc = doc["accessors"][accessor]
    view = doc["bufferViews"][acc["bufferView"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    fmt, size = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}[acc["componentType"]]
    return [struct.unpack_from("<" + fmt, blob, start + i * size)[0] for i in range(acc["count"])]


def samples(a, b, c):
    """Points over a triangle, no further apart than STEP."""
    longest = max(sum((p[i] - q[i]) ** 2 for i in range(3)) ** 0.5 for p, q in ((a, b), (b, c), (c, a)))
    n = max(1, int(longest / STEP) + 1)
    for i in range(n + 1):
        for j in range(n + 1 - i):
            u, v = i / n, j / n
            w = 1.0 - u - v
            yield (a[0] * u + b[0] * v + c[0] * w, a[1] * u + b[1] * v + c[1] * w, a[2] * u + b[2] * v + c[2] * w)


def chest_part(name):
    """Parts that can lie under a necklace: skin, clothes and armour of the trunk."""
    if name in ("Body_Torso", "Body_UpperArms", "Body_Head"):
        return True
    if name.startswith("Hair_") or name in ("Eyes", "Brows", "East_StrawHat"):
        return False
    if name.endswith("_head") or "_hat_" in name or "_att_" in name or "Crest" in name:
        return False
    return name.startswith(("L_", "A_", "X_"))


def bake(gender):
    doc = json.load(open(os.path.join(SRC, "body_%s.gltf" % gender)))
    blob = open(os.path.join(SRC, doc["buffers"][0]["uri"]), "rb").read()
    shoulder = SHOULDER[gender]
    parts = {}
    fronts = {}
    box = {}
    for node in doc["nodes"]:
        name = node.get("name", "")
        if "mesh" not in node:
            continue
        pts = []
        tris = []
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            base = len(pts)
            got = positions(doc, blob, prim["attributes"]["POSITION"])
            pts += got
            idx = indices(doc, blob, prim["indices"]) if "indices" in prim else list(range(len(got)))
            for i in range(0, len(idx) - 2, 3):
                tris.append((base + idx[i], base + idx[i + 1], base + idx[i + 2]))
        box[name] = [round(min(p[i] for p in pts), 3) for i in range(3)] + [round(max(p[i] for p in pts), 3) for i in range(3)]
        if not chest_part(name):
            continue
        cells = {}
        front = {}
        for ia, ib, ic in tris:
            a, b, c = pts[ia], pts[ib], pts[ic]
            if max(a[1], b[1], c[1]) < 1.1 or min(a[1], b[1], c[1]) > shoulder or min(abs(a[0]), abs(b[0]), abs(c[0])) > 0.3:
                continue
            for x, y, z in samples(a, b, c):
                if y < 1.1 or y > shoulder or abs(x) > 0.3:
                    continue
                key = (int(x // CELL), int(z // CELL))
                if y > cells.get(key, -1e9):
                    cells[key] = y
                if abs(x) <= FRONT_HALF_WIDTH:
                    key = (int(x // FRONT_CELL), int(y // FRONT_CELL))
                    if z > front.get(key, -1e9):
                        front[key] = z
        if cells:
            flat = []
            for (cx, cz), y in sorted(cells.items()):
                flat += [cx, cz, round(y, 4)]
            parts[name] = flat
        if front:
            flat = []
            for (cx, cy), z in sorted(front.items()):
                flat += [cx, cy, int(round(z * 1000))]
            fronts[name] = flat
    return {"cell": CELL, "front_cell": FRONT_CELL, "shoulder": shoulder, "parts": parts, "fronts": fronts}, box


def main():
    out = {}
    for gender in ("male", "female"):
        out[gender], box = bake(gender)
        n = sum(len(v) // 3 for v in out[gender]["parts"].values())
        m = sum(len(v) // 3 for v in out[gender]["fronts"].values())
        print("%s: %d parts, %d top cells, %d front cells" % (gender, len(out[gender]["parts"]), n, m))
        if "-v" in sys.argv:
            for k in sorted(box):
                print("  ", k, box[k])
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT, ROOT), os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
