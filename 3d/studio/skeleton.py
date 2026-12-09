"""Squelette de référence (échelle 1.8 m, Z haut, le personnage regarde -Y, côté gauche = +X).
Rotation autour de l'axe X local = balancer d'avant en arrière (os verticaux)."""
import bpy
from mathutils import Vector

# nom: (head, tail, parent)
BONES = {
    "root":        ((0, 0, 0),        (0, 0, 0.10),      None),
    "hips":        ((0, 0, 0.95),     (0, 0, 1.05),      "root"),
    "spine":       ((0, 0, 1.05),     (0, 0, 1.25),      "hips"),
    "chest":       ((0, 0, 1.25),     (0, 0, 1.45),      "spine"),
    "neck":        ((0, 0, 1.45),     (0, 0, 1.55),      "chest"),
    "head":        ((0, 0, 1.55),     (0, 0, 1.79),      "neck"),
    "thigh.L":     ((0.09, 0, 0.95),  (0.09, 0, 0.52),   "hips"),
    "shin.L":      ((0.09, 0, 0.52),  (0.09, 0, 0.09),   "thigh.L"),
    "foot.L":      ((0.09, 0, 0.09),  (0.09, -0.16, 0.04), "shin.L"),
    "thigh.R":     ((-0.09, 0, 0.95), (-0.09, 0, 0.52),  "hips"),
    "shin.R":      ((-0.09, 0, 0.52), (-0.09, 0, 0.09),  "thigh.R"),
    "foot.R":      ((-0.09, 0, 0.09), (-0.09, -0.16, 0.04), "shin.R"),
    "shoulder.L":  ((0.05, 0, 1.42),  (0.19, 0, 1.42),   "chest"),
    "upperarm.L":  ((0.19, 0, 1.42),  (0.21, 0, 1.15),   "shoulder.L"),
    "forearm.L":   ((0.21, 0, 1.15),  (0.22, 0, 0.90),   "upperarm.L"),
    "hand.L":      ((0.22, 0, 0.90),  (0.23, 0, 0.74),   "forearm.L"),
    "shoulder.R":  ((-0.05, 0, 1.42), (-0.19, 0, 1.42),  "chest"),
    "upperarm.R":  ((-0.19, 0, 1.42), (-0.21, 0, 1.15),  "shoulder.R"),
    "forearm.R":   ((-0.21, 0, 1.15), (-0.22, 0, 0.90),  "upperarm.R"),
    "hand.R":      ((-0.22, 0, 0.90), (-0.23, 0, 0.74),  "forearm.R"),
}


def build(ctx):
    arm = bpy.data.armatures.new("Rig")
    rig = bpy.data.objects.new("Rig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (h, t, parent) in BONES.items():
        b = arm.edit_bones.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        if parent:
            b.parent = arm.edit_bones[parent]
    for b in arm.edit_bones:  # axe X local = X monde (sauf os horizontaux)
        d = (b.tail - b.head).normalized()
        z = Vector((1, 0, 0)).cross(d)
        b.align_roll(z if z.length > 0.1 else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode="OBJECT")
    ctx.rig = rig
    return rig
