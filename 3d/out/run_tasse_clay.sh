#!/bin/bash
# Driver idempotent « La tasse » CLAY : 9 plans, 720x1280, 24 img/s natifs, Workbench/Eevee (JAMAIS Cycles), 1 thread, nice 15.
# Usage : out/run_tasse_clay.sh [--check] ; variables : LAYERS="clay depth mask" (defaut "clay depth"), SHOTS="P1 .. P9", CUBES=1 (decor provisoire),
#         RES=720x1280.   Relance = reprend (PNG existants sautes, *.part.png effaces).   --check : compte les images, ne rend rien.
# Un seul processus blender a la fois (verrou /tmp/tasse_clay.lock, distinct de /tmp/render.lock de render_queue).
cd /home/user/DevWeb/3d || exit 1
PY=.venv/bin/python; B=studio_spring/tasse_build.py
LAYERS=${LAYERS:-"clay depth"}; SHOTS=${SHOTS:-"P1 P2 P3 P4 P5 P6 P7 P8 P9"}; RES=${RES:-720x1280}
declare -A A=([P1]=0 [P2]=48 [P3]=108 [P4]=137 [P5]=156 [P6]=204 [P7]=264 [P8]=295 [P9]=355)
declare -A Z=([P1]=47 [P2]=107 [P3]=136 [P4]=155 [P5]=203 [P6]=263 [P7]=294 [P8]=354 [P9]=455)
EXTRA="--blend out/tasse/tasse_base.blend"   # scene de base (choregraphie lente) construite une fois, rouverte ensuite
[ -n "$CUBES" ] && EXTRA="--cubes ${CHARS:+--chars} --blend out/tasse/tasse_base_cubes.blend"
count() { n=0; for ((f=${A[$2]}; f<=${Z[$2]}; f++)); do [ -f "out/tasse/$1/$2/$(printf %04d $f).png" ] && n=$((n+1)); done; echo $n; }
if [ "$1" = "--check" ]; then
  tot=0; need=0
  for L in $LAYERS; do for S in $SHOTS; do n=$(count $L $S); e=$((Z[$S]-A[$S]+1)); printf "%-6s %s %3d/%3d\n" $L $S $n $e; tot=$((tot+n)); need=$((need+e)); done; done
  echo "TOTAL $tot/$need"; [ $tot -eq $need ] && exit 0 || exit 1
fi
if pgrep -f "render_queue.py --worker" >/dev/null; then echo "[tasse_clay] un rendu Cycles tourne : attente non bloquante, on continue en nice 15 / 1 thread (Workbench)"; fi
exec 9>/tmp/tasse_clay.lock; flock -n 9 || { echo "[tasse_clay] deja en cours"; exit 3; }
mkdir -p out/tasse; find out/tasse -name '*.part.png' -delete
for L in $LAYERS; do for S in $SHOTS; do
  n=$(count $L $S); e=$((Z[$S]-A[$S]+1))
  [ "$n" -eq "$e" ] && { echo "[tasse_clay] $L $S deja complet ($n)"; continue; }
  echo "[tasse_clay] $L $S ($n/$e) $(date +%T)"
  nice -n 15 $PY $B --shot $S --layer $L --res $RES $EXTRA 2>&1 | grep -E "TASSE_BUILD|ECHEC|^   -" || true
done; done
$0 --check
