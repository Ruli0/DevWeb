"""tasse_serpent v4 (agent D, iter.13) : serpent clay, couleur unique `snake`, ~1,2 m, jamais gore, aucune morsure.

Instants et positions : STRICTEMENT depuis tasse_times (TT) ; aucun litteral de temps ici. Monde Blender = TT.W_m(plan).
Corps = courbe NURBS (N_CTL points) accrochee par Hooks a des empties `snake_ctl_NN` ; une cle LINEAR par image (24 img/s).
Chaine dense de 61 points (longueur 1,20 m) :
  f < LAUNCH : enroule sur le poteau (74,-86) h100 (helice + cou), dressage 36->60, balancement croissant 60->336,
               recul d'armement vers L (83,-94,112) pendant SNAKE_COIL->LOCK (corps enroule tenu), PAS de recul sur les gaffes ;
  LAUNCH -> CUP_IN : bond (TT.snake_flight_at, 12 img, apex 129, arrivee (-20,-5,81)) ; corps = suiveur de tete (FTL, 4 sous-pas) ;
  CUP_IN -> SNAKE_OUT : tete plonge de SNAKE_CUP_DIVE cm, corps retombe en tas (<= 30 x 15 cm) au nord de la tasse ;
  SNAKE_OUT -> SNAKE_SLIDE1 : sort la tete, glisse vers le bord avant de la table (y plan +30) et tombe hors cadre ; masque a SNAKE_GONE.
Test : nice -n 15 .venv/bin/python studio_spring/tasse_serpent.py --test out/tasse/test/D2
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

from studio_spring import tasse_set as S  # noqa: E402
from studio_spring import tasse_times as TT  # noqa: E402

FPS = TT.FPS
EV = TT.EV
N = TT.N
SNAKE_LEN = TT.SNAKE_LEN / 100.0
N_CTL = 24
NDENSE = 61
BODY_R = 0.045           # DEMANDE coordinateur v4 (lisibilite) ; tasse_times propose 0,025 : ecart documente (D2.md)
G = 9.81


def V(*a):
    return Vector(a[0] if len(a) == 1 else a)


def Wm(p):
    return Vector(TT.W_m(tuple(p)))


POLE = Wm(TT.SNAKE_POLE + (0,))
POLE_TOP = TT.SNAKE_POLE_H / 100.0
L_PT = Wm(TT.SNAKE_L)                       # point de depart du bond
ARRIVE = Wm(TT.SNAKE_ARRIVE)               # bouche de la tasse en C (z 0,81)
CUP_XY = V(ARRIVE.x, ARRIVE.y, 0)
DIVE = TT.SNAKE_CUP_DIVE / 100.0
CUP_INSIDE = ARRIVE - V(0, 0, DIVE)
HEAD_FLIGHT_HIDE = EV["SNAKE_GONE"]


def sm(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def seg(f, a, b):
    return sm((f - a) / (b - a)) if b > a else 1.0


def snake_events():
    """Evenements (noms de tasse_times) avec image exacte pour timeline.json."""
    names = [("SNAKE_RISE0", "dressage sur le poteau (P1)"), ("SNAKE_RISE1", "fin du dressage, balancement croissant"),
             ("SNAKE_COIL", "bruit du pot (POT_LAND 334) : le serpent s'enroule, tenu (tres bas)"),
             ("BEND0", "1er mouvement de LUI (il se baisse vers le torchon)"),
             ("SNAKE_LOCK", "verrou sur la nuque de LUI (= BEND0) ; recul d'armement vers L termine a LAUNCH-2"),
             ("LAUNCH", "bond : 6 images apres le 1er mouvement de LUI (detente par mouvement)"),
             ("PASS", "passe a ~26 cm de la tete de LUI (apex 129 cm a ~363,5)"),
             ("CUP_IN", "entre dans la tasse en C (tete la premiere)"), ("SNAKE_DAZED0", "groggy dans la tasse"),
             ("SNAKE_OUT", "s'extrait de la tasse"), ("SNAKE_OUT1", "sur le plateau, glisse vers le bord avant"),
             ("SNAKE_SLIDE1", "tombe de la table, hors cadre par le bas"), ("SNAKE_GONE", "masque (coupe P9b)")]
    return [dict(name=n, frame=EV[n], t=round(EV[n] / FPS, 4), desc=d) for n, d in names]


# ----------------------------------------------------------------------------------------------- forme (Bezier + ondulation)
def _bez(P0, P1, P2, P3, n):
    pts = []
    for i in range(n + 1):
        u = i / n
        a, b, c, d = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        pts.append(P0 * a + P1 * b + P2 * c + P3 * d)
    return pts


def _length(pts):
    return sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))


def _curve_pts(p, k, amp, phase, n=60):
    H, T0 = p["H"], p["T0"]
    P1 = T0 + p["t0"] * k
    P2 = H - p["neck"] * k
    base = _bez(T0, P1, P2, H, n)
    chord = (H - T0)
    wax = p["wax"] - chord.normalized() * p["wax"].dot(chord.normalized()) if chord.length > 1e-6 else p["wax"]
    if wax.length < 1e-3:
        wax = V((0, 1, 0))
    wax = wax.normalized()
    pts = []
    for i, b in enumerate(base):
        u = i / n
        w = math.sin(math.pi * u) ** 0.7 * (0.35 + 0.65 * u)          # nul aux extremites, plus ample vers la tete
        pts.append(b + wax * amp * w * math.sin(2 * math.pi * p["nw"] * u + phase))
    return pts




def _fit(p, L, n=40):
    """Courbe tail -> head de longueur ~L (k par bissection puis amplitude d'ondulation par bissection)."""
    phase = p.get("phase", 0.0)
    lo, hi = 0.01, 0.9
    for _ in range(24):
        k = 0.5 * (lo + hi)
        if _length(_curve_pts(p, k, 0.0, phase, n)) < L * 0.93:
            lo = k
        else:
            hi = k
    k = 0.5 * (lo + hi)
    pts = _curve_pts(p, k, 0.0, phase, n)
    if _length(pts) < L:
        a_lo, a_hi = 0.0, 0.45 * p["wig"] + 0.02
        if _length(_curve_pts(p, k, a_hi, phase, n)) < L:
            return _curve_pts(p, k, a_hi, phase, n)
        for _ in range(24):
            a = 0.5 * (a_lo + a_hi)
            if _length(_curve_pts(p, k, a, phase, n)) < L:
                a_lo = a
            else:
                a_hi = a
        pts = _curve_pts(p, k, 0.5 * (a_lo + a_hi), phase, n)
    return pts


def resample(pts, n):
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + (pts[i + 1] - pts[i]).length)
    tot = cum[-1]
    out, j = [], 1
    for m in range(n):
        s = tot * m / (n - 1)
        while j < len(cum) - 1 and cum[j] < s:
            j += 1
        u = (s - cum[j - 1]) / max(cum[j] - cum[j - 1], 1e-9)
        out.append(pts[j - 1].lerp(pts[j], max(0.0, min(1.0, u))))
    return out


