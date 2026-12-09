"""AGENTS ANIMATION 1 : locomotion (cycle de marche en place sur ctx.frames, 1 cycle bouclable).
Propriétaire unique. Possède les os : root, hips, spine, chest, thigh.*, shin.*, foot.*.
Ne touche PAS à shoulder/upperarm/forearm/hand/neck/head (anim_secondary.py). Contrat : animate(ctx)."""
import math
from .common import key_rot, key_loc, deg


def animate(ctx):
    f0, f1 = ctx.frames
    n = f1 - f0
    for i in range(0, n + 1, 4):
        f, p = f0 + i, 2 * math.pi * i / n
        for s, ph in (("L", 0), ("R", math.pi)):
            key_rot(ctx, f"thigh.{s}", f, x=deg(28) * math.sin(p + ph))
            key_rot(ctx, f"shin.{s}", f, x=deg(35) * max(0, -math.sin(p + ph + 0.6)))
            key_rot(ctx, f"foot.{s}", f, x=-deg(10) * math.sin(p + ph))
        key_loc(ctx, "hips", f, z=0.015 * math.cos(2 * p))
        key_rot(ctx, "spine", f, z=deg(4) * math.sin(p))
