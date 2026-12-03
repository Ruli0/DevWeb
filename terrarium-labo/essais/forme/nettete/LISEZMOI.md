# Netteté : Real-ESRGAN x4plus (CPU)
Venv /tmp/venv-nettete (pip: torch, spandrel, opencv-python-headless, numpy<2). Poids (releases GitHub) dans /tmp/nettete-w : RealESRGAN_x4plus.pth, x4plus_anime_6B, realesr-animevideov3, realesr-general-x4v3, SwinIR BSRGAN GAN x4.
- sr.py : exécute un modèle par tuiles (spandrel). portrait_sr.py : 3 persos -> out/<perso>/portrait4x.png (+ _rgba.png avec alpha net). planche.py : planches.
- Lancer : OMP_NUM_THREADS=1 /tmp/venv-nettete/bin/python portrait_sr.py
