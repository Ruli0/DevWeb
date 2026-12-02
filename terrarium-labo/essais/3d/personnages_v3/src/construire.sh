#!/bin/bash
# Construit les 3 GLB : ./construire.sh [michael onyx lewis]
# Prérequis : python3 -m venv /tmp/venv-assets && /tmp/venv-assets/bin/pip install bpy numpy pillow ; ./telecharger.sh
set -e
H=$(cd "$(dirname "$0")" && pwd); PY=${PY:-/tmp/venv-assets/bin/python}; G=${GLB_TMP:-/tmp/w2/g}; mkdir -p $G
for n in ${@:-michael onyx lewis}; do
  $PY -I $H/textures.py $n
  $PY -I $H/build.py $n $G/$n.glb
  python3 $H/glb_patch.py $G/$n.glb $H/../$n.glb $n
done
