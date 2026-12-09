"""AGENT FORMES 1 : corps continu (tronc, bassin, cou, bras, mains, jambes, chaussures).
Propriétaire unique de ce fichier. Géométrie = tubes lofts (anneaux elliptiques) skinnés en douceur (bind_weights).
Noms : Body_*, Hand_*, Foot_*. Étiquettes : skin, cloth (blouson), cloth_shirt, cloth_pants, shoe, shoe_sole, accent."""
import math
import bmesh
import bpy
from .common import bind_rigid, bind_weights, finish

SEG = 32


def _smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def tube(name, rings, axis="z", seg=SEG):
    """rings = [(s, c1, c2, r1, r2), ...] le long de l'axe. Rayon ~0 = pôle (sommet unique).
    axis z : s=z, (c1,c2)=(x,y) ; axis y : s=y, (c1,c2)=(x,z)."""
    bm = bmesh.new()
    rows = []
    for (s, c1, c2, r1, r2) in rings:
        if r1 < 1e-5 and r2 < 1e-5:
            p = (c1, s, c2) if axis == "y" else (c1, c2, s)
            rows.append(bm.verts.new(p))
            continue
        row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            u, v = c1 + r1 * math.cos(a), c2 + r2 * math.sin(a)
            row.append(bm.verts.new((u, s, v) if axis == "y" else (u, v, s)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        if not isinstance(a, list):  # pôle -> anneau
            for i in range(seg):
                bm.faces.new((a, b[(i + 1) % seg], b[i]))
        elif not isinstance(b, list):
            for i in range(seg):
                bm.faces.new((a[i], a[(i + 1) % seg], b))
        else:
            for i in range(seg):
                j = (i + 1) % seg
                bm.faces.new((a[i], a[j], b[j], b[i]))
    for r in (rows[0], rows[-1]):  # fermer si anneau ouvert
        if isinstance(r, list):
            bm.faces.new(r if r is rows[-1] else r[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def capped(rings, n=5):
    """Ajoute des calottes hémisphériques (n anneaux) aux deux extrémités d'une liste d'anneaux (axe z croissant ou décroissant)."""
    def cap(ring, direction):
        s, c1, c2, r1, r2 = ring
        out = []
        rr = 0.5 * (r1 + r2)
        for k in range(1, n + 1):
            t = k / n * math.pi / 2
            out.append((s + direction * rr * math.sin(t), c1, c2, r1 * math.cos(t), r2 * math.cos(t)))
        out[-1] = (out[-1][0], c1, c2, 0.0, 0.0)
        return out
    d0 = -1 if rings[0][0] < rings[-1][0] else 1
    head = cap(rings[0], d0)[::-1]
    tail = cap(rings[-1], -d0)
    return head + list(rings) + tail


def lerp(a, b, t):
    return a + (b - a) * t


def profile(keys, z, idx):
    """interpolation lisse (smoothstep) d'un tableau de clés (z, v1, v2, ...) ; idx = index de colonne."""
    if z <= keys[0][0]:
        return keys[0][idx]
    for k0, k1 in zip(keys[:-1], keys[1:]):
        if z <= k1[0]:
            t = (z - k0[0]) / (k1[0] - k0[0])
            return lerp(k0[idx], k1[idx], _smooth01(t))
    return keys[-1][idx]


def hat_weights(keys):
    """keys = [(z, bone), ...] croissant en z ; interpolation linéaire entre os voisins -> weight_fn(world_co)."""
    def fn(co):
        z = co.z
        if z <= keys[0][0]:
            return {keys[0][1]: 1.0}
        if z >= keys[-1][0]:
            return {keys[-1][1]: 1.0}
        for (z0, b0), (z1, b1) in zip(keys[:-1], keys[1:]):
            if z <= z1:
                t = _smooth01((z - z0) / (z1 - z0))
                return {b0: 1 - t, b1: t}
    return fn


def build(ctx):
    # ---------- Tronc : blouson oversize (hem z 0.93 -> col 1.52), demi-largeur <= 0.19 ----------
    J = [  # z, cx, cy, rx, ry  (torse plus étroit : jour bras/torse >= 0.04 m ; ourlet recouvre le bassin)
        (0.900, 0, 0.002, 0.166, 0.116),
        (0.930, 0, 0.002, 0.166, 0.117),
        (1.00, 0, 0.003, 0.152, 0.112),
        (1.12, 0, 0.002, 0.143, 0.106),
        (1.25, 0, 0.000, 0.142, 0.104),
        (1.33, 0, -0.002, 0.142, 0.100),
        (1.375, 0, 0.000, 0.138, 0.092),
        (1.41, 0, 0.001, 0.116, 0.082),
        (1.445, 0, 0.002, 0.086, 0.072),
        (1.475, 0, 0.003, 0.071, 0.066),
        (1.505, 0, 0.003, 0.068, 0.063),
    ]
    o = tube("Body_Jacket", J)
    bind_weights(ctx, o, hat_weights([(0.99, "hips"), (1.15, "spine"), (1.32, "chest"), (1.47, "neck")]))
    finish(ctx, o, "cloth", subsurf=0)

    # t-shirt crème visible au col
    S = [(1.43, 0, 0.003, 0.058, 0.054), (1.50, 0, 0.003, 0.058, 0.054), (1.545, 0, 0.002, 0.054, 0.051), (1.562, 0, 0.002, 0.052, 0.049)]
    o = tube("Body_Shirt", S)
    bind_weights(ctx, o, hat_weights([(1.40, "chest"), (1.50, "neck")]))
    finish(ctx, o, "cloth_shirt", subsurf=0)

    # bassin (sous le blouson) : pantalon
    P = [(0.80, 0, 0, 0.140, 0.094), (0.86, 0, 0, 0.150, 0.102), (0.95, 0, 0, 0.146, 0.104), (1.02, 0, 0, 0.140, 0.098), (1.06, 0, 0, 0.12, 0.08)]
    o = tube("Body_Pelvis", capped(P, 3))
    bind_rigid(ctx, o, "hips")
    finish(ctx, o, "cloth_pants", subsurf=0)

    # cou : z 1.43 -> 1.58 (rentre de >= 0.02 dans le crâne)
    N = [(1.43, 0, 0.002, 0.047, 0.044), (1.50, 0, 0.0, 0.043, 0.041), (1.58, 0, -0.004, 0.042, 0.040)]
    o = tube("Body_Neck", capped(N, 3))
    bind_weights(ctx, o, hat_weights([(1.45, "chest"), (1.50, "neck"), (1.56, "head")]))
    finish(ctx, o, "skin", subsurf=0)

    for s, sg in (("L", 1), ("R", -1)):
        # ---------- Bras : UNE manche continue (deltoïde arrondi -> poignet), sans pastille d'épaule ----------
        # axe (x, z) : épaule (0.19,1.40) -> coude (0.225,1.15) -> poignet (0.232,0.915)
        AX = [(0.915, 0.238), (1.15, 0.238), (1.22, 0.234), (1.30, 0.214), (1.36, 0.196), (1.385, 0.192), (1.40, 0.19)]

        def cx(z):
            z = max(0.915, min(1.40, z))
            for (z0, x0), (z1, x1) in zip(AX[:-1], AX[1:]):
                if z <= z1:
                    return sg * lerp(x0, x1, _smooth01((z - z0) / (z1 - z0)))
            return sg * AX[-1][1]
        RD = [(0.915, 0.0405), (0.96, 0.0415), (1.02, 0.043), (1.10, 0.0445), (1.15, 0.0455), (1.20, 0.047),
              (1.26, 0.050), (1.32, 0.0525), (1.36, 0.052), (1.385, 0.048)]
        zs = [0.915, 0.96, 1.02, 1.07, 1.11, 1.15, 1.19, 1.23, 1.27, 1.31, 1.35, 1.385]
        rings = [(z, cx(z), 0.0, profile(RD, z, 1), profile(RD, z, 1) * 0.97) for z in zs]
        o = tube(f"Body_Sleeve_{s}", capped(rings, 5))
        # os : forearm sous le coude (1.07), upperarm entre 1.24 et coude, épaule/upperarm 50 % au sommet
        def sleeve_w(co, s=s):
            z = co.z
            if z <= 1.07:
                return {f"forearm.{s}": 1.0}
            if z <= 1.23:
                t = _smooth01((z - 1.07) / 0.16)
                return {f"forearm.{s}": 1 - t, f"upperarm.{s}": t}
            if z <= 1.27:
                return {f"upperarm.{s}": 1.0}
            t = _smooth01((z - 1.27) / 0.16) * 0.7
            return {f"upperarm.{s}": 1 - t, f"shoulder.{s}": t}
        bind_weights(ctx, o, sleeve_w)
        finish(ctx, o, "cloth", subsurf=0)

        # ---------- Main : poignet + paume (+ pouce), pas de flottement ----------
        hx = sg * 0.238
        H = [(0.815, 0.0, 0.0, 0.014, 0.022), (0.84, 0.0, 0.0, 0.021, 0.034), (0.875, 0.0, 0.0, 0.024, 0.040),
             (0.905, 0.0, 0.0, 0.024, 0.034), (0.935, 0.0, 0.0, 0.022, 0.028)]
        H = [(z, hx, c2, r1, r2) for (z, c1, c2, r1, r2) in H]
        o = tube(f"Hand_{s}", capped(H, 4))
        bind_rigid(ctx, o, f"hand.{s}")
        finish(ctx, o, "skin", subsurf=0)
        T = [(0.835, hx - sg * 0.020, -0.034, 0.011, 0.011), (0.865, hx - sg * 0.022, -0.034, 0.0135, 0.0135), (0.895, hx - sg * 0.021, -0.028, 0.012, 0.012)]
        o = tube(f"Hand_Thumb_{s}", capped(T, 4))
        bind_rigid(ctx, o, f"hand.{s}")
        finish(ctx, o, "skin", subsurf=0)

        # ---------- Jambe : pantalon cargo slim continu hanche -> cheville ----------
        lx = 0.09 * sg

        def lr(z):
            return profile([(0.09, 0.056, 0), (0.30, 0.058, 0), (0.46, 0.059, 0), (0.52, 0.061, 0), (0.62, 0.066, 0), (0.80, 0.072, 0), (0.93, 0.066, 0), (0.99, 0.056, 0)], z, 1)
        zs = [0.09, 0.10, 0.16, 0.24, 0.32, 0.40, 0.46, 0.52, 0.58, 0.66, 0.76, 0.86, 0.93, 0.99]
        rings = [(z, lx, 0.0 if z < 0.9 else 0.0, lr(z), lr(z) * 1.02) for z in zs]
        o = tube(f"Body_Leg_{s}", rings + [(1.02, lx, 0.0, 0.050, 0.050), (1.04, lx, 0.0, 0.0, 0.0)])
        bind_weights(ctx, o, hat_weights([(0.10, f"shin.{s}"), (0.44, f"shin.{s}"), (0.60, f"thigh.{s}"), (0.86, f"thigh.{s}"), (0.99, "hips")]))
        finish(ctx, o, "cloth_pants", subsurf=0)

        # cheville peau (entre dans la chaussure, r 0.04)
        o = tube(f"Body_Ankle_{s}", capped([(0.05, lx, 0.0, 0.040, 0.040), (0.095, lx, 0.0, 0.040, 0.040)], 3))
        bind_weights(ctx, o, hat_weights([(0.07, f"foot.{s}"), (0.10, f"shin.{s}")]))
        finish(ctx, o, "skin", subsurf=0)

        # ---------- Chaussure : baskets (1 volume) + semelle + liseré corail ; axe y ----------
        def sec(y, cz, rz, rx):
            return (y * 0.85, lx, cz, rx, rz)
        shoe = [sec(0.050, 0.060, 0.036, 0.036), sec(0.030, 0.066, 0.047, 0.046), sec(-0.010, 0.068, 0.049, 0.050),
                sec(-0.070, 0.062, 0.044, 0.054), sec(-0.130, 0.052, 0.036, 0.056), sec(-0.190, 0.044, 0.029, 0.052),
                sec(-0.230, 0.038, 0.024, 0.042)]
        o = tube(f"Foot_{s}", capped(shoe, 5), axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "shoe", subsurf=0)
        sole = [sec(0.052, 0.016, 0.015, 0.038), sec(0.030, 0.017, 0.017, 0.050), sec(-0.010, 0.017, 0.017, 0.054),
                sec(-0.080, 0.017, 0.017, 0.058), sec(-0.150, 0.017, 0.017, 0.058), sec(-0.210, 0.017, 0.016, 0.050),
                sec(-0.236, 0.017, 0.015, 0.040)]
        o = tube(f"Foot_Sole_{s}", capped(sole, 5), axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "shoe_sole", subsurf=0)
    # repères du cou pour la tête élargie (setdefault : ne remplace pas ceux de shapes_head)
    from mathutils import Vector
    lm = getattr(ctx, "landmarks", None)
    if isinstance(lm, dict):
        lm.setdefault("neck_base", Vector((0, 0.002, 1.43)))
        lm.setdefault("neck_top", Vector((0, -0.004, 1.58)))
