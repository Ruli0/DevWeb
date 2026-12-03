#!/usr/bin/env bash
# Assemble : images 270x480 -> x4 nearest 1080x1920 (muet) -> sous-titres jaunes -> sound design plage -> lowpoly-plage-final.mp4
#   bash assembler.sh [dossier_images=/tmp/lp/fr]
set -e
D=${1:-/tmp/lp/fr}; H="$(cd "$(dirname "$0")" && pwd)"; R="$H/../.."; J="$R/videos/dialogues/amis-legumes-hb.json"; N=$(ls "$D"/f*.png | wc -l)
ffmpeg -y -loglevel error -framerate 30 -i "$D/f%05d.png" -vf "scale=1080:1920:flags=neighbor,format=yuv420p" -c:v libx264 -profile:v high -preset slow -crf 14 -r 30 -movflags +faststart "$H/lowpoly-plage-muet.mp4"
python3 "$R/scripts/sous-titres.py" "$J" "$H/lowpoly-plage-muet.mp4" "$H/lowpoly-plage-st-muet.mp4"
python3 "$R/scripts/sound-design.py" "$J" "$H/lowpoly-plage-st-muet.mp4" "$H/lowpoly-plage-final.mp4" --decor plage --coupes "$H/coupes.json"
ffmpeg -y -loglevel error -i "$H/lowpoly-plage-final.mp4" -ss 0.6 -frames:v 1 "$H/couverture-lowpoly.png"
echo "OK $N images -> $H/lowpoly-plage-final.mp4"
