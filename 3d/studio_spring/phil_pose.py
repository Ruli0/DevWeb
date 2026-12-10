"""Poses statiques de Phil (rig CloudRig, Sprite Fright, CC-BY). Positions MONDE, jamais de rotation_mode ecrit.

Convention CloudRig (inverse de BlenRig) : `ik_left_arm/right_arm = 1.0` = IK ACTIF (defaut conserve).
Controle de main = `IK-MSTR-Wrist.L/R` (parent monde `root`) ; `IK-Wrist.*` n'est qu'un suiveur (Copy Location).
API : apply(ns, name='barista_idle', **kw) ; look_at(ns, world_point) ; POSES ; measure(ns) -> dict.
`ns` = SimpleNamespace d'import_phil (attribut `rig`) ou directement l'objet armature.
Kw possibles : counter_top, counter_box=(x0,x1,y0,y1), cup=(x,y,z), lean_deg, look=(x,y,z).
"""
from __future__ import annotations

import math

from mathutils import Matrix, Vector

LOOK_DEFAULT = (0.0, 0.0, 1.15)     # tete de Mila (origine, Spring 1,37 m)
HAND_THICK = 0.0                    # decalage poignet/paume (calibre par mesure, voir rapport)
CUP_PALM_Z = 0.075                  # hauteur du centre de paume au-dessus du plateau (tasse)
WRIST_ABOVE_TOP = 0.045             # z poignet = comptoir + ceci (main a plat)


def _rig(ns):
    return getattr(ns, 'rig', ns)


def _upd():
    import bpy
    bpy.context.view_layer.update()


def _defaults_layout():
    try:
        from studio_spring import cafe_layout as L
        top = L.COUNTER_TOP
        sx, sy = L.MILA_SPOT.x, L.MILA_SPOT.y
        box = (L.COUNTER_X0 - 0.07 - sx, L.COUNTER_X1 - sx, L.COUNTER_Y0 - 0.03 - sy, L.COUNTER_Y1 + 0.03 - sy)
        return top, box
    except Exception:
        return 0.92, (1.13, 1.85, -0.30, 2.33)


def _wmat(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].matrix


def _set_world(rig, name, m):
    pb = rig.pose.bones[name]
    pb.matrix = rig.matrix_world.inverted() @ m
    _upd()


def _frame(rig):
    """Avant (monde) = -Y local du rig, gauche = +X local, arriere = +Y local."""
    r = rig.matrix_world.to_3x3()
    fwd = (r @ Vector((0, -1, 0))).normalized()
    left = (r @ Vector((1, 0, 0))).normalized()
    return fwd, left


def _reset(rig):
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    pb = rig.pose.bones
    for s, side in (('L', 'left'), ('R', 'right')):
        pb['PRP-UpperArm.' + s]['ik_%s_arm' % side] = 1.0     # IK actif
    pb['PRP-Spine']['ik_spine'] = 1.0
    _upd()


def _rotate_about(rig, name, pivot, axis, angle):
    m = _wmat(rig, name)
    r = Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-pivot)
    _set_world(rig, name, r @ m)


# ---------------------------------------------------------------- regard / tete
def look_at(ns, world_point, head_strength=0.6, max_head_deg=40.0):
    """Cible des yeux `MSTR-TGT-Eyes` -> point monde ; la tete suit en partie (FK-Head, <= max_head_deg)."""
    rig = _rig(ns)
    p = Vector(world_point)
    # tete : tourne vers le point d'une fraction de l'ecart (yaw/pitch), compense le penche du torse
    hb = rig.data.bones['FK-Head']
    head_c = rig.matrix_world @ ((hb.head_local + hb.tail_local) * 0.5)
    cur = _wmat(rig, 'FK-Head')
    rest = rig.matrix_world @ Matrix.Translation((0, 0, 0)) @ hb.matrix_local
    fwd0, _ = _frame(rig)
    fwd_now = ((cur.to_3x3() @ rest.to_3x3().inverted()) @ fwd0).normalized()
    want = (p - head_c).normalized()
    q = fwd_now.rotation_difference(want)
    ang = min(q.angle * head_strength, math.radians(max_head_deg))
    if q.angle > 1e-6:
        axis_w = q.axis
        c = cur.translation.copy()
        piv = head_c if False else Vector(rig.matrix_world @ hb.head_local)
        m = Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, axis_w) @ Matrix.Translation(-piv) @ cur
        _set_world(rig, 'FK-Head', m)
    m = _wmat(rig, 'MSTR-TGT-Eyes')
    m.translation = p
    _set_world(rig, 'MSTR-TGT-Eyes', m)


# ---------------------------------------------------------------- bras
def _hand_matrix(rig, side, pos, fwd_dir, roll_deg=0.0, rest=None, pitch_deg=0.0):
    """Matrice monde du controle de main : orientation de repos (T-pose : paume vers le bas, doigts le long de
    +/-X local) tournee autour de Z pour que les doigts pointent vers `fwd_dir` (plan horizontal), puis roulee
    de `roll_deg` autour de cette direction (paume vers le bas -> paume vers l'interieur)."""
    r = rest.to_3x3() if rest is not None else Matrix.Identity(3)
    fingers0 = (rig.matrix_world.to_3x3() @ Vector((1 if side == 'L' else -1, 0, 0))).normalized()
    d = Vector((fwd_dir[0], fwd_dir[1], 0)).normalized()
    a = math.atan2(fingers0.x * d.y - fingers0.y * d.x, fingers0.dot(d))
    R = Matrix.Rotation(a, 3, 'Z')
    if roll_deg:
        R = Matrix.Rotation(math.radians(roll_deg), 3, d) @ R
    if pitch_deg:      # doigts vers le bas (pitch > 0) autour de l'axe lateral horizontal
        R = Matrix.Rotation(math.radians(pitch_deg), 3, Vector((0, 0, 1)).cross(d)) @ R
    m = (R @ r).to_4x4()
    m.translation = Vector(pos)
    return m


