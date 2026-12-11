#!/usr/bin/env bash
# Joins the pictures of the Unity player's film mode into the story film that
# loops behind the connect screen (unity/Assets/StreamingAssets/video/story.webm).
#
#   1. build a player (any desktop target), then let it shoot the film:
#        JadeCaravan -screen-width 1280 -screen-height 544 -screen-fullscreen 0 -jadefilm <folder>
#      (five shots of eight seconds at 24 pictures a second; "-jadefilmstills"
#      writes three pictures of each shot instead, to set the shots up, and a
#      file <folder>/shots.txt replaces the shots written in Film.cs)
#   2. tools/unity/make_film.sh <folder>
#
# VP8 in a .webm plays on every desktop platform of Unity's VideoPlayer.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
IN="${1:?the folder with the pictures f_00000.jpg ...}"
OUT="${2:-$ROOT/unity/Assets/StreamingAssets/video/story.webm}"
mkdir -p "$(dirname "$OUT")"
ffmpeg -y -loglevel error -framerate 24 -i "$IN/f_%05d.jpg" \
  -c:v libvpx -b:v 1300k -crf 10 -g 48 -auto-alt-ref 0 -deadline good -cpu-used 1 \
  -pix_fmt yuv420p -an "$OUT"
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,nb_frames -of default=nw=1 "$OUT"
