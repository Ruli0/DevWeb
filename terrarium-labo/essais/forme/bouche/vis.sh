#!/bin/bash
# usage: vis.sh <dossier-sortie> ; rend 6 visèmes x 3 persos puis planche
cd /home/user/DevWeb/terrarium-labo/essais/forme/bouche/moteur; export OMP_NUM_THREADS=1
for p in michael onyx lewis; do node render.js stills --p $p --w 540 --view '{"x":407,"y":690,"w":270,"h":480}' --presets repos,aa,O,mm,ee,sourire --out ../$1 2>&1 | grep -i erreur; done
/tmp/venv-seg/bin/python ../planche.py ../$1 ../planche-$1.png
