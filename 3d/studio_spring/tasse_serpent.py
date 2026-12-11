"""tasse_serpent : le serpent de « La tasse » v3 (agent D, iter.12). Clay vert/jaune, ~1,2 m, jamais gore, aucune morsure.

Corps = courbe NURBS (12 points de controle, section ronde effilee) dont chaque point est accroche (Hook) a un empty
`snake_ctl_00..11` ; une cle LINEAR par image (24 img/s) sur chaque empty + sur la tete. La forme est calculee par
`pose(t)` : tete H, cou, queue T0 -> courbe de Bezier cubique + ondulation dont l'amplitude est RESOLUE (bissection) pour
que la longueur reste exactement SNAKE_LEN = 1,2 m a chaque image.

Repere : monde Blender (droit) = tasse_set.W(plan) : (x, -y, z). Camera principale a Y_b -1,5 qui regarde +Y ; couple a Y_b +0,5 ;
tasse C = Blender (-0,20 ; +0,05) ; plateau z 0,70 ; bord de tasse z 0,79 ; balustrade y 1,25, lisse haute z 0,825 ; tronc (-0,78 ; 1,55).

Chronologie (secondes, 24 img/s) : voir EV ; `snake_events()` renvoie la liste {name, t, frame, desc} pour timeline.json.
Le serpent reste dans le tiers haut/arriere du cadre sauf la chute dans la tasse (14,5 -> 15,0 s) et la sortie (16 -> 18 s).

Test : nice -n 15 .venv/bin/python studio_spring/tasse_serpent.py --test out/tasse/test/D
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

from studio_spring import tasse_set as S  # noqa: E402

FPS = 24
SNAKE_LEN = 1.20
N_CTL = 12
BODY_R = 0.045                       # rayon max du corps (m)
TOTAL_FRAMES = S.TOTAL_FRAMES

# ----------------------------------------------------------------------------------------------- evenements (s)
EV = dict(
    appear=(4.3, 5.7),               # glisse sur la balustrade depuis la gauche (hors champ) -> pres du tronc
    rise=(5.7, 7.0),                 # se dresse, tete vers le couple
    sway=(7.0, 10.4),                # balancement « prepare l'attaque » (langue)
    recoil=10.5,                     # 1er recul : l'eponge eclabousse (F2)
    recoil_back=(11.2, 12.0),        # reprend sa position
    tension=(12.0, 13.8),            # balancement plus nerveux, monte
    windup=(13.8, 14.3),             # recule la tete (anticipation)
    attack=14.3,                     # fonce (5 images)
    impact=14.5,                     # le pot lance par LUI le frappe a gauche
    in_cup=15.0,                     # tete entierement dans la tasse
    tail_wag=(15.0, 16.3),           # queue qui s'agite
    leave_cup=16.0,                  # sort la tete, groggy
    off_table=(16.9, 17.5),          # tombe du bord gauche de la table
    gone=18.3,                       # hors champ, masque
)
IMPACT = Vector((-0.10, 0.08, 1.02))      # point d'impact (a droite de la tasse, au-dessus) : le pot arrive de LUI par la droite
CUP_C = Vector((-0.20, 0.05, 0.79))       # bouche de la tasse en C (Blender)
CUP_INSIDE = Vector((-0.20, 0.05, 0.745))
KNOCK_V = Vector((0.0, 0.0, 0.5))          # impulsion verticale apres choc ; vx, vy calcules pour viser la tasse
G = 9.81


def f_of(t):
    return int(round(t * FPS))


def snake_events():
    """Evenements du serpent avec image exacte (24 img/s) pour timeline.json."""
    E = [
        ("snake_appear", EV["appear"][0], "SERPENT apparait sur la balustrade, a gauche, derriere le couple (hors de leur regard)"),
        ("snake_rise", EV["rise"][0], "il se dresse pres du tronc, tete tournee vers le couple"),
        ("snake_sway", EV["sway"][0], "balancement + langue : il prepare l'attaque"),
        ("snake_recoil1", EV["recoil"], "1er recul : l'eponge d'ELLE eclabousse vers l'arriere (F2) ; il glisse en arriere"),
        ("snake_recovered", EV["recoil_back"][1], "il reprend sa posture d'attaque"),
        ("snake_windup", EV["windup"][0], "anticipation : tete en arriere"),
        ("snake_attack", EV["attack"], "il fonce vers la table (5 images)"),
        ("snake_impact", EV["impact"], "HASARD : le pot lance par LUI vers la gauche le frappe en pleine tete (pose en C a F1)"),
        ("snake_in_cup", EV["in_cup"], "chute tete la premiere DANS la tasse posee en C"),
        ("snake_tail_wag", EV["tail_wag"][0], "queue qui s'agite hors de la tasse"),
        ("snake_leave_cup", EV["leave_cup"], "il sort la tete de la tasse, groggy"),
        ("snake_off_table", EV["off_table"][0], "il quitte la table par la gauche, titube"),
        ("snake_gone", EV["gone"], "hors champ (masque)"),
    ]
    return [dict(name=n, t=round(t, 4), frame=f_of(t), desc=d) for n, t, d in E]


# ----------------------------------------------------------------------------------------------- interpolation
def sm(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def seg(t, a, b):
    return sm((t - a) / (b - a)) if b > a else 1.0


def lerpv(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def track(keys, t):
    """keys = [(t, Vector|float), ...] : interpolation douce (smoothstep) entre cles."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            u = seg(t, t0, t1)
            return Vector(v0).lerp(Vector(v1), u) if isinstance(v0, Vector) else v0 + (v1 - v0) * u
    return keys[-1][1]


