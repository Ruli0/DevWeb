#!/bin/bash
# idempotent (reprise) ; UN process Blender a la fois : color -> mask -> depth
cd /home/user/DevWeb/3d || exit 1
for L in color mask depth; do
  find out/tasse -name '*.part.png' -path '*boxes_v2*' -delete 2>/dev/null
  nice -n 5 .venv/bin/python studio_spring/tasse_boxes2.py --render --layer $L >> out/tasse/boxes_v2_render.log 2>&1
done
echo ALLDONE >> out/tasse/boxes_v2_render.log
