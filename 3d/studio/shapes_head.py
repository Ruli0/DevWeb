"""AGENT FORMES 2 (it.3 « Mila anime ») : tête ronde, grands yeux, VRAIE bouche, sourcils, nez, oreilles, cheveux.
Propriétaire unique de ce fichier.
CONTRAT FACIAL :
  - "Head" : mesh dense (~36 000 sommets), visage vers -Y, os "head", étiquette skin. Largeur 0.233, hauteur 0.2495 (H/L 1.07).
    OUVERTURE RÉELLE de bouche dans Head : boucle de lèvres ouverte (lentille 57 mm x 2 mm au repos) prolongée en tube de 4.5 mm.
    Groupes de sommets lip_upper / lip_lower + attribut lipmask conservés.
  - "Mouth_Cavity" (mouth_in), "Teeth_Up", "Teeth_Lo" (teeth), "Tongue" (tongue) : rigides sur "head".
    Teeth_Up / Teeth_Lo / Tongue ont une shape key `tooth_show` pilotée (driver) par Head.jaw_open : dents sup. descendent,
    dents inf. et langue montent (relativement à la mâchoire) quand la bouche s'ouvre ; au repos tout est caché derrière les lèvres.
  - "Eye_L/R" globe r EYE_R = 0.028, "Brow_L/R" (hair), "Ear_L/R" (skin), "Hair_Cap", "Hair_Lock_*" (hair).
  - ctx.landmarks : eye_*, brow_*, mouth_*, lip_*, chin, jaw_pivot, jaw_max_angle (float), ...
  - ctx.jaw_weight(co_monde) -> poids [0,1] de la mâchoire (compatible avec l'ouverture réelle : saut net entre les deux bords
    de la fente, transition large sur les joues). À utiliser par face_expressions pour jaw_open (Head, dents, langue, cavité).
Méthode : grille latitude/longitude à densité variable (0.6 mm à la bouche) remappée par un profil de coupes (superellipses)
puis déformations gaussiennes ; ouverture de bouche = suppression de sommets + projection de la boucle sur une lentille."""
import math
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .common import bind_rigid, finish, _to_obj

ZB, ZT = 1.5505, 1.800          # bas du menton, sommet du crâne  (H = 0.2495)
EYE_R = 0.028
EYE_X, EYE_Z = 0.047, 1.672
EYE_D = 0.0135                  # le centre du globe est EYE_D derrière le plan de peau de l'orbite
ORBIT_Y = -0.1010               # plan de peau autour des yeux
ZM = 1.585                      # centre de la bouche
MOUTH_A, MOUTH_B = 0.0285, 0.0010   # demi-largeur / demi-hauteur au repos de la fente
RIM_DEPTH = 0.0045
JAW_PIVOT = (0.0, -0.060, 1.597)
JAW_MAX = 0.25

