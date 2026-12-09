"""AGENTS RENDU 2 (a) : matériaux vêtements/chaussures/accessoires. Propriétaire unique de ce fichier
(le même agent possède aussi stage.py : lumière, caméras, fond, color management).
Contrat : apply(ctx) assigne un matériau aux objets avec obj['mat'] ∈ {cloth, shoe, accent, ...}."""
import bpy

COLORS = {"cloth": (0.12, 0.25, 0.45, 1), "shoe": (0.05, 0.05, 0.05, 1), "accent": (0.8, 0.6, 0.1, 1)}


def apply(ctx):
    mats = {}
    for k, c in COLORS.items():
        m = bpy.data.materials.new(k)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = c
        b.inputs["Roughness"].default_value = 0.7
        mats[k] = m
    for o in ctx.meshes:
        k = o.get("mat")
        if k in mats:
            o.data.materials.clear()
            o.data.materials.append(mats[k])
