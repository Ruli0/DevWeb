"""Ombrage cel (anime) + contours pour Cycles 5.3. Module de BASE écrit et testé par le chef de projet ;
ensuite possédé et affiné par l'agent materials-stage. Les autres modules l'IMPORTENT, n'y écrivent jamais.

Pourquoi « maison » : Cycles n'a pas Shader-to-RGB (EEVEE seulement). On pilote donc une Emission par un
calcul de Lambert contre une direction de lumière FIXE (les lumières de la scène n'affectent que le décor).

Pièges vérifiés par test (critique, itération 3) :
  * Contour = coque inversée (Solidify). BON câblage : Backfacing = 1 -> Transparent ; Backfacing = 0 -> émission sombre.
    (Le câblage inverse rend tout le personnage noir.) thickness NÉGATIF + offset 1 + flip normals + material_offset.
  * Épaisseur fixe en mètres = 0.4 px en plan large, 1.6 px en gros plan : elle est donc recalculée à chaque rendu
    par un handler (`render_pre`) en fonction de la distance caméra.
  * Ombre violette = MIX vers une constante violette (multiplier par du violet ne donne pas de violet sur du jaune).
  * Le denoiser peut effacer des traits de 1 px : voir `configure_cycles_for_toon`.
"""
import math

import bpy
from mathutils import Vector

def lin(c):
    """sRGB (0-1, comme une couleur hex) -> linéaire. Blender attend du LINÉAIRE dans les sockets/valeurs de couleur :
    passer #2A1A2E tel quel (0.165, 0.10, 0.18) donne un gris moyen après la vue Standard, pas un noir."""
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(v) for v in c[:3])


LIGHT_DIR = Vector((-0.45, -0.55, 0.70)).normalized()       # corps : lumière monde fixe
FACE_LIGHT_DIR = Vector((-0.15, -0.80, 0.55)).normalized()  # visage : frontale, ne coupe pas le visage en deux
FACE_THR = -0.15                                            # seuil bas : ombre seulement sous menton/nez
SHADOW_VIOLET = (0.30, 0.10, 0.12)                           # LINÉAIRE, brun-rouge chaud (plus de violet)
MAX_SHADOW_MIX = 0.30                                        # plafond : pas de dérive mauve
OUTLINE_ON = False                                           # contour OFF par défaut (look Spring)
OUTLINE_COLOR = (0.30, 0.16, 0.16)                          # brun teinté sRGB (converti par outline_material)
OUTLINE_PX = 0.9                                             # épaisseur visée à l'écran, en pixels
NO_OUTLINE_LABELS = {"eye", "teeth", "tongue", "mouth_in"}
NO_OUTLINE_PREFIX = ("Lid_", "LidRim_", "Mouth_Slit", "Eye_", "Mouth_Cavity", "Teeth_", "Tongue")
THIN_PREFIX = ("Brow_",)
THIN_FACTOR = 0.6

_STATE = {"objs": []}                                        # noms des objets contourés, pour le handler


# ----------------------------------------------------------------------------- cel
def cel(nt, color_socket, *, light_dir=None, thr=0.10, shadow_color=SHADOW_VIOLET, shadow_mix=0.35,
        shadow_mul=0.78, soft=0.38, face=False, **_legacy):
    """Ombrage cel à 2 niveaux dans `nt` ; renvoie le SOCKET shader à brancher sur Material Output > Surface.

    color_socket : couleur de base en LINÉAIRE (toon.lin(hex) pour une valeur hex).
    Ombre = mix(base * shadow_mul, shadow_color, shadow_mix) ; shadow_color est LINÉAIRE (défaut SHADOW_VIOLET).
    face=True    : FACE_LIGHT_DIR + seuil bas FACE_THR (croissant sous menton/nez seulement) ; thr explicite prime.
    Pas de rim en it.3 (3e niveau supprimé). Les anciens kwargs (rim, shadow_tint...) sont ignorés.
    """
    shadow_mix = min(shadow_mix, MAX_SHADOW_MIX)
    if face:
        light_dir = light_dir if light_dir is not None else FACE_LIGHT_DIR
        thr = FACE_THR if thr == 0.10 else thr
    ld = Vector(light_dir).normalized() if light_dir is not None else LIGHT_DIR
    N = nt.nodes
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = ld
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])

    step = N.new("ShaderNodeMapRange")                       # seuil dur (smoothstep très étroit)
    step.interpolation_type = "SMOOTHSTEP"
    step.inputs[1].default_value = thr - soft
    step.inputs[2].default_value = thr + soft
    nt.links.new(dot.outputs["Value"], step.inputs[0])

    dark = N.new("ShaderNodeMix")                            # base * mul
    dark.data_type = "RGBA"
    dark.blend_type = "MULTIPLY"
    dark.inputs[0].default_value = 1.0
    dark.inputs[7].default_value = (shadow_mul, shadow_mul, shadow_mul, 1)
    nt.links.new(color_socket, dark.inputs[6])
    tint = N.new("ShaderNodeMix")                            # puis mix vers la constante violette (linéaire)
    tint.data_type = "RGBA"
    tint.inputs[0].default_value = shadow_mix
    tint.inputs[7].default_value = (*shadow_color[:3], 1)
    nt.links.new(dark.outputs[2], tint.inputs[6])

    lit = N.new("ShaderNodeMix")                             # 0 = ombre, 1 = lumière
    lit.data_type = "RGBA"
    nt.links.new(step.outputs[0], lit.inputs[0])
    nt.links.new(tint.outputs[2], lit.inputs[6])
    nt.links.new(color_socket, lit.inputs[7])

    em = N.new("ShaderNodeEmission")
    nt.links.new(lit.outputs[2], em.inputs["Color"])
    return em.outputs["Emission"]


