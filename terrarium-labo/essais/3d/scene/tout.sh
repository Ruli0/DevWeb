#!/bin/bash
# Rend les deux vidéos (3 processus taskset chacune), puis assemble. Usage : nohup bash tout.sh > /tmp/scene-tout.log 2>&1 &
cd "$(dirname "$0")/.."
W=${W:-900}; H=${H:-1600}; CPUS=${CPUS:-0,1,2}
for L in hb cine; do
  [ "$L" = hb ] && OUT=haut-bas-3d || OUT=cinema-3d
  S=$(date +%s)
  node scene/rendre.js tout --layout $L --w $W --h $H --preset rapide --procs 3 --cpus $CPUS --dir /tmp/fr-$L
  echo "RENDU $L : $(( $(date +%s) - S )) s"
  node scene/assembler.js --dir /tmp/fr-$L --out scene/$OUT.mp4 --cover scene/couverture-$OUT.png
done
echo FINI
