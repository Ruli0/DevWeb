"""Timeline sonore en secondes (it.9), sans audio : plans reels -> evenements.

build_timeline(shots, fps=24, events_path=...) -> {"total_s","fallback","shots":[{name,t0,t1,scene}],
  "events":[{id,stem,t,gain_db,pan,bus,reverb}], "voice":{"t","path"}, "scene_switch_t", ...}
shots = liste de dicts {name, dir, crossfade_in?} comme assemble_video.assemble.
CLI : python -m studio_spring.sound_timeline --selftest [--print]
"""
import json, os, sys, tempfile
from . import assemble_video as av

EVENTS_PATH = "out/spring/iter_9/sound/anim_events.json"
VOICE_PATH = "assets/audio/voice_mila.wav"
VOICE_OFFSET_S = 0.10
STEP_PERIOD_S = 60.0 / 112.0
STEP_FIRST_S = 0.10
STEP_END_MARGIN_S = 0.15
FALLBACK = dict(latch=4, bell=6, switch=12, wood_end=6, s3b=(8, 20), spoon_t=0.3, cup_t=0.8)
G = dict(step_wet=-14.0, step_wood=-16.0, latch=-10.0, bell=-16.0, cup=-28.0, spoon=-28.0, pad=-26.0, murmur=-24.0,
         rain_ext=-20.0, rain_int=-30.0, room=-42.0)


def _xf(s):
    v = s.get("crossfade_in", False)
    return 4 if v is True else int(v or 0)


def _fr(t, fps):
    return round(t * fps) / fps


