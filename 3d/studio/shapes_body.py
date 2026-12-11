"""AGENT FORMES 1 : corps continu (tronc, bassin, cou, bras, mains, jambes, chaussures).
Propriétaire unique de ce fichier. Géométrie = tubes lofts (anneaux elliptiques) skinnés en douceur (bind_weights).
Noms : Body_*, Hand_*, Foot_*. Étiquettes : skin, cloth (blouson), cloth_shirt, cloth_pants, shoe, shoe_sole, accent."""
import math
import bmesh
import bpy
from mathutils import Vector, noise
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
                d = {b0: 1 - t}
                d[b1] = d.get(b1, 0.0) + t  # b0 == b1 possible : cumuler, ne pas écraser
                return d
    return fn


def skin(ctx, o, fn, fallback_bone):
    """Skin lissé ; repli rigide par objet si exception ou sommet sans poids ([SKIN-FALLBACK])."""
    try:
        bind_weights(ctx, o, fn)
        vs = {v.index for vg in o.vertex_groups for v in o.data.vertices if any(g.group == vg.index and g.weight > 0 for g in v.groups)}
        if len(vs) != len(o.data.vertices):
            raise RuntimeError(f"{len(o.data.vertices) - len(vs)} sommets sans poids")
    except Exception as e:  # noqa
        print(f"[SKIN-FALLBACK] {o.name}: {e}")
        for m in [m for m in o.modifiers if m.type == "ARMATURE"]:
            o.modifiers.remove(m)
        for vg in list(o.vertex_groups):
            o.vertex_groups.remove(vg)
        bind_rigid(ctx, o, fallback_bone)


def displace(o, fn):
    """fn(Vector co) -> Vector décalage (coordonnées monde = locales, objets à l'origine)."""
    for v in o.data.vertices:
        v.co = v.co + fn(v.co.copy())
    o.data.update()


