"""AGENTS ANIMATION 2 : mouvement secondaire (bras, mains, cou, tête, respiration, overlap/follow-through).
Propriétaire unique. Os : shoulder.*, upperarm.*, forearm.*, hand.*, neck, head.
Convention (os verticaux, y local = long de l'os) : x = balancer avant/arrière (+ = vers l'arrière +Y monde),
y = torsion verticale, z = inclinaison latérale. Même phase que anim_locomotion : p = 2π·i/n, n = f1-f0, une clé par frame.
Contrat avec anim_locomotion (sans import) : hips y = -6°·sin p, spine y = +7°·sin p, chest y = +7°·sin p ;
ici neck y = -4.5°·sin p, head y = -3.5°·sin p -> torsion monde de la tête = 0. Si locomotion change, suivre.
Bras L = +25°·sin p (contralatéral à la jambe L : thigh.L.x = A·sin p), abduction L z -8° / R z +8°."""
import math
from .common import key_rot, deg

LAG = 0.3  # retard de phase main (overlap)


def animate(ctx):
    f0, f1 = ctx.frames
    n = f1 - f0
    for i in range(0, n + 1):
        f, p = f0 + i, 2 * math.pi * i / n
        for s, ph in (("L", 0.0), ("R", math.pi)):
            q = p + ph
            sign = 1 if s == "L" else -1
            swing = math.sin(q)                              # + = bras vers l'arrière
            fwd = max(0.0, -math.sin(q - 0.35))              # bras vers l'avant (retard) -> coude plus plié
            key_rot(ctx, f"shoulder.{s}", f, x=deg(2) * math.sin(q + 0.6), z=sign * deg(0.8) * math.sin(2 * p))
            key_rot(ctx, f"upperarm.{s}", f, x=deg(22.5) * swing, z=-sign * deg(8))
            key_rot(ctx, f"forearm.{s}", f, x=-(deg(18) + deg(22) * fwd))
            key_rot(ctx, f"hand.{s}", f, x=deg(10) * -math.sin(q - LAG - 0.5) - deg(4), z=sign * deg(2) * math.sin(q - LAG))
        breath = math.sin(p * 2 + 0.8)  # respiration ~2 par cycle
        key_rot(ctx, "neck", f, x=deg(0.8) * breath, y=-deg(4.5) * math.sin(p), z=deg(0.5) * math.sin(p - 0.5))  # inclinaison portée par head
        key_rot(ctx, "head", f, x=-deg(2) + deg(1.2) * math.cos(2 * p) + deg(0.8) * math.sin(p + 0.9),
                y=-deg(3.5) * math.sin(p), z=deg(4) + deg(0.6) * math.sin(p + 0.7))
