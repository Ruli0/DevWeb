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
    cy.sample_clamp_indirect = 4.0
    cy.sample_clamp_direct = 0.0
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.use_light_tree = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.view_settings.view_transform = "AgX"


# =====================================================================  it.8 (agent A2) : plans verticaux 9:16
# Reperes en monde final (Mila a l'origine, +Y fond). Constantes lues par les autres agents.
RES_V = (720, 1280)
RES_HERO = (1080, 1920)
HEAD_Z = 1.185                          # hauteur d'oeil/visage de Mila (1,37 m x 0,865)
RACK_HOOK = Vector((-3.35, 0.7, 1.55))  # position par defaut du crochet (mur gauche) ; C2 peut la surcharger
STREET_CAM_DEFAULT = dict(loc=(-1.85, 8.6, 1.35), target=(-1.85, 3.2, 1.1), lens=35)   # fournie par A3 (valeurs indicatives)

BAR_WIDE_LOC = (0.3, -3.1, 1.22)         # cam_bar_wide (monde final)
BAR_WIDE_TARGET = (1.9, 1.3, 0.74)
BAR_WIDE_LENS = 32

# par plan : foyer, decalages (key, rim, fill), puissances, volume, hdri
SHOTS = {
    "hero": dict(focus=(0.0, 0.0, HEAD_Z), key=((-1.1, -1.3, 0.55), 80, 0.9), rim=((1.0, 1.5, 0.6), 70, 0.7),
                 fill=((1.2, -2.0, 0.1), 7, 1.6), volume=True, window=45, pendant=60, garland=1.0, door=0),
    "door": dict(focus=(-1.2, 1.5, 1.0), key=((0.8, -2.0, 1.6), 120, 1.4), rim=((-1.0, 3.0, 1.2), 40, 1.0),
                 fill=((0.5, -2.5, 0.8), 10, 2.0), volume=True, window=60, pendant=70, garland=1.2, door=35, edison=4),
    "door_s2": dict(focus=(-1.2, 1.5, 1.0), key=((0.8, -2.0, 1.6), 170, 1.4), rim=((-1.0, 3.0, 1.2), 40, 1.0),   # it.11 3A' : key visage +40 %
                    fill=((0.5, -2.5, 0.8), 10, 2.0), volume=True, window=60, pendant=70, garland=1.2, door=35, edison=4),
    "rack": dict(focus=(-3.0, 0.8, 1.1), key=((-1.4, -0.9, 1.6), 110, 1.2), rim=((-1.0, 2.0, 1.4), 40, 0.8),
                 fill=((0.4, -1.5, 0.6), 9, 1.6), volume=False, window=35, pendant=50, garland=0.8, door=0),
    "bar": dict(focus=(1.6, 0.35, 1.0), key=((0.2, -2.0, 1.7), 100, 1.4), rim=((1.2, 2.2, 1.2), 45, 1.0),
                fill=((0.0, -2.5, 0.6), 9, 2.0), volume=False, window=55, pendant=110, garland=1.0, door=0),
}
SHOTS["rack"]["key"] = ((-0.9, -0.9, 1.3), 190, 1.4)
SHOTS["rack"]["fill"] = ((0.4, -1.5, 0.6), 16, 1.6)
SHOTS["rack"]["garland"] = 1.5
SHOTS["bar_wide"] = dict(focus=(1.6, 1.0, 1.1), key=((-1.4, -2.4, 1.4), 42, 1.6), rim=((1.2, 2.6, 1.4), 25, 1.0),
                         fill=((0.0, -3.0, 0.8), 4, 2.5), volume=False, window=20, pendant=46, garland=0.7, door=0,
                         edison=8, oil=5, backbar=26, barhaze=True, winvis=True, winem=1.8)
ALIAS = {"S0": "bar_wide", "cam_bar_wide": "bar_wide", "S4": "hero", "S2": "door_s2", "S3a": "rack", "S3b": "rack", "S5": "bar", "S1": "door",
         "cam_hero": "hero", "cam_door_in": "door", "cam_rack": "rack", "cam_bar": "bar", "face": "hero"}


def _shot(name):
    k = ALIAS.get(name, name)
    if k not in SHOTS:
        raise KeyError("plan inconnu %r (attendu %s)" % (name, sorted(SHOTS) + sorted(ALIAS)))
    return k


def make_camera(scene, name, loc, target, lens, res=RES_V, dof=None):
    """Camera verticale (capteur 24x36 en portrait). dof=(point_monde_de_mise_au_point, fstop) ou None.
    Retourne l'objet camera (cible 'name_target' + contrainte TRACK_TO). Ne change pas scene.camera."""
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old)
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    if res[1] >= res[0]:
        cd.sensor_fit, cd.sensor_height, cd.sensor_width = "VERTICAL", 36.0, 24.0
    else:
        cd.sensor_fit, cd.sensor_width = "HORIZONTAL", 36.0
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    t = _aim(cam, Vector(target))
    cam["res"] = tuple(res)
    if dof is not None:
        fpt, fstop = dof
        ft = bpy.data.objects.new(name + "_focus", None)
        scene.collection.objects.link(ft)
        ft.location = Vector(fpt)
        cd.dof.use_dof = True
        cd.dof.focus_object = ft
        cd.dof.aperture_fstop = fstop
    else:
        cd.dof.use_dof = False
    cam["look_target"] = tuple(Vector(loc))
    return cam


