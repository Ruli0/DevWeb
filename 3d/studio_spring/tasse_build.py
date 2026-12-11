"""tasse_build (iter.12, agent S) : driver par plan de « La tasse » ; aligne sur build_night.py.

Usage (UN process Blender frais par plan, jamais Cycles) :
  nice -n 15 .venv/bin/python studio_spring/tasse_build.py --shot P1 [--layer clay|depth|mask] [--frames a:b] [--step N]
        [--res 720x1280] [--out DIR] [--cubes] [--chars] [--build-only] [--save X.blend]
  .venv/bin/python studio_spring/tasse_build.py --list        # plans, plages d'images, durees (§3 FINAL.md)
Sorties : out/tasse/<layer>/<Pn>/%04d.png (numero d'image GLOBAL 0..455 du film, 24 img/s).
Modules des agents T et P (contrat FINAL §2/§5) importes TARD, avec message d'erreur clair s'ils manquent :
  tasse_set (table, CUP, POT, LID, SPONGE, PILE, PASTE, PUFF_*), tasse_trajectoires, tasse_cam, tasse_choreo.
  API reelle utilisee : tasse_trajectoires.build_all (appelle tasse_set.build_set), tasse_choreo.build_all(ns_elle, ns_lui), tasse_cam.build_cameras/use_shot.
--cubes : decor provisoire (cubes nommes CUP/POT/LID/SPONGE/PILE/TABLE) pour tester le pipeline clay sans T/P.
"""
import argparse, importlib, inspect, json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "out", "tasse")
STATUS = os.path.join(OUT, "build_status.json")
FPS = 24
RES = (720, 1280)

# 10 plans : SOURCE UNIQUE = tasse_times (images paires a 24 img/s, P9a/P9b)
from studio_spring import tasse_times as TT
DESC = {"P1": "Large 3/4 : hook, serpent se dresse derriere", "P2": "Insert mains : tasse D->C", "P3": "Moyen 2 pers., couvercle saute",
        "P4": "Gros plan ELLE sourire", "P5": "Large haut : verse a cote", "P6": "Moyen : coup d'eponge", "P7": "Gros plan LUI : poudre au nez",
        "P8": "Large haut : atchoum, pot lance, serpent s'arme", "P9a": "LUI se baisse, serpent bondit dans la tasse", "P9b": "Fin : torchon, rires, tasse reposee"}
SHOTS = {n: dict(frames=(a_, b_ - 1), dur=(b_ - a_) / TT.FPS, desc=DESC[n]) for n, (a_, b_, _l) in TT.shot_bounds().items()}
ORDER = list(TT.SHOTS)
TOTAL_FRAMES = TT.N

# §2 geometrie (m) ; yaw 180 = face a la camera sud (+y) pour le rig Spring (yaw 0 = face -Y)
ELLE_FEET, LUI_FEET = (-0.30, -0.50), (0.32, -0.50)
TABLE_Z, CAM_MAIN = TT.TABLE_Z / 100.0, (0.0, 1.50, 1.20)

def _late(name):
    try:
        return importlib.import_module("studio_spring." + name)
    except Exception as e:
        raise RuntimeError("MODULE ABSENT ou casse : studio_spring/%s.py (%s: %s). Attendu de l'agent %s ; "
                           "utiliser --cubes pour tester le pipeline sans lui." % (
                               name, type(e).__name__, e, "P" if name == "tasse_choreo" else "T")) from e


def _call(fn, *args, **opt):
    sig = inspect.signature(fn)
    var = any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values())
    return fn(*args, **{k: v for k, v in opt.items() if var or k in sig.parameters})


