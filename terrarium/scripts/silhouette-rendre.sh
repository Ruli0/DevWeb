#!/usr/bin/env bash
# Rend une vidéo « silhouette » de bout en bout : voix, rendu de l'unique étage, musique + boucle.
#   bash scripts/silhouette-rendre.sh <id>     (voix déjà préparées dans videos/voix-ia/<id>/f1 par scripts/silhouette-voix.py)
set -euo pipefail
ID="$1"; R="$(cd "$(dirname "$0")/.." && pwd)"; cd "$R"
python3 scripts/presentateur-voix.py "$ID" "videos/voix-ia/$ID/f1" < /dev/null
mkdir -p "videos/studio/$ID"
npm run video -- "$ID" --publier > "videos/studio/$ID/rendu.log" 2>&1
bash scripts/assembler-etages.sh "$ID"
echo "Vidéo : videos/studio/$ID/$ID-final.mp4"
