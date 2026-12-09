"""AGENTS ANIMATION 2 : mouvement secondaire (bras, mains, cou, tête, respiration, overlap/follow-through, personnalité).
Propriétaire unique. Possède les os : shoulder.*, upperarm.*, forearm.*, hand.*, neck, head.
Ne touche PAS à root/hips/spine/chest/thigh/shin/foot (anim_locomotion.py). Contrat : animate(ctx)."""
import math
from .common import key_rot, deg


def animate(ctx):
    f0, f1 = ctx.frames
    n = f1 - f0
    for i in range(0, n + 1, 4):
        f, p = f0 + i, 2 * math.pi * i / n
        for s, ph in (("L", math.pi), ("R", 0)):
            key_rot(ctx, f"upperarm.{s}", f, x=deg(22) * math.sin(p + ph))
            key_rot(ctx, f"forearm.{s}", f, x=-deg(12) - deg(10) * math.sin(p + ph))
        key_rot(ctx, "head", f, z=deg(3) * math.sin(p + 0.5))