# ----------------------------------------------------------------------------------------------- pose(t)
def V(*a):
    return Vector(a[0] if len(a) == 1 else a)


RAIL_Z = 0.87                                     # corps pose sur la lisse haute (z 0,825 + rayon)
HB = V((-0.02, 1.22, 1.65))                       # tete en posture d'attaque (en haut a gauche derriere ELLE)
T0_REST = V((-0.85, 1.25, RAIL_Z))


def _head_sway(t, amp, period):
    return V((amp * math.sin(2 * math.pi * t / period), 0.02 * math.sin(2 * math.pi * t / (period * 1.3)), 0.35 * amp * math.sin(2 * math.pi * t / (period * 0.5) + 1.0)))


def pose(t):
    """-> dict : H (tete), hd (cap de la tete), neck (direction du corps pres de la tete), T0 (queue), t0 (tangente queue),
    wax (axe d'ondulation), nw (nb d'ondes), spd (vitesse de l'onde), amp_max, vis, tongue (0..1), g (gravite : non utilise)."""
    e = EV
    p = dict(wax=V((1, 0, 0)), nw=1.5, spd=0.8, vis=True, tongue=0.0, wig=1.0)
    up = V((0, 0, 1))
    face = V((0.15, -0.95, -0.12)).normalized()           # tete tournee vers le couple/la camera
    ts = t
    if t < e["appear"][0] or t >= e["gone"]:
        p.update(vis=False, H=V((-1.6, 1.25, RAIL_Z)), hd=V((1, 0, 0)), neck=V((1, 0, 0)), T0=V((-2.7, 1.25, RAIL_Z)), t0=V((1, 0, 0)))
        return p
    if t < e["rise"][0]:                                  # A : glisse sur la lisse, de gauche vers le tronc
        u = seg(t, *e["appear"])
        H = lerpv(V((-1.65, 1.25, RAIL_Z + 0.03)), V((-0.40, 1.25, RAIL_Z + 0.04)), u)
        p.update(H=H, hd=V((1, 0, 0.12)).normalized(), neck=V((1, 0, 0.1)).normalized(), T0=H + V((-1.0, 0, 0)), t0=V((1, 0, 0)),
                 wax=V((0, 0.4, 1.0)).normalized(), nw=2.5, spd=1.6, wig=0.8)
        return p
    if t < e["sway"][0]:                                  # B : se dresse
        u = seg(t, *e["rise"])
        H = lerpv(V((-0.40, 1.25, RAIL_Z + 0.04)), HB, u)
        hd = V((1, 0, 0.12)).normalized().lerp(face, seg(t, e["rise"][0] + 0.4, e["rise"][1])).normalized()
        T0 = lerpv(V((-1.40, 1.25, RAIL_Z)), T0_REST, u)
        neck = V((1, 0, 0.1)).normalized().lerp(up, u).normalized()
        p.update(H=H, hd=hd, neck=neck, T0=T0, t0=V((1, 0, 0)), nw=1.6, spd=0.9, tongue=0.0)
        return p
    # C..F : posture d'attaque, balancement ; tete = HB + oscillation (x lateral)
    amp, per = 0.13, 1.5
    base = HB
    tongue = 1.0 if (t % 1.1) < 0.22 else 0.0
    if t >= e["tension"][0]:
        amp, per = 0.10, 0.95
        base = HB + V(0.0, 0.0, 0.07 * seg(t, *e["tension"]))
        tongue = 1.0 if (t % 0.7) < 0.2 else 0.0
    H = base + _head_sway(t, amp, per)
    hd = (face + V((0.35 * (H.x - base.x) / 0.13, 0, 0.1 * math.sin(2 * math.pi * t / per)))).normalized()
    neck = up
    T0 = T0_REST
    if e["recoil"] <= t < e["recoil_back"][1]:           # D : recul sec puis retour
        k = seg(t, e["recoil"], e["recoil"] + 0.22)                       # 5 images vers l'arriere
        back = 1.0 - seg(t, *e["recoil_back"])
        sh = 0.0 if t < e["recoil"] + 0.45 else 1.0
        shake = 0.02 * math.sin(2 * math.pi * 9 * t) * (1 - seg(t, e["recoil"] + 0.2, e["recoil_back"][0]))
        Hr = V((-0.50, 1.32, 1.42)) + V(shake, 0, 0.5 * shake)
        H = base.lerp(Hr, k * back) + (H - base) * (1 - k * back) * 0.3
        hd = hd.lerp(V((0.5, -0.4, 0.75)).normalized(), k * back).normalized()
        neck = up.lerp(V((0.4, 0, 0.9)).normalized(), k * back).normalized()
        T0 = T0_REST + V(-0.20, 0, 0) * k * back
        tongue = 1.0 if k * back > 0.3 else 0.0
    if e["windup"][0] <= t < e["attack"]:                # F : anticipation
        w = seg(t, *e["windup"])
        H = lerpv(H, V((-0.28, 1.32, 1.56)), w)
        hd = hd.lerp(V((0.6, -0.8, -0.1)).normalized(), w).normalized()
        T0 = T0_REST + V(-0.05, 0, 0.0) * w
        neck = up.lerp(V((-0.4, 0, 0.9)).normalized(), w).normalized()
    p.update(H=H, hd=hd, neck=neck, T0=T0, t0=V((1, 0, 0.3)).normalized(), tongue=tongue, nw=1.6, spd=0.9 if t < e["tension"][0] else 1.5,
             wig=1.0)
    if t < e["attack"]:
        return p
    # G : attaque (Bezier quadratique accelere, passe a gauche d'ELLE puis devant la table) jusqu'a l'impact
    A = V((-0.28, 1.32, 1.56))
    Bc = V((-0.05, 0.62, 1.38))
    ti = e["impact"]
    if t < ti:
        u = (t - e["attack"]) / (ti - e["attack"])
        u = u * u * (0.4 + 0.6 * u) / 1.0                        # accelere
        u = max(0.0, min(1.0, u))
        H = A * (1 - u) ** 2 + Bc * 2 * u * (1 - u) + IMPACT * u * u
        d = (A * (-2) * (1 - u) + Bc * (2 - 4 * u) + IMPACT * 2 * u)
        T0 = lerpv(T0_REST, V((-0.55, 0.78, 1.00)), seg(t, e["attack"], ti))
        p.update(H=H, hd=d.normalized(), neck=(-d).lerp(up, 0.0).normalized() * -1, T0=T0, t0=V((0.5, -0.3, 0.3)).normalized(), nw=0.9, spd=3.0,
                 tongue=0.0, wig=0.35)
        return p
    # H/I : choc puis chute balistique (tete la premiere) jusqu'a la bouche de la tasse, puis dans la tasse
    tau = ((KNOCK_V.z) + math.sqrt(KNOCK_V.z ** 2 + 2 * G * (IMPACT.z - CUP_C.z))) / G
    vx, vy = (CUP_C.x - IMPACT.x) / tau, (CUP_C.y - IMPACT.y) / tau
    s = t - ti
    if s < tau:
        H = IMPACT + V(vx * s, vy * s, KNOCK_V.z * s - 0.5 * G * s * s)
        vel = V(vx, vy, KNOCK_V.z - G * s)
        # choc : la tete part vers la gauche en tournant tete en bas
        hd = V((-0.6, 0.0, 0.5)).normalized().lerp(V((0, 0, -1)), seg(s, 0.0, tau)).normalized()
        T0 = lerpv(V((-0.55, 0.78, 1.00)), V((-0.50, 0.32, 1.10)), seg(s, 0.0, tau + 0.4))
        p.update(H=H, hd=hd, neck=(-vel).normalized() * -1 if False else V((0.3, 0.2, 0.9)).normalized(), T0=T0,
                 t0=V((-0.3, 0.0, 0.8)).normalized(), nw=1.2, spd=2.5, tongue=0.0, wig=0.9)
        return p
    # entree dans la tasse (0,12 s) : la tete glisse de la bouche (z 0,79) au fond (z 0,745)
    s2 = seg(t, ti + tau, e["in_cup"])
    Hc = CUP_C.lerp(CUP_INSIDE, s2)
    hd = V((0, 0, -1))
    wag_amp = 0.17 * (1.0 - seg(t, 15.4, e["tail_wag"][1]))
    om = 2 * math.pi * 3.2
    T0 = V((-0.55, 0.17, 1.38)) + V(math.cos(om * t), 0.6 * math.sin(om * t), 0.8 * math.sin(2 * om * t)) * wag_amp
    jit = 0.003 * math.sin(2 * math.pi * 11 * t) * (1 - s2)
    H = Hc + V(jit, 0, 0)
    neck = up
    t0 = V((0.2 * math.cos(om * t), 0.3, 0.9)).normalized()
    wig, nw, spd = 1.0, 1.6, 2.5
    if t >= e["leave_cup"]:                              # J : groggy : sort la tete, titube, tombe a gauche
        u1 = seg(t, e["leave_cup"], e["leave_cup"] + 0.55)           # tete remonte
        u2 = seg(t, e["leave_cup"] + 0.55, e["off_table"][0])        # traverse le plateau vers le bord gauche
        u3 = seg(t, *e["off_table"])                                 # tombe hors table
        u4 = seg(t, e["off_table"][1], e["gone"])                    # continue hors champ en bas
        H = CUP_INSIDE.lerp(V((-0.20, 0.05, 0.93)), u1)
        H = H.lerp(V((-0.50, 0.10, 0.80)), u2) + V(0.025 * math.sin(2 * math.pi * 2.0 * (t - e["leave_cup"])), 0, 0.02 * math.sin(2 * math.pi * 3.0 * t)) * (1 - u3)
        H = H.lerp(V((-0.68, 0.12, 0.35)), u3).lerp(V((-1.00, 0.14, -0.45)), u4)
        hd = V((0, 0, -1)).lerp(V((-0.7, 0.0, 0.3)).normalized(), u1).lerp(V((-0.8, 0.0, -0.6)).normalized(), u3).normalized()
        neck = up.lerp(V((0.6, 0, 0.8)).normalized(), u2).normalized()
        T0 = V((-0.55, 0.17, 1.38)).lerp(V((-0.40, 0.12, 0.98)), seg(t, e["leave_cup"], e["leave_cup"] + 0.7))
        T0 = T0.lerp(V((-0.60, 0.12, 0.80)), u2).lerp(V((-0.85, 0.14, 0.25)), u3).lerp(V((-1.10, 0.14, -0.55)), u4)
        t0 = V((0.3, 0, 0.9)).normalized()
        wig, nw = 0.7, 1.3
    p.update(H=H, hd=hd, neck=neck, T0=T0, t0=t0, nw=nw, spd=spd, tongue=0.0, wig=wig)
    return p


