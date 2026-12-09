"""AGENTS FORMES 2 : tête, yeux, nez, oreilles, cheveux, accessoires. Propriétaire unique de ce fichier.
CONTRAT FACIAL (les agents faciaux en dépendent) :
  - un objet "Head" (mesh dense, ≥ 3000 sommets, visage vers -Y) lié à l'os "head", étiquette skin
  - "Eye_L" / "Eye_R" (+X = gauche) liés à "head", origine au centre du globe, étiquette eye
  - la bouche peut être modélisée dans Head ou en objets séparés "Mouth_*" / "Teeth_*" / "Tongue"
Les formes sont rigides par os ; Head porte les shape keys (créées par les agents faciaux)."""
from .common import ellipsoid, bind_rigid, finish


def build(ctx):
    h = ellipsoid("Head", (0, 0, 1.67), (0.095, 0.11, 0.12), u=96, v=64)
    bind_rigid(ctx, h, "head"); finish(ctx, h, "skin", subsurf=0)
    for s, x in (("L", 1), ("R", -1)):
        e = ellipsoid(f"Eye_{s}", (0.036 * x, -0.095, 1.69), (0.017, 0.017, 0.017), u=32, v=16)
        bind_rigid(ctx, e, "head"); finish(ctx, e, "eye", subsurf=0)
    n = ellipsoid("Nose", (0, -0.112, 1.655), (0.014, 0.02, 0.022)); bind_rigid(ctx, n, "head"); finish(ctx, n, "skin")
    c = ellipsoid("Hair", (0, 0.012, 1.71), (0.102, 0.108, 0.098), u=48, v=24); bind_rigid(ctx, c, "head"); finish(ctx, c, "hair")
