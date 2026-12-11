"""B2 : legende des boites (json+png), prompts par plan (prompt_boites_Pn.txt), planche, clips par plan, assemblage des 3 passes, IoU vs clay detaille.
  .venv/bin/python studio_spring/tasse_boxes2_guide.py legend|prompts|assemble|clips|iou|all
"""
import glob, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from studio_spring import tasse_times as TT
from studio_spring import tasse_boxes_palette as PAL
from studio_spring import tasse_guide as G0

OUT = os.path.join(ROOT, "out", "tasse"); FIN = os.path.join(OUT, "final"); GD = os.path.join(OUT, "guide")
REP = os.path.join(ROOT, "agents", "iter_12", "reports")


def sh(*a):
    return subprocess.run(a, check=True, capture_output=True, text=True).stdout.strip()


def legend():
    os.makedirs(GD, exist_ok=True)
    mc = PAL.mask_colors()
    rows = [dict(cle=k, rgb=[round(c * 255) for c in v[0]], hex="#%02x%02x%02x" % tuple(round(c * 255) for c in v[0]), mask_rgb=[round(c * 255) for c in mc[k]], fr=v[1], en=v[2]) for k, v in PAL.BOX.items()]
    bad = PAL.too_close()
    json.dump(dict(note="UNE couleur plate par element ; DeltaE Lab >= 25 entre toutes les paires ; fond clay = (153,217,255) ; passe mask = mask_rgb (fond noir) ; passe depth = blanc proche, noir loin (0,5 m -> 4,5 m)",
                   paires_trop_proches=bad, elements=rows), open(os.path.join(GD, "legende_boites.json"), "w"), ensure_ascii=False, indent=1)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    im = Image.new("RGB", (1000, 34 * len(rows) + 16), "white")
    d = ImageDraw.Draw(im)
    for i, r in enumerate(rows):
        d.rectangle((10, 8 + 34 * i, 60, 34 + 34 * i), fill=tuple(r["rgb"]), outline=(0, 0, 0))
        d.rectangle((66, 8 + 34 * i, 90, 34 + 34 * i), fill=tuple(r["mask_rgb"]), outline=(0, 0, 0))
        d.text((100, 10 + 34 * i), "%s : %s" % (r["cle"], r["fr"]), fill=(0, 0, 0), font=font)
    im.save(os.path.join(GD, "legende_boites.png"))
    print("[B2] legende : %d elements, paires DeltaE<25 : %s" % (len(rows), bad or "aucune"))


