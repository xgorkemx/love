#!/usr/bin/env bash
# Copies the game's assets from the Godot project (pc/) into the Unity project
# (unity/Assets/Resources/G), so both clients are built from one set of files.
# Run before opening or building the Unity project:  tools/unity/sync_assets.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
python3 - "$ROOT" <<'PY'
import os, shutil, sys
root = sys.argv[1]
src, dst = os.path.join(root, "pc", "assets"), os.path.join(root, "unity", "Assets", "Resources", "G")
SKIP = (".import", ".uid", ".meta")
n = 0
def copy(folder, only=None, base=src):
    global n
    for d, _, files in os.walk(os.path.join(base, folder)):
        for f in files:
            if f.endswith(SKIP) or (only and f not in only):
                continue
            s = os.path.join(d, f)
            t = os.path.join(dst, os.path.relpath(s, base))
            os.makedirs(os.path.dirname(t), exist_ok=True)
            if not os.path.exists(t) or os.path.getmtime(s) > os.path.getmtime(t) or os.path.getsize(s) != os.path.getsize(t):
                shutil.copy2(s, t)
            n += 1
for folder in ["architecture", "nature", "peaks", "creatures", "characters", "animations", "npcs", "weapons", "audio", os.path.join("ui", "teleport")]:
    copy(folder)
# pets and mounts: the models named in the baked pets.json alone (their
# textures are inside the .glb; the loose .jpg files are Godot's copies)
import json
pets_file = os.path.join(root, "unity", "Assets", "StreamingAssets", "world", "pets.json")
if os.path.exists(pets_file):
    wanted = {}
    for e in json.load(open(pets_file))["pets"]:
        folder, name = e["model"].split("/")
        wanted.setdefault(folder, set()).add(name)
    for folder, names in wanted.items():
        copy(folder, only=names)
copy("fonts", only={"Cinzel.ttf", "OFL.txt"})  # the start screens' lettering (SIL Open Font License)
copy("materials", only={"diff.jpg"})          # texture sets: the colour maps only
copy("data", base=os.path.join(root, "pc"))   # game data (monsters, items, ...)
# The two cities as this client builds them: the Blender kits (Dunhuang in
# tools/unity/dunhuang/out -> G/city1, Constantinople in tools/unity/city/out
# -> G/city2) and, for their surfaces, the texture sets' normal and
# AO/roughness/metal maps
for kit_dir, folder in (("dunhuang", "city1"), ("city", "city2")):
    kit = os.path.join(root, "tools", "unity", kit_dir, "out")
    if not os.path.isdir(kit):
        continue
    for f in sorted(os.listdir(kit)):
        if f.endswith((".glb", "_ao.jpg")) or f in (folder + ".json", "materials.json"):
            s, t = os.path.join(kit, f), os.path.join(dst, folder, f)
            os.makedirs(os.path.dirname(t), exist_ok=True)
            if not os.path.exists(t) or os.path.getmtime(s) > os.path.getmtime(t) or os.path.getsize(s) != os.path.getsize(t):
                shutil.copy2(s, t)
            n += 1
    sets = {v[0] for v in json.load(open(os.path.join(kit, "materials.json"))).values() if v[0]} \
        if os.path.exists(os.path.join(kit, "materials.json")) else set()
    for name in sorted(sets):
        copy(os.path.join("materials", name), only={"nor.jpg", "arm.jpg"})
# trees, bushes, rocks and plants scanned from nature (tools/unity/nature/out):
# the models in three levels of detail, their maps and the table that names them
scans = os.path.join(root, "tools", "unity", "nature", "out")
if os.path.isdir(scans):
    for f in sorted(os.listdir(scans)):
        if f.endswith((".glb", ".jpg", ".png")) or f == "nature.json":
            s, t = os.path.join(scans, f), os.path.join(dst, "nature2", f)
            os.makedirs(os.path.dirname(t), exist_ok=True)
            if not os.path.exists(t) or os.path.getmtime(s) > os.path.getmtime(t) or os.path.getsize(s) != os.path.getsize(t):
                shutil.copy2(s, t)
            n += 1
# the ground's layers carry their normal and AO/roughness maps too (Jade/Terrain)
world_file = os.path.join(root, "unity", "Assets", "StreamingAssets", "world", "world.json")
if os.path.exists(world_file):
    for name in json.load(open(world_file)).get("layers", []):
        copy(os.path.join("materials", name), only={"nor.jpg", "arm.jpg"})

# Unity names every asset by the GUID in its .meta file. Writing them here,
# derived from the path, gives the same GUIDs on every machine and run, so a
# cached Library stays valid and nothing is imported twice.
import hashlib
OWN_META = (".png", ".jpg", ".jpeg", ".tga", ".wav", ".ogg", ".mp3")
def meta(path, folder):
    m = path + ".meta"
    if path.lower().endswith(OWN_META):
        # Unity must write the .meta of an image or a sound itself: one that
        # holds only a GUID leaves every import setting at zero (for an image:
        # cube map, no compression).
        if os.path.exists(m) and "Importer:" not in open(m).read():
            os.remove(m)
        return
    if os.path.exists(m):
        return
    rel = os.path.relpath(path, os.path.join(root, "unity")).replace(os.sep, "/")
    guid = hashlib.md5(("jade:" + rel).encode()).hexdigest()
    with open(m, "w", newline="\n") as f:
        f.write("fileFormatVersion: 2\nguid: %s\n%s" % (guid, "folderAsset: yes\n" if folder else ""))
meta(dst, True)
for d, dirs, files in os.walk(dst):
    for x in dirs:
        meta(os.path.join(d, x), True)
    for x in files:
        if not x.endswith(".meta"):
            meta(os.path.join(d, x), False)
print("synced %d files into %s" % (n, dst))
PY