# ----------------------------------------------------------------------------------------------- enroulement sur le poteau
RC, PITCH, Z0 = 0.085, 0.060, POLE_TOP + BODY_R + 0.004      # rayon d'helice, pas, base (au-dessus du poteau)
TURNS_MAX = 2.0
TH0 = -math.pi / 2                                            # la queue demarre cote camera... ; le cou finit cote camera


def _helix(turns, n=70):
    pts = []
    for i in range(n + 1):
        th = TH0 + 2 * math.pi * turns * i / n
        z = Z0 + PITCH * turns * i / n
        pts.append(V(POLE.x + RC * math.cos(th), POLE.y + RC * math.sin(th), z))
    return pts


def coil_body(head, f):
    """Corps enroule (poteau) avec la tete en `head` : nb de tours ajuste pour garder la longueur totale 1,2 m."""
    turns = TURNS_MAX
    for _ in range(4):
        hx = _helix(turns)
        base = hx[-1]
        chord = (head - base).length
        neck_len = max(0.10, chord * 1.08)
        per_turn = _length(_helix(1.0, 30))
        turns = max(0.6, min(TURNS_MAX + 0.5, (SNAKE_LEN - neck_len) / per_turn))
    hx = _helix(turns)
    base = hx[-1]
    th = TH0 + 2 * math.pi * turns
    tang = V(-math.sin(th), math.cos(th), 0.0)
    chord = head - base
    p = dict(H=head, T0=base, t0=(V(0, 0, 1) * 0.8 + tang * 0.3).normalized(), neck=(chord.normalized() * 0.5 + V(0, 0, 1) * 0.5).normalized(),
             wax=V(1, 0, 0), nw=0.8, wig=0.4, phase=0.0)
    nk = _fit(p, SNAKE_LEN - _length(hx))
    return resample(hx + nk[1:], NDENSE)


