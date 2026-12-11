#!/bin/bash
# Driver idempotent « La tasse » CLAY : 10 plans (P1..P9b), 720x1280, 24 img/s natifs, Workbench/Eevee (JAMAIS Cycles), 1 thread, nice 10 (NICE=..).
# Usage : out/run_tasse_clay.sh [--check] ; variables : LAYERS="clay depth mask" (defaut "clay"), SHOTS="P1 .. P9b", CUBES=1 (decor provisoire),
#         RES=720x1280.   Relance = reprend (PNG existants sautes, *.part.png effaces).   --check : compte les images, ne rend rien.
# Un seul processus blender a la fois (verrou /tmp/tasse_clay.lock, distinct de /tmp/render.lock de render_queue).
cd /home/user/DevWeb/3d || exit 1
PY=.venv/bin/python; B=studio_spring/tasse_build.py
LAYERS=${LAYERS:-"clay"}; RES=${RES:-720x1280}
# plages = tasse_times (source unique), jamais en dur
declare -A A Z; PLANS=""
while read -r n a z; do A[$n]=$a; Z[$n]=$z; PLANS="$PLANS $n"; done < <($PY -c "
import sys; sys.path.insert(0,'.')
from studio_spring import tasse_times as T
for n,(a,b,l) in T.shot_bounds().items(): print(n,a,b-1)")
SHOTS=${SHOTS:-$PLANS}
EXTRA=""   # base reelle en cache : out/tasse/tasse_full_<times_hash>.blend (construite une fois, ~19 min, refusee si perimee)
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
# 2 passes : A = images PAIRES (guide utilisable a 12 img/s des la fin de la passe A), B = images IMPAIRES (24 img/s natifs complets)
countp() { n=0; e=0; for ((f=${A[$2]}+$3; f<=${Z[$2]}; f+=2)); do e=$((e+1)); [ -f "out/tasse/$1/$2/$(printf %04d $f).png" ] && n=$((n+1)); done; echo "$n $e"; }
for PASS in 0 1; do for L in $LAYERS; do for S in $SHOTS; do
  read n e < <(countp $L $S $PASS)
  [ "$n" -eq "$e" ] && continue
  echo "[tasse_clay] passe $PASS $L $S ($n/$e) $(date +%T)"
  nice -n ${NICE:-10} $PY $B --shot $S --layer $L --res $RES --frames $((A[$S]+PASS)):${Z[$S]} --step 2 $EXTRA 2>&1 | grep -E "TASSE_BUILD|ECHEC|^   -" || true
done; done; done
$0 --check
