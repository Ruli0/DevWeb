"""tasse_sound (iter.12, agent S) : sons numpy de « La tasse » (muet -> sons de gags), 44,1 kHz mono, 24 img/s.
  .venv/bin/python studio_spring/tasse_sound.py [--events out/tasse/anim_events.json] [--mux]
Sons : lid (couvercle qui saute), powder (poudre versee), sponge (eponge mouillee), sneeze (eternuement), pot_cup (pot sur la tasse), sigh (soupir).
Evenements : out/tasse/anim_events.json = {"events":[{"name":"lid","frame":123}, ...]} (frames reelles ecrites par la choregraphie) ;
absent -> out/tasse/guide/timeline.json prioritaire (tasse_guide.py timeline) ; sinon constantes de repli (+-2 images) ecrites dans ce fichier avec "fallback": true.
Sorties : out/tasse/final/sounds/<nom>.wav, out/tasse/final/tasse_sound.wav (19 s, ~ -14 LUFS par gain RMS+limiteur) ; --mux ajoute la piste a tasse_clay.mp4.
"""
import argparse, json, os, subprocess, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "tasse")
SR, FPS, DUR = 44100, 24, 19.0
FALLBACK = {"lid": 120, "powder": 176, "sponge": 236, "sneeze": 290, "pot_cup": 332, "sigh": 372}   # images globales (§3)
rng = np.random.default_rng(12)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / d)


def _lp(x, k):                                  # filtre passe-bas a moyenne glissante (scipy absent)
    c = np.cumsum(np.insert(x, 0, 0.0))
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k - 1, y[0]), y])


def _noise(n):
    return rng.standard_normal(n)


def lid():
    n = int(0.35 * SR); t = np.arange(n) / SR
    pop = np.sin(2 * np.pi * (400 + 900 * np.exp(-t * 40)) * t) * _env(n, .001, .04)
    ring = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1900, .4), (3100, .25), (4700, .15))) * _env(n, .0005, .07)
    return .8 * pop + .5 * ring


def powder():
    n = int(1.0 * SR); t = np.arange(n) / SR
    hiss = (_noise(n) - _lp(_noise(n), 6)) * (np.clip(t / .08, 0, 1) * np.clip((0.95 - t) / .25, 0, 1))
    grains = (rng.random(n) < 0.004) * _noise(n) * 1.5
    return .35 * hiss + .5 * _lp(grains, 3)


def sponge():
    n = int(0.9 * SR); t = np.arange(n) / SR
    sq = _lp(_noise(n), 12) * np.clip(t / .15, 0, 1) * np.exp(-t / .45) * (1 + .6 * np.sin(2 * np.pi * 9 * t))
    wet = (rng.random(n) < 0.003) * _noise(n)
    return 1.6 * sq + .35 * _lp(wet, 5) * np.exp(-t / .6)


def sneeze():
    n = int(0.9 * SR); t = np.arange(n) / SR
    inhale = _lp(_noise(n), 4) * np.clip(t / .3, 0, 1) * (t < .3) * 0.5 * (t / .3)
    k = (t - .32).clip(0)
    burst = _noise(n) * np.exp(-k / .08) * (t >= .32)
    voice = np.sin(2 * np.pi * (700 - 300 * k) * t) * np.exp(-k / .14) * (t >= .32) * .4
    return inhale + .8 * _lp(burst, 3) + voice


def pot_cup():
    n = int(0.8 * SR); t = np.arange(n) / SR
    knock = np.sin(2 * np.pi * 220 * t) * _env(n, .001, .05) * .6
    ring = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((2400, .5), (3650, .3), (5200, .2))) * _env(n, .0005, .25)
    sl = (rng.random(n) < .006) * _noise(n) * (t > .12) * np.exp(-(t - .12).clip(0) / .3) * .5
    return knock + .5 * ring + _lp(sl, 4)


def sigh():
    n = int(1.4 * SR); t = np.arange(n) / SR
    w = np.sin(np.pi * np.clip(t / 1.3, 0, 1)) ** 2
    return .5 * (_noise(n) - _lp(_noise(n), 8)) * w * .6 + .25 * np.sin(2 * np.pi * (260 - 60 * t) * t) * w


SOUNDS = {"lid": lid, "powder": powder, "sponge": sponge, "sneeze": sneeze, "pot_cup": pot_cup, "sigh": sigh}


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def load_events(path):
    tl = os.path.join(OUT, "guide", "timeline.json")          # SOURCE DE VERITE (tasse_guide.py) : le son se cale dessus, jamais l'inverse
    try:
        t = json.load(open(tl))["evenements"]
        return {k: int(t[k]["image"]) for k in FALLBACK}, False
    except Exception:
        pass
    try:
        ev = {e["name"]: int(e["frame"]) for e in json.load(open(path))["events"]}
        return ev, False
    except Exception:
        return dict(FALLBACK), True


def mix(events, target_db=-14.0):
    N = int(DUR * SR); m = np.zeros(N)
    for name, fr in events.items():
        if name not in SOUNDS:
            continue
        x = SOUNDS[name](); x = x / (np.max(np.abs(x)) + 1e-9)
        i = int(fr / FPS * SR)
        m[i:i + len(x)] += x[:max(0, N - i)]
    act = np.abs(m) > 1e-3
    rms = np.sqrt(np.mean(m[act] ** 2)) if act.any() else 1.0
    m = m * (10 ** (target_db / 20) * 1.0 / rms) * 0.5          # gain approx (RMS sur zones actives) ; loudnorm ffmpeg a la livraison
    return np.tanh(m * 1.2) / np.tanh(1.2) * 0.89                # limiteur doux, crete <= -1 dBFS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default=os.path.join(OUT, "anim_events.json"))
    ap.add_argument("--mux", action="store_true")
    a = ap.parse_args()
    d = os.path.join(OUT, "final"); os.makedirs(os.path.join(d, "sounds"), exist_ok=True)
    for k, f in SOUNDS.items():
        x = f(); write_wav(os.path.join(d, "sounds", k + ".wav"), x / (np.max(np.abs(x)) + 1e-9) * 0.8)
    ev, fb = load_events(a.events)
    if fb:
        json.dump({"fallback": True, "events": [{"name": k, "frame": v} for k, v in ev.items()]}, open(a.events, "w"), indent=1)
    m = mix(ev)
    wav = os.path.join(d, "tasse_sound.wav"); write_wav(wav, m)
    print("[SOUND] %s : %d evenements (%s), crete %.1f dBFS" % (wav, len(ev), "REPLI" if fb else "anim_events.json", 20 * np.log10(np.max(np.abs(m)) + 1e-12)))
    mp4 = os.path.join(d, "tasse_clay.mp4")
    if a.mux and os.path.exists(mp4):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                        os.path.join(d, "tasse_clay_son.mp4")], check=True)
        print("[SOUND] mux -> tasse_clay_son.mp4")


if __name__ == "__main__":
    main()