def head_rest(f):
    """Tete au repos / balancement croissant (60 -> COIL) / recul d'armement vers L (COIL -> LAUNCH)."""
    cx, cy = POLE.x, POLE.y - RC
    base_z = Z0 + 2 * PITCH
    rise = seg(f, EV["SNAKE_RISE0"], EV["SNAKE_RISE1"])
    lazy = V(0.0, -0.03, 0.06)                                  # avant 36 : tete posee sur les spires
    up = V(0.0, -0.05, 0.19)
    h = V(cx, cy, base_z) + lazy.lerp(up, rise)
    amp = 0.012 + 0.045 * seg(f, EV["SNAKE_RISE1"], EV["SNAKE_COIL"])
    per = 36.0 - 12.0 * seg(f, EV["SNAKE_RISE1"], EV["SNAKE_COIL"])      # images par oscillation : de plus en plus nerveux
    if f >= EV["SNAKE_RISE0"]:
        w = 2 * math.pi * f / per
        h = h + V(amp * math.sin(w), 0.0, 0.4 * amp * math.sin(2 * w + 1.0)) * rise
    if f >= EV["SNAKE_COIL"]:                                   # le bruit du pot : s'enroule et arme (pas de recul avant)
        u = seg(f, EV["SNAKE_COIL"], EV["LAUNCH"] - 2)
        h = h.lerp(L_PT, u)
        h = h + V(0.004 * math.sin(f * 2.1), 0, 0.003 * math.cos(f * 2.7)) * u * (1 - u) * 4
    return h


def tongue_at(f):
    if f >= EV["LAUNCH"]:
        return 0.0
    return 1.0 if (f % 30) < 6 and f >= EV["SNAKE_RISE0"] else 0.0


# ----------------------------------------------------------------------------------------------- tas dans/pres de la tasse
def _heap_path():
    cx, cy = CUP_XY.x, CUP_XY.y
    z1, z2 = TT.TABLE_Z / 100.0 + BODY_R, TT.TABLE_Z / 100.0 + 3 * BODY_R
    wp = [V(cx, cy, CUP_INSIDE.z), V(cx, cy, ARRIVE.z + 0.04), V(cx, cy + 0.07, ARRIVE.z + 0.03), V(cx + 0.03, cy + 0.09, z1),
          V(cx + 0.10, cy + 0.08, z1), V(cx + 0.38, cy + 0.08, z1), V(cx + 0.38, cy + 0.155, z1), V(cx + 0.08, cy + 0.155, z1),
          V(cx + 0.08, cy + 0.115, z2), V(cx + 0.38, cy + 0.115, z2), V(cx + 0.38, cy + 0.115, z2 + 0.02)]
    return wp


HEAP = _heap_path()


def _on_path(path, s):
    acc = 0.0
    for a, b in zip(path, path[1:]):
        d = (b - a).length
        if acc + d >= s:
            return a.lerp(b, (s - acc) / max(d, 1e-9))
        acc += d
    return path[-1].copy()


