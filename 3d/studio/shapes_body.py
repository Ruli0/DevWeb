"""AGENTS FORMES 1 : corps (tronc, bassin, bras, jambes, mains, pieds). Propriétaire unique de ce fichier.
Contrat : build(ctx) crée des meshes, les lie aux os (bind_rigid/bind_weights), finish(ctx, obj, '<mat>').
Noms d'objets : Body_*, Hand_*, Foot_*. Le Head est fait par shapes_head.py."""
from .common import ellipsoid, limb, bind_rigid, finish


def build(ctx):
    o = ellipsoid("Body_Torso", (0, 0, 1.28), (0.17, 0.10, 0.22)); bind_rigid(ctx, o, "chest"); finish(ctx, o, "cloth")
    o = ellipsoid("Body_Pelvis", (0, 0, 1.0), (0.16, 0.10, 0.12)); bind_rigid(ctx, o, "hips"); finish(ctx, o, "cloth")
    o = limb("Body_Neck", (0, 0, 1.45), (0, 0, 1.58), 0.045, 0.04); bind_rigid(ctx, o, "neck"); finish(ctx, o, "skin")
    for s, x in (("L", 1), ("R", -1)):
        o = limb(f"Body_UpperArm_{s}", (0.19 * x, 0, 1.42), (0.21 * x, 0, 1.15), 0.045, 0.038); bind_rigid(ctx, o, f"upperarm.{s}"); finish(ctx, o, "cloth")
        o = limb(f"Body_Forearm_{s}", (0.21 * x, 0, 1.15), (0.22 * x, 0, 0.90), 0.036, 0.03); bind_rigid(ctx, o, f"forearm.{s}"); finish(ctx, o, "skin")
        o = ellipsoid(f"Hand_{s}", (0.23 * x, 0, 0.82), (0.03, 0.04, 0.075)); bind_rigid(ctx, o, f"hand.{s}"); finish(ctx, o, "skin")
        o = limb(f"Body_Thigh_{s}", (0.09 * x, 0, 0.95), (0.09 * x, 0, 0.52), 0.075, 0.055); bind_rigid(ctx, o, f"thigh.{s}"); finish(ctx, o, "cloth")
        o = limb(f"Body_Shin_{s}", (0.09 * x, 0, 0.52), (0.09 * x, 0, 0.10), 0.052, 0.04); bind_rigid(ctx, o, f"shin.{s}"); finish(ctx, o, "cloth")
        o = ellipsoid(f"Foot_{s}", (0.09 * x, -0.05, 0.05), (0.045, 0.12, 0.05)); bind_rigid(ctx, o, f"foot.{s}"); finish(ctx, o, "shoe")