def cel_material(name, color, **kw):
    """Matériau cel complet à partir d'une couleur unie (raccourci)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*lin(color), 1)         # color en sRGB
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(cel(nt, rgb.outputs[0], **kw), out.inputs["Surface"])
    return m


# ----------------------------------------------------------------------------- contours
def outline_material(color=OUTLINE_COLOR):
    """Matériau de coque inversée. Câblage CORRECT : Backfacing = 1 -> Transparent ; Backfacing = 0 -> émission."""
    m = bpy.data.materials.new("Outline")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*lin(color), 1)     # color en sRGB
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1])               # Backfacing = 0 (face avant de la coque retournée) -> trait
    nt.links.new(tr.outputs[0], mix.inputs[2])               # Backfacing = 1 -> invisible
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def _excluded(o):
    if o.get("mat") in NO_OUTLINE_LABELS:
        return True
    return o.name.startswith(NO_OUTLINE_PREFIX)


def apply_outlines(ctx, px=OUTLINE_PX):
    """Ajoute la coque de contour (Solidify) aux meshes de ctx.meshes, hors yeux/bouche/paupières.
    À appeler APRÈS les matériaux (ils font materials.clear()) et après Armature/Subsurf (Solidify s'ajoute en dernier)."""
    _STATE["objs"] = []
    if not OUTLINE_ON:
        install_handlers(ctx.scene, px)
        return
    mat = outline_material()
    for o in ctx.meshes:
        if o.type != "MESH" or _excluded(o) or not o.data.materials:
            continue
        n = len(o.data.materials)
        for _ in range(n):                                   # un slot contour par slot d'origine : material_offset = n
            o.data.materials.append(mat)
        s = o.modifiers.new("Outline", "SOLIDIFY")           # dernier modificateur : après Armature et Subsurf
        s.thickness = -0.0025
        s.offset = 1
        s.use_flip_normals = True
        s.use_rim = False
        s.material_offset = n
        _STATE["objs"].append(o.name)
    install_handlers(ctx.scene, px)
    update_thickness(ctx.scene, px)


def update_thickness(scene, px=None):
    """thickness (m) = px * distance_caméra / focale_en_pixels : trait de ~px pixels à l'écran, quel que soit le plan."""
    cam = scene.camera
    if cam is None:
        return
    px = px if px is not None else _STATE.get("px", OUTLINE_PX)
    res_x = scene.render.resolution_x * scene.render.resolution_percentage / 100.0
    focal_px = cam.data.lens / cam.data.sensor_width * res_x
    px *= scene.render.resolution_y * scene.render.resolution_percentage / 100.0 / 360.0   # px donné pour 360 de haut
    px = max(px, 1.0)
    for name in _STATE["objs"]:
        o = scene.objects.get(name) or bpy.data.objects.get(name)
        if o is None:
            continue
        m = o.modifiers.get("Outline")
        if m is None:
            continue
        bb = o.bound_box                                      # origine des meshes skinnés = 0 : on prend le centre de la boîte
        ctr = o.matrix_world @ (sum((Vector(c) for c in bb), Vector()) / 8.0)
        dist = (cam.matrix_world.translation - ctr).length
        t = px * max(dist, 0.05) / focal_px
        if o.name.startswith(THIN_PREFIX):
            t *= THIN_FACTOR
        m.thickness = -t


def _on_render(scene, *args):
    _force_toon_settings(scene)
    update_thickness(scene)


def install_handlers(scene, px=OUTLINE_PX):
    _STATE["px"] = px
    for h in (bpy.app.handlers.render_pre, bpy.app.handlers.frame_change_pre):
        for f in list(h):
            if getattr(f, "__name__", "") == "_on_render":
                h.remove(f)
        h.append(_on_render)


def configure_cycles_for_toon(scene, samples=12):
    """Réglages Cycles pour le cel : quasi pas de bruit (Emission), vue Standard (AgX salit les aplats),
    pas de denoise (il peut effacer les traits de 1 px)."""
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = False
    c.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    install_handlers(scene)                                  # render.configure_render est appelé APRÈS stage.setup et
                                                             # réactive denoise+AgX : le handler les ré-impose au rendu


def _force_toon_settings(scene):
    c = scene.cycles
    c.use_denoising = not OUTLINE_ON
    c.denoiser = "OPENIMAGEDENOISE"
    c.samples = min(c.samples, 16)
    c.use_adaptive_sampling = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
