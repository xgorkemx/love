#!/usr/bin/env python3
"""Bake the quests of the Godot client for the Unity client.

The quests live in pc/scripts/logic/quests.gd (const DATA and NPC_NAMES).
This reads them and writes unity/Assets/StreamingAssets/world/quests.json,
in the order they are written there. An objective for a monster that does
not stand anywhere in the Unity world (world.json "monsters") is left out,
and said so, since it could never be met.

    python3 tools/unity/bake_quests.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "pc", "scripts", "logic", "quests.gd")
WORLD = os.path.join(ROOT, "unity", "Assets", "StreamingAssets", "world")


def block(text, name):
    """The dictionary literal of `const name := {...}` as Python data."""
    start = text.index("const %s := {" % name) + len("const %s := " % name)
    depth, i, in_string = 0, start, False
    while True:
        ch = text[i]
        if ch == '"' and text[i - 1] != "\\":
            in_string = not in_string
        elif not in_string:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
        i += 1
    body = text[start:i + 1]
    body = re.sub(r"(?m)^\s*#.*$", "", body)          # comment lines
    body = re.sub(r",(\s*[}\]])", r"\1", body)        # trailing commas
    return json.loads(body)


def main():
    text = open(SRC, encoding="utf-8").read()
    names = block(text, "NPC_NAMES")
    data = block(text, "DATA")
    world = json.load(open(os.path.join(WORLD, "world.json")))
    items = json.load(open(os.path.join(WORLD, "items.json")))["items"]
    standing = {m["k"] for m in world["monsters"]}
    monsters = json.load(open(os.path.join(ROOT, "pc", "data", "monsters.json")))
    roles = {p.get("npc_id") for p in world["people"]}
    quests = []
    for qid, q in data.items():
        objectives = []
        for o in q["objectives"]:
            o = dict(o)
            if o["type"] == "kill":
                if o["monster"] not in standing:
                    print("  %s: no %s stands in the Unity world, objective left out" % (qid, o["monster"]))
                    continue
                o.setdefault("label", "Defeat %s" % monsters.get(o["monster"], {}).get("name", o["monster"]))
            elif o["type"] == "collect":
                if o["item"] not in items:
                    print("  %s: item %s is not in items.json, objective left out" % (qid, o["item"]))
                    continue
                o.setdefault("label", "Collect %s" % items[o["item"]].get("name", o["item"]))
            objectives.append(o)
        if not objectives:
            print("  %s: nothing left to do, quest left out" % qid)
            continue
        for role in (q["giver"], q.get("turn_in", q["giver"])):
            if role not in roles:
                print("  %s: nobody in the Unity world is the %s" % (qid, role))
        q = dict(q, id=qid, objectives=objectives)
        quests.append(q)
    out = os.path.join(WORLD, "quests.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"npc_names": names, "quests": quests}, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote %s: %d quests, %d bytes" % (os.path.relpath(out, ROOT), len(quests), os.path.getsize(out)))


if __name__ == "__main__":
    main()