# ----------------------------------------------------------------------------------------------- forme du corps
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


def body_points(p, t):
    """12 points de controle tail -> head, longueur du corps = SNAKE_LEN a +-1 mm (bissection sur k puis sur l'amplitude)."""
    phase = -2 * math.pi * p["spd"] * t
    lo, hi = 0.02, 0.9
    for _ in range(26):                                    # k : longueur de base ~ 0,93 L (monotone croissante)
        k = 0.5 * (lo + hi)
        if _length(_curve_pts(p, k, 0.0, phase)) < SNAKE_LEN * 0.93:
            lo = k
        else:
            hi = k
    k = 0.5 * (lo + hi)
    pts = _curve_pts(p, k, 0.0, phase)
    if _length(pts) < SNAKE_LEN:                           # amplitude d'ondulation : complete jusqu'a L
        a_lo, a_hi = 0.0, 0.45 * p["wig"] + 0.02
        if _length(_curve_pts(p, k, a_hi, phase)) < SNAKE_LEN:
            pts = _curve_pts(p, k, a_hi, phase)
        else:
            for _ in range(26):
                a = 0.5 * (a_lo + a_hi)
                if _length(_curve_pts(p, k, a, phase)) < SNAKE_LEN:
                    a_lo = a
                else:
                    a_hi = a
            pts = _curve_pts(p, k, 0.5 * (a_lo + a_hi), phase)
    # on garde exactement SNAKE_LEN a partir de la tete (si plus long : on coupe la queue ; si plus court : tel quel)
    cum = [0.0]
    rev = pts[::-1]
    for i in range(len(rev) - 1):
        cum.append(cum[-1] + (rev[i + 1] - rev[i]).length)
    out = []
    total = min(cum[-1], SNAKE_LEN)
    for j in range(N_CTL):
        s = total * j / (N_CTL - 1)                        # j=0 : tete
        i = max(1, next((m for m in range(1, len(cum)) if cum[m] >= s), len(cum) - 1))
        u = (s - cum[i - 1]) / max(cum[i] - cum[i - 1], 1e-9)
        out.append(rev[i - 1].lerp(rev[i], u))
    return out[::-1], total                                # tail -> head


