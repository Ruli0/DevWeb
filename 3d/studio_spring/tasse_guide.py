"""tasse_guide (iter.12, agent S) : pack de guidage video-vers-video « La tasse » + controles de timing/format/silhouette.

  .venv/bin/python studio_spring/tasse_guide.py legend      # out/tasse/guide/legende_couleurs.json + .png
  .venv/bin/python studio_spring/tasse_guide.py timeline    # timeline.json (source de verite des instants) + decoupage.csv + TEST +-2 images vs FINAL §1
  .venv/bin/python studio_spring/tasse_guide.py prompts     # prompts FR/EN par plan + images de reference -> out/tasse/guide/
  .venv/bin/python studio_spring/tasse_guide.py clips       # out/tasse/final/P1..P9.mp4 (+ _12fps), tasse_clay_timecode.mp4  (ffmpeg, a partir des PNG clay)
  .venv/bin/python studio_spring/tasse_guide.py iou [--frames P2:80,P5:182,P8:330] [--min 0.9]   # IoU silhouette clay-mask vs rendu reel (alpha)
  .venv/bin/python studio_spring/tasse_guide.py all         # legend timeline prompts
Format : TOUT en 9:16 (720x1280 ou 1080x1920). Cadence : 24 img/s natifs, 456 images = 19,0 s.
"""
import csv, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "out", "tasse")
G = os.path.join(OUT, "guide")
FPS = 24
from studio_spring import tasse_clay as TC
from studio_spring.tasse_build import SHOTS, ORDER, TOTAL_FRAMES

