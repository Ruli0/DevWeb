"""check_audio (it.9, SON-B) : criteres Q1-Q12 du mix sonore -> JSON + GO/NOGO.

CLI : python -m studio_spring.check_audio [--video V.mp4] [--wav W.wav] [--timeline T.json] [--dir SHOTS_DIR]
        [--names S1,S2,..] [--out check_audio.json] [--no-rebuild]
Par defaut : out/spring/iter_9/sound/{mix.wav?}. Le WAV est celui ecrit par sound_mix a cote du m4a.
"""
import hashlib, json, os, subprocess, sys
import numpy as np
from . import sound_mix as sm, sound_timeline as stl

SR = 48000
FFPROBE = "/usr/bin/ffprobe"


def _onset(y, t, fps, win=0.12):
    """Instant d'attaque (s) autour de t dans la bande > 800 Hz : premier depassement de 35 % du max local."""
    h = np.abs(sm.sd.filt(y, lo=800.0, order=2))
    k = int(0.002 * SR)
    env = np.convolve(h, np.ones(k) / k, mode="same")
    a, b = max(0, int((t - win) * SR)), min(len(env), int((t + win) * SR))
    seg = env[a:b]
    if len(seg) < 10 or seg.max() < 1e-5:
        return None
    # on cherche le front du pic le plus proche de t
    pk = a + int(np.argmax(seg))
    base = np.median(seg)
    thr = base + 0.35 * (env[pk] - base)
    i = pk
    while i > a and env[i] > thr:
        i -= 1
    return i / SR