# ----------------------------------------------------------------------------------------------- construction Blender
def _radius_profile(j):
    u = j / (N_CTL - 1)                                    # 0 queue -> 1 tete
    return min(1.0, 0.18 + 1.6 * u) if u < 0.5 else 1.0 - 0.18 * (u - 0.5) * 2


def build_snake(scene=None):
    """Cree le serpent (courbe + hooks + tete + yeux + langue) et le bake sur 456 images. Retourne dict nom -> objet."""
    sc = scene or bpy.context.scene
    O = {}
    for old in [o for o in bpy.data.objects if o.name.startswith("snake_")]:
        bpy.data.objects.remove(old, do_unlink=True)
    green = S.mat("SNAKE_green", (0.30, 0.72, 0.10))
    yellow = S.mat("SNAKE_yellow", (0.98, 0.84, 0.10))
    red = S.mat("SNAKE_tongue", (0.90, 0.12, 0.20))
    black = S.mat("SNAKE_eye", (0.02, 0.02, 0.02))
    # courbe NURBS : points au repos tous a l'origine ; chaque point deplace par un Hook sur son empty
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
    # hooks (un par point) : le point j suit l'empty j (matrice inverse identite, point au repos a l'origine -> position = empty)
    for j, em in enumerate(ctl):
        h = body.modifiers.new("hook_%02d" % j, "HOOK")
        h.object = em
        h.vertex_indices_set([j])
        h.strength = 1.0
    # tete : ellipsoide jaune-vert + 2 yeux + langue (clay, volumes simples)
    head = S.ico("snake_head", 1.0, yellow, (0, 0, 0), 2, (0.058, 0.095, 0.048))      # long axe = Y local (avant)
    O["snake_head"] = head
    for sx, nm in ((-1, "L"), (1, "R")):
        eye = S.ico("snake_eye_" + nm, 0.014, black, (0.032 * sx, 0.055, 0.024), 1)
        eye.parent = head
        O[eye.name] = eye
    tongue = S.box("snake_tongue", (0.006, 0.07, 0.003), red, (0, 0.085, -0.004))
    tongue.parent = head
    O["snake_tongue"] = tongue
    # anneaux jaunes (selles) : 5 petits ellipsoides colles au corps ? -> trop couteux a suivre ; remplace par queue jaune
    tail_tip = None
    for o in (head, ):
        o.rotation_mode = "QUATERNION"
    # bake : une cle LINEAR par image
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except Exception:
        pass
    vis_prev = None
    lengths = []
    for f in range(TOTAL_FRAMES):
        t = f / FPS
        p = pose(t)
        pts, total = body_points(p, t)
        lengths.append(total)
        for em, q in zip(ctl, pts):
            em.location = q
            em.keyframe_insert("location", frame=f)
        head.location = p["H"]
        fwd = p["hd"].normalized()
        upv = V((0, 0, 1)) if abs(fwd.z) < 0.95 else V((1, 0, 0))
        head.rotation_quaternion = fwd.to_track_quat("Y", "Z") if abs(fwd.z) < 0.95 else fwd.to_track_quat("Y", "X")
        head.keyframe_insert("location", frame=f)
        head.keyframe_insert("rotation_quaternion", frame=f)
        tv = p["tongue"]
        tongue.scale = (1.0, max(tv, 0.001), 1.0)
        tongue.keyframe_insert("scale", frame=f)
        if p["vis"] != vis_prev:
            for ob in (body, head, tongue) + tuple(o for o in head.children):
                ob.hide_render = not p["vis"]
                ob.hide_viewport = not p["vis"]
                ob.keyframe_insert("hide_render", frame=f)
                ob.keyframe_insert("hide_viewport", frame=f)
            vis_prev = p["vis"]
    O["_lengths"] = lengths
    sc.frame_set(0)
    return O


