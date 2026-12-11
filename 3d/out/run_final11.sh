#!/bin/bash
cd /home/user/DevWeb/3d
RQ=".venv/bin/python studio_spring/render_queue.py"
B=out/spring/iter_11/shots; O=out/spring/iter_11/final
r(){ n=$1; fr=$2; st=$3; res=$4; spp=$5; blk=$6
  $RQ --blend $B/$n.blend --shot $n --frames $fr --step $st --res $res --spp $spp --out $O/$n --block $blk --threads 3; }
r S4  0:23 2 1080x1920 24 2
r S5  0:31 2 1080x1920 24 2
r S2  0:31 1 720x1280 24 6
r S1  0:29 1 720x1280 12 6
r S3b 0:19 1 720x1280 14 6
r S3a 0:11 2 720x1280 14 6
r S0  0:23 2 720x1280 24 6
echo ALLDONE > out/final11_done.flag
