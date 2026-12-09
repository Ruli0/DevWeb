"""RENDU 1 : matériaux peau / oeil / cheveux / dents / langue. Propriétaire unique de ce fichier.
apply(ctx) assigne un matériau à chaque objet de ctx.meshes dont obj['mat'] ∈ {skin, eye, hair, teeth, tongue}.
Peau : Principled + SSS (Burley si dispo), teinte variable, rougeur joues/nez/oreilles (Head), micro-bump doux, huile T-zone.
Oeil : coordonnées d'objet centrées, pôle avant = -Y, iris radial, pupille, limbe, cornée (coat) brillante.
Cheveux : Principled doux (pas d'anisotropie) avec variation par mèche (Object Info random)."""
import math
import bpy
from mathutils import Vector

SKIN = (0.52, 0.225, 0.115)     # #C98B66 en linéaire approx
HAIR = (0.069, 0.023, 0.013)     # #4A2A1E
IRIS = (0.254, 0.102, 0.024)     # #8A5A2B
COLORS = {"skin": SKIN + (1,), "eye": (0.9, 0.9, 0.9, 1), "hair": HAIR + (1,),
          "teeth": (0.85, 0.80, 0.70, 1), "tongue": (0.55, 0.18, 0.18, 1)}


def _set(node, names, value):
    """Affecte la première entrée existante parmi `names` (noms variables selon versions)."""
    if isinstance(names, str):
        names = (names,)
    for n in names:
        if n in node.inputs:
            try:
                node.inputs[n].default_value = value
            except Exception:
                pass
            return True
    return False


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'BSDF_PRINCIPLED' and n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    b = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
    return m, nt, b


def _n(nt, typ, x=0, y=0, **kw):
    n = nt.nodes.new(typ)
    n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _lnk(nt, a, ia, b, ib):
    try:
        nt.links.new(a.outputs[ia], b.inputs[ib])
    except Exception:
        pass


def _simple(name, color, rough, sss=0.0):
    m, nt, b = _new(name)
    _set(b, "Base Color", color)
    _set(b, "Roughness", rough)
    if sss:
        _set(b, ("Subsurface Weight", "Subsurface"), sss)
        _set(b, "Subsurface Radius", (0.3, 0.1, 0.05))
    return m


def _skin(name, blush=None):
    """blush : liste de (Vector coord objet, rayon, force) ou None."""
    m, nt, b = _new(name)
    texco = _n(nt, "ShaderNodeTexCoord", -1400, 0)
    # variation de teinte lente
    noise = _n(nt, "ShaderNodeTexNoise", -1200, 200)
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 2.0
    _lnk(nt, texco, "Object", noise, "Vector")
    tint = _n(nt, "ShaderNodeMix", -1000, 200, data_type='RGBA')
    tint.inputs[6].default_value = SKIN + (1,)
    tint.inputs[7].default_value = (0.50, 0.21, 0.11, 1)
    _lnk(nt, noise, "Fac", tint, 0)
    tint.inputs[0].default_value = 0.0
    _lnk(nt, noise, "Fac", tint, "Factor")
    # facteur de rougeur
    base_out = tint
    base_sock = 2
    if blush:
        acc = None
        for i, (c, r, s) in enumerate(blush):
            d = _n(nt, "ShaderNodeVectorMath", -1300, -200 - 150 * i, operation='DISTANCE')
            d.inputs[1].default_value = c
            _lnk(nt, texco, "Object", d, 0)
            ramp = _n(nt, "ShaderNodeMapRange", -1100, -200 - 150 * i, clamp=True)
            ramp.inputs["From Min"].default_value = 0.0
            ramp.inputs["From Max"].default_value = r
            ramp.inputs["To Min"].default_value = s
            ramp.inputs["To Max"].default_value = 0.0
            _lnk(nt, d, "Value", ramp, "Value")
            if acc is None:
                acc = ramp
                acc_sock = "Result"
            else:
                mx = _n(nt, "ShaderNodeMath", -900, -200 - 150 * i, operation='MAXIMUM')
                _lnk(nt, acc, acc_sock, mx, 0)
                _lnk(nt, ramp, "Result", mx, 1)
                acc, acc_sock = mx, "Value"
        flush = _n(nt, "ShaderNodeMix", -700, 100, data_type='RGBA')
        _lnk(nt, tint, 2, flush, 6)
        flush.inputs[7].default_value = (0.72, 0.20, 0.15, 1)
        _lnk(nt, acc, acc_sock, flush, "Factor")
        base_out = flush
    _lnk(nt, base_out, 2, b, "Base Color")
    _set(b, ("Subsurface Weight", "Subsurface"), 0.35)
    _set(b, "Subsurface Radius", (0.55, 0.18, 0.09))
    _set(b, "Subsurface Scale", 0.012)
    try:
        b.subsurface_method = 'BURLEY'
    except Exception:
        pass
    _set(b, "Roughness", 0.5)
    _set(b, ("Specular IOR Level", "Specular"), 0.45)
    _set(b, ("Coat Weight", "Clearcoat"), 0.08)
    _set(b, ("Coat Roughness", "Clearcoat Roughness"), 0.35)
    # micro-bump doux (échelle moyenne, pas de haute fréquence)
    bn = _n(nt, "ShaderNodeTexNoise", -900, -600)
    bn.inputs["Scale"].default_value = 250.0
    bn.inputs["Detail"].default_value = 1.0
    _lnk(nt, texco, "Object", bn, "Vector")
    bump = _n(nt, "ShaderNodeBump", -600, -600)
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.0005
    _lnk(nt, bn, "Fac", bump, "Height")
    _lnk(nt, bump, "Normal", b, "Normal")
    return m


