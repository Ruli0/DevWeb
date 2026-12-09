"""RENDU 1 (itération 3, « Mila anime ») : peau / cheveux / yeux / dents / langue / intérieur de bouche, en CEL.
Propriétaire unique de ce fichier. apply(ctx) assigne un matériau à chaque objet de ctx.meshes dont obj['mat'] ∈
{skin, eye, hair, teeth, tongue, mouth_in}.

  * Tout est Emission (aucun spéculaire). Peau/cheveux/dents passent par `toon.cel` (2 niveaux, ombre rose-violet) ;
    la tête et le cou utilisent `toon.FACE_LIGHT_DIR` (lumière frontale : pas de terminateur au milieu du visage).
  * Yeux plats anime : sclère, iris 2 tons + anneau limbique, pupille, 2 catchlights. Les rayons sont des FRACTIONS du
    globe (coordonnées Generated normalisées) : iris 0.017/0.028, pupille 0.0075/0.028 quel que soit le rayon réel.
  * Langue = aplat rose, mouth_in = aplat bordeaux. `Mouth_Slit` (ancienne fente) est lu comme mouth_in.
  * Fallback visible si toon.py est indisponible : `[TOON-FALLBACK] materials_skin` (émission plate, sans ombre).
Couleurs : tout est donné en hex sRGB et converti en LINÉAIRE par _lin() avant d'entrer dans un socket."""
import inspect
import bpy
from mathutils import Vector

try:
    from . import toon
except Exception as _ex:  # pragma: no cover
    toon = None
    print("[TOON-FALLBACK] materials_skin", _ex)


def _lin(h):
    """'#RRGGBB' ou tuple sRGB 0-1 -> tuple linéaire."""
    if isinstance(h, str):
        h = h.lstrip("#")
        h = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(v) for v in h[:3])


# palette sRGB
C_SKIN = "#E9B79C"
C_BLUSH = "#E5A08E"
C_LIP = "#C9707A"
C_HAIR = "#1E1A20"
C_HAIR_HI = "#3A3440"
C_HAIR_LOCK = "#15121A"        # ombre de mèche (2e valeur des cheveux)
C_BROW = "#1E1620"
C_LASH = "#2A1A2E"
C_SCLERA = "#F7F1EF"
C_SCLERA_SH = "#E2CCD6"        # ombre portée de la paupière sur la sclère
C_IRIS_TOP = "#2C6B45"
C_IRIS_BOT = "#4F9B5E"
C_LIMB = "#10281A"
C_PUPIL = "#150A0E"
C_TEETH = "#F8F4EE"
C_TONGUE = "#D07080"
C_MOUTH = "#4A1820"

# réglages cel (sRGB pour les teintes d'ombre)
SKIN_SHADOW = dict(shadow_tint="#D9906E", tint_amount=0.35, shadow_mul=0.93)
HAIR_SHADOW = dict(shadow_tint="#0E0C12", tint_amount=0.3, shadow_mul=0.75, hi="#3A3440", hi_amt=0.9)
TEETH_SHADOW = dict(shadow_tint="#D8B8A8", tint_amount=0.3, shadow_mul=0.92)
FACE_THR = 0.10                # seuil bas : ombre = croissant sous menton/nez seulement

HEAD_SKIN = ("Head", "Ear_", "Lid_", "Body_Neck")


def _n(nt, typ, **kw):
    n = nt.nodes.new(typ)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _lnk(nt, a, b):
    nt.links.new(a, b)


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def _mix(nt, a, b, fac):
    """Mix RGBA : a (fac=0) -> b (fac=1). a, b : socket ou tuple linéaire ; fac : socket ou float."""
    m = _n(nt, "ShaderNodeMix", data_type='RGBA')
    for idx, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            m.inputs[idx].default_value = (*v, 1.0)
        else:
            _lnk(nt, v, m.inputs[idx])
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = fac
    else:
        _lnk(nt, fac, m.inputs[0])
    return m.outputs[2]