def make_shot_cameras(scene, res=RES_V, rack_hook=None):
    """cam_door_in, cam_rack, cam_hero, cam_bar (verticales). cam_street = A3 (STREET_CAM_DEFAULT)."""
    rk = Vector(rack_hook) if rack_hook is not None else RACK_HOOK
    eye = Vector((0.0, 0.0, HEAD_Z - 0.01))
    # hero : 3/4 depuis la droite de Mila (-X), 85 mm f/2, mise au point sur l'oeil proche
    d3 = Vector((-0.50, -0.86, 0.04)).normalized()
    hero = make_camera(scene, "cam_hero", eye + d3 * 1.75, eye + Vector((-0.02, 0, -0.07)), 85, RES_HERO, dof=(eye + Vector((-0.03, -0.07, 0)), 2.0))
    door = make_camera(scene, "cam_door_in", (0.1, -2.6, 1.30), (-0.9, 3.1, 1.15), 24, res)
    rx = Vector((rk.x + 1.9, rk.y - 1.7, 1.30))
    rack = make_camera(scene, "cam_rack", rx, (rk.x + 0.5, rk.y, 1.05), 32, res, dof=((rk.x + 0.55, rk.y, 1.05), 5.6))
    bar = make_camera(scene, "cam_bar", (1.6, -2.55, 1.22), (1.6, 0.35, 1.0), 30, res)
    # plan large du bar (it.9, 1C) : depuis l'avant-gauche de la salle vers le comptoir (a droite) et Phil, fond = mur du fond
    wide = make_camera(scene, "cam_bar_wide", BAR_WIDE_LOC, BAR_WIDE_TARGET, BAR_WIDE_LENS, res,
                       dof=(Vector((2.0, 0.6, 1.1)), 4.0))
    return {"hero": hero, "door": door, "rack": rack, "bar": bar, "bar_wide": wide}


_RIG = ("LR_key", "LR_rim", "LR_fill", "LR_window", "LR_pendant", "LR_garland_a", "LR_garland_b", "LR_sconce_a", "LR_sconce_b", "LR_door", "LR_edison_0", "LR_edison_1", "LR_edison_2", "LR_oil", "LR_backbar")


