#!/bin/bash
# Assemble les plans P1..P9 (durees FINAL §3 : 48,60,29,19,48,60,31,60,101 images = 456 = 19,0 s) a 24 img/s, SANS interpolation.
# Sorties : out/tasse/final/tasse_clay.mp4 (+ tasse_depth.mp4, tasse_mask.mp4 si les images existent).
# Usage : studio_spring/tasse_assemble.sh [clay|depth|mask ...]   (defaut : clay depth mask, ce qui est complet)
cd /home/user/DevWeb/3d || exit 1
declare -A A=([P1]=0 [P2]=48 [P3]=108 [P4]=137 [P5]=156 [P6]=204 [P7]=264 [P8]=295 [P9]=355)
declare -A Z=([P1]=47 [P2]=107 [P3]=136 [P4]=155 [P5]=203 [P6]=263 [P7]=294 [P8]=354 [P9]=455)
LAYERS=${@:-"clay depth mask"}
mkdir -p out/tasse/final; rc=0
for L in $LAYERS; do
  seq=out/tasse/final/seq_$L; rm -rf $seq; mkdir -p $seq; k=0; miss=0
  for S in P1 P2 P3 P4 P5 P6 P7 P8 P9; do
    for ((f=${A[$S]}; f<=${Z[$S]}; f++)); do
      src="$PWD/out/tasse/$L/$S/$(printf %04d $f).png"
      if [ -f "$src" ]; then ln -s "$src" "$seq/$(printf %04d $k).png"; else miss=$((miss+1)); fi
      k=$((k+1))
    done
  done
  if [ $miss -gt 0 ]; then echo "[assemble] $L : $miss/456 images manquantes -> saute (lancer out/run_tasse_clay.sh)"; rm -rf $seq; continue; fi
  ffmpeg -y -loglevel error -framerate 24 -i $seq/%04d.png -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p" \
    -c:v libx264 -preset medium -crf 14 -r 24 -movflags +faststart out/tasse/final/tasse_$L.mp4 || rc=1
  echo "[assemble] $L -> out/tasse/final/tasse_$L.mp4 : $(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=nb_read_frames,r_frame_rate -of csv=p=0 out/tasse/final/tasse_$L.mp4)"
  rm -rf $seq
done
exit $rc