def _cubes(sc):
    """Decor provisoire : table beige, tasse blanche, pot vert + couvercle, eponge, tas, personnages = capsules (blocs)."""
    import bpy
    from mathutils import Vector

    def box(name, size, loc, collection=sc.collection):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = size
        collection.objects.link(o) if o.name not in collection.objects else None
        return o

    box("TABLE", (1.0, 0.6, 0.04), (0, 0, TABLE_Z - 0.02))
    box("CUP", (0.08, 0.08, 0.09), (-0.20, -0.05, TABLE_Z + 0.045))
    box("POT", (0.06, 0.06, 0.10), (0.30, -0.10, TABLE_Z + 0.05))
    box("LID", (0.06, 0.06, 0.015), (0.30, -0.10, TABLE_Z + 0.108))
    box("SPONGE", (0.10, 0.06, 0.03), (-0.35, -0.15, TABLE_Z + 0.015))
    box("PILE", (0.06, 0.06, 0.02), (0.02, -0.05, TABLE_Z + 0.01))
    box("spring_cube_ELLE", (0.30, 0.20, 1.1), (ELLE_FEET[0], ELLE_FEET[1] - 0.2, 0.55))
    box("phil_cube_LUI", (0.34, 0.24, 1.3), (LUI_FEET[0], LUI_FEET[1] - 0.2, 0.65))
    box("floor", (4, 4, 0.02), (0, 0, -0.01))
    # mini-animation : le pot part vers la gauche (test de rendu image a image)
    pot, lid = bpy.data.objects["POT"], bpy.data.objects["LID"]
    for o in (pot, lid):
        o.location.x = 0.30
        o.keyframe_insert("location", frame=0)
        o.location.x = -0.20
        o.keyframe_insert("location", frame=SHOTS["P8"]["frames"][1])
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 3))
    cam = bpy.data.cameras.new("cam_cubes")
    co = bpy.data.objects.new("CAM_P_cubes", cam)
    sc.collection.objects.link(co)
    co.location = CAM_MAIN
    d = Vector((0, -0.05, 0.95)) - co.location
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.lens = 35
    sc.camera = co
    return {"CAM": co}


def _characters(sc, notes):
    """ELLE (Spring) et LUI (Phil) places selon §2 ; la choregraphie reste a tasse_choreo (agent P)."""
    import math, bpy
    from studio_spring import import_spring, import_phil, pose, face_speak, phil_outfit, phil_pose
    from studio_spring.build_night import _master_static
    ns = import_spring.append_spring(sc)
    pose.apply(ns.rig, "idle_stand")
    face_speak.rest(ns.rig)
    phil = import_phil.append_phil(sc)
    phil_outfit.dress(phil)
    import_phil.place(phil, (LUI_FEET[0], LUI_FEET[1], 0.0), 90)       # a verifier sur image (convention yaw Phil)
    phil.rig.scale = (1.25, 1.25, 1.25)
    bpy.context.view_layer.update()
    phil_pose.apply(phil, "barista_idle", counter_top=TABLE_Z, hand_dy=0.34)
    _master_static(ns, ELLE_FEET[0], ELLE_FEET[1], 180.0)
    notes.append("personnages ELLE %s LUI %s" % (ELLE_FEET, LUI_FEET))
    return ns, phil


def _optional_scenery(sc, notes):
    """VERSION 3 du scenario : decor jungle + serpent (agent D), imports tardifs ; absents -> note, pas d'erreur."""
    for mod, fn in (("tasse_jungle", "build_jungle"), ("tasse_serpent", "build_snake")):
        try:
            m = importlib.import_module("studio_spring." + mod)
        except ImportError as e:
            notes.append("%s absent (%s) : ignore" % (mod, e))
            continue
        f = getattr(m, fn, None)
        if not callable(f):
            notes.append("%s.%s absent : ignore" % (mod, fn))
            continue
        notes.append("%s.%s -> %s" % (mod, fn, str(f(sc))[:100]))


TRACKS = os.path.join(OUT, "choreo_tracks.json")      # ecrit par tasse_choreo.build_all (P)


def full_blend_path():
    return os.path.join(OUT, "tasse_full_%s.blend" % TT.times_hash())


