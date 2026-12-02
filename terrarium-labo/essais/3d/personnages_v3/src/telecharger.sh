#!/bin/bash
# Télécharge les FBX + textures Rocketbox (Business_Male_01/03/05) dans $RB_DIR (défaut /tmp/w/rb2)
set -e
RB=${RB_DIR:-/tmp/w/rb2}; B=https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/Assets/Avatars/Professions
declare -A P=([1]=m005 [3]=m020 [5]=m016)
mkdir -p $RB
for i in 1 3 5; do p=${P[$i]}
  curl -sf -o $RB/bm0$i.fbx $B/Business_Male_0$i/Export/Business_Male_0${i}_facial.fbx
  mkdir -p $RB/t$i
  for n in body_color body_normal head_color head_normal opacity_color; do
    curl -sf -o $RB/t$i/${p}_$n.tga $B/Business_Male_0$i/Textures/${p}_$n.tga || rm -f $RB/t$i/${p}_$n.tga   # BM05 n'a pas de cartes d'opacité
  done
done
