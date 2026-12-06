#!/bin/bash
# Downloads the free (Standard) Quaternius packs the PC client is built from into
# tools/pc/.cache/<pack>/ (not committed). All are CC0 except the Bestiary kit
# (Quaternius Asset License: use in games allowed, raw redistribution not allowed —
# so its files never go into the repository, only into the built game).
set -e
cd "$(dirname "$0")"; mkdir -p .cache
PACKS="universal-base-characters universal-animation-library universal-animation-library-2
modular-character-outfits-fantasy medieval-village-megakit fantasy-props-megakit stylized-nature-megakit
lowpoly-medieval-weapons bestiary-dungeon-monsters-kit"
for P in ${1:-$PACKS}; do
  [ -d ".cache/$P" ] && { echo "have $P"; continue; }
  G="https://quaternius.itch.io/$P"; T=$(mktemp -d); J=$T/cj
  curl -s -c $J -b $J -L "$G" -o $T/page.html
  C=$(grep -oE 'name="csrf_token" value="[^"]+"' $T/page.html | head -1 | sed 's/.*value="//;s/"//')
  U=$(curl -s -c $J -b $J -X POST --data-urlencode "csrf_token=$C" "$G/download_url" | python3 -c 'import sys,json;print(json.load(sys.stdin)["url"])')
  curl -s -c $J -b $J -L "$U" -o $T/dl.html
  C=$(grep -oE 'name="csrf_token" value="[^"]+"' $T/dl.html | head -1 | sed 's/.*value="//;s/"//')
  for ID in $(grep -oE 'data-upload_id="[0-9]+"' $T/dl.html | grep -oE '[0-9]+' | sort -u); do
    F=$(curl -s -c $J -b $J -e "$U" -X POST --data-urlencode "csrf_token=$C" "$G/file/$ID?source=game_download&after_download_lightbox=1&as_props=1" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("url",""))')
    [ -n "$F" ] && curl -s -L "$F" -o $T/$ID.zip && unzip -oq $T/$ID.zip -d ".cache/$P" && echo "got $P/$ID"
  done
  rm -r "$T"
done
# LowPoly RPG Characters (Quaternius, CC0) from OpenGameArt: base of the Armorer NPC
# (tools/pc/build_armorer.py).
if [ -z "$1" ] && [ ! -d ".cache/rpg-characters" ]; then
  T=$(mktemp -d)
  curl -s -L "https://opengameart.org/sites/default/files/rpg_characters_-_nov_2020.zip" -o $T/rpg.zip
  unzip -oq $T/rpg.zip -d ".cache/rpg-characters" && echo "got rpg-characters"
  rm -r "$T"
fi
