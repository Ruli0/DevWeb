"""Lumière, caméras, fond, color management. Caméras : full, three_quarter (inchangés), face (85 mm carré, z 1.515->1.845)."""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import bpy  # noqa: E402
import render as R  # noqa: E402
from mathutils import Vector  # noqa: E402


def _floor_glow(sc, mn, mx):
    """Disque lumineux doux sous le personnage : sol un peu plus clair qui détache les jambes."""
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    bpy.ops.mesh.primitive_plane_add(size=5.0, location=(cx, cy, mn.z + 0.002))
    g = bpy.context.active_object
    g.name = "FloorGlow"
    g.visible_shadow = False
    m = bpy.data.materials.new("FloorGlow")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.30, 0.34, 0.42, 1)
    em.inputs["Strength"].default_value = 0.55
    mix = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    nt.links.new(gr.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    g.data.materials.append(m)
    g.visible_glossy = g.visible_diffuse = g.visible_transmission = False
    return g


def _tune_lights(sc):
    """Key chaude douce, fill froide faible, rim froid net (détache le pantalon marine)."""
    for o in sc.objects:
        if o.type != "LIGHT":
            continue
        if o.name == "Key":
            o.data.energy *= 1.1
            o.data.color = (1.0, 0.92, 0.82)
        elif o.name == "Fill":
            o.data.energy *= 0.8
            o.data.color = (0.80, 0.88, 1.0)
        elif o.name == "Rim":
            o.data.color = (0.72, 0.84, 1.0)
            o.data.energy *= 1.25
            o.data.size *= 0.6


def _face_camera(sc):
    cd = bpy.data.cameras.new("FaceCam")
    cd.lens = 85
    cd.sensor_width = 36
    cd.sensor_fit = "AUTO"
    cam = bpy.data.objects.new("face", cd)
    sc.collection.objects.link(cam)
    cam.location = (0, -0.78, 1.68)
    cam.rotation_euler = (math.pi / 2, 0, 0)   # regarde +Y, horizontal
    tgt = bpy.data.objects.new("Face_focus", None)
    sc.collection.objects.link(tgt)
    tgt.location = (0, -0.086, 1.69)            # yeux
    cd.dof.use_dof = True
    cd.dof.focus_object = tgt
    cd.dof.aperture_fstop = 4.5                 # légère profondeur de champ (oreilles/cheveux arrière doux)
    return cam


def setup(ctx):
    sc = ctx.scene
    mn, mx = ctx.bounds
    R.build_stage(sc, mn, mx)
    R.add_lighting(sc, mn, mx, None)
    _tune_lights(sc)
    _floor_glow(sc, mn, mx)
    ctx.cameras = {}
    for name, az in (("full", 0), ("three_quarter", 35)):
        c = R.add_camera(sc, mn, mx, 50, az, 6)
        c.name = name
        ctx.cameras[name] = c
    ctx.cameras["face"] = _face_camera(sc)
    sc.camera = ctx.cameras["full"]
    # color management
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
