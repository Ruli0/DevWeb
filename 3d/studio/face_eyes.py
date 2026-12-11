"""AGENT FACIAL 2 : yeux, paupières (Lid_L/R), clignement, regard, sourcils.
Propriétaire unique. Conventions : Eye_*/Lid_*/Brow_* ont l'origine au centre ; regard yaw = rotation_euler.z (+ = vers +X),
pitch = rotation_euler.x (+ = vers le bas). Clignement = rotation x de Lid_* (+ = paupière descend vers -Y puis bas).
Ne touche pas aux shape keys."""
import math
import bmesh
import bpy
from mathutils import Vector
from .common import bind_rigid, finish, deg, _to_obj

EYE_R_DEFAULT = 0.028  # globe (contrat it.3) ; la valeur réelle est lue sur Eye_* si présent
LID_R = EYE_R_DEFAULT * 1.055   # recalculé dans apply()
LID_EDGE = 62.0       # bord de la paupière sup. (angle polaire depuis le haut du globe, deg)
LID_REST = 10.0       # regard mi-clos : bord à ~72 deg -> couvre ~25-30 % de l'iris (iris 53..127 deg)
LID_CLOSED = 100.0    # fermeture complète (deg)
LOW_EDGE = 123.0      # bord de la paupière inf. relevée (angle polaire depuis le haut)
EYE_SCALE = 1.22
RIM_W = 6.0           # demi-largeur angulaire du trait de cils (deg)


def _lm(ctx, key, default):
    return Vector(getattr(ctx, "landmarks", {}).get(key, default))


def _recentre(obj, center):
    """Si l'objet a encore son origine en (0,0,0) (ancien shapes_head), recentre le mesh sur `center`."""
    if obj.location.length > 1e-4:
        return Vector(obj.location)
    c = Vector(center)
    for v in obj.data.vertices:
        v.co -= c
    obj.location = c
    return c


def _lid_mesh(name, center):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=LID_R)
    zc = LID_R * math.cos(deg(LID_EDGE))
    kill = [v for v in bm.verts if v.co.z < zc - 1e-6]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    ob = _to_obj(name, bm)
    ob.location = center
    return ob


def _low_lid_mesh(name, center, r):
    """Calotte du bas du globe (paupière inférieure relevée), statique, légèrement plus petite que Lid_*."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r)
    zc = r * math.cos(deg(LOW_EDGE))
    kill = [v for v in bm.verts if v.co.z > zc + 1e-6]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    ob = _to_obj(name, bm)
    ob.location = center
    return ob


def _rim_mesh(name, center):
    """Liseré foncé fin sur l'arête de la paupière (anneau de 2 rangées), animé comme Lid_*."""
    bm = bmesh.new()
    n = 24
    r = LID_R + 0.0008
    rows = []
    for ang in (LID_EDGE - RIM_W, LID_EDGE + 1.8):
        a = deg(ang)
        rows.append([bm.verts.new((r * math.sin(a) * math.cos(2 * math.pi * i / n),
                                   r * math.sin(a) * math.sin(2 * math.pi * i / n), r * math.cos(a))) for i in range(n)])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rows[0][i], rows[0][j], rows[1][j], rows[1][i]))
    ob = _to_obj(name, bm)
    ob.location = center
    return ob


def _key(obj, data_path, frame, value):
    setattr(obj, data_path, value)
    obj.keyframe_insert(data_path, frame=frame)


