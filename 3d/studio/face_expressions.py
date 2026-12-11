"""AGENT FACE-EXPRESSIONS (it.3) : shape keys jaw_open, smile, smirk, pucker, wide sur "Head".
jaw_open existe aussi sur Teeth_Lo / Tongue / Mouth_Cavity (si presents) : MEME fonction de deplacement,
valeur pilotee par un driver SINGLE_PROP sur Head.jaw_open (entree unique, keyframes sur Head).
Aucun sourcil/blink (face_eyes). Reperes lus dans ctx.landmarks, defauts du contrat si absents."""
import math

import bpy
from mathutils import Vector

DEFAULTS = {
    "jaw_pivot": (0.0, -0.010, 1.60),
    "mouth_corner_L": (0.027, -0.093, 1.585),
    "mouth_corner_R": (-0.027, -0.093, 1.585),
    "mouth_center": (0.0, -0.098, 1.585),
    "lip_upper": (0.0, -0.098, 1.5925),
    "lip_lower": (0.0, -0.098, 1.5785),
    "jaw_max_angle": 0.25,
}
# poids de machoire : 1 sous la levre inferieure, 0 au-dessus de la levre superieure
Z_FULL, Z_ZERO = 1.565, 1.595
JAW_OBJECTS = ("Teeth_Lo", "Tongue", "Mouth_Cavity")


def _lm(ctx, name):
    v = getattr(ctx, "landmarks", {}) or {}
    d = v.get(name, DEFAULTS[name])
    return float(d) if name == "jaw_max_angle" else Vector(d)


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _key(obj, name):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    return obj.shape_key_add(name=name, from_mix=False)


_JAW_W = None


def jaw_move(co, pivot, angle):
    """co monde au repos -> co monde machoire ouverte a 1.0. Fonction partagee Head/dents/langue/cavite."""
    if _JAW_W is not None:
        w = _JAW_W(co)
    else:
        w = _smooth((Z_ZERO - co.z) / (Z_ZERO - Z_FULL)) * _smooth((-0.02 - co.y) / 0.03)
    if w <= 0:
        return co.copy()
    a = angle * w
    rel = co - pivot
    c, s = math.cos(a), math.sin(a)
    return pivot + Vector((rel.x, rel.y * c - rel.z * s, rel.y * s + rel.z * c))


def _jaw_key(obj, pivot, angle):
    k = _key(obj, "jaw_open")
    mw, inv = obj.matrix_world, obj.matrix_world.inverted()
    for i, v in enumerate(obj.data.vertices):
        k.data[i].co = inv @ jaw_move(mw @ v.co, pivot, angle)
    return k


def _driver(obj, head_key_path):
    kb = obj.data.shape_keys.key_blocks["jaw_open"]
    fc = kb.driver_add("value")
    d = fc.driver
    d.type = "SUM"
    var = d.variables.new()
    var.name = "j"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "KEY"
    var.targets[0].id = bpy.data.objects["Head"].data.shape_keys
    var.targets[0].data_path = head_key_path
    return fc


def apply(ctx):
    global _JAW_W
    _JAW_W = getattr(ctx, "jaw_weight", None)
    head = bpy.data.objects["Head"]
    pivot = _lm(ctx, "jaw_pivot")
    angle = _lm(ctx, "jaw_max_angle") * 1.15  # it.3b : mesure 9.5 mm levre inf. -> ~11 mm
    cL, cR = _lm(ctx, "mouth_corner_L"), _lm(ctx, "mouth_corner_R")
    half = max(abs(cL.x), 0.02)

    jaw = _jaw_key(head, pivot, angle)
    smile = _key(head, "smile")
    smirk = _key(head, "smirk")
    pucker = _key(head, "pucker")
    wide = _key(head, "wide")

    sig = 0.0135
    for i, v in enumerate(head.data.vertices):
        co = v.co.copy()
        if co.y > -0.05:  # le crane ne bouge jamais
            continue
        cw = min(1.0, (abs(co.x) / half) ** 2)  # centre de bouche ~0
        for c0, sx in ((cL, 1.0), (cR, -1.0)):
            g = math.exp(-(co - c0).length_squared / (2 * sig * sig)) * cw
            if g > 1e-3:
                smile.data[i].co += Vector((0.0085 * sx, -0.0010, 0.0125)) * g   # >= 5 mm a 1.0
                if sx > 0:  # smirk : cote L seulement, un peu plus haut
                    smirk.data[i].co += Vector((0.004, -0.0006, 0.0090)) * g
                wide.data[i].co += Vector((0.0070 * sx, 0.0, -0.0008)) * g
                pucker.data[i].co += Vector((-0.0085 * sx, -0.0060, 0.0)) * g
            # joue/pommette : relevement large (remonte le bas des yeux, sans toucher aux paupieres)
            p = c0 + Vector((0.012 * sx, 0.0, 0.018))
            g2 = math.exp(-(co - p).length_squared / (2 * 0.022 ** 2))
            if g2 > 1e-3:
                smile.data[i].co += Vector((0.0015 * sx, -0.0012, 0.0045)) * g2
                if sx > 0:
                    smirk.data[i].co += Vector((0.0008, -0.0006, 0.0030)) * g2
        # pucker : fronce aussi la zone des levres (resserre x, avance y)
        gl = math.exp(-((co.x) ** 2) / (2 * 0.02 ** 2) - ((co.z - 1.585) ** 2) / (2 * 0.012 ** 2))
        if gl > 1e-3:
            pucker.data[i].co += Vector((-co.x * 0.25, -0.004, 0.0)) * gl

    # dents basses / langue / cavite : meme deplacement, valeur pilotee par Head
    for name in JAW_OBJECTS:
        o = bpy.data.objects.get(name)
        if o is None or o.type != "MESH":
            continue
        _jaw_key(o, pivot, angle)
        _driver(o, 'key_blocks["jaw_open"].value')

    # --- animation : repos smile 0.35 + smirk 0.4, micro-variations lentes ---
    f0, f1 = ctx.frames
    for key, pts in (
        (smile, [(f0, 0.35), (f0 + 12, 0.45), (f0 + 30, 0.38), (f1, 0.35)]),
        (smirk, [(f0, 0.40), (f0 + 16, 0.50), (f0 + 34, 0.42), (f1, 0.40)]),
        (jaw, [(f0, 0.05), (f0 + 8, 0.18), (f0 + 14, 0.08), (f0 + 24, 0.30), (f0 + 32, 0.10),
               (f0 + 40, 0.22), (f1, 0.05)]),
        (pucker, [(f0, 0.0)]),
        (wide, [(f0, 0.0)]),
    ):
        for f, val in pts:
            key.value = val
            key.keyframe_insert("value", frame=f)
