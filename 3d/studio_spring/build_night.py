"""build_night (it.8, agent C2) : integration des 6 plans verticaux du film « Mila au cafe, nuit ».

Usage (un process Blender par plan ; RAM : jamais deux a la fois) :
  flock /tmp/test.lock nice -n 10 .venv/bin/python studio_spring/build_night.py --shot S4 [--no-draft]
  .venv/bin/python studio_spring/build_night.py --all            # un sous-process par plan (sequentiel)
  .venv/bin/python studio_spring/build_night.py --sheet [--only S1,S2]   # (coordinateur) planches 360x640 via render_queue, sous lock
  .venv/bin/python studio_spring/build_night.py --status

API : SHOTS (dict), build_shot(name, save_to=None, draft=True) -> path ; resultat/ etat des plans dans
out/spring/iter_9/build_night_status.json (status = ok | stub (repli C1 absent) | failed, + notes).
Ordre applique dans chaque plan : walk(key_look=False) -> speak(blinks=False) -> smile -> scene (anim_scene, C1) -> gaze (dernier).
Imports tolerants : un module absent => stub documente (le plan est marque `blocked` dans le status, jamais un geste douteux).
"""
import argparse, importlib, inspect, json, math, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

OUT = os.path.join(ROOT, "out", "spring", "iter_11")
SHOT_DIR = os.path.join(OUT, "shots")
STATUS = os.path.join(OUT, "build_night_status.json")
RACK_HOOK = (-3.6, 0.7, 1.55)          # COORD_NOTES : crochet au-dessus de la tete de Mila (1,37 m)
OPEN_DEG = 80.0                         # COORD_NOTES : couloir 0,54 m
HOLD_CUP = (0.40, -0.04, 1.0)           # COORD_NOTES : un seul essai sur la vraie tasse
PHIL_HEAD = (2.24, 0.35, 1.15)          # regard vers Phil (anim_walk.LOOK_COUNTER)

# frames = plage RENDU en frames 24 img/s (inclusive). step=2 : 1 image sur 2 rendue (12 img/s doubles, manifest des doublons) ;
# step=1 : toutes les frames (S1 marche, 24 img/s natifs). hold = frames d'image figee ajoutees a l'encodage (assemble_video).
# CADENCE it.11 (2e passe) : 24 img/s NATIFS (step=1) pour S1 (marche), S2 (porte + main) et S3b (deplacement) ; 12 img/s (step=2, doublons)
# pour S0 (quasi fixe), S3a (geste lent), S4 (gros plan), S5 (hero, budget). Les cles de anim_scene sont posees toutes les 2 frames : les
# frames impaires de S2/S3b sont interpolees (Bezier), jamais dupliquees.
# BUDGET it.11 (rendu final, 4 coeurs, un rendu a la fois ; 720p ~1 min/img a 14 spp, ~1,5 min/img a 24 spp) :
#   S0 12 img x 24 spp x 1,5 = 18 min ; S1 30 img x 1 = 30 ; S2 32 img x 24 spp x 1,5 = 48 ; S3a 6 img x 1 = 6 ; S3b 20 img x 1 = 20 ;
#   S4 hero 12 img x ~5 min = 60 ; S5 hero 1080x1920 16 img x ~5 min = 80 (blocs de 3 img max, watchdog 20 min).
# Total ~262 min (~4 h 20) ; avant : ~3 h 45.
SHOTS = {
    "S0":  dict(cam="cam_bar_wide", light="S0", frames=(0, 23), step=2, res=(720, 1280), spp=24, hair="half", jacket="off", phil=True, rack=False,
                hold=6, desc="plan large bar : Phil derriere le comptoir (Mila hors champ), maintien 0,25 s en fin de plan"),
    "S1":  dict(cam="cam_street", light="S1", frames=(0, 29), step=1, res=(720, 1280), spp=12, hair="half", jacket="worn", phil=False, rack=False,
                hold=0, desc="rue de nuit : Mila marche vers la porte (24 img/s natifs)"),
    "S2":  dict(cam="cam_door_in", light="S2", frames=(0, 31), step=1, smooth=True, res=(720, 1280), spp=24, hair="half", jacket="worn", phil=False, rack=False,
                hold=0, desc="porte : paume a plat pousse le battant (open 80 deg), Mila entre (24 img/s natifs)"),
    "S3a": dict(cam="cam_rack", light="S3a", frames=(0, 11), step=2, res=(720, 1280), spp=14, hair="half", jacket="worn", phil=False, rack=True,
                hold=0, desc="portemanteau (dos 3/4) : les deux mains au col ; COUPE"),
    "S3b": dict(cam="cam_rack", light="S3b", frames=(0, 19), step=1, smooth=True, res=(720, 1280), spp=14, hair="half", jacket="off", phil=False, rack=True,
                hold=0, desc="pull rouge, veste-prop pendue, mains le long du corps, Mila part vers le bar"),
    "S4":  dict(cam="cam_hero", light="S4", frames=(0, 23), step=2, res=(1080, 1920), spp=24, hair="full", jacket="off", phil=False, rack=False,
                hold=6, desc="hero : visage 3/4, micro-sourire, 1 clignement, saccade, DOF f/2 ; maintien 0,25 s en fin de plan"),
    "S5":  dict(cam="cam_hero", light="S4", frames=(0, 31), step=2, res=(1080, 1920), spp=24, hair="full", jacket="off", phil=False, rack=False,
                hold=0, desc="gros plan voix : « Un cafe, s'il vous plait » synchro sur voice_mila.wav, micro-sourire final (camera 3/4 cote +X)"),
}
ORDER = ["S4", "S5", "S0", "S1", "S2", "S3a", "S3b"]   # priorite de rendu FINAL.md (hero et voix d'abord)
FILM_ORDER = ["S0", "S1", "S2", "S3a", "S3b", "S4", "S5"]   # ordre de montage


