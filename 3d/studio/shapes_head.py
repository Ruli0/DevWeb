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
    (1.5620, 0.050, -0.081, -0.020),
    (1.5700, 0.066, -0.089, 0.005),
    (1.5800, 0.082, -0.095, 0.035),
    (1.5950, 0.099, -0.100, 0.066),
    (1.6150, 0.110, -0.1025, 0.089),
    (1.6400, 0.1150, -0.1030, 0.103),
    (1.6700, 0.1160, -0.1030, 0.108),
    (1.7000, 0.1165, -0.1020, 0.108),
    (1.7300, 0.1050, -0.0925, 0.0975),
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
    dy -= 0.0070 * _g(ax - 0.066, z - 1.623, 0.030, 0.022)      # pommettes
    # petit nez : arête, corps, pointe, ailes, narines
    dy -= 0.0040 * _g(ax, z - 1.655, 0.006, 0.017)
    dy -= 0.0055 * _g(ax, z - 1.640, 0.010, 0.012)
    dy -= 0.0070 * _g(ax, z - 1.629, 0.0085, 0.0075)
    dy -= 0.0035 * _g(ax - 0.0115, z - 1.622, 0.0065, 0.0055)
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
HAIRLINE = [(0, 1.738), (30, 1.736), (55, 1.726), (78, 1.716), (88, 1.706), (97, 1.690), (106, 1.600), (125, 1.565),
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
        top = 0.0095 + 0.006 * back + 0.003 * _sstep(1.70, 1.78, p.z) + 0.016 * side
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
            pz = 0.0035 * (1 - t * t) + 0.0028 * t - 0.0006
            pts.append(Vector((px, 0.0, pz)))
        bmb = bmesh.new()
        rings = []
        for i, p in enumerate(pts):
            t = i / (N - 1) * 2 - 1
            wid = 0.0058 * (1 - 0.5 * abs(t) ** 2.2) + 0.0006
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

    # --- oreilles simples ---
    for s, x in (("L", 1), ("R", -1)):
        e = bmesh.new()
        bmesh.ops.create_uvsphere(e, u_segments=20, v_segments=14, radius=1.0)
        for v in e.verts:
            lobe = 1.0 - 0.25 * max(0.0, -v.co.z)
            v.co = Vector((x * (hw + 0.0045 + 0.0035 + v.co.x * 0.0075), 0.004 + v.co.y * 0.0145 * lobe, 1.667 + v.co.z * 0.0255))
        obj = _to_obj(f"Ear_{s}", e)
        bind_rigid(ctx, obj, "head")
        finish(ctx, obj, "skin", subsurf=0)

    # --- cheveux : coque + 7 mèches ---
    cap = _to_obj("Hair_Cap", _hair_cap(bm))
    bind_rigid(ctx, cap, "head")
    finish(ctx, cap, "hair", subsurf=0)

    # --- chignon, boucles, mèches (tout rigide sur head) ---
    bun = bmesh.new()
    bmesh.ops.create_uvsphere(bun, u_segments=40, v_segments=24, radius=1.0)
    for v in bun.verts:
        v.co = Vector((v.co.x * 0.056, 0.052 + v.co.y * 0.056, 1.806 + v.co.z * 0.036))
    bo = _to_obj("Hair_Bun", bun)
    bind_rigid(ctx, bo, "head")
    finish(ctx, bo, "hair_bun", subsurf=1)

    curl_spec = [(38, 1.778, 1), (-38, 1.778, 1), (72, 1.762, 1), (-72, 1.762, 1),
                 (104, 1.775, 1), (-104, 1.775, 1), (140, 1.790, 1), (-140, 1.790, 1)]
    for n, (a, z, _) in enumerate(curl_spec):
        c = _surf(math.radians(a), z, 0.034)
        rx, cy, ry = _profile(z)
        outward = (c - Vector((0, cy, z))).normalized()
        outward.z = 0.25
        outward.normalize()
        tang = outward.cross(Vector((0, 0, 1))).normalized()
        o = _torus(f"Hair_Curl_{n:02d}", c, tang, 0.021, 0.0145 if n < 6 else 0.014, outward, twist=(n % 2) * 0.5)
        bind_rigid(ctx, o, "head")
        finish(ctx, o, "hair_bun", subsurf=0)

    # mèches libres en S devant les oreilles (deux par côté), finissent au-dessus du col
    locks = [("Hair_Lock_L0", 1, 66.0, 0), ("Hair_Lock_L1", 1, 73.0, 1), ("Hair_Lock_R0", -1, 66.0, 0), ("Hair_Lock_R1", -1, 73.0, 1)]
    for name, mir, a0, k in locks:
        zs = [1.700, 1.672, 1.645, 1.618, 1.592]
        ctrl = []
        for i, z in enumerate(zs):
            ps = a0 + (5.0 if i % 2 else -3.0) * (1 if k == 0 else -1) + i * 1.2
            ctrl.append(_surf(math.radians(ps * mir), z, 0.007 + 0.003 * k))
        pts = []
        for i in range(len(ctrl) - 1):
            p0, p1, p2, p3 = ctrl[max(i - 1, 0)], ctrl[i], ctrl[i + 1], ctrl[min(i + 2, len(ctrl) - 1)]
            for q in range(5):
                t = q / 5
                pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        pts.append(ctrl[-1])
        o = _tube(name, pts, 0.0085 - 0.0008 * k, 0.0075 - 0.0008 * k)
        bind_rigid(ctx, o, "head")
        finish(ctx, o, "hair", subsurf=1)
    ctx.landmarks["neck_top"] = Vector((0, 0.012, 1.556))
    ctx.landmarks["head_top"] = Vector((0, 0.0, 1.80))
    ctx.landmarks["cheek_L"] = Vector((0.082, -0.099, 1.612))
    ctx.landmarks["cheek_R"] = Vector((-0.082, -0.099, 1.612))
    bm.free()