def apply(ctx):
    f0, f1 = ctx.frames
    span = f1 - f0
    F = lambda t: int(round(f0 + t * span))   # t en [0,1] de la boucle

    # --- regard : tenu, un changement doux vers la gauche-bas, tenu, retour (boucle) ---
    # (t, yaw deg, pitch deg)
    gaze = [(0.00, 0.0, 0.0), (0.45, 0.0, 0.0), (0.55, 1.8, 1.0), (0.68, 1.8, 1.0), (0.78, 0.0, 0.0), (1.00, 0.0, 0.0)]

    global LID_R
    eyes, lids, rims = {}, {}, {}
    for s, sx in (("L", 1), ("R", -1)):
        ctr = _lm(ctx, f"eye_{s}", (0.0375 * sx, -0.086, 1.69))
        e = bpy.data.objects.get(f"Eye_{s}")
        if e is None:
            continue
        c = _recentre(e, ctr)
        if not e.get("_big"):   # grands yeux : globe x1.22 (une seule fois), un peu avancé
            for v in e.data.vertices:
                v.co *= EYE_SCALE
            e["_big"] = 1
            c = c + Vector((0, -0.0025, 0.0004))
            e.location = c
        try:
            er = max(v.co.length for v in e.data.vertices)
            LID_R = er * 1.055 if 0.01 < er < 0.06 else EYE_R_DEFAULT * 1.055
        except Exception:
            LID_R = EYE_R_DEFAULT * 1.055
        e.rotation_mode = "XYZ"
        eyes[s] = e
        lid = _lid_mesh(f"Lid_{s}", c)
        bind_rigid(ctx, lid, "head")
        finish(ctx, lid, "skin", subsurf=0)
        lid.rotation_mode = "XYZ"
        lids[s] = lid
        low = _low_lid_mesh(f"Lid_Lo_{s}", c, LID_R * 0.997)
        bind_rigid(ctx, low, "head")
        finish(ctx, low, "skin", subsurf=0)
        rim = _rim_mesh(f"LidRim_{s}", c)
        bind_rigid(ctx, rim, "head")
        finish(ctx, rim, "hair", subsurf=0)
        rim.rotation_mode = "XYZ"
        rims[s] = rim

    # clignement : 6 frames (f20 -> f25), asymétrie minime (R d'une demi-frame plus tard)
    blink_t = {"L": (20, 22, 23, 25), "R": (20.5, 22.5, 23.5, 25)}

    for s in eyes:
        e, lid = eyes[s], lids[s]
        for t, yaw, pit in gaze:
            f = F(t)
            _key(e, "rotation_euler", f, (deg(pit), 0.0, deg(yaw)))
            # la paupière suit le pitch du regard (retard/avance léger)
            base = deg(LID_REST + 0.35 * pit)
            _key(lid, "rotation_euler", f, (base, 0.0, deg(0.4 * yaw)))
        # blink (écrase la valeur sur ces frames)
        a, b, c2, d = blink_t[s]
        for fr, val in ((a - 1, LID_REST), (b, LID_CLOSED), (c2, LID_CLOSED), (d, LID_REST)):
            ff = int(round(fr))
            # le regard est stable à ces frames (yaw 0, pitch 0 -> 3 selon t) : on garde le yaw du moment
            t = (ff - f0) / span
            yaw = 0.0
            for (t0, y0, p0), (t1, y1, p1) in zip(gaze, gaze[1:]):
                if t0 <= t <= t1:
                    u = (t - t0) / (t1 - t0) if t1 > t0 else 0
                    u = u * u * (3 - 2 * u)
                    yaw = y0 + (y1 - y0) * u
                    pit = p0 + (p1 - p0) * u
            _key(lid, "rotation_euler", ff, (deg(val + 0.35 * pit * (val == LID_REST)), 0.0, deg(0.4 * yaw)))

    # le liseré copie la rotation de la paupière à chaque frame
    for s in lids:
        for f in range(f0, f1 + 1):
            ctx.scene.frame_set(f)
            rims[s].rotation_euler = lids[s].rotation_euler.copy()
            rims[s].keyframe_insert("rotation_euler", frame=f)

    # --- sourcils : légèrement expressifs, liés au changement de regard (relevé léger) ---
    for s, sx in (("L", 1), ("R", -1)):
        b = bpy.data.objects.get(f"Brow_{s}")
        if b is None:
            continue
        b.rotation_mode = "XYZ"
        c = Vector(b.location)
        if c.length < 1e-4:   # ancien maillage non centré : on n'y touche pas (pas d'anim risquée)
            continue
        # (t, dz, rot y deg) ; rotation y positive = bord externe monte pour L ; signe miroir pour R
        # sourcils bas et relâchés, asymétriques (R plus bas/plat) : décalage de repos
        rz, rr = (0.0008, 5.0) if s == "L" else (-0.0004, 2.0)
        keys = [(0.00, 0.000, 0.0), (0.42, 0.000, 0.0), (0.55, 0.002, 2.5), (0.70, 0.0015, 2.0),
                (0.82, 0.0, 0.0), (1.00, 0.000, 0.0)]
        for t, dz, ry in keys:
            f = F(t)
            ry += rr
            dz += rz
            b.location = (c.x, c.y, c.z + dz)
            b.keyframe_insert("location", frame=f)
            b.rotation_euler = (0.0, deg(ry) * (-sx), 0.0)
            b.keyframe_insert("rotation_euler", frame=f)
