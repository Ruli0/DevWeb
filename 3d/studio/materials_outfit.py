"""Matériaux vêtements/chaussures/accent (procédural, Principled BSDF). Étiquettes gérées : ^(cloth|shoe|accent) ;
tout label inconnu non géré par materials_skin -> fallback cloth."""
import re
import bpy

SKIN_LABELS = {"skin", "hair", "eye", "teeth", "tongue"}


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c]
    return (*lin, 1.0)


def _set(b, **kw):
    for k, v in kw.items():
        k = k.replace("_", " ")
        if k in b.inputs:
            b.inputs[k].default_value = v


def _mat(name, hexcol, rough, sheen=0.0, sheen_rough=0.5, weave=0.0, scale=60.0, darken=0.0, spec=0.3, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    base = srgb(hexcol)
    _set(b, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=sheen_rough, Specular_IOR_Level=spec, Coat_Weight=coat)
    if weave > 0:
        # variation de trame douce (basse fréquence, pas de bump haute fréquence) + vieillissement
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 6.0
        nz.inputs["Detail"].default_value = 3.0
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.inputs["Scale"].default_value = scale * 0.25
        wv.inputs["Distortion"].default_value = 1.5
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        tc2 = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc2.outputs["Object"], nz.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[6].default_value = base
        gray = nt.nodes.new("ShaderNodeMapRange")
        gray.inputs["From Min"].default_value = 0.0
        gray.inputs["From Max"].default_value = 1.0
        gray.inputs["To Min"].default_value = 1.0 - darken
        gray.inputs["To Max"].default_value = 1.0
        nt.links.new(nz.outputs["Fac"], gray.inputs["Value"])
        g2 = nt.nodes.new("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            nt.links.new(gray.outputs["Result"], g2.inputs[ch])
        nt.links.new(g2.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = weave
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(wv.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = base
    return m


def apply(ctx):
    mats = {
        "cloth": _mat("cloth_jacket", "#D9A21B", 0.82, sheen=0.5, sheen_rough=0.45, weave=0.12, scale=70, darken=0.10),
        "cloth_pants": _mat("cloth_pants", "#2A3A63", 0.78, sheen=0.35, sheen_rough=0.5, weave=0.15, scale=90, darken=0.12),
        "cloth_shirt": _mat("cloth_shirt", "#EFE6D2", 0.9, sheen=0.4, sheen_rough=0.5, weave=0.06, scale=120, darken=0.05),
        "shoe": _mat("shoe", "#ECE8E0", 0.5, sheen=0.0, spec=0.45, coat=0.2, weave=0.05, scale=40, darken=0.06),
        "shoe_sole": _mat("shoe_sole", "#F4F0E8", 0.6, spec=0.35),
        "accent": _mat("accent", "#F0624D", 0.55, sheen=0.2, spec=0.4),
    }
    for o in ctx.meshes:
        k = o.get("mat")
        if k is None or k in SKIN_LABELS:
            continue
        if k not in mats:
            if not re.match(r"^(cloth|shoe|accent)", str(k)):
                k = "cloth"
            elif k.startswith("shoe"):
                k = "shoe"
            elif k.startswith("accent"):
                k = "accent"
            else:
                k = "cloth"
        o.data.materials.clear()
        o.data.materials.append(mats[k])
