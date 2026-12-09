"""AGENT FORMES 2 : tête, yeux, sourcils, nez, oreilles, cheveux. Propriétaire unique de ce fichier.
CONTRAT FACIAL :
  - "Head" : mesh dense (~12 000 sommets), visage vers -Y, lié à l'os "head", étiquette skin. Bouche/nez/orbites sont
    modelés DANS Head (anneaux de sommets réguliers autour de la bouche).
  - "Eye_L/R" (+X = gauche), "Brow_L/R" (label hair) : origine au CENTRE de l'objet, rigides sur "head".
  - "Ear_L/R" (skin), "Hair_Cap", "Hair_Lock_*" (hair).
  - ctx.landmarks : dict nom -> Vector (monde, repos), mesurés sur le maillage réel.
Méthode : sphère UV denses -> remappée par un profil de coupes (superellipses z-par-z) puis déformations gaussiennes."""
import math
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .common import bind_rigid, finish, _to_obj

ZC, ZR = 1.665, 0.135          # sphère de base : centre z, rayon z (z 1.53 -> 1.80)
N_SUPER = 2.4                  # exposant de superellipse (face plus plate)

# (z, demi-largeur, y avant, y arrière)
KEYS = [
    (1.530, 0.022, -0.074, -0.060),
    (1.535, 0.038, -0.076, -0.048),
    (1.545, 0.053, -0.080, -0.022),
    (1.560, 0.068, -0.087, 0.004),
    (1.580, 0.082, -0.094, 0.028),
    (1.610, 0.093, -0.097, 0.062),
    (1.650, 0.099, -0.098, 0.093),
    (1.690, 0.102, -0.100, 0.103),
    (1.730, 0.101, -0.101, 0.102),
    (1.765, 0.088, -0.088, 0.088),
    (1.785, 0.062, -0.060, 0.060),
    (1.797, 0.030, -0.025, 0.025),
    (1.800, 0.000, 0.000, 0.000),
]


def _interp(z, col):
    """Hermite cardinal (tangentes par différences finies) sur KEYS."""
    zs = [k[0] for k in KEYS]
    ys = [k[col] for k in KEYS]
    if z <= zs[0]:
        return ys[0]
    if z >= zs[-1]:
        return ys[-1]
    i = 0
    while zs[i + 1] < z:
        i += 1
    h = zs[i + 1] - zs[i]
    t = (z - zs[i]) / h

    def tan(j):
        a, b = max(j - 1, 0), min(j + 1, len(zs) - 1)
        return (ys[b] - ys[a]) / (zs[b] - zs[a])
    m0, m1 = tan(i) * h, tan(i + 1) * h
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * m1)


def _profile(z):
    rx = max(_interp(z, 1), 0.0)
    yf, yb = _interp(z, 2), _interp(z, 3)
    return rx, (yf + yb) / 2, max((yb - yf) / 2, 0.0)


def _surf(psi, z, off=0.0):
    """Point sur le crâne de base : psi = azimut depuis l'avant (0 = -Y, +90° = +X), off = écart horizontal."""
    rx, cy, ry = _profile(z)
    c, s = math.sin(psi), -math.cos(psi)
    r = (abs(c) ** N_SUPER + abs(s) ** N_SUPER) ** (-1.0 / N_SUPER)
    return Vector(((rx + off) * r * c, cy + (ry + off) * r * s, z))


def _sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _g(dx, dz, sx, sz, n=2.0):
    return math.exp(-((dx / sx) ** 2 + (dz / sz) ** 2) ** (n / 2))