def build_scene(name, a, notes):
    """Construit la scene du plan ; renvoie (scene, camera)."""
    import bpy
    P = SHOTS[name]
    full = None if a.cubes else (a.blend or full_blend_path())
    if a.cubes and a.blend and os.path.exists(a.blend):
        bpy.ops.wm.open_mainfile(filepath=a.blend)
        sc = bpy.context.scene
        cam = sc.camera
        sc.render.resolution_x, sc.render.resolution_y = a.res
        notes.append("base cubes ouverte : %s" % a.blend)
        return sc, cam
    if full and os.path.exists(full):               # cache : une seule construction (~19 min) par times_hash
        bpy.ops.wm.open_mainfile(filepath=full)
        sc = bpy.context.scene
        if sc.get("times_hash") != TT.times_hash():
            raise RuntimeError("base PERIMEE %s (times_hash %s != %s) : supprimer et reconstruire" % (full, sc.get("times_hash"), TT.times_hash()))
        cam = _late("tasse_cam").use_shot(name, sc)
        sc.frame_start, sc.frame_end = 0, TT.N - 1
        sc.render.resolution_x, sc.render.resolution_y = a.res
        notes.append("base ouverte : %s, camera %s" % (os.path.basename(full), cam.name))
        return sc, cam
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, SHOTS["P9b"]["frames"][1]
    ns = phil = None
    if a.cubes:
        _cubes(sc)
        if a.chars:
            for o in [o for o in bpy.data.objects if o.name in ("spring_cube_ELLE", "phil_cube_LUI")]:
                bpy.data.objects.remove(o)
            ns, phil = _characters(sc, notes)
        _optional_scenery(sc, notes)
        cam = sc.camera
    else:
        # ordre (iter.13) : rigs + choregraphie de P (une fois) -> decor T -> jungle D -> serpent D -> post_choreo T -> cameras
        t0 = time.time()
        from studio_spring import import_spring, import_phil, pose, face_speak, phil_outfit
        ns = import_spring.append_spring(sc)
        pose.apply(ns.rig, "idle_stand")
        face_speak.rest(ns.rig)
        phil = import_phil.append_phil(sc)
        try:
            phil_outfit.dress(phil)
        except Exception as e:
            notes.append("phil_outfit.dress KO %s" % e)
        ch = _late("tasse_choreo")
        r = ch.build_all(ns, phil)
        notes.append("tasse_choreo.build_all %.0f s -> %s" % (time.time() - t0, str(r)[:140]))
        S = _late("tasse_set")
        O = S.build_set(proxies=False, clear="set")
        for jn, fn in (("tasse_jungle", "build_jungle"), ("tasse_serpent", "build_snake")):
            m = _late(jn)
            notes.append("%s.%s -> %s" % (jn, fn, str(getattr(m, fn)(sc))[:80]))
        traj = _late("tasse_trajectoires")
        st = traj.post_choreo(O, tracks_path=TRACKS, state_path=os.path.join(ROOT, "out", "tasse_state.json"))
        notes.append("post_choreo : avertissements %s" % (st.get("warnings") if isinstance(st, dict) else st,))
        for cube in [o for o in bpy.data.objects if o.name == "Cube"]:      # correction (1) : cube par defaut
            bpy.data.objects.remove(cube, do_unlink=True)
        for o in bpy.data.objects:                                          # correction (4) : dalle de terrasse +1 cm (z-fighting avec FLOOR)
            if o.name.startswith(("terrace_deck", "terrace_plank", "terrace_slat")):
                o.location.z += 0.01
        cm = _late("tasse_cam")
        cm.build_cameras(sc)
        cam = cm.use_shot(name, sc)
        sc.frame_start, sc.frame_end = 0, TT.N - 1
        sc["times_hash"] = TT.times_hash()
        os.makedirs(os.path.dirname(full), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=full + ".part.blend", copy=True, compress=False)
        os.replace(full + ".part.blend", full)
        notes.append("base sauvee %s (%.0f s)" % (os.path.basename(full), time.time() - t0))
    bpy.context.view_layer.update()
    sc.render.resolution_x, sc.render.resolution_y = a.res
    return sc, cam


def _write_status(name, rec):
    os.makedirs(OUT, exist_ok=True)
    try:
        st = json.load(open(STATUS))
    except Exception:
        st = {}
    st[name] = rec
    json.dump(st, open(STATUS, "w"), indent=1, default=str)