# (z, demi-largeur, y avant, y arrière)
KEYS = [
    (1.5505, 0.000, -0.055, -0.055),
    (1.5520, 0.016, -0.060, -0.050),
    (1.5560, 0.036, -0.071, -0.040),
    (1.5620, 0.044, -0.081, -0.020),
    (1.5700, 0.057, -0.089, 0.005),
    (1.5800, 0.070, -0.095, 0.035),
    (1.5950, 0.086, -0.100, 0.066),
    (1.6150, 0.099, -0.1025, 0.089),
    (1.6400, 0.106, -0.1030, 0.103),
    (1.6700, 0.108, -0.1030, 0.108),
    (1.7000, 0.109, -0.1020, 0.108),
    (1.7300, 0.1000, -0.0925, 0.0975),
    (1.7550, 0.0898, -0.0788, 0.0838),
    (1.7750, 0.0700, -0.0611, 0.0661),
    (1.7900, 0.0460, -0.0391, 0.0441),
    (1.7970, 0.0255, -0.0206, 0.0256),
    (1.8000, 0.000, 0.0025, 0.0025),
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


def _sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _nsup(z):
    """Exposant de superellipse : visage plus plat (3.0) entre le menton et le front, crâne rond (2.2) ailleurs."""
    return 2.2 + 0.8 * _sstep(1.585, 1.62, z) * (1.0 - _sstep(1.72, 1.76, z))


def _surf(psi, z, off=0.0):
    """Point sur le crâne de base : psi = azimut depuis l'avant (0 = -Y, +90° = +X), off = écart horizontal."""
    rx, cy, ry = _profile(z)
    n = _nsup(z)
    c, s = math.sin(psi), -math.cos(psi)
    r = (abs(c) ** n + abs(s) ** n) ** (-1.0 / n)
    return Vector(((rx + off) * r * c, cy + (ry + off) * r * s, z))


def _g(dx, dz, sx, sz, n=2.0):
    return math.exp(-((dx / sx) ** 2 + (dz / sz) ** 2) ** (n / 2))


def _sculpt(x, y, z):
    """Déformations faciales. Retourne le nouveau (x, y, z). Symétrique en x."""
    ax = abs(x)
    front = _sstep(-0.005, -0.045, y)          # 1 sur la face, 0 à l'arrière
    if front <= 0:
        return x, y, z
    dy = 0.0                                   # négatif = vers l'avant
    dy -= 0.0035 * _g(ax - 0.045, z - 1.715, 0.034, 0.009)      # arcade
    dy -= 0.0020 * _g(ax, z - 1.745, 0.050, 0.015)              # front
    dy -= 0.0095 * _g(ax - 0.062, z - 1.623, 0.030, 0.022)      # pommettes
    # petit nez : arête, corps, pointe, ailes, narines
    dy -= 0.0040 * _g(ax, z - 1.655, 0.006, 0.017)
    dy -= 0.0085 * _g(ax, z - 1.640, 0.010, 0.012)
    dy -= 0.0110 * _g(ax, z - 1.629, 0.0085, 0.0075)
    dy -= 0.0055 * _g(ax - 0.0115, z - 1.622, 0.0065, 0.0055)
    dy += 0.0040 * _g(ax - 0.0065, z - 1.6155, 0.004, 0.003)
    # bouche : philtrum, lèvres (petites), commissures, creux sous la lèvre, menton court rond
    dy += 0.0015 * _g(ax, z - 1.607, 0.006, 0.007)
    dy -= 0.0060 * _g(ax, z - 1.5925, 0.022, 0.0062)
    dy -= 0.0070 * _g(ax, z - 1.5765, 0.021, 0.0066)
    dy += 0.0040 * _g(ax - 0.0305, z - 1.585, 0.004, 0.005)
    dy += 0.0035 * _g(ax, z - 1.5635, 0.014, 0.0035)
    dy -= 0.0045 * _g(ax, z - 1.5570, 0.014, 0.0075)
    y += dy * front
    # orbites : plan de peau plat autour des yeux -> le globe le traverse en cercle net
    rho = math.hypot(ax - EYE_X, z - EYE_Z)
    wo = 1.0 - _sstep(0.030, 0.048, rho)
    if wo > 0:
        y += (ORBIT_Y - y) * wo * front
    return x, y, z


# --- densité des rangées : 0.6 mm à la bouche, ~1 mm aux yeux, ~1.4 mm ailleurs ---
def _dens(z):
    return 1.0 + 1.7 * math.exp(-((z - ZM) / 0.009) ** 2) + 0.5 * math.exp(-((z - EYE_Z) / 0.030) ** 2)


def _z_table(V):
    n = 6000
    zs = [ZT - (ZT - ZB) * i / n for i in range(n + 1)]
    cum = [0.0]
    for i in range(n):
        cum.append(cum[-1] + _dens(0.5 * (zs[i] + zs[i + 1])))
    tot = cum[-1]
    out = []
    j = 0
    for k in range(V + 1):
        target = tot * k / V
        while j < n - 1 and cum[j + 1] < target:
            j += 1
        seg = cum[j + 1] - cum[j]
        t = (target - cum[j]) / seg if seg > 0 else 0.0
        out.append(zs[j] + (zs[j + 1] - zs[j]) * t)
    out[0], out[-1] = ZT, ZB
    return out


def _head_mesh(U=180, V=200):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=U, v_segments=V, radius=1.0)
    ztab = _z_table(V)
    for v in bm.verts:
        th = math.atan2(v.co.y, v.co.x)
        k = int(round(math.acos(max(-1.0, min(1.0, v.co.z))) / math.pi * V))
        z = ztab[k]
        rx, cy, ry = _profile(z)
        n = _nsup(z)
        c, sn = math.cos(th), math.sin(th)
        r = (abs(c) ** n + abs(sn) ** n) ** (-1.0 / n)
        x, y = rx * r * c, cy + ry * r * sn
        v.co = Vector(_sculpt(x, y, z))
    bm.normal_update()
    return bm


