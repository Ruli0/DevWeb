"""Assemble la version BOITES : out/tasse/boxes/<Pn>/%04d.png -> final/tasse_boxes.mp4 (456 img, 24 img/s, 720x1280, sans interpolation),
tasse_boxes_son.mp4 (son tasse_sound.wav) et sheet_boxes.png (12 images). Echoue si : image manquante, taille != 720x1280, nb d'images != 456,
duree video != 19,000 s (+-0,05), ecart video/son > 0,05 s."""
import glob, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
from studio_spring import tasse_times as TT
OUT = os.path.join(ROOT, "out", "tasse"); FIN = os.path.join(OUT, "final")
seq = os.path.join(FIN, "seq_boxes")


def sh(*a):
    return subprocess.run(a, check=True, capture_output=True, text=True).stdout.strip()


def main():
    os.makedirs(FIN, exist_ok=True)
    subprocess.run(["rm", "-rf", seq]); os.makedirs(seq)
    k, miss = 0, []
    for n, (a, b, _l) in TT.shot_bounds().items():
        for f in range(a, b):
            p = os.path.join(OUT, "boxes", n, "%04d.png" % f)
            if not os.path.exists(p):
                miss.append(p)
            else:
                os.symlink(p, os.path.join(seq, "%04d.png" % f))
            k += 1
    assert k == TT.N == 456, (k, TT.N)
    if miss:
        sys.exit("%d images manquantes, ex. %s" % (len(miss), miss[0]))
    for f in sorted(glob.glob(seq + "/*.png"))[::40]:
        assert Image.open(f).size == (720, 1280), f
    v = os.path.join(FIN, "tasse_boxes.mp4")
    sh("ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", seq + "/%04d.png", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "medium",
       "-crf", "14", "-r", "24", "-movflags", "+faststart", v)
    wh = sh("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames", "-of", "csv=p=0", v)
    nb = int(sh("ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", v))
    dv = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v))
    assert wh.startswith("720,1280,24/1"), wh
    assert nb == 456, nb
    assert abs(dv - 19.0) < 0.05, dv
    wav = os.path.join(FIN, "tasse_sound.wav")
    ds = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav))
    assert abs(ds - dv) < 0.05, (ds, dv)
    vs = os.path.join(FIN, "tasse_boxes_son.mp4")
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "19.0", vs)
    dvs = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vs))
    print("OK video %s %d img %.3f s | son %.3f s | mux %.3f s" % (wh, nb, dv, ds, dvs))
    # planche : 12 images reparties, numero d'image
    fr = [12, 40, 70, 100, 130, 168, 220, 252, 300, 334, 372, 430]
    W, H = 216, 384
    S = Image.new("RGB", (6 * W, 2 * H), "white")
    for i, f in enumerate(fr):
        im = Image.open(os.path.join(seq, "%04d.png" % f)).convert("RGB").resize((W, H))
        ImageDraw.Draw(im).text((4, 4), str(f), fill=(0, 0, 0))
        S.paste(im, ((i % 6) * W, (i // 6) * H))
    S.save(os.path.join(FIN, "sheet_boxes.png"))
    subprocess.run(["rm", "-rf", seq])


if __name__ == "__main__":
    main()