def run(a):
    import bpy
    from studio_spring import tasse_clay
    P = SHOTS[a.shot]
    notes, rec = [], dict(status="failed", frames=P["frames"], layer=a.layer, notes=None)
    t0 = time.time()
    if a.cubes and a.blend and not os.path.exists(a.blend) and not a.save:
        a.save = a.blend                                 # decor provisoire : memorise la base
    try:
        sc, cam = build_scene(a.shot, a, notes)
        if a.save:                                       # AVANT le remplacement des materiaux = base neutre reutilisable (--blend)
            bpy.ops.wm.save_as_mainfile(filepath=a.save, copy=True, compress=False)
            notes.append("base sauvee : %s" % a.save)
        rep = {}
        if a.layer == "clay":
            tasse_clay.apply_clay(sc, "clay", light=a.light, report=rep)
        elif a.layer == "mask":
            rep.update({k: len(v) for k, v in tasse_clay.setup_mask(sc).items()})
        elif a.layer == "real":
            rep["characters"] = tasse_clay.setup_real(sc)
        elif a.layer == "depth":
            tasse_clay.setup_depth(sc, a.near, a.far)
        notes.append("categories: %s" % rep)
        if not a.build_only:
            f0, f1 = P["frames"]
            if a.frames:
                x, y = a.frames.split(":")
                f0, f1 = int(x), int(y)
            frames = list(range(f0, f1 + 1, a.step))
            out = a.out or os.path.join(OUT, a.layer, a.shot)
            done = tasse_clay.render_frames(sc, out, frames, res=a.res)
            notes.append("%d images rendues -> %s" % (len(done), out))
        rec["status"] = "ok"
    except Exception as e:
        import traceback
        notes.append("ECHEC %s: %s" % (type(e).__name__, e))
        notes.append(traceback.format_exc()[-800:])
    rec["notes"], rec["sec"] = notes, round(time.time() - t0, 1)
    _write_status("%s_%s" % (a.shot, a.layer), rec)
    print("[TASSE_BUILD]", a.shot, a.layer, rec["status"], rec["sec"], "s", flush=True)
    for n in notes:
        print("   -", n)
    return 0 if rec["status"] == "ok" else 2


def rebake():
    import bpy
    full = full_blend_path()
    bpy.ops.wm.open_mainfile(filepath=full)
    traj = _late("tasse_trajectoires")
    S = _late("tasse_set")
    coll = bpy.data.collections.get(S.SET_COLL)
    O = {o.name: o for o in coll.all_objects if not o.name.startswith("snake_")}     # le serpent (D) n'est PAS a T : post_choreo effacerait ses cles
    st = traj.post_choreo(O, tracks_path=TRACKS, state_path=os.path.join(ROOT, "out", "tasse_state.json"))
    _late("tasse_serpent").build_snake(bpy.context.scene)        # recree + rebake le serpent (idempotent : supprime les snake_*)
    print("[REBAKE] avertissements :", st.get("warnings") if isinstance(st, dict) else st)
    bpy.context.scene["times_hash"] = TT.times_hash()
    bpy.ops.wm.save_as_mainfile(filepath=full + ".part.blend", copy=True, compress=False)
    os.replace(full + ".part.blend", full)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--layer", default="clay", choices=["clay", "depth", "mask", "real"])
    ap.add_argument("--light", default="FLAT", choices=["STUDIO", "FLAT"])
    ap.add_argument("--frames", default=None, help="a:b (images globales)")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--res", default="720x1280")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cubes", action="store_true")
    ap.add_argument("--chars", action="store_true", help="avec --cubes : vrais personnages Spring/Phil")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--rebake", action="store_true", help="ouvre la base en cache, rejoue tasse_trajectoires.post_choreo avec choreo_tracks.json, resauve (secondes)")
    ap.add_argument("--save", default=None, help="sauve la scene de base AVANT clay")
    ap.add_argument("--blend", default=None, help="ouvre cette base (si elle existe) au lieu de reconstruire")
    ap.add_argument("--near", type=float, default=None)
    ap.add_argument("--far", type=float, default=None)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    a.res = tuple(int(v) for v in a.res.split("x"))
    if a.res[0] * 16 != a.res[1] * 9:              # exigence utilisateur : TOUT en vertical 9:16 exact (720x1280 / 1080x1920 ; 360x640 pour tests)
        sys.exit("resolution %dx%d refusee : 9:16 exact requis (720x1280 ou 1080x1920)" % a.res)
    if a.rebake:
        return rebake()
    if a.list or not a.shot:
        for n in ORDER:
            f = SHOTS[n]["frames"]
            print("%s  images %3d-%3d (%3d)  %.1f s  %s" % (n, f[0], f[1], f[1] - f[0] + 1, SHOTS[n]["dur"], SHOTS[n]["desc"]))
        print("total %d images = %.2f s" % (TOTAL_FRAMES, TOTAL_FRAMES / FPS))
        return 0
    if a.shot not in SHOTS:
        sys.exit("plan inconnu %s (%s)" % (a.shot, ORDER))
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