def jaw_weight(co):
    """Poids de mâchoire [0,1] au repos (co monde). Fente : saut net entre bord supérieur (0) et inférieur (1) ;
    sur les joues la transition s'élargit (pas de déchirure) ; s'éteint vers l'arrière et sur les côtés."""
    ax = abs(co.x)
    s = _sstep(0.028, 0.052, ax)
    z_up = ZM + 0.0006 + 0.012 * s
    z_dn = ZM - 0.0006 - 0.022 * s
    wz = _sstep(0.0, 1.0, (z_up - co.z) / (z_up - z_dn))
    lat = 1.0 - _sstep(0.050, 0.095, ax)
    wy = _sstep(0.0, 1.0, (-0.02 - co.y) / 0.03)
    return wz * lat * wy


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


def _torus(name, center, axis, R, r, outward, twist=0.0, nu=28, nv=10):
    """Boucle (tore) d'axe `axis`, avec légère hélice (twist) pour lire comme une mèche enroulée."""
    axis = axis.normalized()
    u = outward.normalized()
    u = (u - axis * u.dot(axis)).normalized()
    w = axis.cross(u)
    bm = bmesh.new()
    rings = []
    for i in range(nu):
        th = 2 * math.pi * i / nu
        cdir = u * math.cos(th) + w * math.sin(th)
        cc = center + cdir * R + axis * (twist * r * math.sin(th))
        ring = []
        for k in range(nv):
            ph = 2 * math.pi * k / nv + th * 2
            ring.append(bm.verts.new(cc + cdir * (math.cos(ph) * r) + axis * (math.sin(ph) * r * 0.9)))
        rings.append(ring)
    for i in range(nu):
        a, b = rings[i], rings[(i + 1) % nu]
        for k in range(nv):
            bm.faces.new((a[k], a[(k + 1) % nv], b[(k + 1) % nv], b[k]))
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
HAIRLINE = [(0, 1.756), (30, 1.752), (55, 1.742), (78, 1.730), (88, 1.714), (97, 1.706), (104, 1.704), (112, 1.690), (122, 1.640), (135, 1.600),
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
        side = _sstep(35, 85, abs(psi)) * _sstep(1.70, 1.74, p.z) * (1.0 - _sstep(1.775, 1.80, p.z))
        top = 0.0035 + 0.004 * back + 0.002 * _sstep(1.70, 1.78, p.z) + 0.008 * side
        off = -0.006 + (top + 0.006) * w
        if p.y < -0.02 and p.z < 1.74 and abs(psi) < 30:
            off = min(off, -0.006)          # le visage reste dégagé sous la frange
        v.co = p + n * off
    return bm


def _open_mouth(bm):
    """Vraie ouverture : supprime une bande de rangées de sommets, projette la boucle sur la lentille de repos
    (57 x 2 mm, bouts soudés en pointe), puis la prolonge en tube de RIM_DEPTH vers l'arrière (parois des lèvres)."""
    dele = [v for v in bm.verts if v.co.y < -0.05 and abs(v.co.x) < 0.0292 and abs(v.co.z - ZM) < 0.0017]
    bmesh.ops.delete(bm, geom=dele, context='VERTS')
    bm.edges.ensure_lookup_table()
    bedges = [e for e in bm.edges if e.is_boundary]
    bverts = {v for e in bedges for v in e.verts}
    caps = {1: [], -1: []}
    for v in bverts:
        u = v.co.x / MOUTH_A
        if abs(u) >= 0.92:
            v.co.x, v.co.z = math.copysign(MOUTH_A, u), ZM
            caps[1 if u > 0 else -1].append(v)
        else:
            dz = v.co.z - ZM
            v.co.z = ZM + math.copysign(MOUTH_B * math.sqrt(1.0 - u * u), dz if dz != 0 else 1.0)
    bmesh.ops.remove_doubles(bm, verts=caps[1] + caps[-1], dist=1e-4)
    bm.edges.ensure_lookup_table()
    bedges = [e for e in bm.edges if e.is_boundary]
    res = bmesh.ops.extrude_edge_only(bm, edges=bedges)
    nv = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv:
        v.co.y += RIM_DEPTH
        v.co.z = ZM + (v.co.z - ZM) * 0.5
        v.co.x *= 0.985
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return len(bverts)


def _plate(name, half_w, n, yfront, zbot, ztop, thick):
    """Plaque courbe fermée (rangée de dents) : x -half_w..half_w, face avant yfront(x), épaisseur thick vers +Y."""
    bm = bmesh.new()
    cols = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        x = half_w * t
        yf, zb, zt = yfront(x), zbot(t), ztop(t)
        cols.append([bm.verts.new((x, yf, zb)), bm.verts.new((x, yf, zt)),
                     bm.verts.new((x, yf + thick, zt)), bm.verts.new((x, yf + thick, zb))])
    for i in range(n):
        a, b = cols[i], cols[i + 1]
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(cols[0][::-1])
    bm.faces.new(cols[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _to_obj(name, bm)


def _tooth_key(obj, dz, head):
    """Shape key `tooth_show` : décalage vertical dz à 1.0, piloté par Head.jaw_open (driver SINGLE_PROP)."""
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    k = obj.shape_key_add(name="tooth_show", from_mix=False)
    for i, v in enumerate(obj.data.vertices):
        k.data[i].co = v.co + Vector((0, 0, dz))
    fc = k.driver_add("value")
    d = fc.driver
    d.type = "SUM"
    var = d.variables.new()
    var.name = "j"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "KEY"
    var.targets[0].id = head.data.shape_keys
    var.targets[0].data_path = 'key_blocks["jaw_open"].value'


import random as _random


def _cr(ctrl, per=6):
    """Catmull-Rom : points de contrôle -> polyligne lissée."""
    pts = []
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)]
        for k in range(per):
            t = k / per
            pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    pts.append(ctrl[-1])
    return pts


def _add_strand(bm, pts, radius, sides=6, squash=1.0, up=Vector((0, 0, 1))):
    """Tube effilé le long de pts ; radius = float ou f(t) ; repère à transport parallèle ; bouts fermés en pointe."""
    n = len(pts)
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = up if abs(tans[0].dot(up)) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - tans[0] * ref.dot(tans[0])).normalized()
    rings = []
    for i, p in enumerate(pts):
        t = i / (n - 1)
        nrm = (nrm - tans[i] * nrm.dot(tans[i]))
        nrm = nrm.normalized() if nrm.length > 1e-6 else Vector((1, 0, 0))
        bn = tans[i].cross(nrm)
        r = radius(t) if callable(radius) else radius
        ring = [bm.verts.new(p + nrm * math.cos(2 * math.pi * k / sides) * r * squash + bn * math.sin(2 * math.pi * k / sides) * r)
                for k in range(sides)]
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def _taper(r0, peak=0.35, tip0=0.08, tip1=0.04):
    """Profil de rayon : pointe fine au départ, ventre, pointe fine à l'arrivée."""
    def f(t):
        a = _sstep(0.0, peak, t) * (1 - tip0) + tip0
        b = 1.0 - _sstep(0.55, 1.0, t) * (1 - tip1)
        return r0 * a * b
    return f


