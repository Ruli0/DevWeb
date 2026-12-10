"""Montage final (it.8) : plans PNG -> MP4 H.264 yuv420p 24 fps 1080x1920 (/usr/bin/ffmpeg).

assemble(shots, out_mp4, audio=None) -> dict
  shots : [{"name": "S1", "dir": "out/.../S1", "frames": [a, b] (optionnel), "crossfade_in": False|True|N images}, ...]
  - le dossier contient %04d.png (paires) + manifest.json de render_queue (impaires = copie de la paire voisine) ;
    sans manifest, une frame impaire manquante est dupliquee depuis f-1.
  - plans 720x1280 upscales Lanczos x1,5 ; 1080x1920 gardes.
  - plan partiel : seules les frames presentes CONSECUTIVES sont gardees ; trou au milieu => plan supprime
    (jamais d'image brouillon etiree).
  - cadences mixtes : le dossier decrit des frames a 24 img/s ; manifest step=2 (impaires dupliquees = 12 img/s) ou step=1
    (S1, S2, S3b : toutes les frames rendues = 24 img/s natifs ; le manifest dit "step": 1, aucune frame impaire n'est
    alors remplacee par sa voisine paire).
  - "hold": N => maintien d'image figee : la derniere image est repetee N frames en fin de plan (0,25 s = 6).
  - coupes franches ; crossfade_in (4 images par defaut) = xfade avec le plan precedent.
  - piste audio silencieuse si audio=None. credits.txt ecrit a cote du MP4.
CLI : python assemble_video.py --selftest | --spec spec.json --out x.mp4
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

FFMPEG = "/usr/bin/ffmpeg"
FFPROBE = "/usr/bin/ffprobe"
W, H, FPS = 1080, 1920, 24
CRF = 14           # it.11 : 15 -> 14
GRAIN = 1          # grain de film temporel ~0,5 % (noise alls=1 sur 255 niveaux), masque le banding/bruit 8-24 spp
CREDITS = ("Spring Rig (CC-BY 4.0) Blender Foundation | studio.blender.org\n"
           "Phil - Sprite Fright, Blender Studio | studio.blender.org | CC-BY 4.0, modifie\n"
           "Decor : Poly Haven (CC0) | polyhaven.com\n"
           "Personnages modifies (pose, eclairage, materiaux) ; animation originale.\n")


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg: " + " ".join(cmd[:6]) + "\n" + r.stderr[-1500:])
    return r


def shot_frame_files(shot):
    """-> liste ordonnee de chemins PNG (impaires resolues), ou [] si plan inutilisable."""
    d = shot["dir"]
    man = {}
    mp = os.path.join(d, "manifest.json")
    if os.path.exists(mp):
        man = json.load(open(mp))
    a, b = shot.get("frames") or man.get("frames") or (None, None)
    if a is None:
        nums = sorted(int(f[:-4]) for f in os.listdir(d) if f.endswith(".png") and f[:-4].isdigit())
        if not nums:
            return []
        a, b = nums[0], nums[-1]
    dup = {int(k): v for k, v in man.get("dup", {}).items()}
    native = int(man.get("step", 2)) == 1          # step=1 : 24 img/s natifs, chaque frame a son PNG (aucun doublon)
    out = []
    for f in range(a, b + 1):
        src = f
        if f % 2 == 1 and not native:
            src = dup.get(f, f - 1)
        p = os.path.join(d, "%04d.png" % src)
        out.append(p if os.path.exists(p) else None)
    # plus long segment consecutif present qui commence a la premiere frame ; sinon trou => supprime
    present = [p is not None for p in out]
    if not any(present):
        return []
    first = present.index(True)
    last = len(present) - 1 - present[::-1].index(True)
    if not all(present[first:last + 1]):
        return []                                   # trou interne : plan supprime
    out = out[first:last + 1]
    out += [out[-1]] * max(0, int(shot.get("hold", 0) or 0))          # maintien d'image figee
    return out


def film_spec(final_dir, order=("S0", "S1", "S2", "S3a", "S3b", "S4", "S5"), holds=None, crossfade=None):
    """Spec de montage depuis out/spring/iter_9/final/<plan>/ : holds {plan: n} (defaut S0/S4 = 6), crossfade {plan: True|n}."""
    holds = {"S0": 6, "S4": 6} if holds is None else holds
    crossfade = crossfade or {}
    return [dict(name=n, dir=os.path.join(final_dir, n), hold=holds.get(n, 0), crossfade_in=crossfade.get(n, False))
            for n in order if os.path.isdir(os.path.join(final_dir, n))]


def _encode_shot(files, scale, path):
    tmp = tempfile.mkdtemp(prefix="asm_")
    try:
        for i, p in enumerate(files):
            os.symlink(os.path.abspath(p), os.path.join(tmp, "%05d.png" % i))
        vf = "scale=%d:%d:flags=lanczos,format=yuv420p" % (W, H) if scale else "format=yuv420p"
        _run([FFMPEG, "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-vf", vf,
              "-r", str(FPS), "-c:v", "ffv1", path])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _size(p):
    from PIL import Image
    return Image.open(p).size


def _join(a, b, n_xfade, out):
    if n_xfade:
        la = _nframes(a)
        off = (la - n_xfade) / FPS
        _run([FFMPEG, "-y", "-v", "error", "-i", a, "-i", b, "-filter_complex",
              "[0][1]xfade=transition=fade:duration=%f:offset=%f,format=yuv420p" % (n_xfade / FPS, off), "-r", str(FPS),
              "-c:v", "ffv1", out])
    else:
        _run([FFMPEG, "-y", "-v", "error", "-i", a, "-i", b, "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0,format=yuv420p",
              "-r", str(FPS), "-c:v", "ffv1", out])


def _nframes(p):
    r = _run([FFPROBE, "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
              "-of", "csv=p=0", p])
    return int(r.stdout.strip())


def assemble(shots, out_mp4, audio=None):
    out_mp4 = os.path.abspath(out_mp4)
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    work = tempfile.mkdtemp(prefix="asm_w_")
    kept, dropped = [], []
    try:
        clips = []
        for i, s in enumerate(shots):
            files = shot_frame_files(s)
            if len(files) < 2:
                dropped.append(s["name"])
                continue
            wpx, _ = _size(files[0])
            clip = os.path.join(work, "c%02d.mkv" % i)
            _encode_shot(files, scale=(wpx != W), path=clip)
            xf = s.get("crossfade_in", False)
            clips.append((clip, 4 if xf is True else int(xf or 0)))
            kept.append(dict(name=s["name"], frames=len(files)))
        if not clips:
            raise RuntimeError("aucun plan utilisable : %s" % dropped)
        cur = clips[0][0]
        for j, (c, xf) in enumerate(clips[1:]):
            nxt = os.path.join(work, "j%02d.mkv" % j)
            _join(cur, c, xf, nxt)
            cur = nxt
        dur = _nframes(cur) / FPS
        cmd = [FFMPEG, "-y", "-v", "error", "-i", cur]
        if audio:
            cmd += ["-i", audio]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        cmd += ["-vf", "noise=alls=%d:allf=t" % GRAIN, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(CRF), "-preset", "slow",
                "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-t", "%f" % dur, "-movflags", "+faststart", out_mp4]
        _run(cmd)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    with open(os.path.join(os.path.dirname(out_mp4), "credits.txt"), "w") as f:
        f.write(CREDITS)
    return dict(out=out_mp4, kept=kept, dropped=dropped, duration_s=round(dur, 3))


def probe(mp4):
    r = _run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
              "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames,duration", "-of", "json", mp4])
    return json.loads(r.stdout)["streams"][0]


def selftest():
    from PIL import Image, ImageDraw
    root = tempfile.mkdtemp(prefix="asm_self_")
    try:
        def mk(name, size, a, b, col, odd_in_manifest=True, holes=()):
            d = os.path.join(root, name)
            os.makedirs(d)
            even, dup = [], {}
            for f in range(a, b + 1):
                if f % 2 == 0 and f not in holes:
                    im = Image.new("RGB", size, col)
                    ImageDraw.Draw(im).rectangle([f * 3 % size[0], 10, f * 3 % size[0] + 40, 60], fill=(255, 255, 255))
                    im.save(os.path.join(d, "%04d.png" % f))
                    even.append(f)
                elif f % 2 == 1:
                    dup[str(f)] = f - 1
            json.dump(dict(frames=[a, b], rendered=even, dup=dup), open(os.path.join(d, "manifest.json"), "w"))
            return d
        s1 = mk("s1", (720, 1280), 2, 25, (30, 40, 90))             # 24 frames, 720p
        s2 = mk("s2", (720, 1280), 2, 25, (90, 40, 30))
        s3 = mk("s3", (1080, 1920), 2, 19, (40, 90, 40))            # 18 frames hero
        s4 = mk("s4", (720, 1280), 2, 13, (90, 90, 30), holes=(6,))  # trou -> supprime
        s5 = mk("s5", (720, 1280), 0, 9, (30, 90, 90))               # 10 frames, hold 6
        s6 = os.path.join(root, "s6")                               # step=1 : 8 frames natives (24 img/s)
        os.makedirs(s6)
        for f in range(8):
            Image.new("RGB", (720, 1280), (200, 30 + f * 20, 30)).save(os.path.join(s6, "%04d.png" % f))
        json.dump(dict(frames=[0, 7], step=1, rendered=list(range(8)), dup={}), open(os.path.join(s6, "manifest.json"), "w"))
        f6 = shot_frame_files(dict(name="S6", dir=s6))
        f2 = shot_frame_files(dict(name="S2", dir=s2))
        cad_ok = (len(set(f6)) == 8 and len(set(f2)) == len(f2) // 2)      # step=1 : 8 images distinctes ; step=2 : paires dupliquees
        print("[SELFTEST] cadence step=1 distinctes %d/8 ; step=2 distinctes %d/%d" % (len(set(f6)), len(set(f2)), len(f2)))
        out = os.path.join(root, "o", "t.mp4")
        res = assemble([dict(name="S1", dir=s1), dict(name="S2", dir=s2, crossfade_in=True), dict(name="S3", dir=s3),
                        dict(name="S4", dir=s4),
                        dict(name="S5", dir=s5, hold=6), dict(name="S6", dir=s6)], out)
        st = probe(out)
        exp = 24 + 24 - 4 + 18 + 10 + 6 + 8
        ok = (st["codec_name"] == "h264" and st["pix_fmt"] == "yuv420p" and st["r_frame_rate"] == "24/1"
              and (st["width"], st["height"]) == (W, H) and int(st["nb_frames"]) == exp and res["dropped"] == ["S4"] and cad_ok
              and os.path.exists(os.path.join(root, "o", "credits.txt")))
        print("[SELFTEST]", json.dumps(st), res, "attendu frames", exp)
        print("[SELFTEST]", "OK" if ok else "ECHEC")
        return 0 if ok else 1
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--spec")
    ap.add_argument("--out")
    ap.add_argument("--audio")
    ap.add_argument("--final-dir", help="construit la spec depuis out/spring/iter_9/final (holds S0/S4 = 6)")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    r = assemble(film_spec(a.final_dir) if a.final_dir else json.load(open(a.spec)), a.out, a.audio)
    print(json.dumps(r, indent=1))
