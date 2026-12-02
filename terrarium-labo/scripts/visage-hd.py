#!/usr/bin/env python3
"""
Agrandit le visage d'un portrait (×4, super-résolution EDSR d'OpenCV) puis renforce légèrement la netteté → visage4x.png (zone x 340→740, y 640→960 du portrait 1080×1920).
  python3 scripts/visage-hd.py videos/dialogues/images/<perso>/base.png [...]
Modèle : /tmp/sr/EDSR_x4.pb (https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x4.pb, 38 Mo, hors dépôt).
Dépendance : pip install "opencv-contrib-python-headless==4.9.0.80" "numpy<2"  (OpenCV 5 ne lit plus ce modèle).
"""
import sys, os, cv2, numpy as np
sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(os.environ.get('EDSR', '/tmp/sr/EDSR_x4.pb')); sr.setModel('edsr', 4)
for f in sys.argv[1:]:
    im = cv2.imread(f); up = sr.upsample(im[640:960, 340:740]).astype(np.float32)
    flou = cv2.GaussianBlur(up, (0, 0), 1.6); net = np.clip(up + 0.55 * (up - flou), 0, 255).astype(np.uint8)   # netteté douce (unsharp mask)
    out = os.path.join(os.path.dirname(f), 'visage4x.png'); cv2.imwrite(out, net); print(out, net.shape)
