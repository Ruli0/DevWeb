"""RENDU 1 : matériaux peau / oeil / cheveux / dents / langue. Propriétaire unique de ce fichier.
apply(ctx) assigne un matériau à chaque objet de ctx.meshes dont obj['mat'] ∈ {skin, eye, hair, teeth, tongue}.
Peau : Principled + SSS (Burley si dispo), teinte variable, rougeur joues/nez/oreilles (Head), micro-bump doux, huile T-zone.
Oeil : coordonnées d'objet centrées, pôle avant = -Y, iris radial, pupille, limbe, cornée (coat) brillante.
Cheveux : Principled doux (pas d'anisotropie) avec variation par mèche (Object Info random)."""
import math
import bpy
from mathutils import Vector

SKIN = (0.584, 0.258, 0.133)     # #C98B66 en linéaire approx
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
    m, nt, b = _new(name)
    texco = _n(nt, "ShaderNodeTexCoord", -1600, 0)
    sep = _n(nt, "ShaderNodeSeparateXYZ", -1400, 0)
    _lnk(nt, texco, "Object", sep, "Vector")
    # d = distance à l'axe de regard (-Y) ; pôle avant seulement (y<0)
    sx = _n(nt, "ShaderNodeMath", -1200, 100, operation='MULTIPLY')
    _lnk(nt, sep, "X", sx, 0); _lnk(nt, sep, "X", sx, 1)
    sz = _n(nt, "ShaderNodeMath", -1200, -100, operation='MULTIPLY')
    _lnk(nt, sep, "Z", sz, 0); _lnk(nt, sep, "Z", sz, 1)
    s2 = _n(nt, "ShaderNodeMath", -1000, 0, operation='ADD')
    _lnk(nt, sx, 0, s2, 0); _lnk(nt, sz, 0, s2, 1)
    d0 = _n(nt, "ShaderNodeMath", -850, 0, operation='SQRT')
    _lnk(nt, s2, 0, d0, 0)
    # côté avant : y<0 -> d inchangé ; arrière -> d grand (sclère)
    front = _n(nt, "ShaderNodeMath", -850, -150, operation='LESS_THAN')
    _lnk(nt, sep, "Y", front, 0)
    front.inputs[1].default_value = 0.0
    back = _n(nt, "ShaderNodeMath", -700, -150, operation='MULTIPLY_ADD')
    _lnk(nt, front, 0, back, 0)
    back.inputs[1].default_value = -1.0
    back.inputs[2].default_value = 1.0   # 1-front
    big = _n(nt, "ShaderNodeMath", -550, -150, operation='MULTIPLY')
    _lnk(nt, back, 0, big, 0)
    big.inputs[1].default_value = 1.0
    d = _n(nt, "ShaderNodeMath", -550, 0, operation='ADD')
    _lnk(nt, d0, 0, d, 0); _lnk(nt, big, 0, d, 1)
    # angle autour de l'axe pour fibres radiales
    ang = _n(nt, "ShaderNodeMath", -1000, -300, operation='ARCTAN2')
    _lnk(nt, sep, "Z", ang, 0); _lnk(nt, sep, "X", ang, 1)
    vec = _n(nt, "ShaderNodeCombineXYZ", -850, -300)
    _lnk(nt, ang, 0, vec, "X")
    dn = _n(nt, "ShaderNodeMath", -1000, -450, operation='MULTIPLY')
    _lnk(nt, d, 0, dn, 0); dn.inputs[1].default_value = 80.0
    _lnk(nt, dn, 0, vec, "Y")
    fib = _n(nt, "ShaderNodeTexNoise", -700, -300)
    fib.inputs["Scale"].default_value = 9.0
    fib.inputs["Detail"].default_value = 3.0
    _lnk(nt, vec, 0, fib, "Vector")
    # rampe de couleur iris selon d (0.0035 pupille, 0.0085 limbe)
    cr = _n(nt, "ShaderNodeValToRGB", -400, 100)
    cr.color_ramp.interpolation = 'LINEAR'
    el = cr.color_ramp.elements
    el[0].position = 0.0
    el[0].color = (0.003, 0.002, 0.002, 1)          # pupille
    el[1].position = 0.0042
    el[1].color = (0.003, 0.002, 0.002, 1)
    e = el.new(0.0050); e.color = (0.13, 0.045, 0.012, 1)   # bord de pupille, anneau ambré sombre
    e = el.new(0.0068); e.color = IRIS + (1,)
    e = el.new(0.0082); e.color = (0.17, 0.065, 0.016, 1)   # externe plus foncé
    e = el.new(0.0089); e.color = (0.012, 0.007, 0.005, 1)  # limbe sombre
    e = el.new(0.0099); e.color = (0.80, 0.77, 0.72, 1)     # sclère
    # division : valeur normalisée d / 0.0099*... on alimente directement d (en mètres) via MapRange vers [0,1]
    mr = _n(nt, "ShaderNodeMapRange", -550, 100, clamp=True)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.0105
    _lnk(nt, d, 0, mr, "Value")
    # replace positions par normalisées
    for el_ in cr.color_ramp.elements:
        el_.position = el_.position / 0.0105
    _lnk(nt, mr, "Result", cr, "Fac")
    # modulation des fibres sur la zone iris
    fm = _n(nt, "ShaderNodeMix", -200, 100, data_type='RGBA')
    fm.inputs[0].default_value = 0.0
    fm.inputs[6].default_value = (1, 1, 1, 1)
    _lnk(nt, cr, "Color", fm, 6)
    _lnk(nt, cr, "Color", fm, 7)
    mul = _n(nt, "ShaderNodeMix", -200, -100, data_type='RGBA', blend_type='MULTIPLY')
    mul.inputs[0].default_value = 0.35
    _lnk(nt, cr, "Color", mul, 6)
    _lnk(nt, fib, "Color", mul, 7)
    # teinte veinée uniquement dans la zone iris
    _lnk(nt, mul, 2, b, "Base Color")
    _set(b, "Roughness", 0.25)
    _set(b, ("Specular IOR Level", "Specular"), 0.5)
    _set(b, ("Coat Weight", "Clearcoat"), 1.0)
    _set(b, ("Coat Roughness", "Clearcoat Roughness"), 0.0)
    _set(b, ("Subsurface Weight", "Subsurface"), 0.0)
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
            except Exception:
                mat = mats["skin"]
        o.data.materials.clear()
        o.data.materials.append(mat)