def _step(nt, val, lo, hi):
    """smoothstep(lo, hi, val) -> socket 0..1 (lo > hi donne l'inverse)."""
    r = _n(nt, "ShaderNodeMapRange", interpolation_type='SMOOTHSTEP', clamp=True)
    r.inputs[1].default_value = lo
    r.inputs[2].default_value = hi
    _lnk(nt, val, r.inputs[0])
    return r.outputs[0]


def _math(nt, op, a, b=None):
    m = _n(nt, "ShaderNodeMath", operation=op)
    for i, v in ((0, a), (1, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            _lnk(nt, v, m.inputs[i])
    return m.outputs[0]


def _cel(nt, color_socket, face=False, shadow_tint=None, tint_amount=0.3, shadow_mul=0.9, hi=None, hi_amt=0.0, **_kw):
    """Ombrage DOUX (Spring) : wrap-lambert large en émission, ombre chaude (jamais mauve), reflet large optionnel.
    n'utilise plus toon.cel (cel dur)."""
    ld = (toon.FACE_LIGHT_DIR if (toon is not None and face) else Vector((-0.30, -0.65, 0.70))).normalized()
    geo = _n(nt, "ShaderNodeNewGeometry")
    dot = _n(nt, "ShaderNodeVectorMath", operation='DOT_PRODUCT')
    dot.inputs[1].default_value = ld
    _lnk(nt, geo.outputs["Normal"], dot.inputs[0])
    k = _step(nt, dot.outputs["Value"], -0.55, 0.45)            # transition très large, pas de plateau
    sh = tuple(_lin(shadow_tint)) if shadow_tint else (0.6, 0.3, 0.2)
    dark = _n(nt, "ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY')
    dark.inputs[0].default_value = 1.0
    _lnk(nt, color_socket, dark.inputs[6])
    dark.inputs[7].default_value = (shadow_mul, shadow_mul, shadow_mul, 1)
    dk = _mix(nt, dark.outputs[2], sh, tint_amount)
    col = _mix(nt, dk, color_socket, k)
    if hi is not None and hi_amt > 0:
        lw = _n(nt, "ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.5
        f = _step(nt, lw.outputs["Facing"], 0.55, 0.95)          # reflet large face à la caméra
        f = _math(nt, "MULTIPLY", f, hi_amt)
        col = _mix(nt, col, _lin(hi), f)
    em = _n(nt, "ShaderNodeEmission")
    _lnk(nt, col, em.inputs["Color"])
    return em.outputs[0]


def _flat(name, hexcol):
    m, nt, out = _new(name)
    em = _n(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (*_lin(hexcol), 1)
    _lnk(nt, em.outputs[0], out.inputs["Surface"])
    return m


# ----------------------------------------------------------------------------- peau
def _blush_factor(nt, texco, blush):
    acc = None
    for c, r, s in blush:
        d = _n(nt, "ShaderNodeVectorMath", operation='DISTANCE')
        d.inputs[1].default_value = c
        _lnk(nt, texco.outputs["Object"], d.inputs[0])
        k = _step(nt, d.outputs["Value"], 0.0, r)               # 1 au centre -> 0 au bord (smoothstep inversé plus bas)
        k = _math(nt, "SUBTRACT", 1.0, k)
        k = _math(nt, "MULTIPLY", k, s)
        acc = k if acc is None else _math(nt, "MAXIMUM", acc, k)
    return acc


def _skin(name, blush=None, lips=None, face=False):
    """blush : [(Vector coord objet, rayon, force)] ; lips : (centre generated, bbox_min, bbox_size, mouth) ou None."""
    m, nt, out = _new(name)
    texco = _n(nt, "ShaderNodeTexCoord")
    col = (*_lin(C_SKIN),)
    src = _n(nt, "ShaderNodeRGB")
    src.outputs[0].default_value = (*col, 1)
    sock = src.outputs[0]
    if blush:
        f = _blush_factor(nt, texco, blush)
        f = _math(nt, "MULTIPLY", f, 0.80)
        sock = _mix(nt, sock, _lin(C_BLUSH), f)
    if lips:
        mouth, bmin, bsz = lips
        sep = _n(nt, "ShaderNodeSeparateXYZ")
        _lnk(nt, texco.outputs["Generated"], sep.inputs[0])
        c = [(mouth[i] - bmin[i]) / bsz[i] for i in range(3)]
        hw, hh = 0.028 / bsz[0], 0.0075 / bsz[2]
        dx = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", sep.outputs["X"], c[0]), hw)
        dz = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", sep.outputs["Z"], c[2]), hh)
        q = _math(nt, "ADD", _math(nt, "MULTIPLY", dx, dx), _math(nt, "MULTIPLY", dz, dz))
        geo = _step(nt, q, 1.15, 0.80)                           # ellipse, bord net (cel)
        yf = (mouth[1] - bmin[1]) / bsz[1]
        front = _step(nt, sep.outputs["Y"], yf + 0.10, yf + 0.03)
        geo = _math(nt, "MULTIPLY", geo, front)
        at = _n(nt, "ShaderNodeAttribute", attribute_type='GEOMETRY', attribute_name="lipmask")
        lm = _step(nt, at.outputs["Fac"], 0.35, 0.55)
        mask = _math(nt, "MAXIMUM", geo, lm)
        sock = _mix(nt, sock, _lin(C_LIP), mask)
    sh = _cel(nt, sock, face=face, **SKIN_SHADOW)
    _lnk(nt, sh, out.inputs["Surface"])
    return m


# ----------------------------------------------------------------------------- cheveux
def _hair(name, color=C_HAIR, locks=True, cut_face=False, hi_amt=None, soft_kw=None):
    """2 valeurs : base + mèche sombre (bandes dures étirées), + l'ombre cel violette. Pas de spéculaire."""
    m, nt, out = _new(name)
    base = _n(nt, "ShaderNodeRGB")
    base.outputs[0].default_value = (*_lin(color), 1)
    sock = base.outputs[0]
    if locks:
        texco = _n(nt, "ShaderNodeTexCoord")
        info = _n(nt, "ShaderNodeObjectInfo")
        sc = _n(nt, "ShaderNodeVectorMath", operation='MULTIPLY')       # bruit étiré en Z : mèches verticales
        sc.inputs[1].default_value = (1.0, 1.0, 0.10)
        _lnk(nt, texco.outputs["Object"], sc.inputs[0])
        nz = _n(nt, "ShaderNodeTexNoise", noise_dimensions='4D')
        nz.inputs["Scale"].default_value = 45.0
        nz.inputs["Detail"].default_value = 1.0
        nz.inputs["Roughness"].default_value = 0.4
        _lnk(nt, sc.outputs[0], nz.inputs["Vector"])
        w = _math(nt, "MULTIPLY", info.outputs["Random"], 20.0)         # mèches différentes d'un objet à l'autre
        _lnk(nt, w, nz.inputs["W"])
        band = _math(nt, "MULTIPLY", _step(nt, nz.outputs["Fac"], 0.40, 0.70), 0.6)   # mèches douces
        sock = _mix(nt, sock, _lin(C_HAIR_LOCK), band)
    kw = dict(HAIR_SHADOW)
    if hi_amt is not None:
        kw["hi_amt"] = hi_amt
    if soft_kw:
        kw.update(soft_kw)
    sh = _cel(nt, sock, face=True, **kw)
    if cut_face:
        # Contournement : Hair_Cap (shapes_head) affleure à travers les lèvres/le menton. On le rend transparent sur le
        # devant du bas du visage (coords objet : z < 1.635, y < -0.05, |x| < 0.075). A supprimer quand shapes_head corrige.
        tc = _n(nt, "ShaderNodeTexCoord")
        sp = _n(nt, "ShaderNodeSeparateXYZ")
        _lnk(nt, tc.outputs["Object"], sp.inputs[0])
        mz = _step(nt, sp.outputs["Z"], 1.640, 1.630)
        my = _step(nt, sp.outputs["Y"], -0.045, -0.055)
        ax = _math(nt, "ABSOLUTE", sp.outputs["X"])
        mx = _step(nt, ax, 0.080, 0.070)
        cut = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mz, my), mx)
        tr = _n(nt, "ShaderNodeBsdfTransparent")
        ms = _n(nt, "ShaderNodeMixShader")
        _lnk(nt, cut, ms.inputs[0])
        _lnk(nt, sh, ms.inputs[1])
        _lnk(nt, tr.outputs[0], ms.inputs[2])
        sh = ms.outputs[0]
    _lnk(nt, sh, out.inputs["Surface"])
    return m


# ----------------------------------------------------------------------------- yeux
def _eye(name):
    """Oeil plat. Coordonnées Generated (bbox du globe) normalisées : u,v ∈ [-1,1] = x,z / rayon ; axe de regard -Y."""
    m, nt, out = _new(name)
    texco = _n(nt, "ShaderNodeTexCoord")
    sep = _n(nt, "ShaderNodeSeparateXYZ")
    _lnk(nt, texco.outputs["Generated"], sep.inputs[0])
    u = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", sep.outputs["X"], 0.5), 2.0)
    v = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", sep.outputs["Z"], 0.5), 2.0)
    back = _math(nt, "GREATER_THAN", sep.outputs["Y"], 0.5)              # y > centre : arrière -> sclère
    IR = 0.017 / 0.028                                                    # iris   (fraction du rayon du globe)
    PR = 0.0075 / 0.028                                                   # pupille
    # iris légèrement haute (anime) : v compressé
    d = _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", u, u),
                                _math(nt, "POWER", _math(nt, "MULTIPLY", v, 0.92), 2.0)))
    d = _math(nt, "ADD", d, _math(nt, "MULTIPLY", back, 10.0))
    # sclère + ombre de paupière en haut
    scl = _n(nt, "ShaderNodeRGB")
    scl.outputs[0].default_value = (*_lin(C_SCLERA), 1)
    top = _step(nt, v, 0.50, 0.56)
    col = _mix(nt, scl.outputs[0], _lin(C_SCLERA_SH), top)
    # iris : 2 tons (haut sombre / bas clair) + anneau limbique
    t = _step(nt, v, 0.30, -0.10)                                         # 0 en haut, 1 en bas
    iris = _mix(nt, _lin(C_IRIS_TOP), _lin(C_IRIS_BOT), t)
    ring = _step(nt, d, IR - 0.12, IR - 0.07)
    iris = _mix(nt, iris, _lin(C_LIMB), ring)
    im = _step(nt, d, IR + 0.012, IR - 0.012)
    col = _mix(nt, col, iris, im)
    pm = _step(nt, d, PR + 0.012, PR - 0.012)
    col = _mix(nt, col, _lin(C_PUPIL), pm)
    # 2 catchlights (haut-gauche vu de face = x<0 ; petit en bas à droite), face avant seulement
    front = _math(nt, "SUBTRACT", 1.0, back)
    for cu, cv, r in ((-0.22, 0.24, 0.19), (0.18, -0.20, 0.085)):
        dd = _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "POWER", _math(nt, "SUBTRACT", u, cu), 2.0),
                                     _math(nt, "POWER", _math(nt, "SUBTRACT", v, cv), 2.0)))
        cm = _math(nt, "MULTIPLY", _step(nt, dd, r + 0.012, r - 0.012), front)
        col = _mix(nt, col, (1.0, 1.0, 1.0), cm)
    em = _n(nt, "ShaderNodeEmission")
    _lnk(nt, col, em.inputs["Color"])
    _lnk(nt, em.outputs[0], out.inputs["Surface"])
    return m


