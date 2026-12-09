"""AGENTS FACIAL 1 : expressions et bouche (shape keys sur "Head", visèmes, sourire, froncement, joues, jeu de la bouche).
Propriétaire unique de ce fichier. Contrat : apply(ctx) crée les shape keys ET les anime sur ctx.frames
(séquence de parole + émotions lisibles). Ne touche PAS aux yeux/paupières/sourcils (face_eyes.py)."""
import bpy
from .common import deg  # noqa: F401


def _key(head, name):
    if head.data.shape_keys is None:
        head.shape_key_add(name="Basis")
    return head.shape_key_add(name=name, from_mix=False)


def apply(ctx):
    head = bpy.data.objects["Head"]
    jaw = _key(head, "jaw_open")
    for i, v in enumerate(head.data.vertices):
        if v.co.z < 1.64 and v.co.y < -0.02:  # bas du visage, devant
            jaw.data[i].co = v.co + type(v.co)((0, 0, -0.025 * (1.64 - v.co.z) / 0.09))
    f0, f1 = ctx.frames
    for f in range(f0, f1 + 1, 3):
        jaw.value = 0.5 + 0.5 * __import__("math").sin(f * 0.9)
        jaw.keyframe_insert("value", frame=f)
