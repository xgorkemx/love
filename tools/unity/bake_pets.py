#!/usr/bin/env python3
"""Bake the pets and mounts of the Godot client for the Unity client.

Reads pc/scripts/logic/item_mall.gd (const PETS, PET_DEFAULTS), the model
table of pc/scripts/world/pet_model.gd (const DEFS), the growth numbers of
pc/scripts/logic/pet_growth.gd and the saddles of pc/assets/mounts/mounts.json,
and writes unity/Assets/StreamingAssets/world/pets.json.

Only the animals rigged on the project's four-legged skeletons are taken
(the ones whose model has the clips Idle / Walk / Run): five that collect,
five that fight and the ten mounts. The four older pets (bee, hummingbird,
penguin, dog) are left out, and said so.

The Unity client keeps no gold on the ground (it goes straight to the purse),
so "prefer gold" becomes "the most valuable drop first".

    python3 tools/unity/bake_pets.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PC = os.path.join(ROOT, "pc")
OUT = os.path.join(ROOT, "unity", "Assets", "StreamingAssets", "world", "pets.json")

DESC = {
    "pet_piglet": "Sniffs out the most valuable drop first, then collects the rest.",
    "pet_kitten": "Pounces on gear before anything else: equipment comes first.",
}


def literal(text, name, open_ch, close_ch):
    """The literal of `const name := {...}` / `[...]` as Python data."""
    start = text.index("const %s := %s" % (name, open_ch)) + len("const %s := " % name)
    depth, i, in_string = 0, start, False
    while True:
        ch = text[i]
        if ch == '"' and text[i - 1] != "\\":
            in_string = not in_string
        elif not in_string:
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    break
        i += 1
    body = text[start:i + 1]
    body = "\n".join(l for l in body.split("\n") if not l.strip().startswith("#"))
    body = re.sub(r",(\s*[}\]])", r"\1", body)        # trailing commas
    return json.loads(body)


def number(text, name):
    return float(re.search(r"const %s := ([-0-9.]+)" % name, text).group(1))


def main():
    mall = open(os.path.join(PC, "scripts", "logic", "item_mall.gd"), encoding="utf-8").read()
    pets = literal(mall, "PETS", "[", "]")
    defaults = literal(mall, "PET_DEFAULTS", "{", "}")
    models = literal(open(os.path.join(PC, "scripts", "world", "pet_model.gd"), encoding="utf-8").read(), "DEFS", "{", "}")
    growth_src = open(os.path.join(PC, "scripts", "logic", "pet_growth.gd"), encoding="utf-8").read()
    growth = {k.lower(): number(growth_src, k) for k in
              ["SIZE_MIN", "SIZE_MAX", "POWER_MIN", "POWER_MAX", "CD_MIN_LV", "CD_MAX_LV", "CRIT_BONUS", "EFFECT_MIN", "EFFECT_MAX"]}
    mount_src = open(os.path.join(PC, "scripts", "world", "mount.gd"), encoding="utf-8").read()
    seat_adj = literal(mount_src, "SEAT_ADJ", "{", "}")
    seats = json.load(open(os.path.join(PC, "assets", "mounts", "mounts.json")))
    out, left = [], []
    for p in pets:
        m = models.get(p["model"], {})
        if "walk" not in m:
            left.append(p["name"])
            continue
        folder = "mounts" if p["kind"] == "mount" else "pets"
        if not os.path.exists(os.path.join(PC, "assets", folder, p["model"] + ".glb")):
            left.append(p["name"])
            continue
        e = {"id": p["id"], "name": p["name"], "kind": p["kind"], "price": p["price"], "desc": DESC.get(p["id"], p["desc"]),
             "model": "%s/%s.glb" % (folder, p["model"]), "scale": m["scale"], "h": m["h"]}
        if p["kind"] == "pickup":
            for k in ("range", "speed", "prefer"):
                e[k] = p.get(k, defaults[k])
        elif p["kind"] == "attack":
            for k in ("mult", "cd", "crit", "finisher"):
                e[k] = p.get(k, defaults[k])
            if "status" in p:
                e["status"] = p["status"]
            e["acts"] = m.get("acts", [])
        else:
            e["speed"] = p["speed"]
            e["walk_v"] = m.get("walk_v", 1.8)
            e["run_v"] = m.get("run_v", 9.5)
            s = seats.get(p["model"], {})
            e["seat"] = s.get("seat", [0.0, 1.4 / m["scale"], 0.0])
            e["girth"] = s.get("girth", 0.3)
            e["seat_adj"] = seat_adj.get(p["model"], [0.0, 0.0])
        out.append(e)
    data = {"growth": growth, "seat_up": number(mount_src, "SEAT_UP"), "seat_back": number(mount_src, "SEAT_BACK"), "pets": out}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    kinds = {}
    for e in out:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    print("wrote %s: %s, %d bytes" % (os.path.relpath(OUT, ROOT), ", ".join("%d %s" % (n, k) for k, n in sorted(kinds.items())), os.path.getsize(OUT)))
    if left:
        print("  left out (no walking rig): " + ", ".join(left))


if __name__ == "__main__":
    main()