def build(ctx):
    # ---------- Tronc : gros pull ample (ourlet bouffant irrégulier) ----------
    J = [
        (0.860, 0, 0.002, 0.236, 0.172),
        (0.900, 0, 0.002, 0.250, 0.180),
        (0.960, 0, 0.002, 0.240, 0.174),
        (1.05, 0, 0.003, 0.222, 0.164),
        (1.16, 0, 0.002, 0.212, 0.158),
        (1.26, 0, 0.000, 0.218, 0.158),
        (1.33, 0, -0.002, 0.234, 0.154),
        (1.37, 0, 0.000, 0.226, 0.140),
        (1.405, 0, 0.001, 0.190, 0.120),
        (1.435, 0, 0.002, 0.135, 0.100),
        (1.465, 0, 0.003, 0.098, 0.086),
        (1.505, 0, 0.003, 0.086, 0.078),
    ]
    o = tube("Sweater", J, seg=48)

    def hem_fn(co):
        if co.z > 0.9:
            return Vector((0, 0, 0))
        a = math.atan2(co.y, co.x)
        n = noise.noise(Vector((co.x * 9 + 3, co.y * 9, 1.0)))
        k = 0.5 + 0.5 * math.sin(7 * a + 1.3 * n)
        dz = (0.9 - co.z) / 0.04  # 0 -> 1 vers le bas
        return Vector((co.x * 0.04 * n, co.y * 0.04 * n, -0.06 * (k - 0.35) * dz + 0.035 * n * dz))
    displace(o, hem_fn)
    skin(ctx, o, hat_weights([(0.95, "hips"), (1.12, "spine"), (1.30, "chest"), (1.47, "neck")]), "chest")
    finish(ctx, o, "cloth", subsurf=0)

    # ---------- Cowl olive épais : tore froissé (bruit basse fréquence + plis) ----------
    zc, hh, r0, rr = 1.485, 0.085, 0.108, 0.066
    rings = []
    n = 16
    for i in range(n + 1):
        ph = math.radians(-90 + (285 * i / n))
        rr_ = r0 + rr * math.cos(ph)
        rings.append((zc + hh * math.sin(ph), 0, 0.006, rr_, rr_ * 0.92))
    o = tube("Scarf", rings, seg=56)

    def cowl_fn(co):
        a = math.atan2(co.y, co.x)
        rad = math.hypot(co.x, co.y)
        n1 = noise.noise(Vector((co.x * 11 + 5, co.y * 11, co.z * 11)))
        n2 = noise.noise(Vector((co.x * 24, co.y * 24 + 9, co.z * 24)))
        fold = math.sin(6 * a + 4 * co.z * 10 + 2 * n1)
        d = 0.030 * n1 + 0.010 * n2 + 0.014 * fold
        if rad < 1e-5:
            return Vector((0, 0, 0))
        return Vector((co.x / rad * d, co.y / rad * d, 0.012 * n1 * (1 if co.z > zc else 0.3)))
    displace(o, cowl_fn)
    skin(ctx, o, hat_weights([(1.40, "chest"), (1.47, "neck"), (1.55, "neck")]), "neck")
    finish(ctx, o, "cloth_scarf", subsurf=0)

    # bassin (sous le pull) : pantalon
    P = [(0.80, 0, 0, 0.165, 0.112), (0.86, 0, 0, 0.176, 0.120), (0.95, 0, 0, 0.172, 0.122), (1.02, 0, 0, 0.160, 0.112), (1.06, 0, 0, 0.13, 0.09)]
    o = tube("Jeans_Pelvis", capped(P, 3))
    bind_rigid(ctx, o, "hips")
    finish(ctx, o, "cloth_pants", subsurf=0)

    # cou : z 1.43 -> 1.58 (inchangé, repère publié)
    N = [(1.43, 0, 0.002, 0.047, 0.044), (1.50, 0, 0.0, 0.043, 0.041), (1.58, 0, -0.004, 0.042, 0.040)]
    o = tube("Body_Neck", capped(N, 3))
    bind_weights(ctx, o, hat_weights([(1.45, "chest"), (1.50, "neck"), (1.56, "head")]))
    finish(ctx, o, "skin", subsurf=0)

    for s, sg in (("L", 1), ("R", -1)):
        # ---------- Bras : manche ample continue, poignet évasé ----------
        AX = [(0.915, 0.250), (1.15, 0.262), (1.22, 0.262), (1.30, 0.240), (1.36, 0.214), (1.385, 0.205), (1.40, 0.20)]

        def cx(z):
            z = max(0.915, min(1.40, z))
            for (z0, x0), (z1, x1) in zip(AX[:-1], AX[1:]):
                if z <= z1:
                    return sg * lerp(x0, x1, _smooth01((z - z0) / (z1 - z0)))
            return sg * AX[-1][1]
        RD = [(0.915, 0.075), (0.96, 0.084), (1.02, 0.074), (1.10, 0.066), (1.15, 0.064), (1.20, 0.066),
              (1.26, 0.070), (1.32, 0.068), (1.36, 0.062), (1.385, 0.052)]
        zs = [0.985, 0.995, 1.01, 1.00, 1.04, 1.08, 1.12, 1.16, 1.20, 1.24, 1.28, 1.32, 1.36, 1.385]
        rings = []
        for z in zs:
            r = profile(RD, z, 1)
            rings.append((z, cx(z), 0.0, r, r * 0.96))
        # lèvre rentrée sous l'ourlet (rien ne ferme sur le poignet)
        rings = [(0.935, cx(0.915), 0.0, 0.056, 0.054), (0.965, cx(0.915), 0.0, 0.062, 0.060)] + rings
        zt, ct, _, rt1, rt2 = rings[-1]
        for k in range(1, 6):  # calotte d'épaule fermée
            t = k / 5 * math.pi / 2
            rings.append((zt + rt1 * math.sin(t), ct, 0.0, rt1 * math.cos(t), rt2 * math.cos(t)))
        rings[-1] = (rings[-1][0], ct, 0.0, 0.0, 0.0)
        o = tube(f"Body_Sleeve_{s}", rings, seg=40)

        def hemj(co, sg=sg):
            if 0.965 < co.z < 1.02:  # ourlet de manche irrégulier
                a = math.atan2(co.y, co.x - sg * 0.25)
                n1 = noise.noise(Vector((co.x * 20 + 7, co.y * 20, 2.0)))
                return Vector((0, 0, 0.020 * math.sin(4 * a + 2 * n1) - 0.010 * n1))
            if 1.05 < co.z < 1.35:  # plis du tissu
                n1 = noise.noise(Vector((co.x * 13, co.y * 13 + 3, co.z * 13)))
                return Vector((sg * 0.0, 0, 0)) + Vector((co.x - sg * cx(co.z) * 0, 0, 0)) * 0 + Vector((0.004 * n1, 0.004 * n1, 0))
            return Vector((0, 0, 0))
        displace(o, hemj)

        def sleeve_w(co, s=s):
            z = co.z
            if z <= 1.00:
                return {f"forearm.{s}": 1.0}
            if z <= 1.28:
                t = _smooth01((z - 1.00) / 0.28)
                t = _smooth01(t)
                return {f"forearm.{s}": 1 - t, f"upperarm.{s}": t}
            if z <= 1.30:
                return {f"upperarm.{s}": 1.0}
            t = _smooth01((z - 1.30) / 0.14) * 0.65
            return {f"upperarm.{s}": 1 - t, f"shoulder.{s}": t}
        skin(ctx, o, sleeve_w, f"upperarm.{s}")
        finish(ctx, o, "cloth", subsurf=0)

        # poignet crème côtelé, dépasse de l'ourlet
        r0 = 0.058
        cuff = [(z, cx(0.915), 0.0, r0 + (0.002 if k % 2 else 0), (r0 + (0.002 if k % 2 else 0)) * 0.97)
                for k, z in enumerate([0.835, 0.85, 0.865, 0.88, 0.895, 0.91, 0.925, 0.94, 0.955, 0.97])]
        o = tube(f"Cuff_{s}", cuff, seg=36)
        bind_rigid(ctx, o, f"forearm.{s}")
        finish(ctx, o, "cloth_cuff", subsurf=0)

        # ---------- Main plus grande : paume + pouce lisibles ----------
        hx = sg * 0.250
        H = [(0.765, 0.0, 0.004, 0.020, 0.031), (0.795, 0.0, 0.004, 0.030, 0.046), (0.835, 0.0, 0.0, 0.036, 0.053),
             (0.880, 0.0, 0.0, 0.035, 0.048), (0.915, 0.0, 0.0, 0.031, 0.040), (0.945, 0.0, 0.0, 0.028, 0.034)]
        H = [(z, hx, c2, r1, r2) for (z, c1, c2, r1, r2) in H]
        o = tube(f"Hand_{s}", capped(H, 4))
        bind_rigid(ctx, o, f"hand.{s}")
        finish(ctx, o, "skin", subsurf=0)
        T = [(0.800, hx - sg * 0.034, -0.044, 0.014, 0.014), (0.835, hx - sg * 0.040, -0.046, 0.0175, 0.0175), (0.875, hx - sg * 0.036, -0.036, 0.015, 0.015)]
        o = tube(f"Hand_Thumb_{s}", capped(T, 4))
        bind_rigid(ctx, o, f"hand.{s}")
        finish(ctx, o, "skin", subsurf=0)

        # ---------- Jambe ----------
        lx = 0.092 * sg

        def lr(z):
            return profile([(0.09, 0.062, 0), (0.30, 0.066, 0), (0.46, 0.068, 0), (0.52, 0.070, 0), (0.62, 0.078, 0), (0.80, 0.088, 0), (0.93, 0.084, 0), (0.99, 0.070, 0)], z, 1)
        zs = [0.09, 0.10, 0.16, 0.24, 0.32, 0.40, 0.46, 0.52, 0.58, 0.66, 0.76, 0.86, 0.93, 0.99]
        rings = [(z, lx, 0.0, lr(z), lr(z) * 1.02) for z in zs]
        o = tube(f"Jeans_{s}", rings + [(1.02, lx, 0.0, 0.060, 0.060), (1.04, lx, 0.0, 0.0, 0.0)])
        skin(ctx, o, hat_weights([(0.10, f"shin.{s}"), (0.40, f"shin.{s}"), (0.60, f"thigh.{s}"), (0.82, f"thigh.{s}"), (1.00, "hips")]), f"thigh.{s}")
        finish(ctx, o, "cloth_pants", subsurf=0)

        o = tube(f"Body_Ankle_{s}", capped([(0.05, lx, 0.0, 0.040, 0.040), (0.095, lx, 0.0, 0.040, 0.040)], 3))
        bind_weights(ctx, o, hat_weights([(0.07, f"foot.{s}"), (0.10, f"shin.{s}")]))
        finish(ctx, o, "skin", subsurf=0)

        # ---------- Chaussure ----------
        def sec(y, cz, rz, rx):
            return (y * 0.95, lx, cz, rx * 1.22, rz * 1.12)
        shoe = [sec(0.050, 0.060, 0.036, 0.036), sec(0.030, 0.066, 0.047, 0.046), sec(-0.010, 0.068, 0.049, 0.050),
                sec(-0.070, 0.062, 0.044, 0.054), sec(-0.130, 0.052, 0.036, 0.056), sec(-0.190, 0.044, 0.029, 0.052),
                sec(-0.230, 0.038, 0.024, 0.042)]
        o = tube(f"Shoe_{s}", capped(shoe, 5), axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "shoe", subsurf=0)
        sole = [sec(0.052, 0.016, 0.015, 0.038), sec(0.030, 0.017, 0.017, 0.050), sec(-0.010, 0.017, 0.017, 0.054),
                sec(-0.080, 0.017, 0.017, 0.058), sec(-0.150, 0.017, 0.017, 0.058), sec(-0.210, 0.017, 0.016, 0.050),
                sec(-0.236, 0.017, 0.015, 0.040)]
        o = tube(f"Foot_Sole_{s}", capped(sole, 5), axis="y")
        bind_rigid(ctx, o, f"foot.{s}")
        finish(ctx, o, "shoe_sole", subsurf=0)
    lm = getattr(ctx, "landmarks", None)
    if isinstance(lm, dict):
        lm.setdefault("neck_base", Vector((0, 0.002, 1.43)))
        lm.setdefault("neck_top", Vector((0, -0.004, 1.58)))
