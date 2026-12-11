"""File de rendu par blocs (it.8). Ne prepare rien : le .blend du plan est deja anime/sauve, le rendu ne fait que frame_set.

CLI : python render_queue.py --blend X.blend --shot S --frames a:b --res WxH --spp N --out dir [--block 6] [--threads 3] [--step 1|2] [--camera NOM]
API : render_shot(blend, shot, frames, res, spp, out, block=6, threads=3, camera=None) -> dict

- `--step 2` (defaut) : seules les frames PAIRES sont rendues ; `--step 1` : TOUTES les frames (24 img/s natifs, plan S1), pas de doublon.
- (step 2) Seules les frames PAIRES sont rendues ; les impaires sont listees dans out/manifest.json ("dup": {"3": 2}) et copiees a l'encodage
  (assemble_video). Frame impaire f -> copie de f-1 (ou de f+1 si f-1 est hors plage).
- 1 process Blender (worker) par bloc : pas de fuite memoire cumulee. flock BLOQUANT sur /tmp/render.lock PAR BLOC.
- PNG existants sautes (reprise). Watchdog 20 min par bloc, 2 relances. VmHWM de chaque bloc -> out/queue_log.jsonl.
"""
import argparse, fcntl, json, os, subprocess, sys, time

LOCK = "/tmp/render.lock"
WATCHDOG_S = 20 * 60
RETRIES = 2
HERE = os.path.abspath(__file__)
ROOT = os.path.dirname(os.path.dirname(HERE))


def _vmhwm_gb(pid_status_text):
    for ln in pid_status_text.splitlines():
        if ln.startswith("VmHWM:"):
            return round(int(ln.split()[1]) / 1048576, 2)
    return None


def plan_frames(a, b, step=2):
    """-> (frames a rendre, dup {impaire: source}). Plage inclusive. step=1 : toutes les frames, aucun doublon."""
    if step == 1:
        return list(range(a, b + 1)), {}
    even = [f for f in range(a, b + 1) if f % 2 == 0]
    dup = {}
    for f in range(a, b + 1):
        if f % 2 == 1:
            src = f - 1 if f - 1 >= a else f + 1
            if src <= b:
                dup[str(f)] = src
    return even, dup


def _png(out, f):
    return os.path.join(out, "%04d.png" % f)


def _run_block(blend, frames, res, spp, out, threads, camera, log, shot):
    """Un bloc : lock, worker, watchdog, relances. Renvoie True si toutes les frames du bloc existent."""
    for attempt in range(RETRIES + 1):
        todo = [f for f in frames if not os.path.exists(_png(out, f))]
        if not todo:
            return True
        cmd = [sys.executable, HERE, "--worker", "--blend", blend, "--res", "%dx%d" % res, "--spp", str(spp), "--out", out,
               "--threads", str(threads), "--frames-list", ",".join(map(str, todo))]
        if camera:
            cmd += ["--camera", camera]
        t_wait = time.time()
        with open(LOCK, "a+") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)           # bloquant
            waited = round(time.time() - t_wait, 1)
            t0 = time.time()
            p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            status = "ok"
            try:
                txt, _ = p.communicate(timeout=WATCHDOG_S)
                if p.returncode != 0:
                    status = "rc=%d" % p.returncode
            except subprocess.TimeoutExpired:
                p.kill()
                txt, _ = p.communicate()
                status = "watchdog"
            dt = round(time.time() - t0, 1)
        vm, fsec = None, {}
        for ln in (txt or "").splitlines():
            if ln.startswith("[RQ] frame"):
                _, _, fr, sec, _ = ln.split()
                fsec[fr] = float(sec)
            if ln.startswith("[RQ] VmHWM_GB"):
                vm = float(ln.split()[-1])
        rec = dict(shot=shot, frames=todo, attempt=attempt, status=status, sec=dt, lock_wait_s=waited, vmhwm_gb=vm, frame_sec=fsec,
                   sec_per_img=round(dt / len(todo), 1))
        with open(os.path.join(out, "queue_log.jsonl"), "a") as f:
            f.write(json.dumps(rec) + "\n")
        print("[RQ]", json.dumps(rec), flush=True)
        if status != "ok":
            print((txt or "")[-1500:], flush=True)
        if all(os.path.exists(_png(out, f)) for f in frames):
            return True
    return False


def render_shot(blend, shot, frames, res, spp, out, block=6, threads=3, camera=None, step=2):
    a, b = frames
    os.makedirs(out, exist_ok=True)
    even, dup = plan_frames(a, b, step)
    man = dict(shot=shot, step=step, blend=os.path.abspath(blend), frames=[a, b], res=list(res), spp=spp, rendered=even, dup=dup)
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    ok = True
    for i in range(0, len(even), block):
        ok = _run_block(os.path.abspath(blend), even[i:i + block], res, spp, out, threads, camera, None, shot) and ok
    man["complete"] = ok and all(os.path.exists(_png(out, f)) for f in even)
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    return man


def _worker(a):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    sc = bpy.context.scene
    if a.camera:
        sc.camera = bpy.data.objects[a.camera]
    sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in a.res.split("x"))
    sc.render.resolution_percentage = 100
    sc.cycles.samples = a.spp
    sc.render.threads_mode = "FIXED"
    sc.render.threads = a.threads
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_file_extension = False
    for f in (int(v) for v in a.frames_list.split(",")):
        final = _png(a.out, f)
        if os.path.exists(final):
            continue
        tmp = final + ".part"
        sc.frame_set(f)
        sc.render.filepath = tmp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, final)
        print("[RQ] frame", f, round(time.time() - t0, 1), "s", flush=True)
    print("[RQ] VmHWM_GB", _vmhwm_gb(open("/proc/self/status").read()), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--blend", required=True)
    ap.add_argument("--shot", default="shot")
    ap.add_argument("--frames", default="2:2")
    ap.add_argument("--frames-list", default="")
    ap.add_argument("--res", default="auto", help="WxH ; auto = resolution du plan dans build_night.SHOTS (S4/S5 = 1080x1920), sinon 720x1280")
    ap.add_argument("--spp", type=int, default=16)
    ap.add_argument("--out", required=True)
    ap.add_argument("--block", type=int, default=6)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--camera", default=None)
    ap.add_argument("--step", type=int, choices=(1, 2), default=2, help="2 = une frame sur 2 (doublons au montage) ; 1 = toutes (S1 24 img/s)")
    a = ap.parse_args()
    if a.worker:
        return _worker(a)
    fa, fb = (int(v) for v in a.frames.split(":"))
    if a.res == "auto":
        try:
            sys.path.insert(0, ROOT)
            from studio_spring.build_night import SHOTS
            a.res = "%dx%d" % tuple(SHOTS[a.shot]["res"])
        except Exception:
            a.res = "720x1280"
    res = tuple(int(v) for v in a.res.split("x"))
    man = render_shot(a.blend, a.shot, (fa, fb), res, a.spp, a.out, a.block, a.threads, a.camera, a.step)
    print("[RQ] done complete=%s" % man["complete"])
    sys.exit(0 if man["complete"] else 1)


if __name__ == "__main__":
    main()