def light_rig(scene, shot, decor=None, cafe=None):
    """Cree (une fois) toutes les lumieres du decor sombre/cosy puis les regle pour `shot`.
    decor = ns de cafe_decor.add_decor (positions de la guirlande et des appliques) ; cafe = ns layout."""
    if "LR_key" not in bpy.data.objects:
        _world(scene)
        _dim_window()
        anc = decor.anchors if decor is not None else {}
        bulbs = anc.get("bulbs") or [Vector((-0.4, 2.9, 2.5)), Vector((1.6, 2.9, 2.5))]
        sconces = anc.get("sconces") or [Vector((-1.15, 3.0, 1.8)), Vector((-3.4, 2.1, 1.5))]
        win = Vector(cafe.anchors["window_center"]) if cafe is not None else Vector((0.6, 3.1, 1.65))
        lamp = next((o for o in (getattr(cafe, "objs", []) or []) if "hanging" in o.name.lower()), None)
        pend = (lamp.matrix_world.translation.copy() - Vector((0, 0, 0.45))) if lamp else Vector((1.8, 0.7, 2.4))
        _area(scene, "LR_key", (0, -1, 2), (0, 0, 1.2), 100, 1.0, WARM_KEY)
        _area(scene, "LR_rim", (0, 2, 2), (0, 0, 1.2), 60, 0.7, BLUE)
        _area(scene, "LR_fill", (0, -2, 1), (0, 0, 1.2), 8, 1.6, (0.75, 0.8, 1.0))
        _area(scene, "LR_window", win + Vector((0, -0.2, 0)), win + Vector((0, -4.0, -0.4)), 45, 3.0, BLUE, size_y=1.5)
        _point(scene, "LR_pendant", pend, 60, WARM, 0.08)
        ga = bulbs[len(bulbs) // 4]
        gb = bulbs[(3 * len(bulbs)) // 4]
        _point(scene, "LR_garland_a", ga, 14, WARM, 0.03)
        _point(scene, "LR_garland_b", gb, 14, WARM, 0.03)
        _point(scene, "LR_sconce_a", sconces[0] + Vector((0, -0.12, 0.05)), 10, WARM, 0.04)
        _point(scene, "LR_sconce_b", sconces[-1] + Vector((0.12, 0, 0.05)), 10, WARM, 0.04)
        _area(scene, "LR_door", Vector((-1.85, 3.9, 1.2)), Vector((-1.85, 1.0, 0.6)), 0, 1.0, (0.35, 0.5, 1.0), size_y=2.0)
        for i, pt in enumerate(anc.get("edison") or []):               # it.9 (1C) : ampoules Edison du bar
            _point(scene, "LR_edison_%d" % i, pt, 0, WARM, 0.035)
        if anc.get("oil") is not None:
            _point(scene, "LR_oil", anc["oil"], 0, WARM, 0.03)           # lampe a huile du comptoir
        if anc.get("backbar") is not None:
            _area(scene, "LR_backbar", anc["backbar"], anc["backbar"] + Vector((0.5, 0, -1.7)), 0, 0.5, WARM, size_y=1.0)
        vs = scene.view_settings
        vs.view_transform, vs.look, vs.exposure = "AgX", "None", -0.6
    set_shot_lighting(shot)


def set_shot_lighting(shot):
    """Regle puissances/positions des lumieres pour `shot` (hero, door, rack, bar ou S1..S5). Gel du decor apres lot 1."""
    k = _shot(shot)
    P = SHOTS[k]
    F = Vector(P["focus"])
    ob = bpy.data.objects
    for nm, key in (("LR_key", "key"), ("LR_rim", "rim"), ("LR_fill", "fill")):
        o = ob[nm]
        off, w, size = P[key]
        o.location = F + Vector(off)
        o.data.energy, o.data.size = w, size
        if nm == "LR_rim":
            o.data.color = (0.72, 0.80, 1.0)   # it.11 : rim moins bleu saturé (liseré bleu S4)
        for c in o.constraints:
            if c.type == "TRACK_TO" and c.target is not None:
                c.target.location = F
    ob["LR_window"].data.energy = P["window"]
    ob["LR_pendant"].data.energy = P["pendant"]
    g = P["garland"]
    for nm in ("LR_garland_a", "LR_garland_b"):
        ob[nm].data.energy = 14 * g
    for nm in ("LR_sconce_a", "LR_sconce_b"):
        ob[nm].data.energy = 10 * g
    ob["LR_door"].data.energy = P["door"]
    for nm in ("LR_edison_0", "LR_edison_1", "LR_edison_2"):
        if nm in ob:
            ob[nm].data.energy = P.get("edison", 0.0)
    if "LR_oil" in ob:
        ob["LR_oil"].data.energy = P.get("oil", 0.0)
    if "LR_backbar" in ob:
        ob["LR_backbar"].data.energy = P.get("backbar", 0.0)
    for o in bpy.data.objects:                      # vitre du fond : plan emissif bleu nuit visible camera seulement en S0 (it.11)
        if o.name.startswith("Window_night") and o.type == "MESH":
            o.visible_camera = bool(P.get("winvis", False))
            for mt in o.data.materials:
                for nd in (mt.node_tree.nodes if mt and mt.node_tree else []):
                    if nd.type == "EMISSION":
                        nd.inputs["Strength"].default_value = P.get("winem", 0.9)
    is_s2 = str(shot) in ("S2", "cam_door_in")
    for o in bpy.data.objects:                      # it.11 3A' : lumieres de surface = invisibles camera (LR_rim vu par la vitre S2 = « lampe blanche »)
        if o.type == "LIGHT" and o.name.startswith(("LR_", "EXT_")):
            o.visible_camera = False
    if str(shot) == "S1":                           # it.11 3A' : ombre de contact sous les bottes (S1 : Mila marche dans la rue)
        try:
            from studio_spring import street_props
            rig = next((o for o in bpy.data.objects if o.type == "ARMATURE" and "sole_ctrl_L" in o.pose.bones), None)
            if rig is not None:
                street_props.contact_shadows(bpy.context.scene, rig)
        except Exception as e:
            print("WARN contact_shadows:", e)
    sh = ob.get("EXT_sign_halo")                    # halo de l'enseigne = sphere cote rue : visible seulement en S1 (sinon « abat-jour » facette en S2)
    if sh is not None:
        sh.hide_render = str(shot) != "S1"
    if is_s2:                                       # it.11 3A' : S2 = vue par la vitre : ni halo/lanterne de lampadaire (tache blanche),
        for o in bpy.data.objects:                  # ni pluie de la camera rue (rayures blanches sur le bois de la porte)
            if o.name.startswith(("EXT_lamp_halo", "EXT_lamp_head", "EXT_rain")):
                o.hide_render = True
    nd_ = ob.get("EXT_nightdrop")
    if nd_ is not None:
        nd_.hide_render = str(shot) not in ("S2", "cam_door_in")
    haze = ob.get("decor_haze")
    if haze is not None:
        haze.hide_render = not P["volume"]
    bh = ob.get("bar_haze")
    if bh is not None:
        bh.hide_render = not P.get("barhaze", False)
    return k


def configure_vertical(scene, shot="door", spp=16, res=None, hero=False):
    """Cycles pour plan vertical : res 720x1280 (1080x1920 hero), clamp indirect 4, caustiques off."""
    k = _shot(shot)
    if res is None:
        res = RES_HERO if (hero or k == "hero") else RES_V
    configure_cycles(scene, spp=spp, res=res)
    scene.cycles.sample_clamp_indirect = 4.0
    scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 2.0
    return res
