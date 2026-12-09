"""AGENTS RENDU 2 (b) : lumière, caméras, fond, color management. Propriétaire unique (avec materials_outfit.py).
CONTRAT : setup(ctx) doit remplir ctx.cameras = {"full": cam, "three_quarter": cam, "face": cam}
  - full : plan d'ensemble de face ; three_quarter : 3/4 ; face : gros plan visage (pour juger l'animation faciale).
Les caméras doivent être créées dans la scène ; ctx.bounds = (min, max) du personnage est fourni."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import render as R  # noqa: E402
from mathutils import Vector  # noqa: E402


def setup(ctx):
    sc = ctx.scene
    mn, mx = ctx.bounds
    R.build_stage(sc, mn, mx)
    R.add_lighting(sc, mn, mx, None)
    ctx.cameras = {}
    for name, az in (("full", 0), ("three_quarter", 35)):
        c = R.add_camera(sc, mn, mx, 50, az, 6)
        c.name = name
        ctx.cameras[name] = c
    fmn, fmx = Vector((-0.12, -0.12, 1.55)), Vector((0.12, 0.12, 1.80))
    c = R.add_camera(sc, fmn, fmx, 85, 0, 0)
    c.name = "face"
    ctx.cameras["face"] = c
