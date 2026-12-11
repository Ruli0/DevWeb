#!/bin/bash
# 10 images cles (1 par plan) clay + masque/reel sur P2/P5/P8 pour le test IoU ; reprend si relance. nice 10, 1 process.
cd /home/user/DevWeb/3d || exit 1
PY=.venv/bin/python; B=studio_spring/tasse_build.py
for pf in P1:24 P2:72 P3:126 P4:146 P5:180 P6:252 P7:284 P8:334 P9a:372 P9b:420; do
  nice -n 10 $PY $B --shot ${pf%%:*} --layer clay --frames ${pf##*:}:${pf##*:} 2>&1 | grep -E "TASSE_BUILD|ECHEC"
done
for pf in P2:72 P5:180 P8:334; do for L in mask real; do
  nice -n 10 $PY $B --shot ${pf%%:*} --layer $L --frames ${pf##*:}:${pf##*:} --res 360x640 2>&1 | grep -E "TASSE_BUILD|ECHEC"
done; done
echo SAMPLES_DONE