# ----------------------------------------------------------------------------- dents
def _teeth(name):
    m, nt, out = _new(name)
    c = _n(nt, "ShaderNodeRGB")
    c.outputs[0].default_value = (*_lin(C_TEETH), 1)
    sh = _cel(nt, c.outputs[0], face=True, **TEETH_SHADOW)
    _lnk(nt, sh, out.inputs["Surface"])
    return m


# ----------------------------------------------------------------------------- application
def apply(ctx):
    lm = getattr(ctx, "landmarks", {}) or {}

    def P(key, default):
        v = lm.get(key)
        return Vector(v) if v is not None else Vector(default)

    shared = {
        "skin": _skin("skin", face=False),
        "skin_face": _skin("skin_neck", face=True),
        "hair": _hair("hair"),
        "hair_cap": _hair("hair_cap", cut_face=True),
        "brow": _hair("brow", C_BROW, locks=False, hi_amt=0.0),
        "hair_bun": _hair("hair_bun", hi_amt=1.0, soft_kw=dict(hi="#4A4452")),
        "lash": _flat("lash", C_LASH),
        "teeth": _teeth("teeth"),
        "tongue": _flat("tongue", C_TONGUE),
        "mouth_in": _flat("mouth_in", C_MOUTH),
    }
    for o in ctx.meshes:
        if o.type != "MESH":
            continue
        k = o.get("mat")
        if k not in ("skin", "eye", "hair", "hair_bun", "lash", "brow", "teeth", "tongue", "mouth_in"):
            continue
        name = o.name
        try:
            if k == "eye":
                mat = _eye("eye_" + name)
            elif k == "skin":
                if name == "Head":
                    mat = _head_skin(o, P)
                elif name.startswith(HEAD_SKIN):
                    mat = shared["skin_face"]
                else:
                    mat = shared["skin"]
            elif k in ("hair_bun", "lash", "brow"):
                mat = shared[k]
            elif k == "hair":
                if name.startswith("LidRim_"):
                    mat = shared["lash"]
                elif name.startswith("Brow_"):
                    mat = shared["brow"]
                elif name == "Hair_Cap":
                    mat = shared["hair_cap"]
                else:
                    mat = shared["hair"]
            elif k == "tongue" and name.startswith("Mouth_Slit"):
                mat = shared["mouth_in"]                      # ancienne fente : intérieur sombre, pas langue rose
            else:
                mat = shared[k]
        except Exception as ex:
            print("[materials_skin] fallback", name, ex)
            mat = shared.get("skin")
        o.data.materials.clear()
        o.data.materials.append(mat)