# ------------------------------------------------------------------ imports tolerants
PHIL_BACK, PHIL_SCALE, PHIL_HAND_DY = 0.22, 1.3, 0.34


def _opt(name):
    try:
        return importlib.import_module("studio_spring." + name), None
    except Exception as e:                       # module absent ou casse
        return None, "%s: %s" % (type(e).__name__, e)


def _has(mod, fn):
    return mod is not None and callable(getattr(mod, fn, None))


def _call(fn, *args, **opt):
    """Appelle fn(*args) en ne passant dans `opt` que les kwargs que la signature accepte."""
    sig = inspect.signature(fn)
    kw = {k: v for k, v in opt.items() if k in sig.parameters or any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values())}
    return fn(*args, **kw)


def vmhwm_gb():
    for l in open("/proc/self/status"):
        if l.startswith("VmHWM"):
            return round(int(l.split()[1]) / 1048576, 2)


def _write_status(name, rec):
    os.makedirs(OUT, exist_ok=True)
    try:
        st = json.load(open(STATUS))
    except Exception:
        st = {}
    st[name] = rec
    json.dump(st, open(STATUS, "w"), indent=1, default=str)


# ------------------------------------------------------------------ scene commune
def _base_scene(P, notes):
    import bpy
    from mathutils import Vector
    from studio_spring import (import_spring, pose, face_speak, cafe_assets, cafe_materials, cafe_layout, cafe_lighting, cafe_decor,
                               door_street, import_phil, phil_outfit, phil_pose)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ns = import_spring.append_spring(sc)
    cafe_materials.replace_spring_fabrics(ns)
    pose.apply(ns.rig, "idle_stand")
    face_speak.rest(ns.rig)
    phil = None
    if P["phil"]:
        phil = import_phil.append_phil(sc)
        phil_outfit.dress(phil)
        try:                                          # it.11 : iris/pupille visibles (materiau d'oeil)
            from studio_spring import phil_eyes
            notes.append("phil_eyes: %s" % (phil_eyes.set_eyes(phil),))
            notes.append("phil_skin: %s" % (phil_outfit.tone_skin(phil),))
        except Exception as e:
            notes.append("ECHEC phil_eyes %s: %s" % (type(e).__name__, e))
    cafe = cafe_layout.build_cafe(sc, cafe_assets)
    if phil is not None:
        ps = cafe.anchors["phil_spot"]
        import_phil.place(phil, (ps.x, ps.y, 0.0), -90)
    cafe_materials.apply_cafe_materials(cafe)
    decor = cafe_decor.add_decor(cafe, sc)                      # A2 : APRES apply_cafe_materials
    ext = door_street.build_exterior(sc)                        # A3 : APRES build_cafe
    door = door_street.build_door(sc)
    door.open_deg = OPEN_DEG
    cams = cafe_lighting.make_shot_cameras(sc, rack_hook=RACK_HOOK)
    cam_street = door_street.cam_street(sc)
    cafe_lighting.light_rig(sc, P["light"], decor, cafe)
    hero = P["res"][0] >= 1080
    cafe_lighting.configure_vertical(sc, P["light"], spp=P["spp"], res=P["res"], hero=hero)
    cam = {"cam_street": cam_street, "cam_door_in": cams["door"], "cam_rack": cams["rack"], "cam_hero": cams["hero"],
           "cam_bar": cams["bar"], "cam_bar_wide": cams["bar_wide"]}[P["cam"]]
    if P["cam"] == "cam_door_in":
        # cadrage serre sur la porte (reproductible) : camera dans la salle, 2,5 m de la porte, 30 mm
        cam.location = (-1.60, 0.90, 1.35)
        cam.data.lens = 30
        cam.data.dof.use_dof = False
        tgt = bpy.data.objects.get("cam_door_in_target")
        if tgt is not None:
            tgt.location = (-1.85, 3.2, 1.2)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = P["res"]
    sc.cycles.samples = P["spp"]
    _mask_for_shot(P, ns)
    bpy.context.view_layer.update()
    return dict(P=P, sc=sc, ns=ns, phil=phil, cafe=cafe, decor=decor, ext=ext, door=door, cam=cam, cams=cams)


