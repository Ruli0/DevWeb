"""Lumière du café en soirée + 3 caméras (it.5). Ne rend rien.

setup(scene, cafe, mila_bounds) -> {'wide','face','cup'}
  cafe          : SimpleNamespace du layout (root, objs, anchors) ou None (valeurs par défaut de DIRECTION §2).
                  anchors lues si présentes : mila_spot, window_center, bar_top_center, table_cup, camera_wide, camera_cup.
                  Les objets du layout dont le nom contient 'lamp'/'suspension' reçoivent une source ponctuelle chaude.
  mila_bounds   : (mn, mx) monde de Mila.
Repère : +Y fond de salle, Mila regarde -Y (vers les caméras). Chaque caméra a cam['look_target'] (regard de Mila).
"""
import math
import bpy
from mathutils import Vector

WARM = (1.0, 0.62, 0.30)         # ~2800 K linéaire
WARM_KEY = (1.0, 0.66, 0.36)     # ~3000 K
BLUE = (0.30, 0.45, 1.0)         # bleu nuit froid
HDRI = "pond_bridge_night"
HDRI_TINT = (0.6, 0.8, 1.0)
import os
GAZE_BIAS = Vector((float(os.environ.get("GAZE_X", "0.0")), 0.0, 0.0))   # compense le regard qui part vers -X (mesuré)
HAIR_LOD = {"wide": "half", "face": "full", "cup": "half"}


def set_hair_lod_for(view: str) -> str:
    return HAIR_LOD.get(view, "half")


def _anchor(cafe, key, default):
    a = getattr(cafe, "anchors", None) or {}
    return Vector(a[key]) if key in a else Vector(default)


def _hdri_file(asset_id=HDRI):
    import os
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "polyhaven", "hdris", asset_id)
    for f in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if f.lower().endswith((".hdr", ".exr")):
            return os.path.join(root, f)
    return None


