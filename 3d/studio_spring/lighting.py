"""Eclairage de soirée + 3 caméras pour Spring (it.4). Ne rend rien.

setup(scene, bounds) -> {'full','three_quarter','face'} ; bounds = (mn, mx) (Vector/tuple) du personnage.
Spring regarde -Y ; les caméras sont donc côté -Y. Chaque caméra expose la propriété perso
`look_target` (Vector monde) : point que l'os `look` du rig doit viser (regard vers la caméra).
"""
import math
import bpy
from mathutils import Vector

KEY_COLOR = (1.0, 0.69, 0.40)     # ~3000 K (linéaire)
RIM_COLOR = (0.55, 0.70, 1.0)     # froid
FILL_COLOR = (0.60, 0.70, 1.0)
WORLD_COLOR = (0.012, 0.020, 0.045)   # bleu nuit uniforme


def _world(scene):
    w = bpy.data.worlds.new("Soiree")
    scene.world = w
    nt = w.node_tree
    if nt is None:                      # 5.x : use_nodes déprécié, arbre créé d'office
        w.use_nodes = True
        nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*WORLD_COLOR, 1)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _area(scene, name, loc, target, energy, size, color):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size, d.color = energy, size, color
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = loc
    t = bpy.data.objects.new(name + "_target", None)
    scene.collection.objects.link(t)
    t.location = target
    c = o.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = t, "TRACK_NEGATIVE_Z", "UP_Y"
    return o


def _camera(scene, name, loc, target, lens, fstop=5.6):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = lens, 36
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    t = bpy.data.objects.new(name + "_target", None)
    scene.collection.objects.link(t)
    t.location = target
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = t, "TRACK_NEGATIVE_Z", "UP_Y"
    cd.dof.use_dof = True
    cd.dof.focus_object = t
    cd.dof.aperture_fstop = fstop
    cam["look_target"] = tuple(loc)
    return cam


def setup(scene, bounds):
    mn, mx = Vector(bounds[0]), Vector(bounds[1])
    c = (mn + mx) / 2
    h = max(mx.z - mn.z, 0.5)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    _world(scene)

    # Look : AgX, exposition douce (soirée)
    vs = scene.view_settings
    vs.view_transform, vs.look, vs.exposure = "AgX", "None", 0.0

    # Lumières (distances relatives à la hauteur ; Spring h=1,37)
    head = Vector((c.x, c.y, mn.z + h * 0.86))
    s = h
    _area(scene, "Key", c + Vector((-1.1, -1.3, 0.55)) * s, head, 260 * s * s, 0.9 * s, KEY_COLOR)
    _area(scene, "Fill", c + Vector((1.5, -1.6, 0.1)) * s, c, 22 * s * s, 1.6 * s, FILL_COLOR)
    _area(scene, "Rim", c + Vector((0.9, 1.4, 0.9)) * s, head, 220 * s * s, 0.6 * s, RIM_COLOR)

    # Caméras
    fov_v = lambda lens: 2 * math.atan(36 / aspect / 2 / lens)
    # plein pied 50 mm, contre-plongée nulle, marge 1.2
    dist = (h * 1.25 / 2) / math.tan(fov_v(50) / 2)
    full = _camera(scene, "Cam_full", Vector((c.x, c.y - dist, mn.z + h * 0.5 + 0.03 * h)),
                   Vector((c.x, c.y, mn.z + h * 0.5)), 50, 8.0)
    # trois-quarts 70 mm, azimut 35 deg côté +X... cadrage taille/poitrine
    az = math.radians(35)
    d34 = (h * 0.72 / 2) / math.tan(fov_v(70) / 2)
    tgt = Vector((c.x, c.y, mn.z + h * 0.68))
    tq = _camera(scene, "Cam_3q", tgt + Vector((math.sin(az), -math.cos(az), 0.06)) * d34, tgt, 70, 5.6)
    # visage 85 mm : tête (~0,30 m de haut) cadrée avec marge
    face_c = Vector((c.x, c.y, mn.z + h * 0.865))
    dface = (0.40 / 2) / math.tan(fov_v(85) / 2)
    face = _camera(scene, "Cam_face", face_c + Vector((0.0, -dface, 0.0)), face_c, 85, 2.8)

    scene.camera = full
    return {"full": full, "three_quarter": tq, "face": face}


def configure_cycles(scene, spp=32, res=(1280, 720)):
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    cy.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.view_settings.view_transform = "AgX"
