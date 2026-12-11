"""Lumière, caméras, fond, color management. Caméras : full, three_quarter (inchangés), face (85 mm carré, z 1.515->1.845)."""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import bpy  # noqa: E402
import render as R  # noqa: E402
from . import toon  # noqa: E402
from mathutils import Vector  # noqa: E402


def _tune_lights(sc):
    """Key chaude douce, fill froide faible, rim froid net (détache le pantalon marine)."""
    for o in sc.objects:
        if o.type != "LIGHT":
            continue
        if o.name == "Key":
            o.data.energy *= 1.1
            o.data.color = (1.0, 0.94, 0.86)
        elif o.name == "Fill":
            o.data.energy *= 0.8
            o.data.color = (0.80, 0.88, 1.0)
        elif o.name == "Rim":
            o.data.color = (0.72, 0.84, 1.0)
            o.data.energy *= 1.25
            o.data.size *= 0.6


def _face_camera(sc, rig):
    """85 mm carré, cadre ~0.34 m ; attaché au bone head (Copy Location x,z avec offset) -> cadrage stable malgré le rebond."""
    cd = bpy.data.cameras.new("FaceCam")
    cd.lens = 85
    cd.sensor_width = 36
    cd.sensor_fit = "AUTO"
    cam = bpy.data.objects.new("face", cd)
    sc.collection.objects.link(cam)
    hz = 1.55                                   # queue/tête du bone head au repos
    cam.location = (0, -0.85, 1.675 - hz)       # offset relatif au bone
    cam.rotation_euler = (math.pi / 2, 0, 0)
    tgt = bpy.data.objects.new("Face_focus", None)
    sc.collection.objects.link(tgt)
    tgt.location = (0, -0.086, 1.69 - hz)
    for o, axes in ((cam, (True, False, True)), (tgt, (True, True, True))):
        if rig is not None and "head" in rig.pose.bones:
            c = o.constraints.new("COPY_LOCATION")
            c.target, c.subtarget = rig, "head"
            c.use_x, c.use_y, c.use_z = axes
            c.use_offset = True
            c.target_space = c.owner_space = "WORLD"
    cd.dof.use_dof = False                      # cel : pas de flou (toon.py)
    cd.dof.focus_object = tgt
    cd.dof.aperture_fstop = 16
    return cam


def setup(ctx):
    sc = ctx.scene
    mn, mx = ctx.bounds
    R.build_stage(sc, mn, mx)
    R.add_lighting(sc, mn, mx, None)
    _tune_lights(sc)
    ctx.cameras = {}
    for name, az in (("full", 0), ("three_quarter", 35)):
        c = R.add_camera(sc, mn, mx, 50, az, 6)
        c.name = name
        # cadrage serré : personnage >= 300 px en 640x360
        ctr = (mn + mx) / 2
        c.location = ctr + (c.location - ctr) * 0.90
        ctx.cameras[name] = c
    ctx.cameras["face"] = _face_camera(sc, ctx.rig)
    sc.camera = ctx.cameras["full"]
    # cel : vue Standard, pas de denoise, contours ; APRÈS les matériaux (déjà faits avant stage dans le pipeline)
    toon.configure_cycles_for_toon(sc)
    toon.apply_outlines(ctx)
