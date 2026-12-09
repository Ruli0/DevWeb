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
    J = [  # z, cx, cy, rx, ry  (ourlet z 0.90 plus large que le bassin : recouvre >= 1 cm)
        (0.900, 0, 0.002, 0.176, 0.118),
        (0.930, 0, 0.002, 0.178, 0.119),
        (1.00, 0, 0.003, 0.176, 0.113),
        (1.12, 0, 0.002, 0.170, 0.106),
        (1.25, 0, 0.000, 0.172, 0.104),
        (1.33, 0, -0.002, 0.172, 0.100),
        (1.375, 0, 0.000, 0.150, 0.092),
        (1.41, 0, 0.001, 0.115, 0.082),
        (1.445, 0, 0.002, 0.088, 0.072),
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
    P = [(0.80, 0, 0, 0.150, 0.094), (0.86, 0, 0, 0.162, 0.102), (0.95, 0, 0, 0.160, 0.104), (1.02, 0, 0, 0.150, 0.098), (1.06, 0, 0, 0.12, 0.08)]
    o = tube("Body_Pelvis", capped(P, 3))
    bind_rigid(ctx, o, "hips")
    finish(ctx, o, "cloth_pants", subsurf=0)

    # cou : z 1.43 -> 1.58 (rentre de >= 0.02 dans le crâne)
    N = [(1.43, 0, 0.002, 0.050, 0.047), (1.50, 0, 0.0, 0.048, 0.045), (1.58, 0, -0.004, 0.046, 0.043)]
    o = tube("Body_Neck", capped(N, 3))
    bind_weights(ctx, o, hat_weights([(1.45, "chest"), (1.50, "neck"), (1.56, "head")]))
    finish(ctx, o, "skin", subsurf=0)

    for s, sg in (("L", 1), ("R", -1)):
        # ---------- Épaule (sphère r 0.06) + manche continue (épaule -> poignet) ----------
        o = tube(f"Body_Shoulder_{s}", capped([(1.285, 0.186 * sg, 0, 0.054, 0.054), (1.295, 0.186 * sg, 0, 0.054, 0.054)], 6))
        bind_weights(ctx, o, hat_weights([(1.25, f"upperarm.{s}"), (1.36, f"shoulder.{s}")]))
        finish(ctx, o, "cloth", subsurf=0)

        # axe de manche : (0.19,1.42) -> (0.21,1.15) -> (0.22,0.90) ; rayon 0.055 / 0.045 / 0.04
        def cx(z):
            return sg * (0.186 + 0.024 * (1.38 - z) / 0.23) if z > 1.15 else sg * (0.21 + 0.01 * (1.15 - z) / 0.25)
        zs = [1.31, 1.28, 1.26, 1.20, 1.15, 1.10, 1.02, 0.96, 0.93, 0.915]
        rad = {1.31: 0.053, 1.28: 0.052, 1.26: 0.050, 1.20: 0.048, 1.15: 0.047, 1.10: 0.046, 1.02: 0.043, 0.96: 0.041, 0.93: 0.0415, 0.915: 0.0405}
        rings = [(z, cx(z), 0.0, rad[z], rad[z] * 0.97) for z in zs[::-1]]  # z croissant
        o = tube(f"Body_Sleeve_{s}", capped(rings, 4))
        bind_weights(ctx, o, hat_weights([(1.10, f"forearm.{s}"), (1.22, f"upperarm.{s}")]))
        finish(ctx, o, "cloth", subsurf=0)

        # ---------- Main : poignet + paume (+ pouce), pas de flottement ----------
        hx = sg * 0.222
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
            return profile([(0.09, 0.046, 0), (0.30, 0.054, 0), (0.46, 0.058, 0), (0.52, 0.061, 0), (0.62, 0.068, 0), (0.80, 0.079, 0), (0.97, 0.082, 0)], z, 1)
        zs = [0.085, 0.10, 0.16, 0.24, 0.32, 0.40, 0.46, 0.52, 0.58, 0.66, 0.76, 0.86, 0.95, 0.99]
        rings = [(z, lx, 0.0 if z < 0.9 else 0.0, lr(z), lr(z) * 1.02) for z in zs]
        o = tube(f"Body_Leg_{s}", capped(rings, 3))
        bind_weights(ctx, o, hat_weights([(0.10, f"shin.{s}"), (0.44, f"shin.{s}"), (0.60, f"thigh.{s}"), (0.86, f"thigh.{s}"), (0.99, "hips")]))
        finish(ctx, o, "cloth_pants", subsurf=0)

        # cheville peau (entre dans la chaussure, r 0.04)
        o = tube(f"Body_Ankle_{s}", capped([(0.05, lx, 0.0, 0.040, 0.040), (0.095, lx, 0.0, 0.040, 0.040)], 3))
        bind_weights(ctx, o, hat_weights([(0.07, f"foot.{s}"), (0.10, f"shin.{s}")]))
        finish(ctx, o, "skin", subsurf=0)

        # ---------- Chaussure : baskets (1 volume) + semelle + liseré corail ; axe y ----------
        def sec(y, cz, rz, rx):
            return (y, lx, cz, rx, rz)
        shoe = [sec(0.075, 0.062, 0.040, 0.034), sec(0.060, 0.064, 0.046, 0.044), sec(0.020, 0.066, 0.046, 0.050),
                sec(-0.030, 0.063, 0.044, 0.052), sec(-0.090, 0.052, 0.036, 0.052), sec(-0.150, 0.045, 0.030, 0.046),
                sec(-0.190, 0.039, 0.024, 0.034)]
        o = tube(f"Foot_{s}", capped(shoe, 4), axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "shoe", subsurf=0)
        sole = [sec(0.078, 0.016, 0.014, 0.034), sec(0.05, 0.016, 0.016, 0.048), sec(-0.03, 0.016, 0.016, 0.054),
                sec(-0.12, 0.016, 0.016, 0.050), sec(-0.19, 0.016, 0.0145, 0.036)]
        o = tube(f"Foot_Sole_{s}", capped(sole, 4), axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "shoe_sole", subsurf=0)
        lis = [sec(-0.045, 0.0615, 0.0455, 0.0535), sec(-0.065, 0.0585, 0.0425, 0.0545), sec(-0.085, 0.0535, 0.0375, 0.0535)]
        lis = [(y, c1, c2, r1, r2) for (y, c1, c2, r1, r2) in lis]
        o = tube(f"Foot_Stripe_{s}", lis, axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "accent", subsurf=0)