MAP = {  # role -> matiere reelle (FR)
    "mila_head": "tete de Mila (peau, cheveux noirs/violets en chignon-tresses : AJOUTER les cheveux, ne pas les deviner dans la boite)",
    "mila_nose": "le nez de Mila ; cette petite boite pointe dans la direction du regard/visage (pas un objet)",
    "mila_scarf": "echarpe vert anis de Mila", "mila_torso": "veste orange + pull de Mila", "mila_pelvis": "bassin / jean de Mila",
    "mila_uarm": "haut du bras de Mila (manche de veste)", "mila_farm": "avant-bras de Mila (manche, poignet rouge)", "mila_hand": "main de Mila (5 doigts, la boite est la paume+doigts)",
    "mila_leg": "cuisse et jambe de Mila (jean)", "mila_foot": "botte noire de Mila",
    "phil_head": "tete de Phil (creature bleue lisse, gros visage)", "phil_nose": "le nez de Phil ; pointe dans la direction de son regard",
    "phil_torso": "ventre rond / chemise jaune pale de Phil", "phil_pelvis": "bassin / short bordeaux de Phil", "phil_uarm": "haut du bras de Phil (peau bleue)",
    "phil_farm": "avant-bras de Phil (peau bleue)", "phil_hand": "main de Phil (peau bleue)", "phil_leg": "cuisse et jambe de Phil (peau bleue)", "phil_foot": "palme de Phil (orange)",
    "cup": "tasse en ceramique blanche (la boite est creuse et OUVERTE en haut : on voit dedans)", "powder": "poudre / grains bruns (petites boites)", "paste": "trace de pate brun fonce",
    "puff": "nuage de poudre (leger, flou)", "pot": "pot de poudre vert", "lid": "couvercle vert fonce du pot", "sponge": "eponge jaune", "towel": "torchon bleu-vert", "stool": "tabouret violet",
    "stain": "aureole/trace sous la tasse", "table": "table en bois clair (plateau + 4 pieds)", "snake": "serpent vert vif (8 boites + tete = UN corps souple qui suit la chaine)",
    "floor": "sol de la terrasse", "deck": "dalle de terrasse en bois", "rail": "balustrade en bois", "post": "poteau / pilotis en bois sombre",
    "hill_far": "montagnes lointaines vertes (blocs = massifs, pas des murs)", "hill_mid": "collines proches vertes", "river": "riviere", "trunk": "troncs de palmiers/bananiers",
    "crown": "feuillage de palmiers/bananiers (bloc aplati = couronne de palmes)",
}
ONSHOT = {  # roles utiles par plan (en plus des communs)
    "P1": ("snake", "post", "rail", "hill_far", "hill_mid", "trunk", "crown"), "P2": ("cup", "mila_hand", "mila_farm", "phil_hand", "table"),
    "P3": ("pot", "lid", "cup", "snake"), "P4": ("mila_head", "mila_nose", "mila_scarf"), "P5": ("pot", "powder", "puff", "cup", "phil_hand", "phil_uarm", "phil_farm"),
    "P6": ("sponge", "powder", "mila_hand", "mila_farm"), "P7": ("phil_head", "phil_nose", "puff", "powder", "phil_torso"),
    "P8": ("puff", "pot", "lid", "snake", "phil_head", "phil_nose", "phil_uarm", "phil_farm"), "P9a": ("snake", "cup", "powder", "phil_torso", "phil_uarm", "phil_farm", "towel", "pot"),
    "P9b": ("towel", "cup", "snake", "mila_hand", "mila_farm", "mila_head", "mila_nose"),
}


def prompts():
    os.makedirs(GD, exist_ok=True); os.makedirs(os.path.join(REP, "prompts_boites"), exist_ok=True)
    for n in G0.ORDER:
        a, b = G0.SHOTS[n]["frames"]
        fr, en = G0.PLAN_TXT[n]
        keys = list(dict.fromkeys(list(ONSHOT[n]) + ["mila_head", "mila_nose", "mila_torso", "phil_head", "phil_nose", "phil_torso", "table"]))
        lines = "\n".join("- %s (RVB %s) = %s" % (k, tuple(round(c * 255) for c in PAL.BOX[k][0]), MAP[k]) for k in keys)
        txt = ("# %s (images %d-%d, %d images, %.2f s, 24 img/s, vertical 9:16 720x1280)\n\n"
               "ENTREE : video GUIDE EN BOITES (tasse_boxes_v2 ; passes mask et depth fournies). Chaque boite = UNE piece du decor/personnage ; la couleur identifie l'element (legende_boites.json).\n"
               "SCENE : %s\n\n"
               "CE QUE REPRESENTENT LES BOITES (couleur -> matiere reelle) :\n%s\n\n"
               "REGLES : (1) Mila (ELLE) est A GAUCHE, Phil (LUI) A DROITE, ne jamais inverser. (2) Les personnages n'ont PAS de cheveux ni de vetements detailles dans le guide : "
               "ajouter cheveux (Mila : chignon + tresses ; Phil : petite touffe), visage, yeux, doigts ; la petite boite « nez » indique le sens de la tete. "
               "(3) Les boites fines (bras, avant-bras, mains) sont des membres : les epaissir en bras naturels sans depasser la boite de plus de 20 %% ; la tasse est creuse (boite ouverte). "
               "(4) Suivre EXACTEMENT le timing du guide (456 images, 24 img/s, pas de re-echantillonnage). (5) Style : film d'animation 3D soigne, jungle colombienne, valleee degagee derriere, serpent vert, terrasse en bois. "
               "(6) Denoise bas (0,3-0,45), image de reference Mila/Phil (ref/mila.png, ref/phil.png), image cle toutes les 12 images.\n"
               "NEGATIF : pas de morsure, pas de sang, pas de gore, pas de texte, pas de doigts en trop, pas de mur de montagne continu.\n") % (n, a, b, b - a + 1, (b - a + 1) / 24.0, fr, lines)
        for d in (GD, os.path.join(REP, "prompts_boites")):
            open(os.path.join(d, "prompt_boites_%s.txt" % n), "w").write(txt)
    print("[B2] %d prompts boites" % len(G0.ORDER))