BUN_C = Vector((0.0, 0.050, 1.815))


def _scalp_strands(rng):
    """Mèches couchées sur le crâne : du bord d'implantation vers le chignon (2 couches décalées)."""
    bm = bmesh.new()
    for layer in range(2):
        step = 6.0
        a = -118.0 + (step / 2) * layer
        while a <= 118.0:
            psi = a + rng.uniform(-1.5, 1.5)
            z0 = _hairline_z(psi) + rng.uniform(-0.006, 0.008) + 0.004 + (0.006 if abs(psi) < 14 else 0.0) - 0.004 * math.sin(math.radians(min(abs(psi), 90)) * 2) 
            if abs(psi) > 120:
                z0 = max(z0, 1.60)
            end = BUN_C + Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.012, 0.012), -0.004 + rng.uniform(0, 0.01)))
            ctrl = []
            N = 7
            ph = rng.uniform(0, 6.28)
            for i in range(N):
                t = i / (N - 1)
                z = z0 + (1.800 - z0) * (t ** 0.9) * 0.97
                # azimut : les mèches glissent légèrement vers l'arrière en montant
                ps = psi * (1.0 - 0.08 * t) + math.copysign(18.0, psi if psi else 1) * t * (1.6 if abs(psi) < 60 else 0.1)
                off = (0.0035 + 0.0045 * layer + 0.0012 * math.sin(ph + t * 9) + 0.010 * _sstep(40, 88, abs(ps)) * _sstep(1.64, 1.70, z) * (1 - _sstep(1.77, 1.80, z)) + 0.004 * _sstep(1.74, 1.79, z))
                p = _surf(math.radians(ps), z, off)
                w = _sstep(0.62, 1.0, t)
                ctrl.append(p * (1 - w) + end * w if w > 0 else p)
            r0 = rng.uniform(0.0050, 0.0068) * (1.0 + 0.25 * layer)
            _add_strand(bm, _cr(ctrl, 4), _taper(r0, 0.2, 0.25, 0.06), sides=6, squash=0.8, up=Vector((0, 1, 0)))
            a += step
    return bm


