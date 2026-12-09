"""Matériaux vêtements/chaussures/accent en CEL (Emission pilotée par toon.cel). Labels gérés : ^(cloth|shoe|accent).
Tout autre label est IGNORÉ (c'est materials_skin qui gère skin/hair/eye/teeth/tongue/mouth_in)."""
import re

import bpy

from . import toon

SKIN_LABELS = {"skin", "hair", "eye", "teeth", "tongue", "mouth_in"}

# nom -> (hex sRGB, options cel). Ombre = mix(base*0.70, violet linéaire (0.28,0.14,0.42), 0.35) via toon.cel.
SPECS = {
    "cloth": ("#D9A21B", {}),
    "cloth_pants": ("#2A3A63", {}),
    "cloth_shirt": ("#EFE6D2", {}),
    "shoe": ("#ECE8E0", {}),
    "shoe_sole": ("#F7F4EE", {}),
    "accent": ("#F0624D", {}),
}


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def apply(ctx):
    mats = {k: toon.cel_material(f"cel_{k}", _hex(h), **kw) for k, (h, kw) in SPECS.items()}
    for o in ctx.meshes:
        k = o.get("mat")
        if k is None or k in SKIN_LABELS:
            continue
        k = str(k)
        if not re.match(r"^(cloth|shoe|accent)", k):
            continue                                   # label inconnu : ignoré (plus de conversion en cloth)
        if k not in mats:
            k = "shoe" if k.startswith("shoe") else "accent" if k.startswith("accent") else "cloth"
        o.data.materials.clear()
        o.data.materials.append(mats[k])