def _sculpt(x, y, z):
    """Déformations faciales. Retourne le nouveau (x, y, z). Symétrique en x."""
    ax = abs(x)
    front = _sstep(-0.005, -0.045, y)          # 1 sur la face, 0 à l'arrière
    if front <= 0:
        return x, y, z
    dy = 0.0                                   # négatif = vers l'avant
    # arcades sourcilières + front
    dy -= 0.0045 * _g(ax - 0.040, z - 1.723, 0.030, 0.010)
    dy -= 0.0030 * _g(ax, z - 1.742, 0.045, 0.012)
    # joues / pommettes
    dy -= 0.0095 * _g(ax - 0.058, z - 1.630, 0.028, 0.024)
    # nez : arête, corps, pointe, ailes
    dy -= 0.0060 * _g(ax, z - 1.672, 0.006, 0.020)
    dy -= 0.0080 * _g(ax, z - 1.648, 0.012, 0.016)
    dy -= 0.0085 * _g(ax, z - 1.637, 0.0095, 0.0095)
    dy -= 0.0050 * _g(ax - 0.0140, z - 1.629, 0.0085, 0.0080)
    dy += 0.0055 * _g(ax - 0.0075, z - 1.6205, 0.0045, 0.0035)        # narines
    # bouche : philtrum creux léger, lèvres, fente, commissures, creux sous la lèvre
    dy += 0.0020 * _g(ax, z - 1.606, 0.007, 0.007)
    dy -= 0.0085 * _g(ax, z - 1.5945, 0.026, 0.0062)
    dy -= 0.0095 * _g(ax, z - 1.5765, 0.024, 0.0068)
    dy += 0.0160 * _g(ax, z - 1.5855, 0.031, 0.0017, 3.0)
    dy += 0.0050 * _g(ax - 0.029, z - 1.585, 0.0050, 0.006)
    dy += 0.0030 * _g(ax, z - 1.5625, 0.016, 0.0055)
    # menton
    dy -= 0.0050 * _g(ax, z - 1.5450, 0.013, 0.011)
    y += dy * front
    # orbites : on ramène la peau à un plan y = -0.0885 autour du globe (flat-top), le globe reste visible
    wo = _g(ax - 0.0375, z - 1.690, 0.025, 0.022, 4.0)
    tgt = -0.0985
    if y < tgt:
        y += (tgt - y) * wo * front
    # arcade : légère rainure sous le sourcil
    return x, y, z


def _head_mesh():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=144, v_segments=160, radius=1.0)
    polar = {}
    for v in bm.verts:
        th = math.atan2(v.co.y, v.co.x)
        polar[v.index] = (th, v.co.z)
    for v in bm.verts:
        th, s = polar[v.index]
        z = ZC + ZR * s
        rx, cy, ry = _profile(z)
        c, sn = math.cos(th), math.sin(th)
        r = (abs(c) ** N_SUPER + abs(sn) ** N_SUPER) ** (-1.0 / N_SUPER)
        x, y = rx * r * c, cy + ry * r * sn
        v.co = Vector(_sculpt(x, y, z))
    bm.normal_update()
    return bm


def _surface_y(bvh, x, z):
    hit = bvh.ray_cast(Vector((x, -0.4, z)), Vector((0, 1, 0)))
    return hit[0].y if hit[0] is not None else None


def _tube(name, pts, widths, thick, sides=10, outward=Vector((0, 0, 0)), center=Vector((0, 0.003, 1.62))):
    """Tube aplati le long de pts (wide = largeur, thick = épaisseur radiale), extrémités fermées."""
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = (p - center)
        nrm = (nrm - t * nrm.dot(t)).normalized()
        wide = t.cross(nrm).normalized()
        f = i / (n - 1)
        taper = 1.0 if f < 0.55 else max(0.12, 1.0 - ((f - 0.55) / 0.45) ** 1.6 * 0.88)
        w = widths * taper * (0.55 + 0.45 * math.sin(math.pi * min(1.0, f * 4 + 0.15) * 0.5 + 0.3)) if False else widths * taper
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(bm.verts.new(p + wide * math.cos(a) * w + nrm * math.sin(a) * thick * taper))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _to_obj(name, bm)


def _lock(name, spec, mirror=1, width=0.017, thick=0.0042):
    """spec = [(psi_deg, z, off), ...] -> points sur le crâne (mirror = -1 inverse l'azimuth)."""
    ctrl = [_surf(math.radians(a * mirror), z, off) for a, z, off in spec]
    # échantillonnage lissé (Catmull-Rom)
    pts = []
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)]
        for k in range(5):
            t = k / 5
            pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    pts.append(ctrl[-1])
    return _tube(name, pts, width, thick)


# ligne d'implantation des cheveux : (azimut depuis l'avant en degrés, z)
HAIRLINE = [(0, 1.752), (30, 1.746), (55, 1.730), (78, 1.718), (88, 1.706), (97, 1.690), (106, 1.600), (125, 1.565),
            (180, 1.560)]


def _hairline_z(psi_deg):
    a = abs(psi_deg)
    for (a0, z0), (a1, z1) in zip(HAIRLINE, HAIRLINE[1:]):
        if a <= a1:
            t = (a - a0) / (a1 - a0)
            t = t * t * (3 - 2 * t)
            return z0 + (z1 - z0) * t
    return HAIRLINE[-1][1]