def _eye(name):
    """Oeil procédural : d = distance à l'axe de regard (-Y) en coordonnées objet (origine au centre du globe).
    Rampe normalisée [0,1] -> pupille / iris / limbe / sclère. Pôle arrière -> sclère."""
    m, nt, b = _new(name)
    texco = _n(nt, "ShaderNodeTexCoord", -1600, 0)
    sep = _n(nt, "ShaderNodeSeparateXYZ", -1400, 0)
    # coordonnées Generated (bbox du globe -> [0,1]) : indépendantes de l'échelle/parent (Object coords étaient
    # faux dans la scène complète : d > 12 mm partout -> oeil tout blanc). Recentré puis * diamètre = mètres locaux.
    gc = _n(nt, "ShaderNodeVectorMath", -1550, 0, operation='SUBTRACT')
    gc.inputs[1].default_value = (0.5, 0.5, 0.5)
    _lnk(nt, texco, "Generated", gc, 0)
    gs = _n(nt, "ShaderNodeVectorMath", -1480, 0, operation='SCALE')
    gs.inputs["Scale"].default_value = 0.036
    _lnk(nt, gc, 0, gs, 0)
    _lnk(nt, gs, 0, sep, "Vector")
    sx = _n(nt, "ShaderNodeMath", -1200, 100, operation='MULTIPLY')
    _lnk(nt, sep, "X", sx, 0); _lnk(nt, sep, "X", sx, 1)
    sz = _n(nt, "ShaderNodeMath", -1200, -100, operation='MULTIPLY')
    _lnk(nt, sep, "Z", sz, 0); _lnk(nt, sep, "Z", sz, 1)
    s2 = _n(nt, "ShaderNodeMath", -1000, 0, operation='ADD')
    _lnk(nt, sx, 0, s2, 0); _lnk(nt, sz, 0, s2, 1)
    d0 = _n(nt, "ShaderNodeMath", -850, 0, operation='SQRT')
    _lnk(nt, s2, 0, d0, 0)
    # arrière (y > 0) : +1 m -> sclère
    back = _n(nt, "ShaderNodeMath", -850, -150, operation='GREATER_THAN')
    _lnk(nt, sep, "Y", back, 0)
    back.inputs[1].default_value = 0.0
    d = _n(nt, "ShaderNodeMath", -650, 0, operation='ADD')
    _lnk(nt, d0, 0, d, 0); _lnk(nt, back, 0, d, 1)
    RMAX = 0.0120
    mr = _n(nt, "ShaderNodeMapRange", -500, 100, clamp=True)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = RMAX
    _lnk(nt, d, 0, mr, "Value")
    cr = _n(nt, "ShaderNodeValToRGB", -300, 100)
    cr.color_ramp.interpolation = 'LINEAR'
    # (rayon en m, couleur linéaire) ; iris r 0.0085, pupille r 0.0036, limbe sombre fin
    stops = [(0.0000, (0.002, 0.002, 0.002)), (0.0034, (0.002, 0.002, 0.002)),
             (0.0042, (0.075, 0.028, 0.008)), (0.0060, (0.20, 0.08, 0.02)),
             (0.0076, (0.16, 0.062, 0.016)), (0.0084, (0.035, 0.014, 0.006)),
             (0.0092, (0.05, 0.03, 0.025)), (0.0102, (0.78, 0.74, 0.66)),
             (0.0120, (0.78, 0.74, 0.66))]
    el = cr.color_ramp.elements
    el[0].position = stops[0][0] / RMAX
    el[0].color = stops[0][1] + (1,)
    el[1].position = stops[-1][0] / RMAX
    el[1].color = stops[-1][1] + (1,)
    for r, c in stops[1:-1]:
        e = el.new(r / RMAX)
        e.color = c + (1,)
    _lnk(nt, mr, "Result", cr, "Fac")
    _lnk(nt, cr, "Color", b, "Base Color")
    # Les grosses softbox du studio saturent toute la calotte si la cornée est miroir (oeil = disque blanc) :
    # cornée mate-satinée + reflet peint (catchlight) piloté plus bas.
    _set(b, "Roughness", 0.45)
    _set(b, ("Specular IOR Level", "Specular"), 0.0)
    _set(b, ("Coat Weight", "Clearcoat"), 0.0)
    _set(b, ("Subsurface Weight", "Subsurface"), 0.0)
    # catchlight peint : petit disque (haut-gauche de l'iris, vu de face = x<0 ... z>0), émission douce
    cx = _n(nt, "ShaderNodeMath", -500, -250, operation='SUBTRACT'); cx.inputs[1].default_value = 0.0045
    _lnk(nt, sep, "X", cx, 0)
    cz = _n(nt, "ShaderNodeMath", -500, -400, operation='SUBTRACT'); cz.inputs[1].default_value = 0.0050
    _lnk(nt, sep, "Z", cz, 0)
    cx2 = _n(nt, "ShaderNodeMath", -350, -250, operation='MULTIPLY'); _lnk(nt, cx, 0, cx2, 0); _lnk(nt, cx, 0, cx2, 1)
    cz2 = _n(nt, "ShaderNodeMath", -350, -400, operation='MULTIPLY'); _lnk(nt, cz, 0, cz2, 0); _lnk(nt, cz, 0, cz2, 1)
    cs = _n(nt, "ShaderNodeMath", -200, -300, operation='ADD'); _lnk(nt, cx2, 0, cs, 0); _lnk(nt, cz2, 0, cs, 1)
    cm = _n(nt, "ShaderNodeMapRange", -50, -300, clamp=True)
    cm.inputs["From Min"].default_value = 0.0000012     # r ~ 1.1 mm plein
    cm.inputs["From Max"].default_value = 0.0000030     # r ~ 1.7 mm fondu
    cm.inputs["To Min"].default_value = 1.0; cm.inputs["To Max"].default_value = 0.0
    _lnk(nt, cs, 0, cm, "Value")
    fr = _n(nt, "ShaderNodeMath", -50, -450, operation='LESS_THAN')    # face avant seulement
    _lnk(nt, sep, "Y", fr, 0); fr.inputs[1].default_value = 0.0
    ch = _n(nt, "ShaderNodeMath", 100, -350, operation='MULTIPLY'); _lnk(nt, cm, 0, ch, 0); _lnk(nt, fr, 0, ch, 1)
    _lnk(nt, ch, 0, b, "Emission Strength")
    b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    return m


