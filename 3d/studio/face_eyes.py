"""AGENTS FACIAL 2 : yeux, paupières, clignements, regard, sourcils (micro-expressions).
Propriétaire unique de ce fichier. Contrat : apply(ctx) anime Eye_L/Eye_R (rotation), clignement, sourcils sur ctx.frames.
Ne touche PAS aux shape keys de bouche (face_expressions.py). Peut ajouter des objets paupières/sourcils/cils."""
import math
import bpy


def apply(ctx):
    f0, f1 = ctx.frames
    for s in ("L", "R"):
        e = bpy.data.objects[f"Eye_{s}"]
        e.rotation_mode = "XYZ"
        for f, z in ((f0, 0.0), ((f0 + f1) // 2, 0.25), (f1, 0.0)):
            e.rotation_euler = (0, 0, z)
            e.keyframe_insert("rotation_euler", frame=f)