def _world(scene):
    """HDRI nuit visible uniquement par les rayons caméra ; sinon quasi noir (pas de bruit indirect)."""
    w = bpy.data.worlds.new("CafeSoir")
    scene.world = w
    nt = w.node_tree
    if nt is None:
        w.use_nodes = True
        nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    dark = nt.nodes.new("ShaderNodeBackground")
    dark.inputs["Color"].default_value = (0.002, 0.003, 0.006, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(dark.outputs["Background"], mix.inputs[1])
    path = _hdri_file()
    if path:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(path, check_existing=True)
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs["B"].default_value = (*HDRI_TINT, 1)
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 1.0
        nt.links.new(tc.outputs["Generated"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], mul.inputs["A"])
        nt.links.new(mul.outputs["Result"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], mix.inputs[2])
    else:
        nt.links.new(dark.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _dim_window(strength=0.9):
    """Fenêtre : dégradé nuit (bas sombre, haut un peu plus bleu) au lieu d'un aplat émissif."""
    for o in bpy.data.objects:
        if o.name.startswith("Window_night") and o.type == "MESH" and o.data.materials:
            m = o.data.materials[0]
            nt = m.node_tree
            em = next((n for n in nt.nodes if n.type == "EMISSION"), None)
            if em is None:
                continue
            tc = nt.nodes.new("ShaderNodeTexCoord")
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 3.0
            e = ramp.color_ramp.elements
            e[0].position, e[0].color = 0.0, (0.004, 0.008, 0.03, 1)
            e[1].position, e[1].color = 1.0, (0.03, 0.07, 0.26, 1)
            nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
            nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
            em.inputs["Strength"].default_value = strength


def _aim(o, target):
    t = bpy.data.objects.new(o.name + "_target", None)
    bpy.context.scene.collection.objects.link(t)
    t.location = target
    c = o.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = t, "TRACK_NEGATIVE_Z", "UP_Y"
    return t


def _area(scene, name, loc, target, watts, size, color, size_y=None):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.color = watts, color
    if size_y:
        d.shape, d.size, d.size_y = "RECTANGLE", size, size_y
    else:
        d.size = size
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = loc
    _aim(o, target)
    return o


def _point(scene, name, loc, watts, color, radius=0.06):
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size = watts, color, radius
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = loc
    return o


def _camera(scene, name, loc, target, lens, fstop):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = lens, 36
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    t = _aim(cam, target)
    cd.dof.use_dof = True
    cd.dof.focus_object = t
    cd.dof.aperture_fstop = fstop
    cam["look_target"] = tuple(Vector(loc) + GAZE_BIAS)
    return cam


def setup(scene, cafe, mila_bounds):
    mn, mx = Vector(mila_bounds[0]), Vector(mila_bounds[1])
    c = (mn + mx) / 2
    h = max(mx.z - mn.z, 0.5)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    _world(scene)
    vs = scene.view_settings
    vs.view_transform, vs.look, vs.exposure = "AgX", "None", -1.0
    _dim_window()

    head = Vector((c.x, c.y, mn.z + h * 0.865))
    win = _anchor(cafe, "window_center", (1.0, 4.0, 1.65))
    bar = _anchor(cafe, "bar_top_center", (3.0, 2.0, 1.05))

    # --- chaud : suspension(s) du layout, sinon position par défaut au-dessus du bar
    lamps = [o for o in getattr(cafe, "objs", []) or [] if any(k in o.name.lower() for k in ("hanging", "suspension", "lamp"))]
    pos = [o.matrix_world.translation.copy() - Vector((0, 0, 0.45)) for o in lamps[:1]] or [Vector((bar.x - 0.7, bar.y - 0.6, 2.0))]
    for i, p in enumerate(pos):
        _point(scene, f"Susp_{i}", p, 90, WARM, 0.08)
    # key latérale côté bar (+X), 3/4 face, sur Mila
    _area(scene, "KeyBar", head + Vector((1.6, -1.2, 0.5)), head, 150, 0.9, WARM_KEY)
    # lampe du comptoir (petit spot chaud bas sur le bar, ambiance)
    _point(scene, "LampeComptoir", bar + Vector((-0.2, -0.3, 0.45)), 35, WARM, 0.05)
    # --- froid : baie (area derrière) + rim bleu sur Mila
    _area(scene, "Baie", win + Vector((0, -0.15, 0)), win + Vector((0, -4.0, -0.4)), 40, 3.0, BLUE, size_y=1.5)
    _area(scene, "RimBleu", head + Vector((-0.9, 1.6, 0.6)), head, 110, 0.7, BLUE)
    # --- fill faible côté caméra (froid-neutre)
    _area(scene, "Fill", head + Vector((-1.3, -2.2, 0.2)), head, 14, 1.8, (0.75, 0.8, 1.0))

    # --- caméras
    vfov = lambda lens: 2 * math.atan(36 / aspect / 2 / lens)
    wide_loc = _anchor(cafe, "camera_wide", (c.x + 0.6, c.y - 4.1, 1.25))
    wide = _camera(scene, "Cam_wide", wide_loc, Vector((c.x + 0.6, c.y + 0.6, 1.0)), 28, 5.6)
    d = (0.40 / 2) / math.tan(vfov(85) / 2)
    off = Vector((-0.10, -1.0, 0.03)).normalized() * d
    face = _camera(scene, "Cam_face", head + off, head, 85, 2.8)
    tc = _anchor(cafe, "table_cup", (-1.9, 1.2, 0.78))
    cup_loc = _anchor(cafe, "camera_cup", tuple(tc + Vector((0.55, -1.15, 0.30))))
    cup = _camera(scene, "Cam_cup", cup_loc, tc + Vector((0.0, 0.0, 0.07)), 85, 4.0)
    scene.camera = wide
    return {"wide": wide, "face": face, "cup": cup}


def configure_cycles(scene, spp: int = 16, res: tuple = (1280, 720)) -> None:
    spp = max(8, min(24, spp))
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.04
    cy.adaptive_min_samples = 8
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except (TypeError, AttributeError):
        pass
    cy.max_bounces = 5
    cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 4, 4, 4
    cy.sample_clamp_indirect = 3.0
    cy.sample_clamp_direct = 0.0
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.use_light_tree = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.view_settings.view_transform = "AgX"
