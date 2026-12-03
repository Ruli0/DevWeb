#!/usr/bin/env bash
# Gros plans des 3 visages à plusieurs angles : bash stills.sh sortie.png [opts-json] [yaws="0 -12 12 -20 20"] [distance=1.5] [t=36.9]
set -e; H="$(cd "$(dirname "$0")" && pwd)"; OUT=${1:-/tmp/hy_stills.png}; OPTS=${2:-"{}"}; YAWS=${3:-"0 -12 12 -20 20"}; D=${4:-1.5}; T=${5:-36.9}; TMP=$(mktemp -d /tmp/hy-st-XXXX)
for w in M O L; do for y in $YAWS; do taskset -c 0,1 node "$H/rendre.js" image --t $T --opts "$OPTS" --ov "{\"who\":\"$w\",\"yaw\":$y,\"d\":$D,\"fov\":24,\"aura\":1,\"cy\":1.42}" --out "$TMP/${w}_$y.png" >/dev/null; done
  ffmpeg -y -loglevel error $(for y in $YAWS; do echo -n "-i $TMP/${w}_$y.png "; done) -filter_complex "hstack=inputs=$(echo $YAWS | wc -w)" "$TMP/row_$w.png"; done
ffmpeg -y -loglevel error -i "$TMP/row_M.png" -i "$TMP/row_O.png" -i "$TMP/row_L.png" -filter_complex vstack=inputs=3 "$OUT"; echo "OK $OUT"
