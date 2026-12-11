"""Mode CLAY « La tasse » (agent S, iter.12) : la video Blender MINIMALISTE servant de guide a l'appli video-vers-video.

Formes simples, couleurs PLATES distinctes par personnage/objet, aucune texture, anti-aliasing.
  apply_clay(sc, palette="clay"|"mask", light="STUDIO"|"FLAT")  -> remplace TOUS les materiaux, regle Workbench
  setup_depth(sc, near, far)   -> Eevee + materiau de remplacement « profondeur normalisee » (blanc = pres, noir = loin) ; SANS compositor
  setup_mask(sc)               -> Workbench FLAT sans AA, un ID couleur par personnage/objet (lisible par seuillage)
  render_frames(sc, outdir, frames)  -> PNG par image, saute les existants (reprise)
Aucun Cycles. Pur bpy ; a lancer dans un process Blender frais (.venv/bin/python).
"""
import fnmatch
import os

# ---- palette (sRGB 0-1, appliquee telle quelle : view_transform Standard)
CLAY = {
    "mila":   (0.86, 0.12, 0.12),    # rouge
    "phil":   (0.15, 0.32, 0.88),    # bleu
    "table":  (0.90, 0.80, 0.60),    # beige
    "cup":    (0.97, 0.97, 0.97),    # blanc
    "powder": (0.45, 0.28, 0.14),    # poudre brune
    "paste":  (0.30, 0.18, 0.09),    # pate brun fonce
    "puff":   (0.62, 0.45, 0.28),    # nuage brun clair
    "pot":    (0.15, 0.62, 0.25),    # vert
    "lid":    (0.08, 0.40, 0.16),    # vert fonce
    "sponge": (0.95, 0.80, 0.12),    # jaune
    "marble": (0.95, 0.50, 0.10),    # orange
    "stain":  (0.74, 0.60, 0.38),    # auréole sous la tasse
    "mote":   (0.25, 0.15, 0.08),    # miette
    "floor":  (0.70, 0.72, 0.76),
    "wall":   (0.80, 0.82, 0.86),
    "eye":    (0.05, 0.05, 0.05),
    "other":  (0.60, 0.60, 0.60),
}
# ID purs pour les masques (R,G,B,... distincts, aucun degrade)
MASK = {
    "mila": (1, 0, 0), "phil": (0, 0, 1), "table": (0.5, 0.5, 0.5), "cup": (1, 1, 1), "powder": (1, 0.5, 0),
    "paste": (0.5, 0.25, 0), "puff": (1, 0.8, 0.4), "pot": (0, 1, 0), "lid": (0, 0.5, 0), "sponge": (1, 1, 0),
    "marble": (1, 0, 1), "stain": (0.8, 0.7, 0.3), "mote": (0.3, 0.1, 0.1), "floor": (0.2, 0.2, 0.2), "wall": (0.1, 0.1, 0.1), "eye": (0, 0, 0), "other": (0, 1, 1),
}
PALETTES = {"clay": CLAY, "mask": MASK}

# (motif de nom, categorie) ; premier qui correspond gagne ; nom en minuscules
NAME_RULES = [
    ("cup_fill*", "powder"), ("bead*", "powder"), ("stain*", "stain"), ("mote*", "mote"),
    ("cup*", "cup"), ("tasse*", "cup"), ("mug*", "cup"),
    ("lid*", "lid"), ("couvercle*", "lid"),
    ("pot*", "pot"),
    ("sponge*", "sponge"), ("eponge*", "sponge"), ("éponge*", "sponge"),
    ("pile*", "powder"), ("powder*", "powder"), ("poudre*", "powder"), ("tas*", "powder"), ("crumb*", "powder"), ("miette*", "powder"),
    ("paste*", "paste"), ("pate*", "paste"), ("pâte*", "paste"), ("trace*", "paste"),
    ("puff*", "puff"), ("nuage*", "puff"), ("cloud*", "puff"),
    ("marble*", "marble"), ("bille*", "marble"),
    ("table*", "table"), ("plateau*", "table"), ("desk*", "table"),
    ("floor*", "floor"), ("sol*", "floor"), ("ground*", "floor"),
    ("wall*", "wall"), ("mur*", "wall"),
]
EYE_WORDS = ("eye", "iris", "pupil", "cornea", "oeil")
HIDE_WORDS = ("ext_", "rain", "facade", "cs_", "wgt", "proxy_")      # decor exterieur du cafe + widgets de rig (cs_*) : masques


def _rig_kind(o):
    """'mila' / 'phil' si l'objet suit (modifier Armature ou parent) un rig dont le nom contient spring/mila/phil."""
    cands = []
    p = o
    while p is not None:
        cands.append(p.name.lower())
        p = p.parent
    for m in o.modifiers:
        if m.type == 'ARMATURE' and m.object is not None:
            cands.append(m.object.name.lower())
            q = m.object.parent
            while q is not None:
                cands.append(q.name.lower())
                q = q.parent
    for c in cands:
        if "phil" in c:
            return "phil"
    for c in cands:
        if "spring" in c or "mila" in c or "elle" == c:
            return "mila"
    return None


def classify(o):
    """Categorie d'un objet (cle de palette) ; None = a ignorer (lampes, cameras, vide...)."""
    if o.type not in ('MESH', 'CURVE', 'CURVES', 'SURFACE', 'META', 'FONT'):
        return None
    n = o.name.lower()
    if any(w in n for w in HIDE_WORDS):
        return "hide"
    k = _rig_kind(o)
    if k:
        if any(w in n for w in EYE_WORDS):
            return "eye"
        return k
    for pat, cat in NAME_RULES:
        if fnmatch.fnmatch(n, pat):
            return cat
    if "phil" in n:
        return "phil"
    if "spring" in n or "mila" in n:
        return "mila"
    return "other"