def _fringe(rng):
    """Frange légère : mèches partant de la raie, retombant sur les tempes (restent au-dessus des sourcils)."""
    bm = bmesh.new()
    for s in (1, -1):
        for j in range(5):
            psi0 = s * (4.0 + 5.0 * j)
            ctrl = []
            for i, t in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
                ps = psi0 + s * (62.0 - 4 * j) * (t ** 1.2)
                z = 1.782 - (0.052 + 0.006 * j) * (t ** 1.5) + rng.uniform(-0.001, 0.001)
                ctrl.append(_surf(math.radians(ps), z, 0.0045 + 0.0012 * j + 0.003 * math.sin(math.pi * t)))
            _add_strand(bm, _cr(ctrl, 5), _taper(0.0050 - 0.0003 * j, 0.25, 0.1, 0.05), sides=6, squash=0.75, up=Vector((0, 1, 0)))
    return bm


def _bun_loops(rng):
    """Chignon : 12 boucles/spirales de tailles différentes autour de BUN_C + noyau."""
    bm = bmesh.new()
    specs = [  # (azimut deg, élévation deg, rayon de boucle, rayon du tube, tours)
        (0, 85, 0.020, 0.0105, 1.25), (35, 60, 0.017, 0.0090, 1.1), (-40, 55, 0.019, 0.0095, 1.2),
        (80, 35, 0.015, 0.0085, 1.0), (-85, 30, 0.016, 0.0088, 1.15), (130, 55, 0.014, 0.0080, 1.0),
        (-135, 50, 0.017, 0.0090, 1.2), (180, 30, 0.015, 0.0085, 1.1), (20, 15, 0.012, 0.0072, 1.0),
        (-20, 20, 0.013, 0.0075, 1.1), (110, 10, 0.011, 0.0068, 1.0), (-110, 8, 0.012, 0.0070, 1.0),
        (155, 75, 0.011, 0.0070, 1.0), (-160, 70, 0.010, 0.0065, 1.0)]
    for az, el, R, r, turns in specs:
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))     # direction radiale
        c = BUN_C + Vector((d.x * 0.034, d.y * 0.030, d.z * 0.026))
        u = d.cross(Vector((0, 0, 1)))
        if u.length < 0.2:
            u = Vector((1, 0, 0))
        u.normalize()
        w = d.cross(u)
        ctrl = []
        M = 16
        for i in range(M + 1):
            t = i / M
            th = 2 * math.pi * turns * t
            rr = R * (1.0 - 0.28 * t)
            ctrl.append(c + u * math.cos(th) * rr + w * math.sin(th) * rr + d * (0.006 * math.sin(th * 0.5) + 0.010 * t))
        _add_strand(bm, _cr(ctrl, 2), _taper(r, 0.15, 0.55, 0.45), sides=7)
    return bm


