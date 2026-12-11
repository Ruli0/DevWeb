#!/bin/bash
# Assemble les plans P1..P9b (durees de tasse_times : 48,60,30,18,48,60,32,48,64,48 images = 456 = 19,0 s) a 24 img/s, SANS interpolation.
# Sorties : out/tasse/final/tasse_clay.mp4 (+ tasse_depth.mp4, tasse_mask.mp4 si les images existent).
# Usage : studio_spring/tasse_assemble.sh [clay|depth|mask ...]   (defaut : clay depth mask, ce qui est complet)
cd /home/user/DevWeb/3d || exit 1
# plages lues dans tasse_times (source unique) : P9a 344-407, P9b 408-455
declare -A A Z; PLANS=""
while read -r n a z; do A[$n]=$a; Z[$n]=$z; PLANS="$PLANS $n"; done < <(.venv/bin/python -c "
import sys; sys.path.insert(0,'.')
from studio_spring import tasse_times as T
for n,(a,b,l) in T.shot_bounds().items(): print(n,a,b-1)")
# HALF=1 : apercu 12 img/s = images PAIRES GLOBALES seulement (utile tant que la passe impaire du driver n'est pas finie) -> tasse_<couche>_12fps.mp4
LAYERS=${@:-"clay depth mask"}
STEP=${HALF:+2}; STEP=${STEP:-1}; FR=$((24/STEP)); SUF=${HALF:+_12fps}; NEED=$((456/STEP))
mkdir -p out/tasse/final; rc=0
for L in $LAYERS; do
  seq=out/tasse/final/seq_$L; rm -rf $seq; mkdir -p $seq; k=0; miss=0
  for S in $PLANS; do
    for ((f=${A[$S]}; f<=${Z[$S]}; f+=STEP)); do
      src="$PWD/out/tasse/$L/$S/$(printf %04d $f).png"
      if [ -f "$src" ]; then ln -s "$src" "$seq/$(printf %04d $k).png"; else miss=$((miss+1)); fi
      k=$((k+1))
    done
  done
  if [ $miss -gt 0 ]; then echo "[assemble] $L : $miss/$NEED images manquantes -> saute (lancer out/run_tasse_clay.sh)"; rm -rf $seq; continue; fi
  # (2) taille 9:16 EXACTE de chaque PNG, uniforme, 720x1280 ou 1080x1920 ; (4) zone de securite TikTok (marges 10 % haut/bas) sur le masque
  if ! .venv/bin/python - "$seq" "$L" <<'PYEOF'
import sys, os, glob
from PIL import Image
seq, layer = sys.argv[1], sys.argv[2]
sizes = {}
for f in sorted(glob.glob(seq + "/*.png")):
    sizes.setdefault(Image.open(f).size, []).append(f)
if len(sizes) != 1 or list(sizes)[0] not in ((720, 1280), (1080, 1920)):
    print("[assemble] ECHEC %s : tailles PNG %s (attendu uniquement 720x1280 ou 1080x1920, 9:16 exact)" % (layer, {k: len(v) for k, v in sizes.items()}))
    sys.exit(1)
if layer == "mask":
    import numpy as np
    bad = 0
    fs = sorted(glob.glob(seq + "/*.png"))
    for f in fs[::12]:
        a = np.asarray(Image.open(f).convert("RGB")).sum(axis=2) > 0
        h = a.shape[0]; m = int(0.10 * h)
        sub = a[:, :]
        if a[:m].mean() > 0.0 and False:
            pass
        # personnages/objets (hors sol/mur/table gris) : on ne mesure que le rouge pur (ELLE) et le bleu pur (LUI) = visages/corps cles
        im = np.asarray(Image.open(f).convert("RGB")).astype(int)
        key = ((im[..., 0] > 200) & (im[..., 1] < 50) & (im[..., 2] < 50)) | ((im[..., 2] > 200) & (im[..., 0] < 50) & (im[..., 1] < 50))
        if key.sum() and (key[:m].sum() + key[-m:].sum()) / key.sum() > 0.5:
            bad += 1
    print("[assemble] zone de securite 10 %% : %d/%d images echantillonnees avec >50 %% des personnages dans les marges haut/bas%s" % (bad, len(fs[::12]), " (AVERTISSEMENT)" if bad else ""))
PYEOF
  then rc=1; rm -rf $seq; continue; fi
  ffmpeg -y -loglevel error -framerate $FR -i $seq/%04d.png -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p" \
    -c:v libx264 -preset medium -crf 14 -r $FR -movflags +faststart out/tasse/final/tasse_$L$SUF.mp4 || rc=1
  wh=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 out/tasse/final/tasse_$L$SUF.mp4)
  case "$wh" in 720x1280|1080x1920) echo "[assemble] ffprobe width/height = $wh (9:16 OK)";; *) echo "[assemble] ECHEC : sortie $wh, attendu 720x1280 ou 1080x1920"; rc=1;; esac
  echo "[assemble] $L -> out/tasse/final/tasse_$L$SUF.mp4 : $(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=nb_read_frames,r_frame_rate -of csv=p=0 out/tasse/final/tasse_$L$SUF.mp4)"
  rm -rf $seq
done
[ -z "$HALF" ] && [ -f out/tasse/final/tasse_clay.mp4 ] && .venv/bin/python studio_spring/tasse_guide.py clips || true   # clips P1..P9b, 12 img/s, timecode
exit $rc