def _load_events(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


def build_timeline(shots, fps=24, events_path=EVENTS_PATH, voice_path=VOICE_PATH):
    ev_json = _load_events(events_path) or {}
    fallback = False
    plan = []        # plans retenus
    t_cursor = 0.0
    prev_n = 0
    for s in shots:
        files = av.shot_frame_files(s)
        n = len(files)
        if n < 2:
            continue
        xf = _xf(s) if plan else 0
        t0 = t_cursor - xf / fps if plan else 0.0
        if plan:
            t0 = plan[-1]["t0"] + (prev_n - xf) / fps
        plan.append(dict(name=s["name"], n=n, xf=xf, t0=t0, t1=t0 + n / fps))
        prev_n = n
        t_cursor = t0 + n / fps
    total_s = (sum(p["n"] for p in plan) - sum(p["xf"] for p in plan)) / fps if plan else 0.0
    by = {p["name"]: p for p in plan}
    events = []

    def add(id_, stem, t, gain, pan, bus, rev):
        events.append(dict(id=id_, stem=stem, t=round(_fr(t, fps), 4), gain_db=gain, pan=pan, bus=bus, reverb=rev))

    # --- scenes
    switch_t = None
    scenes = {}
    s2 = by.get("S2")
    s2_frames = ev_json.get("S2", {}) if s2 else {}
    for p in plan:
        scenes[p["name"]] = "EXT" if p["name"] in ("S1", "S2") else "INT"
    if s2:
        if "door_open_start" in s2_frames and "door_open_end" in s2_frames:
            fs = int(s2_frames["door_open_start"])
            fe = int(s2_frames["door_open_end"])
            f_latch, f_bell, f_switch = fs, fs + 2, (fs + fe) // 2
        else:
            fallback = True
            f_latch, f_bell, f_switch = FALLBACK["latch"], FALLBACK["bell"], FALLBACK["switch"]
        switch_t = _fr(s2["t0"] + f_switch / fps, fps)
        add("S2_latch", "door_latch", s2["t0"] + f_latch / fps, G["latch"], 0.3, "foley", "rue")
        add("S2_bell", "bell", s2["t0"] + f_bell / fps, G["bell"], 0.3, "foley", "cafe")
        f_w = s2["n"] - FALLBACK["wood_end"]
        if f_w > f_switch:
            add("S2_step_wood", "step_wood_R", s2["t0"] + f_w / fps, G["step_wood"], 0.1, "foley", "cafe")
    elif "S1" in by:
        nxt = [p for p in plan if p["t0"] >= by["S1"]["t1"] - 1e-6 and scenes[p["name"]] == "INT"]
        switch_t = _fr(nxt[0]["t0"], fps) if nxt else None
    # S1 : pas
    s1 = by.get("S1")
    if s1:
        foot = ev_json.get("S1", {}).get("footfalls")
        k = 0
        if foot:
            for i, ff in enumerate(foot):
                side = "L" if str(ff.get("side", "LR"[i % 2])).upper().startswith("L") else "R"
                tt = s1["t0"] + int(ff["frame"]) / fps
                if tt <= s1["t1"] - 1.0 / fps:
                    add("S1_step%d" % i, "step_wet_" + side, tt, G["step_wet"], -0.15 if side == "L" else 0.15, "foley", "rue")
        else:
            fallback = True
            tt = s1["t0"] + STEP_FIRST_S
            while tt <= s1["t1"] - STEP_END_MARGIN_S:
                side = "L" if k % 2 == 0 else "R"
                add("S1_step%d" % k, "step_wet_" + side, tt, G["step_wet"], -0.15 if side == "L" else 0.15, "foley", "rue")
                k += 1
                tt += STEP_PERIOD_S
    s3b = by.get("S3b")
    if s3b:
        for i, f in enumerate(FALLBACK["s3b"]):
            if f < s3b["n"] - 1:
                add("S3b_step%d" % i, "step_wood_" + "LR"[i % 2], s3b["t0"] + f / fps, G["step_wood"], -0.2 + 0.1 * i, "foley", "cafe")
    s4 = by.get("S4")
    if s4:
        add("S4_spoon", "spoon", s4["t0"] + FALLBACK["spoon_t"], G["spoon"], 0.5, "foley", "cafe")
        if FALLBACK["cup_t"] < s4["n"] / fps - 0.2:
            add("S4_cup", "cup_clink", s4["t0"] + FALLBACK["cup_t"], G["cup"], 0.4, "foley", "cafe")
    # --- voix
    voice = None
    s5 = by.get("S5")
    if s5:
        voice = dict(t=round(s5["t0"] + VOICE_OFFSET_S, 4), path=voice_path)
    # --- lits (beds)
    first_ext = next((p for p in plan if scenes[p["name"]] == "EXT"), None)
    first_int = next((p for p in plan if scenes[p["name"]] == "INT"), None)
    if first_ext:
        events.append(dict(id="bed_rain", stem="rain", t=round(first_ext["t0"], 4), gain_db=G["rain_ext"], pan=0.0, bus="amb_ext",
                           reverb=None, gain_int_db=G["rain_int"], lowpass_int_hz=2000))
    if first_int:
        starts_int = first_int is plan[0]
        t_i = first_int["t0"] if (starts_int or switch_t is None) else switch_t
        events.append(dict(id="bed_murmur", stem="murmur", t=round(t_i, 4), gain_db=G["murmur"], pan=0.0, bus="amb_int", reverb=None))
    if plan:
        events.append(dict(id="bed_room_tone", stem="room_tone", t=0.0, gain_db=G["room"], pan=0.0, bus="room", reverb=None))
        pad_shot = next((by[n] for n in ("S3a", "S3b", "S4", "S5") if n in by), None)
        if pad_shot:
            events.append(dict(id="bed_pad", stem="pad", t=round(pad_shot["t0"], 4), gain_db=G["pad"], pan=0.0, bus="music",
                               reverb=None, duck_db=-12.0))
    events.sort(key=lambda e: (e["t"], e["id"]))
    return dict(total_s=round(total_s, 6), fallback=fallback, fps=fps, scene_switch_t=switch_t,
                shots=[dict(name=p["name"], t0=round(p["t0"], 6), t1=round(p["t1"], 6), scene=scenes[p["name"]]) for p in plan],
                events=events, voice=voice)


def write_timeline(tl, path="out/spring/iter_9/sound/timeline.json"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(tl, f, indent=1)


def format_table(tl):
    out = ["total %.3f s  fallback=%s  switch=%s" % (tl["total_s"], tl["fallback"], tl["scene_switch_t"])]
    for s in tl["shots"]:
        out.append("  plan %-4s %7.3f -> %7.3f  %s" % (s["name"], s["t0"], s["t1"], s["scene"]))
    for e in tl["events"]:
        out.append("  %7.3f  %-14s %-12s %-7s gain %+5.1f pan %+.2f rev %s" % (e["t"], e["id"], e["stem"], e["bus"], e["gain_db"], e["pan"], e["reverb"]))
    if tl["voice"]:
        out.append("  %7.3f  voix" % tl["voice"]["t"])
    return "\n".join(out)


# ------------------------------------------------------------------ selftest
def _mk(tmp, name, n, step=2):
    d = os.path.join(tmp, name)
    os.makedirs(d, exist_ok=True)
    for f in range(0, n, step):
        open(os.path.join(d, "%04d.png" % f), "wb").write(b"x")
    json.dump({"frames": [0, n - 1]}, open(os.path.join(d, "manifest.json"), "w"))
    return d


def selftest(show=False):
    ok = True

    def check(c, msg):
        nonlocal ok
        print(("OK   " if c else "FAIL ") + msg)
        ok &= bool(c)

    with tempfile.TemporaryDirectory() as tmp:
        N = dict(S0=24, S1=48, S2=36, S3a=24, S3b=36, S4=30, S5=35)
        dirs = {k: _mk(tmp, k, v, 1 if k == "S1" else 2) for k, v in N.items()}

        def sh(names, xf=None):
            return [dict(name=n, dir=dirs[n], crossfade_in=(xf or {}).get(n, False)) for n in names]

        full = ["S1", "S2", "S3a", "S3b", "S4", "S5"]
        ev = os.path.join(tmp, "none.json")
        # 1 coupes franches
        tl = build_timeline(sh(full), events_path=ev)
        exp = sum(N[k] for k in full) / 24
        check(abs(tl["total_s"] - exp) < 1e-6 and tl["fallback"], "coupes franches : total %.3f = %.3f, fallback" % (tl["total_s"], exp))
        check(abs(tl["voice"]["t"] - (tl["shots"][-1]["t0"] + 0.1)) < 1e-6, "voix a t0_S5+0,10")
        if show:
            print(format_table(tl))
        # 2 crossfade 4
        tl = build_timeline(sh(full, {"S2": True, "S5": 4}), events_path=ev)
        exp = (sum(N[k] for k in full) - 8) / 24
        check(abs(tl["total_s"] - exp) < 1e-6, "crossfade 4 : total %.3f = %.3f" % (tl["total_s"], exp))
        check(abs(tl["shots"][1]["t0"] - (N["S1"] - 4) / 24) < 1e-6, "t0_S2 = (n_S1-4)/24")
        # 3 S0 present
        tl = build_timeline(sh(["S0"] + full), events_path=ev)
        check(tl["shots"][0]["scene"] == "INT" and tl["shots"][1]["t0"] == N["S0"] / 24 and tl["scene_switch_t"] is not None,
              "S0 present : scene INT, S1 a %.3f" % tl["shots"][1]["t0"])
        # 4 S3a absent
        tl = build_timeline(sh(["S1", "S2", "S3b", "S4", "S5"]), events_path=ev)
        check([s["name"] for s in tl["shots"]] == ["S1", "S2", "S3b", "S4", "S5"] and
              any(e["id"] == "bed_pad" for e in tl["events"]), "S3a absent : pad sur S3b")
        # 5 S5 partiel (1 frame -> ignore) et plan vide
        d1 = _mk(tmp, "S5p", 1, 1)
        tl = build_timeline([sh(["S1"])[0], dict(name="S5", dir=d1)], events_path=ev)
        check(tl["voice"] is None and len(tl["shots"]) == 1, "S5 partiel (<2 frames) ignore, pas de voix")
        # 6 anim_events present
        evp = os.path.join(tmp, "ev.json")
        json.dump({"S1": {"footfalls": [{"frame": 3, "side": "L"}, {"frame": 16, "side": "R"}]},
                   "S2": {"door_open_start": 6, "door_open_end": 22}}, open(evp, "w"))
        tl = build_timeline(sh(full), events_path=evp)
        steps = [e for e in tl["events"] if e["id"].startswith("S1_step")]
        latch = [e for e in tl["events"] if e["stem"] == "door_latch"][0]
        check(not tl["fallback"] and len(steps) == 2 and abs(latch["t"] - (48 + 6) / 24) < 1e-6,
              "anim_events lu : fallback=False, 2 pas, loquet a %.3f" % latch["t"])
        # frames
        check(all(abs(e["t"] * 24 - round(e["t"] * 24)) < 1e-3 for e in tl["events"]), "t arrondis a la frame")
    print("RESULT", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest("--print" in sys.argv) else 1)
    print("usage: python -m studio_spring.sound_timeline --selftest [--print]")