# ----------------------------------------------------------------------------------------------- tete : trajectoire apres le bond
def head_after(f):
    """Tete de CUP_IN a GONE (tasse, groggy, extraction, glissade, chute)."""
    e = EV
    if f < e["CUP_IN"] + 4:                                       # plongeon 372 -> 376
        return ARRIVE.lerp(CUP_INSIDE, seg(f, e["CUP_IN"], e["CUP_IN"] + 4))
    if f < e["SNAKE_OUT"]:                                        # groggy : petite houle, tete dans la tasse
        return CUP_INSIDE + V(0.004 * math.sin(f * 0.9), 0.003 * math.cos(f * 0.7), 0.0)
    if f < e["SNAKE_OUT1"]:                                       # s'extrait : monte au niveau de la bouche + hauteur de tete, titube
        u = seg(f, e["SNAKE_OUT"], e["SNAKE_OUT1"])
        return CUP_INSIDE.lerp(ARRIVE + V(0, 0, 0.07), u) + V(0.012 * math.sin(f * 0.8) * u, 0.0, 0.0)
    # glissade vers le bord avant (y plan +30 = Blender -0,30) puis chute
    top = ARRIVE + V(0, 0, 0.07)
    edge_y = -TT.SNAKE_EXIT_Y / 100.0
    u = (f - e["SNAKE_OUT1"]) / float(e["SNAKE_SLIDE1"] - e["SNAKE_OUT1"])
    u = max(0.0, u)
    y = top.y + (edge_y - 0.10 - top.y) * (u * u * 0.4 + u * 0.6)
    z0 = TT.TABLE_Z / 100.0 + BODY_R
    z = top.z + (z0 - top.z) * seg(f, e["SNAKE_OUT1"], e["SNAKE_OUT1"] + 3)
    if y < edge_y:                                                # au-dela du bord : chute libre
        tau = (edge_y - y) / max(abs((edge_y - 0.10 - top.y)) / (e["SNAKE_SLIDE1"] - e["SNAKE_OUT1"]) * FPS, 1e-6)
        z = z0 - 0.5 * G * tau * tau - 0.9 * tau
    return V(top.x + 0.01 * math.sin(f * 0.9), y, z)


def head_at(f):
    if f <= EV["LAUNCH"]:
        return head_rest(f)
    if f < EV["CUP_IN"]:
        return Wm(TT.snake_flight_at(f))
    return head_after(f)


# ----------------------------------------------------------------------------------------------- simulation de la chaine
def _ftl(chain, head, s):
    chain[-1] = head.copy()
    for i in range(len(chain) - 2, -1, -1):
        d = chain[i] - chain[i + 1]
        if d.length < 1e-9:
            d = V(0, 0, -1)
        chain[i] = chain[i + 1] + d.normalized() * s


def simulate():
    """-> liste par image de (chaine dense tail->head, tete, cap) ; chain[-1] = tete."""
    out = []
    chain = None
    prev_head = None
    s = SNAKE_LEN / (NDENSE - 1)
    for f in range(N):
        h = head_at(f)
        if f <= EV["LAUNCH"]:
            chain = coil_body(h, f)
        else:
            steps = 4
            heap_len = SNAKE_LEN
            for k in range(1, steps + 1):
                hk = prev_head.lerp(h, k / steps)
                _ftl(chain, hk, s)
                if f >= EV["CUP_IN"]:                             # retombe en tas pres de la tasse (tete = chain[-1])
                    w = 0.10 + 0.35 * seg(f, EV["CUP_IN"], EV["SNAKE_DAZED0"]) if f < EV["SNAKE_OUT"] else 0.0
                    if f >= EV["SNAKE_OUT1"]:
                        w = 0.0
                    if w > 0:
                        for i in range(len(chain) - 1):
                            tgt = _on_path(HEAP, (len(chain) - 1 - i) * s)
                            chain[i] = chain[i].lerp(tgt, w)
                        _ftl(chain, hk, s) if False else None
        hd = h - prev_head if prev_head is not None else V(0, -1, 0)
        out.append((list(chain), h.copy(), hd))
        prev_head = h
    return out