def _head_skin(o, P):
    """Peau de la tête : rougeur joues/nez/oreilles + lèvres (lipmask ou ellipse) + cel de visage."""
    inv = o.matrix_world.inverted()
    eyeL, eyeR = P("eye_L", (0.047, -0.086, 1.672)), P("eye_R", (-0.047, -0.086, 1.672))
    nose = P("nose_tip", (0, -0.118, 1.638))
    earL, earR = P("ear_L", (0.093, 0, 1.665)), P("ear_R", (-0.093, 0, 1.665))
    sp = []
    for e in (eyeL, eyeR):                      # pommettes sous et en dehors des yeux
        c = Vector((e.x * 1.35, e.y + 0.012, e.z - 0.040))
        sp.append((inv @ c, 0.034, 0.55))
    sp.append((inv @ nose, 0.018, 0.40))
    for e in (earL, earR):
        sp.append((inv @ e, 0.030, 0.45))
    lips = None
    try:
        vs = [v.co for v in o.data.vertices]
        bmin = [min(c[i] for c in vs) for i in range(3)]
        bsz = [max(max(c[i] for c in vs) - bmin[i], 1e-6) for i in range(3)]
        mc = inv @ P("mouth_center", (0, -0.098, 1.585))
        lips = (mc, bmin, bsz)
    except Exception as ex:
        print("[materials_skin] lips fallback", ex)
    return _skin("skin_head", sp, lips, face=True)