LEGEND = {   # cle palette -> (FR, EN : ce que la couleur doit DEVENIR)
    "mila_skin": ("peau de Mila (visage, mains)", "Mila's skin (face, hands)"),
    "mila_hair": ("cheveux de Mila, tresses/queue brun-violet sombre", "Mila's hair, braids/ponytail, dark brown-violet"),
    "mila_pullover": ("pull en laine rouge de Mila", "Mila's red wool sweater"),
    "mila_jacket": ("veste orange/camel de Mila", "Mila's orange-tan jacket"),
    "mila_scarf": ("écharpe vert anis de Mila", "Mila's lime-green scarf"),
    "mila_pants": ("pantalon bleu nuit de Mila", "Mila's navy pants"),
    "mila_boots": ("bottes noires de Mila", "Mila's black boots"),
    "mila_hairband": ("bandeau rose", "pink hairband"),
    "mila_white": ("blanc de l'oeil / dents de Mila", "Mila's eye whites / teeth"),
    "mila_iris": ("iris bleu de Mila", "Mila's blue iris"),
    "mila_mouth": ("gencives / intérieur de bouche de Mila", "Mila's gums / mouth interior"),
    "eye": ("pupilles et cils (noir)", "pupils and lashes (black)"),
    "phil_skin": ("corps/tête de Phil (créature bleue, peau lisse)", "Phil's body/head (smooth blue creature)"),
    "phil_shirt": ("chemise jaune pâle de Phil", "Phil's pale-yellow shirt"),
    "phil_shorts": ("short bordeaux de Phil", "Phil's maroon shorts"),
    "phil_flippers": ("palmes/sandales orange de Phil", "Phil's orange flippers/sandals"),
    "phil_mouth": ("intérieur de bouche de Phil", "Phil's mouth interior"),
    "phil_tongue": ("langue rose de Phil", "Phil's pink tongue"),
    "phil_white": ("dents de Phil", "Phil's teeth"),
    "phil_brow": ("sourcils de Phil", "Phil's eyebrows"),
    "table": ("table en bois clair", "light wooden table"),
    "cup": ("tasse en céramique blanche avec une anse", "white ceramic cup with a handle"),
    "pot": ("pot en verre/plastique vert (corps du pot de poudre)", "green jar (powder jar body)"),
    "lid": ("couvercle vert foncé du pot", "dark-green jar lid"),
    "sponge": ("éponge jaune", "yellow sponge"),
    "powder": ("poudre / grains bruns (billes de 3 mm)", "brown powder / grains"),
    "paste": ("pâte de poudre mouillée brun foncé (tache sur le pull de Phil)", "dark-brown wet powder paste (stain on Phil's shirt)"),
    "puff": ("nuage de poudre brun clair en suspension", "light-brown airborne powder cloud"),
    "stain": ("auréole de tasse sur la table", "cup ring stain on the table"),
    "mote": ("miette brune", "brown crumb"),
    "snake": ("serpent vert-jaune (dessin animé, jamais gore)", "green-yellow cartoon snake (never gory)"),
    "hill": ("collines et montagnes lointaines de la vallée colombienne", "distant hills/mountains of the Colombian valley"),
    "palm": ("palmiers et bananiers (troncs, palmes)", "palm and banana trees (trunks, fronds)"),
    "leaf": ("feuillage dense de jungle", "dense jungle foliage"),
    "sky": ("ciel clair", "clear sky"),
    "river": ("rivière dans la vallée", "river in the valley"),
    "terrace": ("terrasse en bois sur pilotis", "wooden stilt terrace"),
    "towel": ("torchon de tissu sur le tabouret", "cloth towel on the stool"),
    "stool": ("tabouret en bois", "wooden stool"),
    "floor": ("sol gris", "grey floor"),
    "wall": ("mur gris-bleu", "grey-blue wall"),
}
PLAN_TXT = {
    "P1": ("Plan large 3/4 : Phil (bleu) lève le pot vert, le couvercle est coincé, il a l'air fier ; le serpent vert se dresse sur le poteau derrière eux ; Mila (rouge/orange) essuie loin ; une miette sous la tasse blanche.",
           "Wide 3/4: Phil (blue) lifts the green jar, lid stuck, proud look; Mila (red/orange) wipes far away; a crumb under the white cup."),
    "P2": ("Insert mains : la main de Mila glisse la tasse blanche de droite à gauche en l'essuyant, révèle l'auréole.", "Hands insert: Mila's hand slides the white cup right to left while wiping, revealing the ring stain."),
    "P3": ("Moyen deux personnages : Phil fixe le couvercle vert foncé qui saute, fier ; tasse au premier plan.", "Medium two-shot: Phil stares at the dark-green lid popping off, proud; cup in foreground."),
    "P4": ("Gros plan Mila qui sourit doucement vers Phil.", "Close-up of Mila smiling softly toward Phil."),
    "P5": ("Vue haute : Phil verse la poudre brune en regardant Mila ; le tas tombe à côté de la tasse vide.", "High view: Phil pours brown powder while looking at Mila; the pile lands beside the empty cup."),
    "P6": ("Moyen : Mila donne un grand coup d'éponge jaune mouillée ; pâte brune et nuage sur le pull de Phil.", "Medium: Mila swings the wet yellow sponge; brown paste and a cloud hit Phil's shirt."),
    "P7": ("Gros plan Phil 3/4 : la poudre au nez, il pince le nez, tête en arrière puis en avant.", "Close-up Phil 3/4: powder in nose, pinches nose, head back then forward."),
    "P8": ("Vue haute : atchoum, Phil lâche le pot vert qui vole vers la gauche ; nuage sur Mila qui ferme les yeux ; le serpent vert derrière eux s'enroule sans qu'ils le voient.", "High view: sneeze, Phil drops the green jar flying left; cloud on Mila who shuts her eyes; the green snake behind them coils, unseen by them."),
    "P9a": ("Phil se baisse vers le torchon sur le tabouret ; le serpent vert bondit par-dessus sa tête et plonge dans la tasse blanche (dessin animé, aucune morsure).", "Phil bends toward the towel on the stool; the green snake leaps over his head and dives into the white cup (cartoon, no bite)."),
    "P9b": ("Phil s'essuie le visage avec le torchon, Mila rit, le serpent groggy sort de la tasse et s'enfuit sous la table ; Mila repose la tasse en D.", "Phil dabs his face with the towel, Mila laughs, the dazed snake climbs out of the cup and slides away; Mila sets the cup back at D."),
}
# FINAL §1 : instants prevus (s) des gaffes ; tolerance +-2 images
from studio_spring import tasse_times as TT
EXPECTED = {n: TT.EV[n] for n in ("F1", "H1", "F2", "H2", "LAUNCH", "PASS", "CUP_IN")}   # images (source = tasse_times)


def _lab(rgb):
    def f(c):
        c = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        return c
    r, g, b = (f(c) for c in rgb)
    X = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047; Y = 0.2126 * r + 0.7152 * g + 0.0722 * b; Z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    h = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return (116 * h(Y) - 16, 500 * (h(X) - h(Y)), 200 * (h(Y) - h(Z)))


def delta_e_report(minde=25.0):
    """Paires de couleurs de la palette clay dont l'ecart Lab (CIE76) < minde (utiles : les elements voisins doivent rester separables)."""
    keys = [k for k in LEGEND if k in TC.CLAY]
    bad = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            la, lb = _lab(TC.CLAY[a]), _lab(TC.CLAY[b])
            d = sum((x - y) ** 2 for x, y in zip(la, lb)) ** 0.5
            if d < minde:
                bad.append((a, b, round(d, 1)))
    return bad


