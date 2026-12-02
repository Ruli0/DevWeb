#!/usr/bin/env python3
"""
Buste d'un portrait en super-résolution (×4, EDSR d'OpenCV) + netteté douce → portrait4x.png (zone x 360→720, y 300→1230 du portrait 1080×1920, soit 1440×3720 px).
  python3 scripts/portrait-hd.py videos/dialogues/images/<perso>/base.png [...]
Modèle : /tmp/sr/EDSR_x4.pb (https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x4.pb, 38 Mo, hors dépôt) ; OpenCV 4.9 : pip install "opencv-contrib-python-headless==4.9.0.80" "numpy<2".
"""
import sys, os, cv2, numpy as np
sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(os.environ.get('EDSR', '/tmp/sr/EDSR_x4.pb')); sr.setModel('edsr', 4)
for f in sys.argv[1:]:
    im = cv2.imread(f); out_ = []
    for y0, y1 in ((300, 765), (765, 1230)):   # deux moitiés (économie de mémoire), recollées après
        out_.append(sr.upsample(im[max(0, y0 - 6):y1 + 6, 360:720]).astype(np.float32)[(6 if y0 > 300 else 0) * 4:(-6 * 4 if y1 < 1230 else None)])
    up = np.vstack(out_); flou = cv2.GaussianBlur(up, (0, 0), 1.6); net = np.clip(up + 0.5 * (up - flou), 0, 255).astype(np.uint8)
    out = os.path.join(os.path.dirname(f), 'portrait4x.png'); cv2.imwrite(out, net); print(out, net.shape, flush=True)
