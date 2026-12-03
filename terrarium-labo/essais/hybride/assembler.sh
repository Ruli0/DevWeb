#!/usr/bin/env bash
# Assemble : images 540x960 -> x2 nearest 1080x1920 (muet) -> sous-titres jaunes -> sound design plage -> hybride-plage-final.mp4 + couverture
#   bash assembler.sh [dossier_images=/tmp/hy/fr] [facteur=2]
set -e
D=${1:-/tmp/hy/fr}; K=${2:-2}; H="$(cd "$(dirname "$0")" && pwd)"; R="$H/../.."; J="$R/videos/dialogues/amis-legumes-hb.json"; N=$(ls "$D"/f*.png | wc -l)
ffmpeg -y -loglevel error -framerate 30 -i "$D/f%05d.png" -vf "scale=1080:1920:flags=neighbor,format=yuv420p" -c:v libx264 -profile:v high -preset slow -crf 14 -r 30 -movflags +faststart "$H/hybride-plage-muet.mp4"
python3 "$R/scripts/sous-titres.py" "$J" "$H/hybride-plage-muet.mp4" "$H/hybride-plage-st-muet.mp4"
python3 "$R/scripts/sound-design.py" "$J" "$H/hybride-plage-st-muet.mp4" "$H/hybride-plage-final.mp4" --decor plage --coupes "$H/coupes.json"
ffmpeg -y -loglevel error -i "$H/hybride-plage-final.mp4" -ss 0.6 -frames:v 1 "$H/couverture-hybride.png"
echo "OK $N images -> $H/hybride-plage-final.mp4"