# ----------------------------------------------------------------------------------------------- Blender
def _radius_profile(j):
    u = j / (N_CTL - 1)
    return min(1.0, 0.25 + 1.6 * u) if u < 0.47 else 1.0 - 0.15 * (u - 0.47) / 0.53


def build_snake(scene=None):
    """Cree le serpent et bake 456 images. Retourne dict nom -> objet (+ `_state`)."""
    sc = scene or bpy.context.scene
    O = {}
    for old in [o for o in bpy.data.objects if o.name.startswith("snake_")]:
        bpy.data.objects.remove(old, do_unlink=True)
    green = S.mat("SNAKE_green", (0.55, 0.85, 0.05))          # couleur unique `snake` (tasse_clay.CLAY["snake"])
    black = S.mat("SNAKE_eye", (0.02, 0.02, 0.02))
    cu = bpy.data.curves.new("snake_body", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = BODY_R
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    cu.resolution_u = 6
    sp = cu.splines.new("NURBS")
    sp.points.add(N_CTL - 1)
    for j, pt in enumerate(sp.points):
        pt.co = (0.0, 0.0, 0.0, 1.0)
        pt.radius = _radius_profile(j)
    sp.order_u = 4
    sp.use_endpoint_u = True
    cu.materials.append(green)
    body = bpy.data.objects.new("snake_body", cu)
    sc.collection.objects.link(body)
    O["snake_body"] = body
    ctl = []
    for j in range(N_CTL):
        em = bpy.data.objects.new("snake_ctl_%02d" % j, None)
        em.empty_display_size = 0.02
        sc.collection.objects.link(em)
        ctl.append(em)
        O[em.name] = em
    bpy.context.view_layer.update()
    for j, em in enumerate(ctl):
        h = body.modifiers.new("hook_%02d" % j, "HOOK")
        h.object = em
        h.vertex_indices_set([j])
        h.strength = 1.0
    hx, hy, hz = [c / 100.0 for c in TT.SNAKE_HEAD_SIZE]
    head = S.ico("snake_head", 1.0, green, (0, 0, 0), 2, (hx * 0.5 * 1.45, hy * 0.5 * 1.45, hz * 0.5 * 1.45))   # volumes de TT x 1,45 (BODY_R 4,5)
    O["snake_head"] = head
    for sx, nm in ((-1, "L"), (1, "R")):
        eye = S.ico("snake_eye_" + nm, 0.013, black, (0.030 * sx, 0.050, 0.022), 1)
        eye.parent = head
        O[eye.name] = eye
    tongue = S.box("snake_tongue", (0.008, 0.09, 0.004), green, (0, 0.11, -0.006))
    tongue.parent = head
    O["snake_tongue"] = tongue
    head.rotation_mode = "QUATERNION"
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except Exception:
        pass
    states = simulate()
    state = []
    vis_prev = None
    last_fwd = V(0, -1, 0)
    for f, (chain, h, hd) in enumerate(states):
        vis = f < HEAD_FLIGHT_HIDE
        pts = resample(chain, N_CTL)
        for em, q in zip(ctl, pts):
            em.location = q
            em.keyframe_insert("location", frame=f)
        head.location = h
        fwd = hd.normalized() if hd.length > 1e-4 else last_fwd
        if f <= EV["LAUNCH"]:                                  # au repos : cap = vers la camera (-Y) + un peu de la direction de la chaine
            fwd = (chain[-1] - chain[-4]).normalized() * 0.5 + V(0, -1, 0) * 0.5
            fwd.normalize()
        last_fwd = fwd
        head.rotation_quaternion = fwd.to_track_quat("Y", "Z") if abs(fwd.z) < 0.95 else fwd.to_track_quat("Y", "X")
        head.keyframe_insert("location", frame=f)
        head.keyframe_insert("rotation_quaternion", frame=f)
        tongue.scale = (1.0, max(tongue_at(f), 0.001), 1.0)
        tongue.keyframe_insert("scale", frame=f)
        if vis != vis_prev:
            for ob in (body, head, tongue) + tuple(head.children):
                ob.hide_render = not vis
                ob.hide_viewport = not vis
                ob.keyframe_insert("hide_render", frame=f)
                ob.keyframe_insert("hide_viewport", frame=f)
            vis_prev = vis
        state.append(dict(f=f, t=round(f / FPS, 4), vis=vis, head_plan_cm=[round(h.x * 100, 1), round(-h.y * 100, 1), round(h.z * 100, 1)],
                          length_m=round(_length(chain), 3)))
    O["_state"] = state
    O["_chains"] = [c for c, _, _ in states]
    sc.frame_set(0)
    return O


def write_state(O, path):
    d = dict(version=TT.VERSION, hash=TT.times_hash(), fps=FPS, events=snake_events(), frames=O["_state"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(d, fh)
    return path


def gaps(O):
    """Ecarts de surface minimaux (cm) serpent/LUI et serpent/ELLE (hypotheses de tete de tasse_times)."""
    bend = TT.LUI_BENT["head"]
    res = {}
    gl, ge = (999, None), (999, None)
    for f in range(EV["SNAKE_COIL"], EV["SNAKE_GONE"]):
        ch = O["_chains"][f]
        lh = Vector(TT.W_m(TT.lui_head_at(f)))
        eh = Vector(TT.W_m(TT.ELLE_HEAD))
        for q in ch:
            dl = (q - lh).length * 100 - TT.LUI_HEAD_R - TT.SNAKE_DIAM / 2 * 0 - BODY_R * 100
            de = (q - eh).length * 100 - TT.ELLE_HEAD_R - BODY_R * 100
            if dl < gl[0] and EV["BEND0"] <= f <= EV["RISE1"]:
                gl = (dl, f)
            if de < ge[0] and EV["SNAKE_COIL"] <= f <= EV["SNAKE_SLIDE1"]:
                ge = (de, f)
    return dict(lui=gl, elle=ge)


def _test(outdir):
    from studio_spring import tasse_cam as C
    from studio_spring import tasse_jungle as J
    from studio_spring import tasse_trajectoires as T
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    T.build_all(proxies=True, state_path=os.path.join(here, "out", "tasse_state.json"))
    if "Cube" in bpy.data.objects:                  # cube par defaut de la scene de depart (non supprime par build_set v4)
        bpy.data.objects.remove(bpy.data.objects["Cube"], do_unlink=True)
    J.build_jungle()
    O = build_snake()
    cams = C.build_cameras()
    sc = S.setup_render(engine="WORKBENCH", res=(360, 640))
    sc.world.color = J.COL["sky"]
    write_state(O, os.path.join(here, "out", "snake_state.json"))
    os.makedirs(outdir, exist_ok=True)
    L = [x["length_m"] for x in O["_state"] if x["vis"]]
    print("longueur corps min/max : %.3f / %.3f m" % (min(L), max(L)))
    g = gaps(O)
    print("ecart de surface min serpent/LUI : %.1f cm (img %d) ; serpent/ELLE : %.1f cm (img %d)" % (g["lui"][0], g["lui"][1], g["elle"][0], g["elle"][1]))
    shots = [(n, c, f) for n, c, f in (("repos", "CAM_P1", 30), ("dresse", "CAM_P1", 56), ("arme", "CAM_P8", 350), ("bond", "CAM_P9a", 363), ("passe", "CAM_P9a", 366),
                                         ("tasse", "CAM_P9a", 380), ("sort", "CAM_P9a", 395), ("glisse", "CAM_P9a", 404))]
    for nm, cam, f in shots:
        sc.camera = cams.get(cam) or sc.camera
        sc.frame_set(f)
        sc.render.filepath = os.path.join(outdir, "snake_%s_%s_f%03d.png" % (nm, cam, f))
        bpy.ops.render.render(write_still=True)
        print("OK", sc.render.filepath)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test(sys.argv[sys.argv.index("--test") + 1])