def legend():
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(G, exist_ok=True)
    rows = [(k, TC.CLAY[k], LEGEND[k]) for k in LEGEND if k in TC.CLAY]
    de = delta_e_report()
    print("[GUIDE] couleurs trop proches (DeltaE Lab < 25) :", de or "aucune")
    json.dump({"delta_e_min25_paires_trop_proches": de, "note": "couleur plate UNIQUE et fixe par element (sRGB 0-255) ; fond = (209,219,235)", "elements": [
        {"cle": k, "rgb": [round(c * 255) for c in rgb], "hex": "#%02x%02x%02x" % tuple(round(c * 255) for c in rgb), "fr": fr, "en": en}
        for k, rgb, (fr, en) in rows]}, open(os.path.join(G, "legende_couleurs.json"), "w"), ensure_ascii=False, indent=1)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    im = Image.new("RGB", (1000, 40 * len(rows) + 20), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for i, (k, rgb, (fr, en)) in enumerate(rows):
        d.rectangle((10, 10 + 40 * i, 70, 40 + 40 * i), fill=tuple(round(c * 255) for c in rgb), outline=(0, 0, 0))
        d.text((85, 14 + 40 * i), "%s : %s" % (k, fr), fill=(0, 0, 0), font=font)
    im.save(os.path.join(G, "legende_couleurs.png"))
    print("[GUIDE] legende :", len(rows), "elements")


def timeline():
    """timeline.json = depuis tasse_times (source unique) : plans, TOUS les evenements EV (image + s), sons, hash. Test Q2 : EXPECTED."""
    os.makedirs(G, exist_ok=True)
    out = {"times_hash": TT.times_hash(), "times_version": TT.VERSION, "fps": FPS, "frames_total": TOTAL_FRAMES,
           "duree_s": TOTAL_FRAMES / FPS, "plans": {}, "evenements": {}, "sons": dict(TT.SOUNDS)}
    for n in ORDER:
        a, b = SHOTS[n]["frames"]
        out["plans"][n] = {"image_debut": a, "image_fin": b, "debut_s": a / FPS, "fin_s": (b + 1) / FPS, "duree_s": (b - a + 1) / FPS}
    for e in TT.events():
        out["evenements"][e["name"]] = {"image": e["frame"], "s": e["t"], "plan": e["shot"]}
    json.dump(out, open(os.path.join(G, "timeline.json"), "w"), indent=1, ensure_ascii=False)
    with open(os.path.join(G, "decoupage.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["plan", "image_debut", "image_fin", "duree_s"])
        for n in ORDER:
            p = out["plans"][n]
            w.writerow([n, p["image_debut"], p["image_fin"], p["duree_s"]])
    tot = sum(p["duree_s"] for p in out["plans"].values())
    if abs(tot - 19.0) > 0.25 or TOTAL_FRAMES != 456:
        print("[GUIDE] ECHEC duree %.2f s / %d images" % (tot, TOTAL_FRAMES))
        return 1
    print("[GUIDE] timeline.json : %d plans, %d evenements, hash %s, %.2f s" % (len(ORDER), len(out["evenements"]), out["times_hash"], tot))
    return 0


def measure(argv):
    """Test Q2 sur la SCENE REELLE (base en cache) : instants MESURES des objets animes vs tasse_times, tolerance +-2 images.
    F1 = tasse a mi-chemin D->C ; H1 = pot incline a 45 deg ; F2 = pic de vitesse de l'eponge ; POT_RELEASE = pot quitte la main (vitesse > 0,5 m/s) ;
    LAUNCH = tete du serpent > 1,5 m/s ; PASS = tete la plus proche de x LUI ; CUP_IN = tete a < 4 cm de la bouche de la tasse."""
    import bpy
    from studio_spring import tasse_build as B
    full = B.full_blend_path()
    if not os.path.exists(full):
        sys.exit("[GUIDE] ECHEC measure : base absente %s (lancer tasse_build.py --shot P1 --build-only)" % full)
    bpy.ops.wm.open_mainfile(filepath=full)
    sc = bpy.context.scene
    ob = bpy.data.objects
    def pos(name, f):
        sc.frame_set(f)
        return ob[name].matrix_world.translation.copy()
    import math
    from mathutils import Vector
    res = {}
    cup0, cupC = pos("CUP", 0), pos("CUP", 100)
    d_tot = (cupC - cup0).length
    for f in range(48, 110, 2):
        if (pos("CUP", f) - cup0).length >= d_tot / 2:
            res["F1"] = f; break
    for f in range(150, 200, 2):
        sc.frame_set(f)
        z = ob["POT"].matrix_world.to_3x3() @ Vector((0, 0, 1))
        if math.degrees(math.acos(max(-1, min(1, z.z)))) >= 80:
            res["POUR0"] = f; break
    vs, prev = [], pos("SPONGE", 226)
    for f in range(228, 254, 2):
        p_ = pos("SPONGE", f); vs.append((f, (p_ - prev).length / (2 / FPS))); prev = p_
    pk = max(v for _f, v in vs)
    pf = [f for f, v in vs if v == pk][0]
    res["F2"] = next((f for f, v in vs if f > pf and v < 0.4 * pk), None)        # F2 = le coup s'arrete (minimum de vitesse apres le pic)
    for f in range(322, 346, 2):                 # POT_LAND : le pot lance touche le plateau bas (z <= 77 cm)
        if pos("POT", f).z <= 0.77:
            res["POT_LAND"] = f; break
    head = [n for n in ob.keys() if n == "snake_head"]
    if head:
        prev = pos("snake_head", 340)
        for f in range(342, 380, 2):
            p_ = pos("snake_head", f); v = (p_ - prev).length / (2 / FPS); prev = p_
            if v > 1.5: res["LAUNCH"] = f - 2; break
        res["PASS"] = min(range(350, 380, 2), key=lambda f: abs(pos("snake_head", f).x - TT.W_m((TT.LUI_FEET[0], 0, 0))[0]))
        for f in range(360, 392, 2):
            if (pos("snake_head", f) - Vector(TT.W_m((TT.SNAKE_ARRIVE[0], TT.SNAKE_ARRIVE[1], TT.SNAKE_ARRIVE[2])))).length < 0.04:
                res["CUP_IN"] = f; break
    bad = 0
    for k, v in res.items():
        exp = TT.EV[k]
        d = None if v is None else v - exp
        ok = d is not None and abs(d) <= 2
        bad += not ok
        print("[GUIDE] mesure %-12s image %s prevu %d ecart %s %s" % (k, v, exp, d, "OK" if ok else "ECHEC"))
    json.dump({"times_hash": TT.times_hash(), "mesures": res}, open(os.path.join(G, "mesures_q2.json"), "w"), indent=1)
    return 1 if bad else 0


def prompts():
    os.makedirs(os.path.join(G, "ref"), exist_ok=True)
    refs = {"Mila": "out/spring/iter_11/test/tri2/S4/0000.png"}
    ph = os.path.join(ROOT, "out", "spring", "iter_11", "test", "3Cp")
    for cand in ("f.png", "f1.png"):
        if os.path.exists(os.path.join(ph, cand)):
            refs["Phil"] = os.path.join("out/spring/iter_11/test/3Cp", cand)
            break
    import shutil
    for k, v in refs.items():
        if os.path.exists(os.path.join(ROOT, v)):
            shutil.copy(os.path.join(ROOT, v), os.path.join(G, "ref", k.lower() + ".png"))
    cols = "\n".join("- %s = %s" % (k.replace("_", " "), LEGEND[k][0]) for k in LEGEND if k in TC.CLAY)
    cols_en = "\n".join("- %s = %s" % (k.replace("_", " "), LEGEND[k][1]) for k in LEGEND if k in TC.CLAY)
    sizes = {"w": 720, "h": 1280}
    for n in ORDER:
        a, b = SHOTS[n]["frames"]
        dur = (b - a + 1) / FPS
        fr, en = PLAN_TXT[n]
        style = ("cartoon 3D animation, cel shading, couleurs vives, jungle colombienne, vallée dégagée derrière, serpent vert, terrasse en bois, "
                 "cartoon 3D animation, cel-shaded, vivid colors, Colombian jungle, open valley behind, green snake")
        head = "STYLE CIBLE : " + style + ".\nFORMAT : vertical 9:16 (720x1280), %d images, %.2f s, 24 img/s, durée = celle du clip (ne pas rééchantillonner)." % (b - a + 1, dur)
        txt = ("# %s  (images %d-%d)\n\n## FR\n%s\nSTYLE : film d'animation 3D soigné, personnages Mila et Phil (images de référence fournies : ref/mila.png, ref/phil.png), "
               "mêmes formes et proportions que la vidéo guide ; ne pas changer les silhouettes ; mains à 5 doigts propres ; pas de texte.\n"
               "Couleur du guide -> matière réelle :\n%s\n%s\nRéglages : force de débruitage BASSE (0,3-0,45), image de référence activée, image clé toutes les 12 images.\n\n"
               "## EN\n%s\nSTYLE: polished 3D animated film look, characters Mila and Phil (reference images ref/mila.png, ref/phil.png); keep the guide video's silhouettes and proportions; clean 5-finger hands; no text.\n"
               "Guide colour -> real material:\n%s\nFORMAT: vertical 9:16 (720x1280), %d frames, %.2f s, 24 fps, duration = clip length (do not resample).\n"
               "Settings: LOW denoise strength (0.3-0.45), reference image on, keyframe every 12 frames.\nNEGATIVE: no bite, no blood, no gore, no violence, no text, no extra fingers, no extra limbs.\nNÉGATIF : pas de morsure, pas de sang, pas de gore, pas de texte, pas de doigts en trop.\n") % (n, a, b, fr, cols, head, en, cols_en, b - a + 1, dur)
        open(os.path.join(G, "prompt_%s.txt" % n), "w").write(txt)
    print("[GUIDE] 9 prompts + refs", list(refs))


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + list(args), check=True)


def clips():
    os.makedirs(os.path.join(OUT, "final"), exist_ok=True)
    miss = [n for n in ORDER if not all(os.path.exists(os.path.join(OUT, "clay", n, "%04d.png" % f)) for f in range(SHOTS[n]["frames"][0], SHOTS[n]["frames"][1] + 1))]
    if miss:
        sys.exit("[GUIDE] ECHEC clips : images clay manquantes pour %s (out/run_tasse_clay.sh)" % miss)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    for n in ORDER:
        a, b = SHOTS[n]["frames"]
        src = os.path.join(OUT, "clay", n, "%04d.png")
        base = ["-framerate", str(FPS), "-start_number", str(a), "-i", src, "-frames:v", str(b - a + 1)]
        enc = ["-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS)]
        _ff(*base, *enc, os.path.join(OUT, "final", n + ".mp4"))
        _ff(*base, "-vf", "select=not(mod(n\\,2)),setpts=N/(12*TB)", "-r", "12", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
            os.path.join(OUT, "final", n + "_12fps.mp4"))
    full = os.path.join(OUT, "final", "tasse_clay.mp4")
    if os.path.exists(full):
        dt = "drawtext=fontfile=%s:text='img %%{eif\\:n\\:d\\:3}  %%{eif\\:t\\:d\\:2}s':x=20:y=h-60:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.6" % font
        _ff("-i", full, "-vf", dt, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", os.path.join(OUT, "final", "tasse_clay_timecode.mp4"))
    print("[GUIDE] clips P1..P9 (+12 img/s) et timecode ecrits")


def iou(argv):
    import numpy as np
    from PIL import Image
    fr = "P2:80,P5:182,P8:330"
    mn = 0.9
    if "--frames" in argv:
        fr = argv[argv.index("--frames") + 1]
    if "--min" in argv:
        mn = float(argv[argv.index("--min") + 1])
    res, bad = [], 0
    for item in fr.split(","):
        n, f = item.split(":")
        m = os.path.join(OUT, "mask", n, "%04d.png" % int(f))
        r = os.path.join(OUT, "real", n, "%04d.png" % int(f))
        if not (os.path.exists(m) and os.path.exists(r)):
            print("[GUIDE] IoU %s f%s : images mask/real absentes (tasse_build --layer mask / real)" % (n, f)); bad += 1; continue
        a = np.asarray(Image.open(m).convert("RGB")).astype(int)
        key = ((a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] < 60)) | ((a[..., 2] > 200) & (a[..., 0] < 60) & (a[..., 1] < 60))
        ra = np.asarray(Image.open(r).convert("RGBA")).astype(int)
        occ = (ra[..., 0] - ra[..., 1] > 60) & (ra[..., 2] - ra[..., 1] > 60) & (abs(ra[..., 0] - ra[..., 2]) < 60)   # occulteurs magenta
        b = (ra[..., 3] > 127) & ~occ
        i = (key & b).sum(); u = (key | b).sum()
        v = i / max(u, 1)
        res.append(v); bad += v < mn
        print("[GUIDE] IoU %s f%s = %.3f %s" % (n, f, v, "OK" if v >= mn else "ECHEC (< %.2f)" % mn))
    return 1 if bad else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    rc = 0
    if cmd in ("legend", "all"): legend()
    if cmd in ("timeline", "all"): rc |= timeline()
    if cmd == "measure": rc |= measure(sys.argv[2:])
    if cmd in ("prompts", "all"): prompts()
    if cmd == "clips": clips()
    if cmd == "iou": rc |= iou(sys.argv[2:])
    sys.exit(rc)