def _test(outdir):
    from studio_spring import tasse_cam as C
    from studio_spring import tasse_jungle as J
    from studio_spring import tasse_trajectoires as T
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    T.build_all(proxies=True, state_path=os.path.join(here, "out", "tasse_state.json"))
    J.build_jungle()
    O = build_snake()
    cams = C.build_cameras()
    J.fix_cameras()
    sc = S.setup_render(engine="WORKBENCH", res=(360, 640))
    sc.world.color = J.COL["sky"]
    os.makedirs(outdir, exist_ok=True)
    L = [x for x in O["_lengths"] if x > 0]
    print("longueur corps min/max : %.3f / %.3f m" % (min(L), max(L)))
    for ev in snake_events():
        print("%-18s t=%.2f f=%d" % (ev["name"], ev["t"], ev["frame"]))
    shots = [("dresse", "CAM_P1", 9.0), ("recul", "CAM_P6", 10.75), ("attaque", "CAM_P8", 14.42), ("impact", "CAM_P8", 14.55), ("tasse", "CAM_P8", 15.6)]
    if "--all" in sys.argv:
        shots += [("appar", "CAM_P3", 5.6), ("sortie", "CAM_P9", 17.0)]
    for nm, cam, t in shots:
        sc.camera = cams[cam]
        sc.frame_set(f_of(t))
        sc.render.filepath = os.path.join(outdir, "snake_%s_%s_f%03d.png" % (nm, cam, f_of(t)))
        bpy.ops.render.render(write_still=True)
        print("OK", sc.render.filepath)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test(sys.argv[sys.argv.index("--test") + 1])