def _hair_cap(head_bm_src):
    """Coque de cheveux : copie du crâne gonflée le long des normales au-dessus de la ligne d'implantation."""
    bm = head_bm_src.copy()
    bm.normal_update()
    for v in bm.verts:
        p, n = v.co.copy(), v.normal.copy()
        rx, cy, ry = _profile(p.z)
        psi = math.degrees(math.atan2(p.x, -(p.y - cy)))
        zh = _hairline_z(psi)
        w = _sstep(zh - 0.004, zh + 0.012, p.z)
        back = _sstep(80, 140, abs(psi)) * _sstep(1.68, 1.58, p.z)       # volume du carré dans la nuque
        top = 0.0075 + 0.006 * back + 0.002 * _sstep(1.70, 1.78, p.z)
        off = -0.006 + (top + 0.006) * w
        if p.y < -0.02 and p.z < 1.74 and abs(psi) < 30:
            off = min(off, -0.006)          # le visage reste dégagé sous la frange
        v.co = p + n * off
    return bm


def build(ctx):
    # --- crâne + visage ---
    bm = _head_mesh()
    head = _to_obj("Head", bm.copy())
    bind_rigid(ctx, head, "head")
    finish(ctx, head, "skin", subsurf=0)
    bvh = BVHTree.FromBMesh(bm)

    # --- repères mesurés sur le maillage réel ---
    def sy(x, z):
        y = _surface_y(bvh, x, z)
        return Vector((x, y if y is not None else -0.098, z))
    chin = min((v.co for v in bm.verts), key=lambda c: c.z)
    nose = min((v.co for v in bm.verts if abs(v.co.x) < 0.006 and 1.60 < v.co.z < 1.68), key=lambda c: c.y)
    chin_z = min(v.co.z for v in bm.verts)
    lm = {
        "chin": Vector((0, chin.y, chin_z)),   # point le plus bas du menton
        "nose_tip": Vector(nose),
        "mouth_center": sy(0, 1.585),
        "mouth_corner_L": sy(0.027, 1.585), "mouth_corner_R": sy(-0.027, 1.585),
        "lip_upper": sy(0, 1.5925), "lip_lower": sy(0, 1.5785),
        "eye_L": Vector((0.0375, -0.086, 1.69)), "eye_R": Vector((-0.0375, -0.086, 1.69)),
        "ear_L": Vector((0.101, 0.0, 1.665)), "ear_R": Vector((-0.101, 0.0, 1.665)),
        "jaw_pivot": Vector((0, -0.010, 1.60)),
        "crown": Vector((0, 0.0, max(v.co.z for v in bm.verts))),
    }
    lm["mouth_center"].y = lm["mouth_center"].y
    for s, x in (("L", 1), ("R", -1)):
        b = sy(0.038 * x, 1.728)
        lm[f"brow_{s}"] = Vector((0.038 * x, b.y + 0.0012, 1.728))
    ctx.landmarks = lm
    # --- groupes de lèvres + lipmask (écrits au repos) ---
    hm = head.data
    gu, gl = head.vertex_groups.new(name="lip_upper"), head.vertex_groups.new(name="lip_lower")
    att = hm.attributes.new("lipmask", 'FLOAT', 'POINT')
    for v in hm.vertices:
        c = v.co
        if c.y > -0.04:
            continue
        ax = abs(c.x)
        wx = 1.0 - _sstep(0.026, 0.035, ax)
        wz = _sstep(1.5655, 1.5775, c.z) * (1.0 - _sstep(1.5995, 1.6075, c.z))
        m = wx * wz
        att.data[v.index].value = m
        if m > 0.01:
            (gu if c.z >= 1.5855 else gl).add([v.index], m, 'REPLACE')
    print('[LANDMARKS]', {k: tuple(round(c, 4) for c in v) for k, v in lm.items()})

    # --- fente de bouche : lentille sombre au fond du sillon (label tongue) ---
    mc = sy(0, 1.5855)
    mb = bmesh.new()
    bmesh.ops.create_uvsphere(mb, u_segments=24, v_segments=8, radius=1.0)
    for v in mb.verts:
        v.co = Vector((v.co.x * 0.029, v.co.y * 0.004, v.co.z * 0.0016 * (1 - 0.6 * abs(v.co.x))))
    mo = _to_obj("Mouth_Slit", mb)
    mo.location = Vector((0, mc.y + 0.0045, 1.5855))
    bind_rigid(ctx, mo, "head")
    finish(ctx, mo, "tongue", subsurf=0)

    # --- yeux : globe r 0.018, pôle -Y vers l'avant, origine au centre ---
    for s, x in (("L", 1), ("R", -1)):
        e = bmesh.new()
        bmesh.ops.create_uvsphere(e, u_segments=48, v_segments=32, radius=0.018)
        bmesh.ops.rotate(e, verts=e.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(-math.pi / 2, 3, "X"))
        obj = _to_obj(f"Eye_{s}", e)
        obj.location = lm[f"eye_{s}"]
        bind_rigid(ctx, obj, "head")
        finish(ctx, obj, "eye", subsurf=0)

    # --- sourcils : arqué, origine au centre ---
    for s, x in (("L", 1), ("R", -1)):
        pts = []
        N = 9
        for i in range(N):
            t = i / (N - 1) * 2 - 1                   # -1 (interne) .. 1 (externe) après miroir
            px = x * (0.0225 * t)
            pz = 0.0035 * (1 - t * t) + 0.0028 * t - 0.0006
            pts.append(Vector((px, 0.0, pz)))
        bmb = bmesh.new()
        rings = []
        for i, p in enumerate(pts):
            t = i / (N - 1) * 2 - 1
            wid = 0.0052 * (1 - 0.5 * abs(t) ** 2.2) + 0.0006     # un peu plus épais côté interne
            ring = [bmb.verts.new(p + Vector((0, -math.sin(a) * 0.0030, math.cos(a) * wid)))
                    for a in [2 * math.pi * k / 8 for k in range(8)]]
            rings.append(ring)
        for i in range(N - 1):
            for k in range(8):
                bmb.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k]))
        bmb.faces.new(rings[0][::-1]); bmb.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bmb, faces=bmb.faces)
        obj = _to_obj(f"Brow_{s}", bmb)
        obj.location = lm[f"brow_{s}"]
        bind_rigid(ctx, obj, "head")
        finish(ctx, obj, "hair", subsurf=0)

    # --- oreilles simples (coque aplatie, partiellement dans le crâne) ---
    for s, x in (("L", 1), ("R", -1)):
        e = bmesh.new()
        bmesh.ops.create_uvsphere(e, u_segments=20, v_segments=14, radius=1.0)
        for v in e.verts:
            lobe = 1.0 - 0.25 * max(0.0, -v.co.z)          # plus étroit vers le lobe
            v.co = Vector((x * (0.101 + 0.005 + v.co.x * 0.0075), 0.004 + v.co.y * 0.0145 * lobe, 1.667 + v.co.z * 0.0255))
        obj = _to_obj(f"Ear_{s}", e)
        bind_rigid(ctx, obj, "head")
        finish(ctx, obj, "skin", subsurf=0)

    # --- cheveux : coque + 7 mèches ---
    cap = _to_obj("Hair_Cap", _hair_cap(bm))
    bind_rigid(ctx, cap, "head")
    finish(ctx, cap, "hair", subsurf=0)

    # frange asymétrique : raie côté +X, balayée vers -X
    locks = [
        ("Hair_Lock_F1", [(32, 1.797, 0.004), (22, 1.785, 0.008), (2, 1.765, 0.0105), (-25, 1.746, 0.0115), (-52, 1.722, 0.0105)], 1, 0.020),
        ("Hair_Lock_F2", [(36, 1.795, 0.004), (22, 1.778, 0.008), (0, 1.757, 0.0105), (-22, 1.746, 0.0115), (-40, 1.738, 0.011)], 1, 0.019),
        ("Hair_Lock_F3", [(40, 1.790, 0.004), (34, 1.774, 0.008), (22, 1.760, 0.0115), (8, 1.752, 0.0115)], 1, 0.016),
        ("Hair_Lock_SL", [(100, 1.742, 0.0032), (108, 1.690, 0.0032), (112, 1.630, 0.0032), (116, 1.575, 0.0032)], 1, 0.018),
        ("Hair_Lock_SR", [(100, 1.742, 0.0032), (108, 1.690, 0.0032), (112, 1.630, 0.0032), (116, 1.575, 0.0032)], -1, 0.018),
        ("Hair_Lock_BL", [(145, 1.765, 0.0032), (148, 1.700, 0.0032), (152, 1.630, 0.0032), (156, 1.570, 0.0032)], 1, 0.022),
        ("Hair_Lock_BR", [(145, 1.765, 0.0032), (148, 1.700, 0.0032), (152, 1.630, 0.0032), (156, 1.570, 0.0032)], -1, 0.022),
    ]
    for name, spec, mir, w in locks:
        o = _lock(name, spec, mir, width=w)
        bind_rigid(ctx, o, "head")
        finish(ctx, o, "hair", subsurf=1)
    bm.free()