def _flat_material(name, rgb):
    import bpy
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = False                      # aucun noeud, aucune texture
    lin = [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in rgb]   # sRGB -> lineaire : l'image Standard rend la couleur EXACTE
    mat.diffuse_color = (lin[0], lin[1], lin[2], 1.0)
    mat.roughness, mat.metallic = 1.0, 0.0
    return mat


def apply_clay(sc, palette="clay", light="FLAT", aa=True, outline=True, shadows=True, report=None):
    """Remplace TOUS les materiaux de la scene ; configure Workbench ; renvoie {categorie: [noms d'objets]}."""
    import bpy
    pal = PALETTES[palette] if isinstance(palette, str) else palette
    mats = {k: _flat_material("CLAY_" + k, v) for k, v in pal.items()}
    seen = {}
    for o in sc.objects:
        cat = classify(o)
        if cat is None:
            continue
        seen.setdefault(cat, []).append(o.name)
        if cat == "hide":
            o.hide_render = True
            continue
        # particules/cheveux = textures et brins : coupes au rendu clay
        for ps in list(getattr(o, "particle_systems", [])):
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM':
                    m.show_render = m.show_viewport = False
        data = o.data
        if data is None or not hasattr(data, "materials"):
            continue
        data.materials.clear()
        data.materials.append(mats.get(cat, mats["other"]))
        for slot in o.material_slots:                 # overrides d'objet eventuels
            slot.link = 'DATA'
        if o.type == 'MESH':
            for p in data.polygons:
                p.material_index = 0
    # moteur Workbench, couleur = materiau, pas de texture
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = light                             # 'STUDIO' (relief) ou 'FLAT' (aplats purs)
    sh.color_type = 'MATERIAL'
    sh.show_cavity = (palette == "clay")           # relief lisible en aplats (cavite + contour), sans eclairage qui ternit les couleurs
    if sh.show_cavity:
        sh.cavity_type = 'BOTH'
        sh.cavity_ridge_factor, sh.cavity_valley_factor = 0.8, 1.0
    sh.show_object_outline = bool(outline)
    sh.show_specular_highlight = False
    sh.show_shadows = bool(shadows)
    if shadows:
        sh.shadow_intensity = 0.35
    sh.use_dof = False
    sc.display.render_aa = '8' if aa else 'OFF'
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.dither_intensity = 0.0               # masques exacts (sinon +-1)
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure, sc.view_settings.gamma = 0.0, 1.0
    sc.display_settings.display_device = 'sRGB'
    _world(sc, (0.82, 0.86, 0.92) if palette == "clay" else (0, 0, 0))
    if report is not None:
        report.update({k: len(v) for k, v in seen.items()})
    return seen


def _world(sc, rgb):
    import bpy
    w = sc.world or bpy.data.worlds.new("CLAY_world")
    sc.world = w
    w.color = rgb
    w.use_nodes = True                         # Eevee lit les noeuds ; Workbench lit w.color
    bg = [n for n in w.node_tree.nodes if n.type == 'BACKGROUND']
    if bg:
        bg[0].inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bg[0].inputs["Strength"].default_value = 1.0 if max(rgb) > 0 else 0.0


def setup_mask(sc):
    """Masque par personnage/objet : aplats purs sans AA ni ombre ni contour (a seuiller par couleur exacte)."""
    return apply_clay(sc, palette="mask", light="FLAT", aa=False, outline=False, shadows=False)


def setup_depth(sc, near=None, far=None):
    """Profondeur normalisee (blanc = pres, noir = loin) : Eevee + materiau de remplacement emissif, sans compositor.
    near/far en metres (distance camera, defaut = 0,6 m / 3,5 m). Renvoie True si Eevee demarre."""
    import bpy
    near = 0.8 if near is None else near
    far = 2.6 if far is None else far
    mat = bpy.data.materials.get("CLAY_depth") or bpy.data.materials.new("CLAY_depth")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    cam = nt.nodes.new("ShaderNodeCameraData")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = near, far
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 1.0, 0.0
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(cam.outputs["View Z Depth"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    for vl in sc.view_layers:
        vl.material_override = mat
    for o in sc.objects:
        if classify(o) == "hide":
            o.hide_render = True
        elif o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM':
                    m.show_render = False
    sc.render.engine = 'BLENDER_EEVEE'
    try:
        sc.eevee.taa_render_samples = 8
    except Exception:
        pass
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = 'Raw'         # valeur ecrite telle quelle (lineaire en distance)
    sc.view_settings.look = 'None'
    _world(sc, (0, 0, 0))
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    return True


def render_frames(sc, outdir, frames, prefix="", res=None, threads=1):
    """Un PNG par image (nom %04d.png), saute les existants. Renvoie la liste des fichiers produits."""
    import bpy
    os.makedirs(outdir, exist_ok=True)
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
    done = []
    for f in frames:
        p = os.path.join(outdir, "%s%04d.png" % (prefix, f))
        if os.path.exists(p):
            continue
        sc.frame_set(f)
        part = p[:-4] + ".part.png"
        sc.render.filepath = part
        bpy.ops.render.render(write_still=True)
        os.replace(part, p)
        done.append(p)
    return done