def _place_arm(rig, side, wrist_pos, fwd_dir, roll_deg, rest, pole_back=0.5, pole_out=0.30, pole_up=0.35, pitch_deg=0.0):
    fwd, left = _frame(rig)
    sh = rig.matrix_world @ rig.data.bones['FK-UpperArm.' + side].head_local
    sh_now = _wmat(rig, 'FK-UpperArm.' + side).translation
    mid = (Vector(wrist_pos) + sh_now) * 0.5
    sgn = 1 if side == 'L' else -1
    pole = mid - fwd * pole_back + left * sgn * pole_out + Vector((0, 0, pole_up))
    pm = _wmat(rig, 'IK-POLE-Arm.' + side)
    pm.translation = pole
    _set_world(rig, 'IK-POLE-Arm.' + side, pm)
    _set_world(rig, 'IK-MSTR-Wrist.' + side, _hand_matrix(rig, side, wrist_pos, fwd_dir, roll_deg, rest, pitch_deg))


def _rests(rig):
    out = {}
    for s in 'LR':
        out[s] = rig.matrix_world.inverted() @ (rig.matrix_world @ rig.data.bones['IK-MSTR-Wrist.' + s].matrix_local)
    # matrice de repos en espace monde du controle = matrix_world @ bone.matrix_local
    return {s: rig.matrix_world @ rig.data.bones['IK-MSTR-Wrist.' + s].matrix_local for s in 'LR'}


# ---------------------------------------------------------------- poses
def _common(rig, lean_deg, look, head_strength=0.6):
    _reset(rig)
    fwd, left = _frame(rig)
    # torse : penche vers l'avant autour des hanches (MSTR-Spine_Chest), axe = haut x avant
    hips = rig.matrix_world @ rig.data.bones['MSTR-Spine_Hips'].head_local
    axis = Vector((0, 0, 1)).cross(fwd).normalized()
    _rotate_about(rig, 'MSTR-Spine_Chest', Vector((hips.x, hips.y, hips.z)), axis, math.radians(lean_deg))
    # compense la baisse d'epaule due au penche (z epaule de repos conserve : epaule >= comptoir + 0,10)
    z_rest = (rig.matrix_world @ rig.data.bones['FK-UpperArm.L'].head_local).z
    dz = z_rest - _wmat(rig, 'FK-UpperArm.L').translation.z
    if 0 < dz < 0.03:
        m = _wmat(rig, 'MSTR-Spine_Chest')
        m.translation.z += dz
        _set_world(rig, 'MSTR-Spine_Chest', m)
    look_at(rig, look, head_strength=head_strength)


def barista_idle(ns, counter_top=None, counter_box=None, lean_deg=10.0, look=LOOK_DEFAULT, hand_dy=0.34,
                 reach=0.12, pitch_deg=5.0, head_strength=0.6, **_):
    """Phil debout derriere le comptoir, penche, les 2 mains a plat sur le plateau, regard vers Mila."""
    rig = _rig(ns)
    top, box = _defaults_layout()
    top = top if counter_top is None else counter_top
    box = box if counter_box is None else counter_box
    _common(rig, lean_deg, look, head_strength)
    rests = _rests(rig)
    fwd, left = _frame(rig)
    base = rig.matrix_world.translation
    edge = box[1]                                  # bord de service du comptoir (cote Phil)
    for s in 'LR':
        sgn = 1 if s == 'L' else -1
        pos = Vector((edge - reach, 0, top + WRIST_ABOVE_TOP))
        pos.y = base.y + (left.y * sgn) * hand_dy
        _place_arm(rig, s, pos, fwd, 0.0, rests[s], pitch_deg=pitch_deg)
    _upd()


def serve_cup(ns, cup=None, counter_top=None, counter_box=None, lean_deg=12.0, look=LOOK_DEFAULT, **_):
    """Bras droit tendu : la main droite (paume vers l'interieur) accompagne la tasse vers `cup` ; gauche posee a plat."""
    rig = _rig(ns)
    top, box = _defaults_layout()
    top = top if counter_top is None else counter_top
    box = box if counter_box is None else counter_box
    cup = Vector(cup) if cup is not None else Vector((1.65, 0.35, top))
    _common(rig, lean_deg, look)
    rests = _rests(rig)
    fwd, left = _frame(rig)
    base = rig.matrix_world.translation
    # gauche : a plat sur le comptoir
    pos = Vector((box[1] - 0.12, base.y + left.y * 0.30, top + WRIST_ABOVE_TOP))
    _place_arm(rig, 'L', pos, fwd, 0.0, rests['L'], pitch_deg=5.0)
    # droite : cote exterieur de la tasse (cote +Y monde si Phil regarde -X), paume vers la tasse
    side_out = -left                                # droite de Phil
    palm = cup + side_out * 0.075 + Vector((0, 0, CUP_PALM_Z)) - fwd * 0.0
    wrist = palm - fwd * 0.09
    _place_arm(rig, 'R', wrist, fwd, 90.0 * (side_out.y >= 0) - 90.0 * (side_out.y < 0), rests['R'], pole_out=0.35)
    _upd()


def place_cup(ns, **kw):
    return serve_cup(ns, **kw)


POSES = {'barista_idle': barista_idle, 'serve_cup': serve_cup, 'place_cup': place_cup}


def apply(ns, name='barista_idle', **kw):
    rig = _rig(ns)
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action = None
    POSES[name](ns, **kw)
    _upd()
