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
FACE_LIGHT_DIR = Vector((-0.20, -0.85, 0.40)).normalized()  # visage : plus frontale, ne coupe pas le visage en deux
OUTLINE_COLOR = (0.165, 0.10, 0.18)                          # #2A1A2E, en sRGB (converti par outline_material)
OUTLINE_PX = 1.5                                             # épaisseur visée à l'écran, en pixels
NO_OUTLINE_LABELS = {"eye", "teeth", "tongue", "mouth_in"}
NO_OUTLINE_PREFIX = ("Lid_", "LidRim_", "Mouth_Slit", "Eye_", "Mouth_Cavity", "Teeth_", "Tongue")
THIN_PREFIX = ("Head", "Hair", "Brow_", "Ear_", "Nose")     # contour plus fin sur la tête
THIN_FACTOR = 0.6

_STATE = {"objs": []}                                        # noms des objets contourés, pour le handler


# ----------------------------------------------------------------------------- cel
def cel(nt, color_socket, *, thr=0.10, soft=0.01, shadow_tint=(0.62, 0.52, 0.82), tint_amount=0.45,
        shadow_mul=0.80, rim=0.22, rim_color=(0.80, 0.88, 1.0), light_dir=None):
    """Construit dans `nt` (node_tree d'un matériau) un ombrage cel à 2 niveaux et renvoie le SOCKET de shader
    à brancher sur Material Output > Surface.

    color_socket : socket couleur de base, en LINÉAIRE (l'appelant construit son graphe : peau, tissu, ... ; pour une
                   valeur hex utiliser toon.lin()). shadow_tint, rim_color et les couleurs de cel_material/outline_material
                   sont, eux, donnés en sRGB et convertis ici.
    thr          : seuil lumière/ombre sur N·L (0.10 = ombre sur les faces tournées à ~84° de la lumière).
    shadow_tint  : couleur violette vers laquelle l'ombre est MÉLANGÉE (tint_amount) après assombrissement (shadow_mul).
    rim          : intensité de la lumière de contour (0 = aucune). light_dir : direction monde (défaut LIGHT_DIR).
    """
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

    dark = N.new("ShaderNodeMix")                            # ombre = couleur * mul, puis MIX vers le violet
    dark.data_type = "RGBA"
    dark.blend_type = "MULTIPLY"
    dark.inputs[0].default_value = 1.0
    dark.inputs[7].default_value = (shadow_mul, shadow_mul, shadow_mul, 1)
    nt.links.new(color_socket, dark.inputs[6])
    tint = N.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.inputs[0].default_value = tint_amount
    tint.inputs[7].default_value = (*lin(shadow_tint), 1)   # shadow_tint est donné en sRGB
    nt.links.new(dark.outputs[2], tint.inputs[6])

    lit = N.new("ShaderNodeMix")                             # 0 = ombre, 1 = lumière
    lit.data_type = "RGBA"
    nt.links.new(step.outputs[0], lit.inputs[0])
    nt.links.new(tint.outputs[2], lit.inputs[6])
    nt.links.new(color_socket, lit.inputs[7])
    final = lit.outputs[2]

    if rim > 0:                                              # lumière de contour : Fresnel seuillé, ajouté en mélange
        fres = N.new("ShaderNodeLayerWeight")
        fres.inputs["Blend"].default_value = 0.5
        rm = N.new("ShaderNodeMapRange")
        rm.interpolation_type = "SMOOTHSTEP"
        rm.inputs[1].default_value = 0.60
        rm.inputs[2].default_value = 0.66
        nt.links.new(fres.outputs["Fresnel"], rm.inputs[0])
        k = N.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        k.inputs[1].default_value = rim
        nt.links.new(rm.outputs[0], k.inputs[0])
        rmix = N.new("ShaderNodeMix")
        rmix.data_type = "RGBA"
        rmix.inputs[7].default_value = (*lin(rim_color), 1)
        nt.links.new(k.outputs[0], rmix.inputs[0])
        nt.links.new(final, rmix.inputs[6])
        final = rmix.outputs[2]

    em = N.new("ShaderNodeEmission")
    nt.links.new(final, em.inputs["Color"])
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
    mat = outline_material()
    _STATE["objs"] = []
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
    for name in _STATE["objs"]:
        o = scene.objects.get(name) or bpy.data.objects.get(name)
        if o is None:
            continue
        m = o.modifiers.get("Outline")
        if m is None:
            continue
        dist = (cam.matrix_world.translation - o.matrix_world.translation).length
        t = px * max(dist, 0.05) / focal_px
        if o.name.startswith(THIN_PREFIX):
            t *= THIN_FACTOR
        m.thickness = -t


def _on_render(scene, *args):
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
