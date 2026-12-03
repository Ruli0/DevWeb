#!/usr/bin/env bash
# Assemble : images 540x960 -> x2 (lanczos) 1080x1920 (muet) -> sous-titres jaunes -> sound design plage -> lowpoly2${SUF}-plage-final.mp4
#   bash assembler.sh [dossier_images=/tmp/lp2/fr] [suffixe, ex. -v04]
set -e
D=${1:-/tmp/lp2/fr}; SUF=${2:-}; H="$(cd "$(dirname "$0")" && pwd)"; R="$H/../.."; J="$R/videos/dialogues/amis-legumes-hb.json"; N=$(ls "$D"/f*.png | wc -l)
ffmpeg -y -loglevel error -framerate 30 -i "$D/f%05d.png" -vf "scale=1080:1920:flags=lanczos,format=yuv420p" -c:v libx264 -profile:v high -preset slow -crf 20 -r 30 -movflags +faststart "$H/lowpoly2${SUF}-plage-muet.mp4"
python3 "$R/scripts/sous-titres.py" "$J" "$H/lowpoly2${SUF}-plage-muet.mp4" "$H/lowpoly2${SUF}-plage-st-muet.mp4"
python3 "$R/scripts/sound-design.py" "$J" "$H/lowpoly2${SUF}-plage-st-muet.mp4" "$H/lowpoly2${SUF}-plage-final.mp4" --decor plage --coupes "$H/coupes.json"
ffmpeg -y -loglevel error -i "$H/lowpoly2${SUF}-plage-final.mp4" -ss 0.6 -frames:v 1 "$H/couverture-lowpoly2${SUF}.png"
echo "OK $N images -> $H/lowpoly2${SUF}-plage-final.mp4"
