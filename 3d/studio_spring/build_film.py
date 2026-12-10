"""Montage final : S1 rue -> S2 porte -> S3a portemanteau -> S3b -> S4 visage -> S5 voix. Usage : python studio_spring/build_film.py [--out out/final/mila_cafe_tiktok.mp4]"""
import argparse, os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio_spring import assemble_video as av, voice_mix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "out/spring/iter_8/final")
ORDER = ["S1", "S2", "S3a", "S3b", "S4", "S5"]
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(ROOT, "out/final/mila_cafe_tiktok.mp4"))
a = ap.parse_args()
shots, t, start = [], 0, {}
for n in ORDER:
    s = {"name": n, "dir": os.path.join(F, n)}
    if n == "S1":
        pass
    k = len(av.shot_frame_files(s)) if os.path.isdir(s["dir"]) else 0
    if k < 2:
        print("plan ignore :", n); continue
    start[n] = t / 24.0; t += k; shots.append(s)
total = t / 24.0
voice = os.path.join(ROOT, "assets/audio/voice_mila.wav")
audio = None
if "S5" in start:
    audio = os.path.join(os.path.dirname(a.out), "audio.m4a")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    try:  # it.9 : mixage sonore complet (sound_mix) ; repli sur l'ancien comportement (voix seule) si echec
        from studio_spring import sound_mix
        sound_mix.build_film_audio(shots, audio, voice)
    except Exception as e:
        print("sound_mix echec (%s) -> repli voice_mix" % e)
        voice_mix.build_audio(start["S5"], voice, total, audio)
print("duree %.2f s, plans %s, debut S5 %s" % (total, [s["name"] for s in shots], start.get("S5")))
print(av.assemble(shots, a.out, audio=audio))
