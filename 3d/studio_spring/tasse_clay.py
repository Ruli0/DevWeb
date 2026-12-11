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
    "mila":   (0.86, 0.12, 0.12),    # rouge (defaut Mila)
    "phil":   (0.15, 0.32, 0.88),    # bleu (defaut Phil)
    # --- Mila par element (couleur FIXE, une seule par element)
    "mila_skin": (1.0, 0.7, 0.7), "mila_hair": (0.45, 0.2, 0.65), "mila_pullover": (0.86, 0.12, 0.12),
    "mila_jacket": (0.95, 0.5, 0.05), "mila_scarf": (0.9, 1.0, 0.1), "mila_pants": (0.2, 0.2, 0.5),
    "mila_boots": (0.14, 0.14, 0.17), "mila_hairband": (1.0, 0.4, 0.72), "mila_white": (0.8, 1.0, 0.8),
    "mila_iris": (0.1, 0.65, 0.95), "mila_mouth": (0.8, 0.3, 0.4), "mila_stitch": (0.95, 0.95, 0.55),
    # --- Phil par element
    "phil_skin": (0.15, 0.32, 0.88), "phil_shirt": (0.97, 0.97, 0.6), "phil_shorts": (0.6, 0.1, 0.1),
    "phil_flippers": (0.8, 0.6, 0.2), "phil_mouth": (0.5, 0.1, 0.3), "phil_tongue": (0.8, 0.5, 0.7),
    "phil_white": (0.8, 0.7, 1.0), "phil_brow": (0.0, 0.0, 0.4),
    "table":  (0.9, 0.8, 0.6),    # beige
    "cup":    (0.97, 0.97, 0.97),    # blanc
    "powder": (0.45, 0.28, 0.14),    # poudre brune
    "paste":  (0.3, 0.1, 0.1),    # pate brun fonce
    "puff":   (0.5, 0.5, 0.3),    # nuage brun clair
    "pot":    (0.15, 0.62, 0.25),    # vert
    "lid":    (0.08, 0.4, 0.16),    # vert fonce
    "sponge": (0.95, 0.8, 0.12),    # jaune
    "marble": (0.95, 0.50, 0.10),    # orange
    "stain":  (0.6, 0.7, 0.3),    # auréole sous la tasse
    "mote":   (0.2, 0.2, 0.0),    # miette
    "towel":  (0.2, 0.85, 0.9),    # torchon
    "stool":  (0.6, 0.2, 0.9),    # tabouret
    "post":   (0.42, 0.26, 0.12),    # poteau du serpent
    "rail":   (0.80, 0.66, 0.42),    # balustrade
    "snake":  (0.55, 0.85, 0.05),    # serpent : vert-jaune vif, unique
    "hill":   (0.2, 0.4, 0.4),    # collines / montagnes lointaines
    "palm":   (0.0, 0.7, 0.0),    # palmiers / bananiers (troncs et palmes)
    "leaf":   (0.3, 0.7, 0.5),    # feuillage de jungle
    "sky":    (0.6, 0.85, 1.0),    # ciel (aussi couleur de fond du rendu clay)
    "river":  (0.1, 0.6, 0.7),    # riviere
    "terrace":(0.8, 0.4, 0.2),    # terrasse en bois
    "floor":  (0.8, 0.7, 0.8),
    "wall":   (0.8, 0.5, 0.9),
    "eye":    (0.0, 0.0, 0.2),
    "other":  (0.60, 0.60, 0.60),
}
# ID purs pour les masques (R,G,B,... distincts, aucun degrade)
MASK = {
    "mila": (1, 0, 0), "phil": (0, 0, 1), "table": (0.5, 0.5, 0.5), "cup": (1, 1, 1), "powder": (1, 0.5, 0),
    "paste": (0.5, 0.25, 0), "puff": (1, 0.8, 0.4), "pot": (0, 1, 0), "lid": (0, 0.5, 0), "sponge": (1, 1, 0),
    "marble": (1, 0, 1), "stain": (0.8, 0.7, 0.3), "mote": (0.3, 0.1, 0.1), "snake": (0.6, 1, 0), "towel": (0, 1, 1), "stool": (0.6, 0, 0.6), "post": (0.4, 0.2, 0), "rail": (0.8, 0.8, 0.3), "hill": (0, 0.4, 0.2), "palm": (0, 0.6, 0.1), "leaf": (0.3, 0.8, 0.3), "sky": (0.1, 0.1, 0.4), "river": (0, 0.5, 1), "terrace": (0.6, 0.3, 0.1), "floor": (0.2, 0.2, 0.2), "wall": (0.1, 0.1, 0.1), "eye": (0, 0, 0), "other": (0, 1, 1),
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
    ("snake*", "snake"), ("serpent*", "snake"), ("towel*", "towel"), ("stool*", "stool"),
    ("post*", "post"), ("pole*", "post"), ("poteau*", "post"), ("pilot*", "post"), ("rail*", "rail"), ("balustr*", "rail"),
    ("hill*", "hill"), ("colline*", "hill"), ("mountain*", "hill"), ("montagne*", "hill"),
    ("palm*", "palm"), ("banana*", "palm"), ("trunk*", "palm"),
    ("leaf*", "leaf"), ("leaves*", "leaf"), ("feuille*", "leaf"), ("jungle*", "leaf"), ("foliage*", "leaf"),
    ("sky*", "sky"), ("ciel*", "sky"), ("river*", "river"), ("riviere*", "river"), ("rivière*", "river"),
    ("terrace*", "terrace"), ("terrasse*", "terrace"), ("deck*", "terrace"), ("railing*", "terrace"),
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


# (mot du nom de materiau d'origine, role) ; premier qui correspond ; par personnage
SLOT_RULES = {
    "mila": [("iris", "mila_iris"), ("pupil", "eye"), ("eyes_white", "mila_white"), ("cornea", "mila_white"), ("teeth", "mila_white"),
             ("gums", "mila_mouth"), ("mouth", "mila_mouth"), ("hairband", "mila_hairband"), ("stitch", "mila_stitch"), ("button", "mila_stitch"),
             ("hair", "mila_hair"), ("eyebrow", "mila_hair"), ("eyelash", "eye"), ("pullover", "mila_pullover"), ("jacket", "mila_jacket"),
             ("scarf", "mila_scarf"), ("pants", "mila_pants"), ("boots", "mila_boots"), ("head", "mila_skin"), ("hands", "mila_skin"),
             ("skin", "mila_skin")],
    "phil": [("teeth", "phil_white"), ("gums", "phil_mouth"), ("inner_mouth", "phil_mouth"), ("tongue", "phil_tongue"),
             ("eyebrow", "phil_brow"), ("shirt", "phil_shirt"), ("shorts", "phil_shorts"), ("flipper", "phil_flippers"),
             ("body", "phil_skin"), ("head", "phil_skin")],
}
SHOW_FOR_CLAY = ("geo_spring_hair_", "geo_spring_hairband")   # volumes de cheveux (hide_render dans le fichier) : montres en clay


def slot_role(cat, matname):
    n = (matname or "").lower()
    for w, role in SLOT_RULES.get(cat, []):
        if w in n:
            return role
    return cat


def _pal_color(pal, role):
    return pal.get(role) or pal.get(role.split("_")[0]) or pal["other"]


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
    mats = {k: _flat_material("CLAY_%s_%s" % (palette if isinstance(palette, str) else "x", k), v) for k, v in pal.items()}
    def mat_for(role):
        if role in mats:
            return mats[role]
        base = role.split("_")[0]
        return mats.get(base, mats["other"])
    seen = {}
    for o in sc.objects:
        cat = classify(o)
        if cat is None:
            continue
        seen.setdefault(cat, []).append(o.name)
        if cat == "hide":
            o.hide_render = True
            continue
        for m in o.modifiers:                       # cloth/cheveux coupes AVANT tout frame_set (evite la simulation image a image)
            if m.type in ('CLOTH', 'PARTICLE_SYSTEM', 'HAIR'):
                m.show_viewport = m.show_render = False
        # particules/cheveux = textures et brins : coupes au rendu clay
        for ps in list(getattr(o, "particle_systems", [])):
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM':
                    m.show_render = m.show_viewport = False
        data = o.data
        if data is None or not hasattr(data, "materials"):
            continue
        if cat in SLOT_RULES or cat == "eye":
            # volumes de cheveux caches dans le fichier : visibles en clay (queue/chignon lisibles)
            if any(o.name.lower().startswith(w) for w in SHOW_FOR_CLAY):
                o.hide_render = False
                for c in o.users_collection:
                    c.hide_render = False
            if "cornea" in o.name.lower():          # cornee transparente : en clay elle masquerait iris/pupille
                o.hide_render = True
                continue
            owner = _rig_kind(o) or cat
            old = [m.name if m else "" for m in data.materials] or [""]
            roles = [slot_role(owner, nm) if cat != "eye" or owner == cat else slot_role(owner, nm) for nm in old]
            if cat == "eye" and owner in SLOT_RULES and all(r == owner for r in roles):
                roles = ["eye"] * len(roles)
            data.materials.clear()
            for r in roles:
                data.materials.append(mat_for(r))
        else:
            data.materials.clear()
            data.materials.append(mat_for(cat))
        for slot in o.material_slots:                 # overrides d'objet eventuels
            slot.link = 'DATA'
        if o.type == 'MESH' and not (cat in SLOT_RULES or cat == "eye"):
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
    sc.display.render_aa = os.environ.get('TASSE_AA', '5') if aa else 'OFF'
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.dither_intensity = 0.0               # masques exacts (sinon +-1)
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure, sc.view_settings.gamma = 0.0, 1.0
    sc.display_settings.display_device = 'sRGB'
    _world(sc, (0.60, 0.85, 1.00) if palette == "clay" else (0, 0, 0))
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


def setup_real(sc):
    """Couche « real » pour le test de silhouette : materiaux d'ORIGINE, cheveux/particules actifs, seuls Mila et Phil rendus,
    fond transparent (canal alpha = silhouette reelle). Workbench MATERIAL, basse resolution."""
    n = 0
    for o in sc.objects:
        cat = classify(o)
        if cat in ("mila", "phil", "eye"):
            n += 1
        elif cat == "hide":
            o.hide_render = True
        elif o.type == 'MESH' and o.data is not None:
            # occulteurs (table, objets) visibles mais MAGENTA plat : le test IoU les exclut (sinon jambes derriere la table comptees a tort)
            o.data.materials.clear()
            o.data.materials.append(_flat_material("REAL_occluder", (1.0, 0.0, 1.0)))
            for p in o.data.polygons:
                p.material_index = 0
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
    sc.display.render_aa = '8'
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    return n