def _lid(name, zheight):
    """Paupière : peau, liseré foncé sur l'arête (z objet bas de la calotte = arête)."""
    m = _skin(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    texco = _n(nt, "ShaderNodeTexCoord", -1400, 500)
    sep = _n(nt, "ShaderNodeSeparateXYZ", -1200, 500)
    _lnk(nt, texco, "Generated", sep, "Vector")   # Generated : robuste à l'échelle/parent
    mr = _n(nt, "ShaderNodeMapRange", -1000, 500, clamp=True)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.0016 / max(zheight, 1e-5)
    mr.inputs["To Min"].default_value = 1.0     # sur l'arête : 1
    mr.inputs["To Max"].default_value = 0.0
    _lnk(nt, sep, "Z", mr, "Value")
    rim = _n(nt, "ShaderNodeMix", -300, 400, data_type='RGBA')
    link = b.inputs["Base Color"].links[0]
    nt.links.new(link.from_socket, rim.inputs[6])
    rim.inputs[7].default_value = (0.045, 0.016, 0.010, 1)
    _lnk(nt, mr, "Result", rim, "Factor")
    nt.links.new(rim.outputs[2], b.inputs["Base Color"])
    return m


def _lips(name, base_blush, mouth, bbox_min, bbox_size):
    """Peau de la tête + lèvres #B4574A : attribut `lipmask` (si présent) OU ellipse en coordonnées Generated (repos)."""
    m = _skin(name, base_blush)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    link = b.inputs["Base Color"].links[0]
    src = link.from_socket
    # masque géométrique (Generated) : ellipse x,z autour de la bouche + face avant seulement
    g = _n(nt, "ShaderNodeTexCoord", -1700, 900)
    sep = _n(nt, "ShaderNodeSeparateXYZ", -1500, 900)
    _lnk(nt, g, "Generated", sep, "Vector")
    c = [(mouth[i] - bbox_min[i]) / bbox_size[i] for i in range(3)]
    hw, hh = 0.028 / bbox_size[0], 0.0075 / bbox_size[2]
    dx = _n(nt, "ShaderNodeMath", -1300, 900, operation='SUBTRACT'); dx.inputs[1].default_value = c[0]
    _lnk(nt, sep, "X", dx, 0)
    dz = _n(nt, "ShaderNodeMath", -1300, 750, operation='SUBTRACT'); dz.inputs[1].default_value = c[2]
    _lnk(nt, sep, "Z", dz, 0)
    nx = _n(nt, "ShaderNodeMath", -1150, 900, operation='DIVIDE'); nx.inputs[1].default_value = hw
    _lnk(nt, dx, 0, nx, 0)
    nz = _n(nt, "ShaderNodeMath", -1150, 750, operation='DIVIDE'); nz.inputs[1].default_value = hh
    _lnk(nt, dz, 0, nz, 0)
    qx = _n(nt, "ShaderNodeMath", -1000, 900, operation='MULTIPLY'); _lnk(nt, nx, 0, qx, 0); _lnk(nt, nx, 0, qx, 1)
    qz = _n(nt, "ShaderNodeMath", -1000, 750, operation='MULTIPLY'); _lnk(nt, nz, 0, qz, 0); _lnk(nt, nz, 0, qz, 1)
    q = _n(nt, "ShaderNodeMath", -850, 800, operation='ADD'); _lnk(nt, qx, 0, q, 0); _lnk(nt, qz, 0, q, 1)
    em = _n(nt, "ShaderNodeMapRange", -700, 800, clamp=True)
    em.inputs["From Min"].default_value = 0.55; em.inputs["From Max"].default_value = 1.15
    em.inputs["To Min"].default_value = 1.0; em.inputs["To Max"].default_value = 0.0
    _lnk(nt, q, 0, em, "Value")
    fr = _n(nt, "ShaderNodeMapRange", -1150, 600, clamp=True)   # avant du visage : y generated petit
    yf = (mouth[1] - bbox_min[1]) / bbox_size[1]
    fr.inputs["From Min"].default_value = yf + 0.10
    fr.inputs["From Max"].default_value = yf + 0.03
    fr.inputs["To Min"].default_value = 0.0; fr.inputs["To Max"].default_value = 1.0
    _lnk(nt, sep, "Y", fr, "Value")
    geo = _n(nt, "ShaderNodeMath", -550, 800, operation='MULTIPLY')
    _lnk(nt, em, "Result", geo, 0); _lnk(nt, fr, "Result", geo, 1)
    at = _n(nt, "ShaderNodeAttribute", -700, 1000)
    at.attribute_type = 'GEOMETRY'; at.attribute_name = "lipmask"
    mx = _n(nt, "ShaderNodeMath", -400, 900, operation='MAXIMUM')
    _lnk(nt, geo, 0, mx, 0); _lnk(nt, at, "Fac", mx, 1)
    lip = _n(nt, "ShaderNodeMix", -250, 300, data_type='RGBA')
    nt.links.new(src, lip.inputs[6])
    lip.inputs[7].default_value = (0.40, 0.055, 0.040, 1)    # #B4574A linéaire
    lip.inputs[0].default_value = 0.0
    nt.links.new(mx.outputs[0], lip.inputs[0])
    nt.links.new(lip.outputs[2], b.inputs["Base Color"])
    return m


def _hair(name, shade):
    m, nt, b = _new(name)
    info = _n(nt, "ShaderNodeObjectInfo", -1200, 0)
    texco = _n(nt, "ShaderNodeTexCoord", -1200, -250)
    # variation par mèche : random -> mélange châtain / roux
    mix = _n(nt, "ShaderNodeMix", -800, 100, data_type='RGBA')
    mix.inputs[6].default_value = HAIR + (1,)
    mix.inputs[7].default_value = (0.13, 0.045, 0.02, 1)   # reflet roux
    rg = _n(nt, "ShaderNodeMapRange", -1000, 100, clamp=True)
    rg.inputs["To Min"].default_value = 0.0
    rg.inputs["To Max"].default_value = 0.8
    _lnk(nt, info, "Random", rg, "Value")
    _lnk(nt, rg, "Result", mix, "Factor")
    # stries fines le long de la mèche (bruit étiré sur Z objet)
    st = _n(nt, "ShaderNodeTexNoise", -1000, -250)
    st.inputs["Scale"].default_value = 60.0
    st.inputs["Detail"].default_value = 1.0
    _lnk(nt, texco, "Object", st, "Vector")
    dark = _n(nt, "ShaderNodeMix", -600, 0, data_type='RGBA', blend_type='MULTIPLY')
    dark.inputs[0].default_value = 0.25
    _lnk(nt, mix, 2, dark, 6)
    _lnk(nt, st, "Color", dark, 7)
    _lnk(nt, dark, 2, b, "Base Color")
    _set(b, "Roughness", 0.42)
    _set(b, ("Specular IOR Level", "Specular"), 0.55)
    _set(b, ("Coat Weight", "Clearcoat"), 0.0)
    _set(b, ("Sheen Weight", "Sheen"), 0.15)
    return m


def apply(ctx):
    mats = {
        "skin": _skin("skin"),
        "eye": _eye("eye"),
        "hair": _hair("hair", 0.0),
        "teeth": _simple("teeth", COLORS["teeth"], 0.35),
        "tongue": _simple("tongue", COLORS["tongue"], 0.45, sss=0.2),
    }
    lm = getattr(ctx, "landmarks", {}) or {}

    def P(key, default):
        v = lm.get(key)
        return Vector(v) if v is not None else Vector(default)

    for o in ctx.meshes:
        k = o.get("mat")
        if k not in mats:
            continue
        mat = mats[k]
        if k == "skin" and o.name == "Head":
            try:
                inv = o.matrix_world.inverted()
                eyeL, eyeR = P("eye_L", (0.0375, -0.086, 1.69)), P("eye_R", (-0.0375, -0.086, 1.69))
                nose = P("nose_tip", (0, -0.118, 1.638))
                earL, earR = P("ear_L", (0.093, 0, 1.665)), P("ear_R", (-0.093, 0, 1.665))
                sp = []
                for e in (eyeL, eyeR):   # pommettes sous et en dehors des yeux
                    c = Vector((e.x * 1.45, e.y + 0.012, e.z - 0.040))
                    sp.append((inv @ c, 0.034, 0.55))
                sp.append((inv @ nose, 0.020, 0.45))
                for e in (earL, earR):
                    sp.append((inv @ e, 0.030, 0.45))
                mat = _skin("skin_head", sp)
                try:
                    vs = [v.co for v in o.data.vertices]
                    bmin = [min(c[i] for c in vs) for i in range(3)]
                    bsz = [max(max(c[i] for c in vs) - bmin[i], 1e-6) for i in range(3)]
                    mc = inv @ P("mouth_center", (0, -0.098, 1.585))
                    mat = _lips("skin_head", sp, mc, bmin, bsz)
                except Exception as ex:
                    print("[materials_skin] lips fallback", ex)
            except Exception:
                mat = mats["skin"]
        if k == "skin" and o.name.startswith("Lid_"):
            try:
                zs = [v.co.z for v in o.data.vertices]
                mat = _lid("skin_lid", max(zs) - min(zs))
            except Exception as ex:
                print("[materials_skin] lid fallback", ex)
        o.data.materials.clear()
        o.data.materials.append(mat)
