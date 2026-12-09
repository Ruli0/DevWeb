"""AGENTS ANIMATION 2 : mouvement secondaire (bras, mains, cou, tête, respiration, overlap/follow-through).
Propriétaire unique. Os : shoulder.*, upperarm.*, forearm.*, hand.*, neck, head.
Convention (os verticaux) : x = balancer avant/arrière, y = torsion verticale, z = inclinaison latérale.
Cycle 48 frames, p = 2π·i/n ; bras L en opposition de la jambe L (thigh.L.x = A·sin p)."""
import math
from .common import key_rot, deg

LAG = 0.3  # retard de phase main/avant-bras (overlap)


def animate(ctx):
    f0, f1 = ctx.frames
    n = f1 - f0
    for i in range(0, n + 1, 2):
        f, p = f0 + i, 2 * math.pi * i / n
        for s, ph in (("L", 0.0), ("R", math.pi)):
            q = p + ph
            swing = -math.sin(q)                      # bras L : -sin(p), opposé à la jambe L
            fwd = max(0.0, -math.sin(q - 0.35))
            sign = 1 if s == "L" else -1
            key_rot(ctx, f"shoulder.{s}", f, x=deg(3) * math.sin(q + 0.6), z=sign * deg(0.8) * math.sin(2 * p))
            key_rot(ctx, f"upperarm.{s}", f, x=deg(25) * swing, z=sign * deg(2.5))
            key_rot(ctx, f"forearm.{s}", f, x=-(deg(10) + deg(20) * fwd))
            key_rot(ctx, f"hand.{s}", f, x=deg(8) * -math.sin(q - LAG - 0.5), z=sign * deg(2) * math.sin(q - LAG))
        # tête stabilisée : chest.y = -8°·sin p -> neck +4.5°, head +3.5°
        breath = math.sin(p * 2 + 0.8)  # respiration ~2 par cycle
        key_rot(ctx, "neck", f, x=deg(0.8) * breath + deg(1.0) * math.sin(p + 0.3),
                y=deg(4.5) * math.sin(p), z=deg(0.8) * math.sin(p - 0.5))
        key_rot(ctx, "head", f, x=deg(1.5) * math.cos(2 * p) + deg(1.0) * math.sin(p + 0.9),
                y=deg(3.5) * math.sin(p), z=deg(1.2) * math.sin(p + 0.7))