def _ringlet(name, mir, a0, z0, length, hr, r, turns, drift):
    """Mèche libre bouclée en tire-bouchon, devant l'oreille ; part du crâne et descend."""
    ctrl = []
    M = 28
    base = []
    for i in range(M + 1):
        t = i / M
        z = z0 - length * t
        ps = a0 + drift * t
        base.append(_surf(math.radians(ps * mir), z, 0.008 + 0.002 * t))
    for i in range(M + 1):
        t = i / M
        th = 2 * math.pi * turns * t
        tan = (base[min(i + 1, M)] - base[max(i - 1, 0)]).normalized()
        out = Vector((base[i].x, base[i].y - 0.003, 0)).normalized() if True else tan
        nrm = out
        bn = tan.cross(nrm).normalized()
        amp = hr * _sstep(0.0, 0.18, t) * (1.0 - 0.35 * t)
        ctrl.append(base[i] + nrm * math.cos(th) * amp + bn * math.sin(th) * amp)
    bm = bmesh.new()
    _add_strand(bm, _cr(ctrl, 2), _taper(r, 0.12, 0.6, 0.12), sides=7)
    return _to_obj(name, bm)


def _ear(name, s, hw):
    """Oreille : disque polaire avec hélix en bourrelet, conque creuse, lobe ; solidifié + subsurf."""
    bm = bmesh.new()
    NR, NS = 9, 26
    cx, cy, cz = s * (hw - 0.001), 0.004, 1.664
    A, B = 0.0185, 0.0310
    grid = [[None] * NS for _ in range(NR + 1)]
    center = bm.verts.new((0, 0, 0))
    for ri in range(1, NR + 1):
        rr = ri / NR
        for k in range(NS):
            th = 2 * math.pi * k / NS
            ca, sa = math.cos(th), math.sin(th)
            # contour : ovale plus étroit en bas (lobe) ; bord supérieur légèrement incliné vers l'arrière
            ey = A * (1.0 - 0.18 * max(0.0, -sa)) * ca
            ez = B * sa
            y = cy + ey * rr + 0.0015 * rr * sa
            z = cz + ez * rr
            hgt = (0.0065 * math.exp(-((rr - 0.9) / 0.13) ** 2)            # hélix
                   - 0.0058 * math.exp(-((rr - 0.30) / 0.22) ** 2)           # conque
                   + 0.0035 * math.exp(-((rr - 0.58) / 0.12) ** 2) * (0.5 + 0.5 * sa)  # anti-hélix
                   + 0.0012 * (1 - rr))
            if sa < -0.6:
                hgt *= 0.45                                                     # lobe plus plat
            grid[ri][k] = bm.verts.new((cx + s * hgt + s * 0.0045 * sa * rr + s * 0.013 * (0.5 + 0.5 * ca * rr) ** 1.5, y, z))
    center.co = Vector((cx + s * (-0.0030 + 0.0012), cy, cz))
    for ri in range(1, NR):
        for k in range(NS):
            bm.faces.new((grid[ri][k], grid[ri][(k + 1) % NS], grid[ri + 1][(k + 1) % NS], grid[ri + 1][k]))
    for k in range(NS):
        bm.faces.new((center, grid[1][(k + 1) % NS], grid[1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if s < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    # renverse pour que la normale regarde vers l'extérieur (+x*s)
    bm.normal_update()
    nx = sum(f.normal.x * s for f in bm.faces) / len(bm.faces)
    if nx < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    return _to_obj(name, bm)


def build(ctx):
    # --- crâne + visage (bm = peau SANS trou : sert au BVH et aux cheveux ; hm = Head avec bouche ouverte) ---
    bm = _head_mesh()
    bvh = BVHTree.FromBMesh(bm)
    hm = bm.copy()
    nb = _open_mouth(hm)
    head = _to_obj("Head", hm)
    bind_rigid(ctx, head, "head")
    head.shape_key_add(name="Basis")           # face_expressions ajoute ses clés ; Basis permet aux drivers dents/langue
    finish(ctx, head, "skin", subsurf=0)
    print('[HEAD] verts', len(head.data.vertices), 'mouth loop verts', nb)

    # --- repères mesurés sur le maillage réel ---
    def sy(x, z):
        y = _surface_y(bvh, x, z)
        return Vector((x, y if y is not None else -0.100, z))
    chin_z = min(v.co.z for v in bm.verts)
    nose = min((v.co for v in bm.verts if abs(v.co.x) < 0.006 and 1.60 < v.co.z < 1.68), key=lambda c: c.y)
    hw = _profile(1.667)[0]
    lm = {
        "chin": Vector((0, sy(0, chin_z + 0.003).y, chin_z)),
        "nose_tip": Vector(nose),
        "mouth_center": sy(0, ZM),
        "mouth_corner_L": sy(MOUTH_A, ZM), "mouth_corner_R": sy(-MOUTH_A, ZM),
        "lip_upper": sy(0, ZM + 0.0075), "lip_lower": sy(0, ZM - 0.0075),
        "eye_L": Vector((EYE_X, ORBIT_Y + EYE_D, EYE_Z)), "eye_R": Vector((-EYE_X, ORBIT_Y + EYE_D, EYE_Z)),
        "ear_L": Vector((hw + 0.0045, 0.0, 1.665)), "ear_R": Vector((-hw - 0.0045, 0.0, 1.665)),
        "jaw_pivot": Vector(JAW_PIVOT),
        "jaw_max_angle": JAW_MAX,
        "crown": Vector((0, 0.0, max(v.co.z for v in bm.verts))),
    }
    for s, x in (("L", 1), ("R", -1)):
        b = sy(EYE_X * x, 1.708)
        lm[f"brow_{s}"] = Vector((EYE_X * x, b.y + 0.0012, 1.708))
    ctx.landmarks = lm
    ctx.jaw_weight = jaw_weight
    # --- groupes de lèvres + lipmask (écrits au repos) ---
    hmesh = head.data
    gu, gl = head.vertex_groups.new(name="lip_upper"), head.vertex_groups.new(name="lip_lower")
    att = hmesh.attributes.new("lipmask", 'FLOAT', 'POINT')
    for v in hmesh.vertices:
        c = v.co
        if c.y > -0.04:
            continue
        ax = abs(c.x)
        rr = math.hypot(ax / 0.031, (c.z - ZM) / 0.0095)        # lèvres : ellipse autour de la bouche (pas un rectangle)
        m = 1.0 - _sstep(0.55, 1.0, rr)
        att.data[v.index].value = m
        if m > 0.01:
            (gu if c.z >= ZM else gl).add([v.index], m, 'REPLACE')
    print('[LANDMARKS]', {k: (tuple(round(c, 4) for c in v) if hasattr(v, '__len__') else v) for k, v in lm.items()})

    # --- intérieur de bouche : cavité sombre, dents, langue (rigides sur head) ---
    yl0 = sy(0, ZM).y
    yl = lambda x: sy(max(-0.05, min(0.05, x)), ZM).y
    cav = bmesh.new()
    bmesh.ops.create_uvsphere(cav, u_segments=48, v_segments=32, radius=1.0)
    cy_front = yl0 + 0.014
    for v in cav.verts:
        v.co = Vector((v.co.x * 0.040, cy_front + 0.020 + v.co.y * 0.020, ZM - 0.003 + v.co.z * 0.017))
    co = _to_obj("Mouth_Cavity", cav)
    bind_rigid(ctx, co, "head")
    finish(ctx, co, "mouth_in", subsurf=0)

    tu = _plate("Teeth_Up", 0.0205, 14, lambda x: yl(x) + 0.0062,
                lambda t: ZM + 0.0030 - 0.0005 * (1 - t * t), lambda t: ZM + 0.0100, 0.003)
    bind_rigid(ctx, tu, "head")
    finish(ctx, tu, "teeth", subsurf=0)
    tl = _plate("Teeth_Lo", 0.0195, 14, lambda x: yl(x) + 0.0095,
                lambda t: ZM - 0.0095, lambda t: ZM - 0.0035 - 0.0003 * t * t, 0.003)
    bind_rigid(ctx, tl, "head")
    finish(ctx, tl, "teeth", subsurf=0)

    tg = bmesh.new()
    bmesh.ops.create_uvsphere(tg, u_segments=24, v_segments=12, radius=1.0)
    for v in tg.verts:
        v.co = Vector((v.co.x * 0.0165, yl0 + 0.0247 + v.co.y * 0.0115, ZM - 0.0095 + v.co.z * 0.0050))
    tgo = _to_obj("Tongue", tg)
    bind_rigid(ctx, tgo, "head")
    finish(ctx, tgo, "tongue", subsurf=0)
    _tooth_key(tu, -0.0050, head)
    _tooth_key(tl, +0.0040, head)
    _tooth_key(tgo, +0.0110, head)

    # --- yeux : globe r EYE_R, pôle -Y vers l'avant, origine au centre ---
    for s, x in (("L", 1), ("R", -1)):
        e = bmesh.new()
        bmesh.ops.create_uvsphere(e, u_segments=64, v_segments=40, radius=EYE_R)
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
            t = i / (N - 1) * 2 - 1
            px = x * (0.0265 * t)
            pz = 0.0050 * (1 - (t + 0.25) ** 2 / 1.56) - 0.0016 * t + 0.0020
            pts.append(Vector((px, 0.0, pz)))
        bmb = bmesh.new()
        rings = []
        for i, p in enumerate(pts):
            t = i / (N - 1) * 2 - 1
            wid = 0.0066 * (1 - 0.55 * abs(t) ** 2.0) + 0.0007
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

    # --- vraies oreilles ---
    for s_, x in (("L", 1), ("R", -1)):
        obj = _ear(f"Ear_{s_}", x, hw)
        sol = obj.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = 0.0035
        sol.offset = -1.0
        bind_rigid(ctx, obj, "head")
        finish(ctx, obj, "skin", subsurf=1)

    rng = _random.Random(7)
    # --- cheveux : sous-coque fine + mèches couchées + frange + chignon bouclé + mèches libres bouclées ---
    cap = _to_obj("Hair_Cap", _hair_cap(bm))
    bind_rigid(ctx, cap, "head")
    finish(ctx, cap, "hair", subsurf=0)
    for nm, b, lab in (("Hair_Strands", _scalp_strands(rng), "hair"), ("Hair_Fringe", _fringe(rng), "hair"),
                       ("Hair_Bun_Loops", _bun_loops(rng), "hair_bun")):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
        o = _to_obj(nm, b)
        bind_rigid(ctx, o, "head")
        finish(ctx, o, lab, subsurf=0)
    bun = bmesh.new()
    bmesh.ops.create_uvsphere(bun, u_segments=32, v_segments=20, radius=1.0)
    for v in bun.verts:
        v.co = Vector((BUN_C.x + v.co.x * 0.046, BUN_C.y + v.co.y * 0.044, BUN_C.z - 0.004 + v.co.z * 0.028))
    bo = _to_obj("Hair_Bun", bun)
    bind_rigid(ctx, bo, "head")
    finish(ctx, bo, "hair_bun", subsurf=1)

    for name, mir, a0, z0, ln, hr, r, turns, drift in (
            ("Hair_Lock_L0", 1, 58.0, 1.705, 0.135, 0.0095, 0.0068, 3.5, 3.0),
            ("Hair_Lock_L1", 1, 67.0, 1.690, 0.105, 0.0080, 0.0058, 3.0, 4.0),
            ("Hair_Lock_R0", -1, 58.0, 1.705, 0.135, 0.0095, 0.0068, 3.5, 3.0),
            ("Hair_Lock_R1", -1, 67.0, 1.690, 0.105, 0.0080, 0.0058, 3.0, 4.0)):
        o = _ringlet(name, mir, a0, z0, ln, hr, r, turns, drift)
        bind_rigid(ctx, o, "head")
        finish(ctx, o, "hair", subsurf=0)
    ctx.landmarks["neck_top"] = Vector((0, 0.012, 1.556))
    ctx.landmarks["head_top"] = Vector((0, 0.0, 1.80))
    ctx.landmarks["cheek_L"] = Vector((0.082, -0.099, 1.612))
    ctx.landmarks["cheek_R"] = Vector((-0.082, -0.099, 1.612))
    bm.free()
