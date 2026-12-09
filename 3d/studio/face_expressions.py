"""AGENT FACE-EXPRESSIONS : shape keys `jaw_open`, `smile`, `frown` sur "Head" uniquement (locaux, doux).
Aucun sourcil/blink (face_eyes). Repères lus dans ctx.landmarks (défauts du contrat si absents)."""
import math

import bpy
from mathutils import Vector

DEFAULTS = {
    "jaw_pivot": (0.0, -0.010, 1.60),
    "mouth_corner_L": (0.027, -0.093, 1.585),
    "mouth_corner_R": (-0.027, -0.093, 1.585),
    "mouth_center": (0.0, -0.098, 1.585),
}


def _lm(ctx, name):
    v = getattr(ctx, "landmarks", {}) or {}
    return Vector(v.get(name, DEFAULTS[name]))


def _key(head, name):
    if head.data.shape_keys is None:
        head.shape_key_add(name="Basis")
    return head.shape_key_add(name=name, from_mix=False)


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def apply(ctx):
    head = bpy.data.objects["Head"]
    pivot = _lm(ctx, "jaw_pivot")
    cL, cR, mc = _lm(ctx, "mouth_corner_L"), _lm(ctx, "mouth_corner_R"), _lm(ctx, "mouth_center")
    z_top, z_bot = pivot.z, pivot.z - 0.07  # smoothstep 1.60 -> 1.53

    jaw = _key(head, "jaw_open")
    smile = _key(head, "smile")
    frown = _key(head, "frown")
    sig = 0.03
    for i, v in enumerate(head.data.vertices):
        co = v.co.copy()
        # mâchoire : rotation locale autour du pivot, poids smoothstep en z, avant du visage seulement
        w = _smooth((z_top - co.z) / (z_top - z_bot)) * _smooth((-0.02 - co.y) / 0.03)
        if w > 0:
            ang = 0.4 * 0.35 * w  # amplitude max à valeur 1 (animée <= 0.25)
            rel = co - pivot
            c, s = math.cos(ang), math.sin(ang)
            # ouverture : le menton descend (z-) et recule légèrement (y+)
            ny = rel.y * c - rel.z * s
            nz = rel.y * s + rel.z * c
            jaw.data[i].co = pivot + Vector((rel.x, ny, nz)) + Vector((0, 0, -0.012 * w))
        # sourire / froncement : gaussienne autour de chaque coin de bouche
        for c0, sx in ((cL, 1.0), (cR, -1.0)):
            d2 = (co - c0).length_squared
            g = math.exp(-d2 / (2 * sig * sig))
            if g < 1e-3 or co.y > -0.03:
                continue
            smile.data[i].co += Vector((0.004 * sx, -0.001, 0.008)) * g
            frown.data[i].co += Vector((-0.002 * sx, 0.0, -0.006)) * g
    # sourire : relève aussi légèrement la joue (pommette), plus large et plus faible
    for i, v in enumerate(head.data.vertices):
        co = v.co
        for c0 in (cL, cR):
            p = c0 + Vector((0.012 * (1 if c0.x > 0 else -1), 0, 0.018))
            g = math.exp(-(co - p).length_squared / (2 * 0.025 ** 2))
            if g > 1e-3 and co.y < -0.03:
                smile.data[i].co += Vector((0, -0.0015, 0.003)) * g

    f0, f1 = ctx.frames
    # sourire tenu ~0.5 (montée f1-f10, tenu, retour à la boucle), micro-ouverture douce
    pts = [(f0, 0.45), (f0 + 10, 0.55), (f0 + 28, 0.5), (f1, 0.45)]
    for f, val in pts:
        smile.value = val
        smile.keyframe_insert("value", frame=f)
    jpts = [(f0, 0.04), (f0 + 8, 0.14), (f0 + 14, 0.05), (f0 + 24, 0.2), (f0 + 32, 0.06), (f0 + 40, 0.15), (f1, 0.04)]
    for f, val in jpts:
        jaw.value = val
        jaw.keyframe_insert("value", frame=f)
    frown.value = 0.0
    frown.keyframe_insert("value", frame=f0)