def _patch_rack_glint():
    """it.11 4B : lisere bleu-blanc parasite en haut a droite en S3a/S3b (cam_rack) = eclat de lumiere sur le mur gauche
    (-3.6, y~2.73, z~2.77), a la jonction mur/plafond ; produit par la somme des lumieres de salle (disparait sans lumieres ; aucune
    lumiere seule ne le supprime). Pas de cause isolee : on le recouvre d'une plaque mate couleur du mur, collee a 5 mm."""
    import bpy
    me = bpy.data.meshes.new("rack_glint_patch")
    y0, y1, z0, z1, x = 2.64, 2.82, 2.64, 2.88, -3.595
    me.from_pydata([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("rack_glint_patch_m")
    m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs["Base Color"].default_value = (0.075, 0.048, 0.034, 1)
    b.inputs["Roughness"].default_value = 1.0
    for k in ("Specular IOR Level",):
        if k in b.inputs:
            b.inputs[k].default_value = 0.0
    me.materials.append(m)
    o = bpy.data.objects.new("rack_glint_patch", me)
    bpy.context.scene.collection.objects.link(o)


def _mask_for_shot(P, ns):
    """Masques de rendu par plan, sans toucher aux modules d'autrui :
    - S0 : Mila hors champ (objets/collections spring* masques au rendu) ; plan large = bar + Phil.
    - plans interieurs : plans de pluie EXT_rain_* (enfants de cam_street) masques, sauf S1 et S2 (vue par la porte).
    - S2 (cam_door_in) : le « carton beige » et le « fond bois raye » vus par la porte = EXT_window_0..2 (rectangles emissifs
      beiges) et EXT_facade (brique mal projetee) de door_street : masques au rendu ; le ciel/immeubles lointains de 1B restent.
    """
    import bpy
    name = P["light"]
    if P["cam"] == "cam_bar_wide":
        for o in bpy.data.objects:
            if "spring" in o.name.lower() or (o.name.startswith(("GEO", "MAT")) and "phil" not in o.name.lower()):
                o.hide_render = True
        for c in bpy.data.collections:
            if c.name.startswith(("spring", "CH-spring")):
                c.hide_render = True
    if P["cam"] != "cam_street":
        for o in bpy.data.objects:
            if o.name.startswith("EXT_rain") and P["cam"] != "cam_door_in":
                o.hide_render = True
    if P["cam"] == "cam_rack":
        _patch_rack_glint()
    if P["cam"] == "cam_door_in":
        for o in bpy.data.objects:
            if o.name == "EXT_facade" or o.name.startswith("EXT_window_"):
                o.hide_render = True
            # it.11 4B : la tache blanche floue dans la vitre = reflet (rayon glossy) de l'applique murale
            # (LR_sconce_*, derriere la camera) ; prouve par rendu avec/sans. Invisible aux rayons glossy
            # (la lumiere LR_sconce_* reste, seul le reflet disparait).
            # (la tache vient en fait de la LIGHT ponctuelle LR_sconce_a (rayon > 0 => visible en glossy), l'applique-mesh aussi masquee)
            if o.name.startswith(("industrial_wall_sconce", "LR_sconce")):
                o.visible_glossy = False


def write_events(name, P, B, notes, rec):
    """POINT D'EXTENSION (agent SON) : ecrit out/spring/iter_9/anim_events.json (pas, porte, ...) pour le plan `name`.
    Appelee par build_shot APRES la choregraphie complete (rig anime, porte animee) et avant la sauvegarde du .blend.
    Entrees : name (S0..S5), P (entree de SHOTS : frames, step...), B (dict de _base_scene : sc, ns, door, cam, rack...),
    notes (liste de messages du plan), rec (enregistrement de statut). Doit fusionner dans le JSON existant (cle = plan),
    ne jamais lever d'exception (try/except interne). Vide pour l'instant."""
    return None


def _master_static(ns, x, y, yaw_deg):
    """Mila immobile a (x, y) regardant yaw_deg (+90 = +X) : os master seul (le rig objet reste a l'origine)."""
    import bpy
    from mathutils import Matrix
    from studio_spring import pose
    rig = ns.rig
    rest = rig.matrix_world @ rig.pose.bones["master"].matrix.copy()
    B = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    pose.set_bone_world(rig, "master", B @ rest)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ chorégraphie par plan
def _walk(ns, aw, start, end, f0, f1, notes, **kw):
    from studio_spring import anim_walk
    info = _call(anim_walk.build_walk, ns, start, end, f0, f1, key_look=False, **kw)
    notes.append("walk %s->%s: %s pas, cadence %s, v %s, ok=%s" % (start, end, info.get("N"), info.get("cadence_spm"),
                                                                    info.get("speed_mps"), info.get("ok")))
    return info


def _scene_fn(name, notes):
    mod, err = _opt("anim_scene")
    if _has(mod, name):
        return getattr(mod, name)
    notes.append("STUB: anim_scene.%s indisponible (%s)" % (name, err or "fonction absente"))
    return None


def _reset_pose(ns):
    """Apres un echec d'une fonction C1 : retire l'action partielle et remet la pose de repos (avant repli stub)."""
    from studio_spring import pose, face_speak
    pose.apply(ns.rig, "idle_stand")
    face_speak.rest(ns.rig)


def _try(fn, ns, notes, *a, **kw):
    """Appelle une fonction de anim_scene ; renvoie (ok, resultat). Echec => note + repli stub par l'appelant."""
    try:
        return True, _call(fn, *a, **kw)
    except Exception as e:
        notes.append("STUB: anim_scene.%s a echoue (%s: %s) -> repli §4 documente" % (fn.__name__, type(e).__name__, str(e)[:120]))
        import traceback
        notes.append("TRACE " + traceback.format_exc()[-500:].replace("\n", " | "))
        _reset_pose(ns)
        return False, None


def _smooth_keys(notes):
    """Plans 24 img/s natifs bases sur des cles « sur les paires » (interpolation CONSTANTE des modules anim_*) : sans ceci les frames
    impaires seraient des doublons (mesure S2 : ecart 14->15 = 0,009). On passe les cles de la choregraphie en LINEAR (apres _choreo,
    AVANT le regard : saccades et clignements du regard restent CONSTANTS, instantanes)."""
    import bpy
    n = 0
    for o in bpy.data.objects:
        ad = o.animation_data
        act = ad.action if ad else None
        if act is None:
            continue
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'LINEAR'
                            n += 1
                        fc.update()
    notes.append("smooth: %d cles passees en LINEAR (24 img/s natifs)" % n)


def _choreo(name, P, B, f1, notes):
    """Applique walk -> speak -> smile -> scene ; renvoie (status, gaze_targets)."""
    import bpy
    from mathutils import Vector
    from studio_spring import anim_walk, anim_speak, anim_smile, door_street
    ns, door = B["ns"], B["door"]
    status = "ok"
    f0 = 0
    if name == "S1":
        end = Vector((-1.75, 3.95))
        d = Vector((-0.25, -1.0)).normalized()
        # 30 frames a 24 img/s (1,25 s) : cles sur TOUTES les frames (step=1), ~0,6 m
        maxd, L = 0.6, 0.6
        start = end - d * L
        yaw = math.degrees(math.atan2(d.x, -d.y))
        info = _walk(ns, anim_walk, tuple(start), tuple(end), f0, f1, notes, already_walking=True, face_yaw_deg=yaw, settle=0, step=P.get("step", 2))
        notes.append("S1 distance %.2f m (max %.2f)" % (L, maxd))
        if not info.get("ok"):
            notes.append("WARN walk S1 ok=False (cadence/vitesse hors cible)")
        return status, [(f0, (-1.7, 3.2, 1.0))]
    if name == "S2":
        fn = _scene_fn("build_push_door", notes)
        tg = door_street.door_targets(door)
        ok, r = _try(fn, ns, notes, ns, door, f0, f1, key_look=False) if fn is not None else (False, None)
        if ok:
            if not (door.leaf.animation_data and door.leaf.animation_data.action):
                door_street.animate_door(door, f0 + 4, f1 - 6, open_deg=OPEN_DEG)
                notes.append("porte animee par build_night (build_push_door ne l'a pas fait)")
            notes.append("build_push_door -> %s" % (str(r)[:200],))
        else:
            status = "stub"
            door.leaf.animation_data_clear()
            door_street.animate_door  # (porte reanimee ci-dessous)
            _walk(ns, anim_walk, (-1.75, 3.55), (-1.72, 2.95), f0, f1, notes, already_walking=True, face_yaw_deg=0.0, settle=0)
            door_street.animate_door(door, f0 + 2, f0 + 20, open_deg=OPEN_DEG)
        return status, [(f0, tg["push_world"]), (f1 - 12, (-1.2, 1.0, 1.1))]
    if name in ("S3a", "S3b"):
        rack = B["rack"]
        fn = _scene_fn("build_rack_approach" if name == "S3a" else "build_after_rack", notes)
        args = (ns, rack, f0, f1) if name == "S3a" else (ns, rack, B.get("prop"), f0, f1)
        ok, r = _try(fn, ns, notes, *args, key_look=False) if fn is not None else (False, None)
        if ok:
            notes.append("%s -> %s" % (fn.__name__, str(r)[:200]))
        else:
            status = "stub"
            # 24 frames : marche impossible (cadence) -> Mila immobile devant le portemanteau
            _master_static(ns, -2.55, 0.7, -90.0)
        if name == "S3a":
            return status, [(f0, rack.hook_world)]
        return status, [(f0, rack.hook_world), (f1 - 10, PHIL_HEAD)]
    if name == "S0":                      # Phil seul (Mila masquee) : pose posee dans build_shot ; regard Mila vers Phil
        return status, [(f0, PHIL_HEAD)]
    if name == "S4":
        anim_smile_mod = anim_smile
        info = anim_smile_mod.build_smile(ns, 2, f1, 14, intensity=0.35)
        notes.append("smile 4..%d pic 20 (coins -> neutre %s)" % (f1, info["end_neutral"]))
        cam = B["cam"].location
        return status, [(f0, tuple(cam))]
    if name == "S5":
        return _choreo_s5(B, f1, notes)
    raise KeyError(name)


# ------------------------------------------------------------------ S5 : gros plan voix
S5_WAV = os.path.join(ROOT, "assets", "audio", "voice_mila.wav")
S5_F0 = 2                      # voix a shot_start + 0,1 s (frame 2,4) ; paire la plus proche
S5_JAW_SCALE = 1.0
S5_ENV_FOLLOW = 0.7
# decoupage aligne sur l'enveloppe mesuree (s, depuis le debut du wav) : Un | ca | fe | silence 0,61-0,76 | s'il | vous | plait
S5_PHONES = [("_", 0.07), ("œ̃", 0.12), ("_", 0.03), ("k", 0.03), ("a", 0.09), ("f", 0.10), ("é", 0.17), ("_", 0.15),
             ("s", 0.06), ("i", 0.07), ("l", 0.03), ("v", 0.03), ("ou", 0.08), ("p", 0.04), ("l", 0.02), ("è", 0.15)]


def _choreo_s5(B, f1, notes):
    import numpy as np
    from mathutils import Vector
    from studio_spring import anim_speak, anim_smile, cafe_lighting
    ns, sc = B["ns"], B["sc"]
    # camera : 3/4 oppose a S4 (cote +X), 78 mm f/2.2, DOF sur l'oeil proche
    eye = Vector((0.0, 0.0, cafe_lighting.HEAD_Z - 0.01))
    d3 = Vector((-0.28, -0.96, 0.03)).normalized()      # it.11 : meme cote (-X) que S4 -> fond raccord (ancien : +X, fond different)
    cam = cafe_lighting.make_camera(sc, "cam_s5", eye + d3 * 1.55, eye + Vector((-0.02, 0.0, -0.06)), 78, B["P"]["res"],
                                    dof=(eye + Vector((-0.03, -0.07, 0)), 2.2))
    B["cam"] = cam
    env = anim_speak.envelope_from_wav(S5_WAV)
    dur = len(env) / 24.0
    ph = list(S5_PHONES)
    ph.append(("_", max(0.02, dur - sum(w for _, w in ph))))
    info = anim_speak.build_speech(ns, S5_F0, envelope=env, phrases={"mila": ph}, phrase="mila", blinks=False, brows=True,
                                   animate_look=False, jaw_scale=S5_JAW_SCALE, env_follow=S5_ENV_FOLLOW)
    jaw = np.array(info["jaw"], float)           # une valeur toutes les 2 frames
    ev = np.array([env[min(2 * k, len(env) - 1)] for k in range(len(jaw))], float)
    cc = float(np.corrcoef(jaw, ev)[0, 1])
    notes.append("S5 speech f0=%d duree %.2f s ; correlation machoire/enveloppe (cle) = %.2f" % (S5_F0, dur, cc))
    sm = anim_smile.build_smile(ns, 10, 34, 26, intensity=0.35)
    notes.append("smile 10..34 pic 26 (poids a f36 ~ %s)" % sm["weights"].get(36))
    sc.frame_end = B['P']['frames'][1]
    camp = cam.location
    # it.11 (4A, 3e passe) : regard DANS le cadre, vers la camera, sur tout le plan (plus de hors-champ a droite) ; petit hochement 9-12
    tg = [(0, tuple(camp)), (9, tuple(camp - Vector((0, 0, 0.05)))), (13, tuple(camp))]
    return "ok", tg


def _phil_close_cam(B):
    """Camera de controle `cam_phil_close` (S0) : meme axe que cam_bar_wide, 55 % plus pres de la tete de Phil (verifs it.11)."""
    import bpy
    from mathutils import Vector
    from studio_spring import cafe_lighting
    rig = B["phil"].rig
    bpy.context.view_layer.update()
    pbh = rig.pose.bones["DEF-Head"]                     # position reelle (pose + echelle du rig), pas le repos
    head = rig.matrix_world @ ((pbh.head + pbh.tail) * 0.5)
    wide = B["cams"]["bar_wide"]
    pos = head + (wide.location - head) * 0.30
    cafe_lighting.make_camera(B["sc"], "cam_phil_close", pos, head, 50, B["P"]["res"])


# ------------------------------------------------------------------ build
def build_shot(name, save_to=None, draft=True):
    """Construit le .blend du plan `name` (process Blender frais requis) ; sauve out/spring/iter_9/shots/<name>.blend
    (+ <name>_draft.blend : cheveux coupes, pour les planches 360x640). Retourne le chemin."""
    import bpy
    from mathutils import Vector
    from studio_spring import import_spring, import_phil, anim_gaze, anim_speak, jacket_prop, cafe_lighting, phil_pose, cafe_layout
    P = SHOTS[name]
    t0 = time.time()
    notes = []
    path = save_to or os.path.join(SHOT_DIR, name + ".blend")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    rec = dict(status="failed", desc=P["desc"], frames=P["frames"], step=P.get("step", 2), hold=P.get("hold", 0), notes=notes, blend=path)
    try:
        B = _base_scene(P, notes)
        ns, sc = B["ns"], B["sc"]
        f1 = P["frames"][1] - (P["frames"][1] & 1 if P.get("step", 2) == 2 else 0)   # derniere cle (paire si step=2 ; toutes si step=1)
        sc.frame_start, sc.frame_end = P["frames"]
        # veste-prop : AVANT les poses du plan, sur la pose idle_stand
        prop = None
        B["rack"] = None
        if P["rack"]:
            B["rack"] = jacket_prop.build_coat_rack(sc, loc=RACK_HOOK, wall_x=-3.6)
        if P["jacket"] == "off" and P["rack"]:
            prop = jacket_prop.make_prop(ns, frame=0)
            jacket_prop.hang(prop, B["rack"])
            rep = jacket_prop.hang_report(prop, B["rack"])
            notes.append("prop: %s" % (str(rep)[:160],))
        if P["phil"]:
            # it.11 4B : le ventre de Phil debordait de 0,3 m sur le comptoir (avant-bras noyes dans le tablier) :
            # recule de PHIL_BACK m, corps x1,3, mains un peu plus ecartees
            _pr = B["phil"].rig
            import_phil.place(B["phil"], (_pr.location.x + PHIL_BACK, _pr.location.y, 0.0), -90)
            _pr.scale = (PHIL_SCALE,) * 3
            bpy.context.view_layer.update()
            phil_pose.apply(B["phil"], "barista_idle", counter_top=cafe_layout.COUNTER_TOP, hand_dy=PHIL_HAND_DY)
            try:                                  # it.11 : idle visible sur toutes les images (respiration, tete, essuyage, clignement)
                from studio_spring import phil_anim
                notes.append("phil_anim: %s" % (str(phil_anim.build_idle(B["phil"], P["frames"][0], P["frames"][1], body_scale=PHIL_SCALE))[:160],))
                _phil_close_cam(B)
            except Exception as e:
                import traceback
                notes.append("ECHEC phil_anim %s: %s | %s" % (type(e).__name__, e, traceback.format_exc()[-400:].replace("\n", " | ")))
        B['prop'] = prop
        status, targets = _choreo(name, P, B, f1, notes)
        if P.get("smooth"):
            _smooth_keys(notes)
        rec["gaze_targets"] = [[int(f), [round(float(v), 3) for v in t]] for f, t in targets]
        # veste : etat par plan (le basculement worn->off n'a lieu qu'entre deux plans, sur la coupe)
        jacket_prop.set_jacket_state(ns, prop, P["jacket"])
        # gaze en dernier (unique proprietaire de `look`)
        g = anim_gaze.build_gaze(ns, f0=0, f1=f1, targets=targets, blink=True, saccades=True, head_follow=0.5, seed=sum(map(ord, name)) % 97)
        errs = [e[2] for e in g["eye_err"]]
        notes.append("gaze: %d blinks, %d saccades, eye_err max %.1f deg" % (len(g["blinks"]), len(g["saccades"]), max(errs) if errs else -1))
        # meta lue par check_it8 (gaze_targets present dans TOUS les plans : aucun controle « skipped »)
        sc["it8_meta"] = json.dumps(dict(shot=name, jacket=P["jacket"], hero=P["res"][0] >= 1080, door=(name == "S2"),
                                         frames=list(P["frames"]), step=P.get("step", 2), cut_frames=[],
                                         gaze_targets=rec["gaze_targets"]))
        write_events(name, P, B, notes, rec)
        # lumiere + LOD
        cafe_lighting.set_shot_lighting(P["light"])
        sc.camera = B["cam"]
        sc.frame_set(0)
        rig_loc = tuple(round(v, 6) for v in ns.rig.location)
        assert rig_loc == (0.0, 0.0, 0.0), "rig deplace: %s" % (rig_loc,)
        rec["rig_location"] = rig_loc
        if draft:                                       # copie brouillon : particules coupees
            import_spring.set_particle_lod(ns, "off")
            if B["phil"] is not None:
                import_phil.set_hair_lod(B["phil"], "off")
            dpath = path.replace(".blend", "_draft.blend")
            bpy.ops.wm.save_as_mainfile(filepath=dpath, copy=True, compress=False)
            rec["draft"] = dpath
        import_spring.set_particle_lod(ns, "off" if name == "S0" else P["hair"])
        try:                                           # it.11 : ruban, halo gris, meches (phil_hair)
            from studio_spring import phil_hair
            notes.append("hair: %s" % (phil_hair.tune_mila_hair(ns, "off" if name == "S0" else P["hair"]),))
        except Exception as e:
            notes.append("ECHEC phil_hair %s: %s" % (type(e).__name__, e))
        if B["phil"] is not None:
            import_phil.set_hair_lod(B["phil"], "half")
        if prop is not None and not P["rack"]:
            prop.hide_render = True
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, compress=False)
        rec["status"] = status
    except Exception as e:
        import traceback
        notes.append("ECHEC: %s: %s" % (type(e).__name__, e))
        notes.append(traceback.format_exc()[-1200:])
        rec["status"] = "failed"
    rec["blocked"] = rec["status"] != "ok"
    rec["sec"] = round(time.time() - t0, 1)
    rec["vmhwm_gb"] = vmhwm_gb()
    _write_status(name, rec)
    print("[BUILD_NIGHT]", name, rec["status"], rec["sec"], "s VmHWM", rec["vmhwm_gb"], flush=True)
    for n in notes:
        print("   -", n)
    return path


# ------------------------------------------------------------------ planches (coordinateur)
def sheet(only=None):
    """Planche 360x640, 6 spp, cheveux coupes : 4 frames par plan, via render_queue (flock par bloc). A lancer par le coordinateur."""
    from PIL import Image
    from studio_spring import render_queue
    sd = os.path.join(OUT, "sheets")
    os.makedirs(sd, exist_ok=True)
    for name in (only or ORDER):
        P = SHOTS[name]
        bl = os.path.join(SHOT_DIR, name + "_draft.blend")
        if not os.path.exists(bl):
            print("[SHEET] %s : %s absent, plan saute" % (name, bl))
            continue
        a, b = P["frames"]
        st = P.get("step", 2)
        uniq = list(range(a + (a & 1 if st == 2 else 0), b + 1, st))
        pick = sorted({uniq[int(round(i * (len(uniq) - 1) / 3.0))] for i in range(4)})
        out = os.path.join(sd, name)
        os.makedirs(out, exist_ok=True)
        ok = render_queue._run_block(bl, pick, (360, 640), 6, out, 3, None, None, name)
        ims = [Image.open(os.path.join(out, "%04d.png" % f)).convert("RGB") for f in pick if os.path.exists(os.path.join(out, "%04d.png" % f))]
        if ims:
            w, h = ims[0].size
            sh = Image.new("RGB", (w * len(ims), h))
            for i, im in enumerate(ims):
                sh.paste(im, (i * w, 0))
            sh.save(os.path.join(sd, "%s_sheet.png" % name))
        print("[SHEET]", name, "frames", pick, "ok" if ok else "INCOMPLET")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--save", default=None)
    ap.add_argument("--no-draft", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--draft", action="store_true", help="(defaut) produit aussi <plan>_draft.blend ; sans effet avec --no-draft")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    only = [s for s in a.only.split(",") if s] or None
    if a.status:
        print(open(STATUS).read() if os.path.exists(STATUS) else "{}")
    elif a.sheet:
        sheet(only)
    elif a.all:
        # --all (avec ou sans --draft) reconstruit TOUS les plans (un sous-process par plan) : .blend final + _draft.blend
        for n in (only or ORDER):
            subprocess.run([sys.executable, os.path.abspath(__file__), "--shot", n] + (["--no-draft"] if a.no_draft else []), cwd=ROOT)
        try:
            st = json.load(open(STATUS))
            bad = [n for n in (only or ORDER) if st.get(n, {}).get("status") != "ok"]
            print("[BUILD_NIGHT] --all : %d/%d plans ok ; non-ok : %s" % (len(only or ORDER) - len(bad), len(only or ORDER), bad or "aucun"))
        except Exception as e:
            print("[BUILD_NIGHT] statut illisible", e)
    elif a.shot:
        build_shot(a.shot, a.save, draft=not a.no_draft)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