def run(wav, video=None, timeline=None, report=None, rebuild_shots=None, voice_path="assets/audio/voice_mila.wav"):
    x, sr = sm.read_wav(wav)
    tl = json.load(open(timeline))
    rep = json.load(open(report)) if report and os.path.exists(report) else {}
    res = {}
    fps = tl.get("fps", 24)
    fr = 1.0 / fps

    def put(q, ok, **kw):
        res[q] = dict(ok=bool(ok), **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in kw.items()})

    # Q1 crete
    pk = float(np.max(np.abs(x)))
    tp = sm.true_peak_db(x)
    put("Q1_peak", pk < 0.999 and tp <= -1.0, sample_peak=pk, true_peak_dbtp=tp)
    # Q2 loudness
    m = sm.ebur128(wav)
    put("Q2_lufs", m["lufs"] is not None and abs(m["lufs"] + 14) <= 1.0, lufs=m["lufs"], lra=m["lra"], s_max=m["s_max"])
    # Q3 voix - fond
    vmb = rep.get("voice_minus_bg_db")
    put("Q3_voice_priority", vmb is not None and vmb >= 12.0 and (m["m_max"] or -99) >= -12.0, voice_minus_bg_db=vmb, m_max=m["m_max"], s_max=m["s_max"])
    # Q4/Q5 attaques
    tol = (2 if tl["fallback"] else 1) * fr + 0.012
    ymono = x.mean(axis=1) if x.ndim == 2 else x
    for q, pred in (("Q4_latch", lambda e: e["stem"] in ("door_latch",)), ("Q5_steps", lambda e: e["stem"].startswith("step_wet"))):
        errs = []
        for e in [e for e in tl["events"] if pred(e)]:
            o = _onset(ymono, e["t"], fps)
            errs.append(None if o is None else o - e["t"])
        good = [abs(v) for v in errs if v is not None]
        # tolerance inferieure : le son peut preceder de 0..20 ms ; reverb/pre-delay ne decalent pas l'attaque
        put(q, bool(good) and max(good) <= tol and len(good) == len(errs), n=len(errs), max_err_s=max(good) if good else None, tol_s=tol)
    # Q6 trous
    gap = rep.get("longest_gap_s")
    lvl = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
    q = (lvl < sm.lin(-60)).astype(np.int8)
    d = np.diff(np.concatenate([[0], q, [0]]))
    s_, e_ = np.where(d == 1)[0], np.where(d == -1)[0]
    gap = float((e_ - s_).max() / SR) if len(s_) else 0.0
    put("Q6_gaps", gap <= 0.3, longest_gap_s=gap)
    # Q7 duree audio / video apres mux
    if video and os.path.exists(video):
        def dur(stream):
            r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", stream, "-show_entries", "stream=duration", "-of", "csv=p=0", video],
                               capture_output=True, text=True)
            return float(r.stdout.strip().split("\n")[0])
        dv, da = dur("v:0"), dur("a:0")
        put("Q7_av_sync", abs(dv - da) <= 1.0 / 24 + 1e-3, video_s=dv, audio_s=da, wav_s=len(x) / SR)
        r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,sample_rate,channels",
                            "-of", "json", video], capture_output=True, text=True)
        st = json.loads(r.stdout)["streams"][0]
        put("Q8_codec", st["codec_name"] == "aac" and int(st["sample_rate"]) == 48000 and st["channels"] == 2, **st)
    else:
        put("Q7_av_sync", abs(len(x) / SR - tl["total_s"]) <= 1.0 / 48000 * 2, wav_s=len(x) / SR, total_s=tl["total_s"], note="pas de video")
    # Q9 voix dans S5 (energie 300-3000 Hz dans la fenetre de parole, non nulle et jusqu'a la fin de la parole)
    if tl.get("voice"):
        t0 = tl["voice"]["t"]
        v = sm.sd.filt(ymono, lo=300.0, hi=3000.0, order=2)
        a, b = int(t0 * SR), min(len(v), int((t0 + 1.24) * SR))
        bg = np.sqrt(np.mean(v[int(max(0, t0 - 0.6) * SR):int(max(0, t0 - 0.1) * SR)] ** 2) + 1e-12)
        tail = v[b - int(0.25 * SR):b]
        voice_tail_db = sm.db(sm.rms(tail)) - sm.db(bg)
        put("Q9_voice_in_S5", b > a and sm.rms(v[a:b]) > 2 * bg and voice_tail_db > 6, window_db_over_pre=sm.db(sm.rms(v[a:b])) - sm.db(bg),
            tail_over_pre_db=voice_tail_db, end_t=len(x) / SR, speech_end_t=t0 + 1.24)
    # Q10 clics aux bords
    edge = np.abs(x[:2]).max() + np.abs(x[-2:]).max()
    put("Q10_edges", edge < 0.01, first_last_samples=float(edge))
    # Q11 determinisme
    if rebuild_shots:
        h1 = hashlib.md5(open(wav, "rb").read()).hexdigest()
        tmp = os.path.join(os.path.dirname(wav), "_rebuild.m4a")
        sm.build_film_audio(rebuild_shots, tmp, voice_path, wav_only=True, report_path=os.path.join(os.path.dirname(wav), "_rebuild_report.json"))
        h2 = hashlib.md5(open(os.path.splitext(tmp)[0] + ".wav", "rb").read()).hexdigest()
        put("Q11_determinism", h1 == h2, md5=h1[:12])
        for f in ("_rebuild.wav", "_rebuild_report.json", "_rebuild.m4a", "timeline.json"):
            pass
    # Q12 mono
    if x.ndim == 2:
        mono = (x[:, 0] + x[:, 1]) / np.sqrt(2)
        dm = sm.db(sm.rms(mono)) - sm.db(sm.rms(x))
        put("Q12_mono", dm >= -3.0, mono_vs_stereo_db=dm)
    res["verdict"] = "GO" if all(v["ok"] for v in res.values() if isinstance(v, dict)) else "NOGO"
    res["red"] = [k for k, v in res.items() if isinstance(v, dict) and not v["ok"]]
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    sd_dir = "out/spring/iter_9/sound"
    wav = g("--wav", os.path.join(os.path.dirname(g("--video", "x/x")) or ".", "audio.wav") if "--video" in a else sd_dir + "/mix.wav")
    shots = None
    if "--dir" in a and "--no-rebuild" not in a:
        shots = [dict(name=n, dir=os.path.join(g("--dir"), n)) for n in g("--names", "S1,S2,S3a,S3b,S4,S5").split(",")
                 if os.path.isdir(os.path.join(g("--dir"), n))]
    r = run(wav, g("--video"), g("--timeline", sd_dir + "/timeline.json"), g("--report", sd_dir + "/mix_report.json"), shots)
    out = g("--out", sd_dir + "/check_audio.json")
    json.dump(r, open(out, "w"), indent=1)
    for k, v in r.items():
        if isinstance(v, dict):
            print("%-20s %s  %s" % (k, "OK " if v["ok"] else "ROUGE", {kk: vv for kk, vv in v.items() if kk != "ok"}))
    print("VERDICT", r["verdict"], r["red"])
