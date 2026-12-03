#!/usr/bin/env bash
# Rend, pour chaque variante 1..10, 3 stills (Michael, Onyx, Lewis ; plan moyen de face, comptoir + accessoires) dans /tmp/lp2/var/
#   bash rendre-variantes.sh [1 2 3 ...]   puis   python3 composer-variantes.py
cd "$(dirname "$0")"; mkdir -p /tmp/lp2/var
for N in ${@:-1 2 3 4 5 6 7 8 9 10}; do for W in M O L; do
  node rendre.js image --t 36 --variante $N --ov "{\"who\":\"$W\",\"pose\":\"hold\",\"cam\":[0,0.55,3.05,0,0.36,0,28],\"state\":{\"mouth\":0}}" --out /tmp/lp2/var/v${N}_$W.png 2>&1 | grep -v triang
done; done
