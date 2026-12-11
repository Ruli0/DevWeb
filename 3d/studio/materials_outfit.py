"""Matériaux vêtements/chaussures en ombrage DOUX (Emission pilotée par toon.cel à rampe large) + texture tricot basse fréquence (<=8 %).
Labels gérés : ^(cloth|shoe|accent). Tout autre label est IGNORÉ (materials_skin gère skin/hair/eye/...)."""
import re

import bpy

from . import toon

SKIN_LABELS = {"skin", "hair", "eye", "teeth", "tongue", "mouth_in", "lash", "brow", "hair_bun"}

# nom -> (hex sRGB, ombre sRGB hex, amplitude texture)
SPECS = {
    "cloth": ("#B8393B", "#7E2430", 0.07),          # pull rouge
    "cloth_cuff": ("#E8D9B8", "#B8A27E", 0.06),     # poignets crème
    "cloth_scarf": ("#6B6A45", "#403F2A", 0.07),    # col olive
    "cloth_pants": ("#3C4F7A", "#232F52", 0.05),    # jean
    "cloth_shirt": ("#E8D9B8", "#B8A27E", 0.05),
    "shoe": ("#E8E2D6", "#B5AC9A", 0.03),           # baskets
    "shoe_sole": ("#BDB4A2", "#8A8170", 0.02),      # semelle distincte
    "accent": ("#B8393B", "#7E2430", 0.04),
}


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _soft_material(name, base, shade, amp):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes
    out = N.new("ShaderNodeOutputMaterial")
    rgb = N.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*toon.lin(_hex(base)), 1)
    col = rgb.outputs[0]
    if amp > 0:                                       # tricot : bruit basse fréquence, modulation <= amp
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 18.0
        nz.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        col = _comp(nt, col, nz.outputs["Color"], amp)
    sh = toon.lin(_hex(shade))
    nt.links.new(toon.cel(nt, col, shadow_color=sh, shadow_mix=0.30, shadow_mul=0.80, thr=0.05, soft=0.40),
                 out.inputs["Surface"])
    return m


def _comp(nt, base, noisecol, amp):
    """mélange base <-> base*noise avec poids amp (assombrit <= amp*0.6)."""
    N = nt.nodes
    dbl = N.new("ShaderNodeMix")
    dbl.data_type = "RGBA"
    dbl.blend_type = "MULTIPLY"
    dbl.inputs[0].default_value = 1.0
    nt.links.new(base, dbl.inputs[6])
    nt.links.new(noisecol, dbl.inputs[7])
    mixf = N.new("ShaderNodeMix")
    mixf.data_type = "RGBA"
    mixf.inputs[0].default_value = amp
    nt.links.new(base, mixf.inputs[6])
    nt.links.new(dbl.outputs[2], mixf.inputs[7])
    return mixf.outputs[2]


def apply(ctx):
    mats = {k: _soft_material(f"soft_{k}", b, s, a) for k, (b, s, a) in SPECS.items()}
    for o in ctx.meshes:
        k = o.get("mat")
        if k is None or k in SKIN_LABELS:
            continue
        k = str(k)
        if not re.match(r"^(cloth|shoe|accent)", k):
            continue                                   # label inconnu : ignoré
        if k not in mats:
            k = "shoe" if k.startswith("shoe") else "accent" if k.startswith("accent") else "cloth"
        o.data.materials.clear()
        o.data.materials.append(mats[k])
