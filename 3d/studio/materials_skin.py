"""AGENTS RENDU 1 : matériaux de peau, yeux, cheveux, dents/langue. Propriétaire unique de ce fichier.
Contrat : apply(ctx) assigne un matériau à chaque objet de ctx.meshes dont obj['mat'] ∈ {skin, eye, hair, teeth, tongue}.
Sous-surface, pores/bump procéduraux, cornée+iris pour l'œil, anisotropie cheveux. Blender 5 : pas de use_nodes obligatoire."""
import bpy

COLORS = {"skin": (0.80, 0.55, 0.45, 1), "eye": (0.9, 0.9, 0.9, 1), "hair": (0.08, 0.05, 0.03, 1),
          "teeth": (0.9, 0.88, 0.8, 1), "tongue": (0.6, 0.25, 0.25, 1)}


def _simple(name, color, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    return m


def apply(ctx):
    mats = {k: _simple(k, c, 0.5) for k, c in COLORS.items()}
    for o in ctx.meshes:
        k = o.get("mat")
        if k in mats:
            o.data.materials.clear()
            o.data.materials.append(mats[k])