def seq_dir(layer):
    d = {"color": "boxes_v2", "mask": "boxes_v2_mask", "depth": "boxes_v2_depth"}[layer]
    return os.path.join(OUT, d)


def frames_of(layer):
    out = []
    for n, (a, b, _l) in TT.shot_bounds().items():
        for f in range(a, b):
            out.append((n, f, os.path.join(seq_dir(layer), n, "%04d.png" % f)))
    return out


def encode(layer, name, crf=14):
    fl = frames_of(layer)
    miss = [p for _, _, p in fl if not os.path.exists(p)]
    if miss:
        print("[B2] %s : %d images manquantes (ex. %s) -> saute" % (layer, len(miss), miss[0])); return None
    tmp = os.path.join(FIN, "seq_b2_" + layer)
    subprocess.run(["rm", "-rf", tmp]); os.makedirs(tmp)
    for n, f, p in fl:
        os.symlink(p, os.path.join(tmp, "%04d.png" % f))
    for p in sorted(glob.glob(tmp + "/*.png"))[::50]:
        assert Image.open(p).size == (720, 1280), p
    v = os.path.join(FIN, name)
    pix = "yuv444p" if layer == "mask" else "yuv420p"        # masque : pas de sous-echantillonnage de chroma (couleurs exactes), CRF bas
    sh("ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", tmp + "/%04d.png", "-vf", "format=" + pix, "-c:v", "libx264", "-preset", "medium", "-crf", "6" if layer == "mask" else str(crf), "-r", "24", "-movflags", "+faststart", v)
    nb = int(sh("ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", v))
    wh = sh("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", v)
    dv = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v))
    assert wh == "720,1280,24/1" and nb == 456 and abs(dv - 19.0) < 0.05, (wh, nb, dv)
    print("[B2] %s : %s %d img %.3f s" % (name, wh, nb, dv))
    return tmp, v


