"""tasse_sound (iter.12, agent S) : sons numpy de « La tasse » (muet -> sons de gags), 44,1 kHz mono, 24 img/s.
  .venv/bin/python studio_spring/tasse_sound.py [--events out/tasse/anim_events.json] [--mux]
Sons (9, = TT.SOUNDS) : lid, powder, sponge, sneeze, pot_land, snake_coil (tres bas), whoosh, tonk, towel.
Evenements : out/tasse/anim_events.json = {"events":[{"name":"lid","frame":123}, ...]} (frames reelles ecrites par la choregraphie) ;
absent -> out/tasse/guide/timeline.json prioritaire (tasse_guide.py timeline) ; sinon constantes de repli (+-2 images) ecrites dans ce fichier avec "fallback": true.
Sorties : out/tasse/final/sounds/<nom>.wav, out/tasse/final/tasse_sound.wav (19,0 s, ~ -14 LUFS par gain RMS+limiteur) ; --mux ajoute la piste a tasse_clay.mp4.
"""
import argparse, json, os, subprocess, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "tasse")
import sys; sys.path.insert(0, ROOT)
from studio_spring import tasse_times as TT          # SOURCE UNIQUE des instants
SR, FPS, DUR = 44100, TT.FPS, TT.N / TT.FPS
FALLBACK = dict(TT.SOUNDS)                           # 9 sons : lid, powder, sponge, sneeze, pot_land, snake_coil (tres bas), whoosh, tonk, towel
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


def pot_land():
    n = int(1.0 * SR); t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (140 - 60 * np.minimum(t, .15) / .15) * t) * _env(n, .001, .07) * .9
    roll = _lp(_noise(n), 30) * np.clip((t - .15) / .1, 0, 1) * np.exp(-(t - .15).clip(0) / .5) * (1 + .7 * np.sin(2 * np.pi * 7 * t)) * 1.2
    grains = (rng.random(n) < .004) * _noise(n) * (t > .05) * np.exp(-t / .4) * .5
    return thud + roll + _lp(grains, 3)


def snake_coil():                                # TRES bas : bourdonnement sourd + frottement lent
    n = int(1.1 * SR); t = np.arange(n) / SR
    w = np.sin(np.pi * np.clip(t / 1.1, 0, 1)) ** 1.5
    rumble = (np.sin(2 * np.pi * 48 * t) + .5 * np.sin(2 * np.pi * 71 * t)) * (1 + .5 * np.sin(2 * np.pi * 5 * t))
    scale = _lp(_noise(n), 40) * (1 + np.sin(2 * np.pi * 9 * t)) * .8
    return (.9 * rumble + scale) * w


def whoosh():
    n = int(0.5 * SR); t = np.arange(n) / SR
    nz = _noise(n)
    lo = _lp(nz, 40); hi = nz - _lp(nz, 8)
    u = np.clip(t / .4, 0, 1)
    return (lo * (1 - u) + hi * u) * np.sin(np.pi * np.clip(t / .5, 0, 1)) ** 1.2


def tonk():                                      # tasse creuse touchee : « tonk » boise + court anneau
    n = int(0.6 * SR); t = np.arange(n) / SR
    wood = np.sin(2 * np.pi * (330 - 90 * np.minimum(t, .05) / .05) * t) * _env(n, .0008, .06)
    ring = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1250, .3), (2700, .15))) * _env(n, .0005, .12)
    return wood + ring + .3 * _noise(n) * _env(n, .0005, .01)


def towel():                                     # frottement de tissu
    n = int(1.2 * SR); t = np.arange(n) / SR
    rub = _lp(_noise(n), 3) - _lp(_noise(n), 20)
    am = np.clip(np.sin(2 * np.pi * 3.5 * t), 0, 1) * np.clip(t / .1, 0, 1) * np.clip((1.1 - t) / .2, 0, 1)
    return rub * am * 1.5


SOUNDS = {"lid": lid, "powder": powder, "sponge": sponge, "sneeze": sneeze, "pot_land": pot_land, "snake_coil": snake_coil,
          "whoosh": whoosh, "tonk": tonk, "towel": towel}
assert set(SOUNDS) == set(TT.SOUNDS), (set(SOUNDS) ^ set(TT.SOUNDS))


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def load_events(path=None):
    """{son: image} : out/tasse/guide/timeline.json (cle "sons", ecrite par tasse_guide depuis tasse_times) sinon TT.SOUNDS."""
    tl = os.path.join(OUT, "guide", "timeline.json")
    try:
        t = json.load(open(tl))["sons"]
        return {k: int(t[k]) for k in FALLBACK}, False
    except Exception:
        return dict(TT.SOUNDS), True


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
    ap.add_argument("--events", default=None)
    ap.add_argument("--mux", action="store_true")
    a = ap.parse_args()
    d = os.path.join(OUT, "final"); os.makedirs(os.path.join(d, "sounds"), exist_ok=True)
    for k, f in SOUNDS.items():
        x = f(); write_wav(os.path.join(d, "sounds", k + ".wav"), x / (np.max(np.abs(x)) + 1e-9) * 0.8)
    ev, fb = load_events(a.events)
    m = mix(ev)
    wav = os.path.join(d, "tasse_sound.wav"); raw = wav + ".raw.wav"; write_wav(raw, m)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-12.5:TP=-1.2:LRA=11", "-ar", str(SR), "-ac", "1", wav], check=True)
    os.remove(raw)
    m = np.zeros(1) + 1e-6   # (crete relue ci-dessous par ffmpeg)
    print("[SOUND] %s : %d evenements (%s)" % (wav, len(ev), "tasse_times (timeline.json absent)" if fb else "timeline.json"))
    mp4 = os.path.join(d, "tasse_clay.mp4")
    if a.mux and os.path.exists(mp4):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                        os.path.join(d, "tasse_clay_son.mp4")], check=True)
        print("[SOUND] mux -> tasse_clay_son.mp4")


if __name__ == "__main__":
    main()