def assemble():
    os.makedirs(FIN, exist_ok=True)
    r = encode("color", "tasse_boxes_v2.mp4")
    if r:
        tmp, v = r
        wav = os.path.join(FIN, "tasse_sound.wav")
        ds = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav))
        assert abs(ds - 19.0) < 0.05, ds
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "19.0", os.path.join(FIN, "tasse_boxes_v2_son.mp4"))
        print("[B2] mux son : %s s" % sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(FIN, "tasse_boxes_v2_son.mp4")))
        fr = [8, 30, 60, 76, 100, 130, 150, 180, 214, 252, 280, 310, 334, 360, 372, 392, 420, 446]
        W, Hh = 216, 384
        S = Image.new("RGB", (6 * W, 3 * Hh), "white")
        for i, f in enumerate(fr):
            im = Image.open(os.path.join(tmp, "%04d.png" % f)).convert("RGB").resize((W, Hh))
            ImageDraw.Draw(im).text((4, 4), str(f), fill=(0, 0, 0))
            S.paste(im, ((i % 6) * W, (i // 6) * Hh))
        S.save(os.path.join(FIN, "sheet_boxes_v2.png"))
        subprocess.run(["rm", "-rf", tmp])
    for layer, nm in (("mask", "tasse_boxes_mask.mp4"), ("depth", "tasse_boxes_depth.mp4")):
        r = encode(layer, nm)
        if r:
            subprocess.run(["rm", "-rf", r[0]])


def clips():
    cd = os.path.join(FIN, "boxes_clips"); os.makedirs(cd, exist_ok=True)
    for n, (a, b, _l) in TT.shot_bounds().items():
        for step, suf in ((1, ""), (2, "_12fps")):
            tmp = os.path.join(FIN, "seq_clip"); subprocess.run(["rm", "-rf", tmp]); os.makedirs(tmp)
            k = 0
            for f in range(a, b, step):
                os.symlink(os.path.join(seq_dir("color"), n, "%04d.png" % f), os.path.join(tmp, "%04d.png" % k)); k += 1
            fps = 24 // step
            v = os.path.join(cd, "%s_boites%s.mp4" % (n, suf))
            sh("ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", tmp + "/%04d.png", "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "14", "-r", str(fps), v)
            nb = int(sh("ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", v))
            assert nb == k == len(range(a, b, step)), (n, nb, k)
        subprocess.run(["rm", "-rf", tmp])
    print("[B2] 10 clips + 10 clips 12 img/s -> %s" % cd)


def iou():
    """IoU des silhouettes personnages : boites (masque exact par role) vs clay detaille (classification par couleur la plus proche de la palette clay).
    Le clay detaille a les CHEVEUX/vetements : la boite n'en a pas, donc l'IoU est un plafond honnete, pas une cible de design."""
    from studio_spring import tasse_clay as CL
    pal = dict(CL.CLAY); pal["_sky"] = (0.60, 0.85, 1.00)
    keys = list(pal)
    arr = np.array([[round(c * 255) for c in pal[k]] for k in keys], dtype=np.int16)
    isM = np.array([k.startswith("mila") or k in ("eye",) for k in keys]); isP = np.array([k.startswith("phil") for k in keys])
    mc = {k: np.array([round(c * 255) for c in v], dtype=np.int16) for k, v in PAL.mask_colors().items()}
    res = []
    for n, (a, b, _l) in TT.shot_bounds().items():
        for f in list(range(a, b, 12)):
            cp = os.path.join(OUT, "clay", n, "%04d.png" % f); mp = os.path.join(OUT, "boxes_v2_mask", n, "%04d.png" % f)
            if not (os.path.exists(cp) and os.path.exists(mp)):
                continue
            im = np.asarray(Image.open(cp).convert("RGB"), dtype=np.int16)
            d = np.abs(im[:, :, None, :] - arr[None, None, :, :]).sum(axis=3)
            nearest = d.argmin(axis=2)
            ok = d.min(axis=2) < 120
            cm = ok & isM[nearest]; cpil = ok & isP[nearest]
            mk = np.asarray(Image.open(mp).convert("RGB"), dtype=np.int16)
            bm = np.zeros(cm.shape, bool); bp = np.zeros(cm.shape, bool)
            for k, c in mc.items():
                m = (np.abs(mk - c).sum(axis=2) < 6)
                if k.startswith("mila"): bm |= m
                if k.startswith("phil"): bp |= m
            def iu(x, y):
                u = (x | y).sum()
                return None if u < 300 else float((x & y).sum() / u)
            res.append(dict(shot=n, frame=f, mila=iu(cm, bm), phil=iu(cpil, bp), both=iu(cm | cpil, bm | bp)))
    def mean(key):
        v = [r[key] for r in res if r[key] is not None]
        return (round(float(np.mean(v)), 3), round(float(np.min(v)), 3), len(v)) if v else None
    summ = dict(mila=mean("mila"), phil=mean("phil"), both=mean("both"), n_frames=len(res))
    per = {}
    for r in res:
        per.setdefault(r["shot"], []).append(r["both"])
    summ["both_par_plan"] = {k: round(float(np.mean([x for x in v if x is not None])), 2) for k, v in per.items() if any(x is not None for x in v)}
    json.dump(dict(summary=summ, frames=res), open(os.path.join(OUT, "boxes_v2_iou.json"), "w"), indent=1)
    print("[B2] IoU (moyenne, min, n) :", summ)


if __name__ == "__main__":
    for c in (sys.argv[1:] or ["all"]):
        for fn in ((legend, prompts, assemble, clips, iou) if c == "all" else (globals()[c],)):
            fn()
