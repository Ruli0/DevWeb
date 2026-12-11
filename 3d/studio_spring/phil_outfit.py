"""Phil (Sprite Fright, CC-BY) - tenue de barista, materiaux SEULEMENT.

neutralize_shirt(ns)  : phil.shirt -> coton neuf uni creme (0 noeud image, 0 Union Jack).
paint_apron(ns, color): bavette de tablier peinte par coordonnees OBJET dans le meme materiau (aucune geometrie).
dress(ns)             : les deux, + rapport. `ns` peut etre None (le materiau est global : 'phil.shirt').
Phil regarde -Y en repos ; devant = y negatif ; shirt local : x +-0,32, y -0,338..0,235, z 0,553..1,171.
"""
import bpy

SHIRT_NAME = "phil.shirt"
COTTON = (0.62, 0.57, 0.47)         # lineaire, creme desature (~#D0C7B3 sRGB)
APRON = (0.29, 0.20, 0.15)          # brun cafe #4A3326 (valeur sRGB, convertie ci-dessous)
ROUGH = 0.72
# bavette (espace objet du t-shirt) : demi-largeur, bas, haut, bord doux 2 cm, devant seulement
APRON_BOX = dict(hx=0.22, z0=0.60, z1=1.08, soft=0.02, y_front=-0.03)


def _srgb_to_lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def _mat():
    m = bpy.data.materials.get(SHIRT_NAME)
    if m is None:
        raise RuntimeError("materiau phil.shirt absent (append CH-phil d'abord)")
    return m


def _reset(m):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return nt


def _n(nt, typ, x, y, **kw):
    n = nt.nodes.new(typ)
    n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _map(nt, src, a, b, c, d, x, y):
    n = _n(nt, "ShaderNodeMapRange", x, y)
    n.clamp = True
    n.inputs[1].default_value, n.inputs[2].default_value = a, b
    n.inputs[3].default_value, n.inputs[4].default_value = c, d
    nt.links.new(src, n.inputs[0])
    return n.outputs[0]


def _build(nt, apron_color=None):
    out = _n(nt, "ShaderNodeOutputMaterial", 1400, 0)
    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", 1100, 0)
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs["Roughness"].default_value = ROUGH
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    bsdf.inputs["Metallic"].default_value = 0.0
    tc = _n(nt, "ShaderNodeTexCoord", -900, 0)
    # tissu : bruit fin tres discret (bump) + legere variation de teinte, sans image
    noise = _n(nt, "ShaderNodeTexNoise", -650, -250)
    noise.inputs["Scale"].default_value = 420.0
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = _n(nt, "ShaderNodeBump", 800, -250)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    cloud = _n(nt, "ShaderNodeTexNoise", -650, 100)
    cloud.inputs["Scale"].default_value = 6.0
    cloud.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], cloud.inputs["Vector"])
    cr = _n(nt, "ShaderNodeMix", -350, 100, data_type="RGBA", blend_type="MIX")
    cr.inputs[0].default_value = 0.10
    cr.inputs[6].default_value = (*COTTON, 1)
    cr.inputs[7].default_value = tuple(v * 0.92 for v in COTTON) + (1,)
    nt.links.new(cloud.outputs["Fac"], cr.inputs[0])
    base = cr.outputs[2]
    if apron_color is not None:
        b = APRON_BOX
        sep = _n(nt, "ShaderNodeSeparateXYZ", -650, -500)
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        ab = _n(nt, "ShaderNodeMath", -450, -500, operation="ABSOLUTE")
        nt.links.new(sep.outputs["X"], ab.inputs[0])
        s = b["soft"]
        mx = _map(nt, ab.outputs[0], b["hx"], b["hx"] + s, 1, 0, -250, -500)
        mzl = _map(nt, sep.outputs["Z"], b["z0"], b["z0"] + s, 0, 1, -250, -650)
        mzh = _map(nt, sep.outputs["Z"], b["z1"] - s, b["z1"], 1, 0, -250, -800)
        my = _map(nt, sep.outputs["Y"], b["y_front"], b["y_front"] + s, 1, 0, -250, -950)
        m1 = _n(nt, "ShaderNodeMath", 0, -500, operation="MULTIPLY")
        m2 = _n(nt, "ShaderNodeMath", 150, -550, operation="MULTIPLY")
        m3 = _n(nt, "ShaderNodeMath", 300, -650, operation="MULTIPLY")
        m4 = _n(nt, "ShaderNodeMath", 450, -750, operation="MULTIPLY")
        nt.links.new(mx, m1.inputs[0]); nt.links.new(mzl, m1.inputs[1])
        nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(mzh, m2.inputs[1])
        nt.links.new(m2.outputs[0], m3.inputs[0]); nt.links.new(my, m3.inputs[1])
        m4.inputs[1].default_value = 1.0
        nt.links.new(m3.outputs[0], m4.inputs[0])
        # toile du tablier : un peu plus rugueuse, teinte brun cafe avec variation douce
        ap = _n(nt, "ShaderNodeMix", 500, 100, data_type="RGBA", blend_type="MIX")
        ap.inputs[6].default_value = (*apron_color, 1)
        ap.inputs[7].default_value = tuple(v * 0.8 for v in apron_color) + (1,)
        nt.links.new(cloud.outputs["Fac"], ap.inputs[0])
        mixc = _n(nt, "ShaderNodeMix", 800, 100, data_type="RGBA", blend_type="MIX")
        nt.links.new(m4.outputs[0], mixc.inputs[0])
        nt.links.new(base, mixc.inputs[6])
        nt.links.new(ap.outputs[2], mixc.inputs[7])
        base = mixc.outputs[2]
        rough = _n(nt, "ShaderNodeMix", 800, -50, data_type="FLOAT")
        rough.inputs[2].default_value = ROUGH
        rough.inputs[3].default_value = 0.82
        nt.links.new(m4.outputs[0], rough.inputs[0])
        nt.links.new(rough.outputs[0], bsdf.inputs["Roughness"])
    nt.links.new(base, bsdf.inputs["Base Color"])


def logo_nodes(m=None):
    m = m or _mat()
    return [n for n in m.node_tree.nodes
            if n.type == "TEX_IMAGE" and n.image and ("logo" in n.image.name.lower() or "union" in n.image.name.lower())]


def neutralize_shirt(ns=None):
    m = _mat()
    _build(_reset(m), None)
    return {"logo_nodes_left": len(logo_nodes(m))}


def paint_apron(ns=None, color=APRON):
    m = _mat()
    _build(_reset(m), _srgb_to_lin(color))   # color donnee en sRGB
    return {"logo_nodes_left": len(logo_nodes(m)), "apron_box": dict(APRON_BOX)}


def dress(ns=None):
    r = paint_apron(ns)
    m = _mat()
    imgs = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
    rough_min = min(ROUGH, 0.82)
    r.update(neutralize=True, image_nodes=len(imgs), roughness_min=rough_min,
             new_objects=0, material=m.name)
    return r


def _trees(nt, seen=None):
    seen = set() if seen is None else seen
    if nt in seen:
        return
    seen.add(nt)
    yield nt
    for n in nt.nodes:
        if n.type == "GROUP" and n.node_tree:
            yield from _trees(n.node_tree, seen)


def tone_skin(ns=None, saturation=0.78, value=1.06, hue=0.5):
    """Peau de Phil plus proche de Mila (peche clair) : nez moins rose, bras/visage moins orange.
    Insere un noeud Teinte/Saturation devant l'entree `Base Color` des groupes SH-skin (y compris imbriques) de phil.head et
    phil.body. Idempotent."""
    done = []
    for mn in ("phil.head", "phil.body"):
        m = bpy.data.materials.get(mn)
        if m is None or not m.node_tree:
            continue
        for nt in _trees(m.node_tree):
            for g in [n for n in nt.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == "SH-skin"]:
                if any(n.name == "SKINTONE_" + g.name for n in nt.nodes):
                    continue
                sock = g.inputs["Base Color"]
                if not sock.links:
                    continue
                src = sock.links[0].from_socket
                hs = nt.nodes.new("ShaderNodeHueSaturation")
                hs.name = "SKINTONE_" + g.name
                hs.location = (g.location[0] - 200, g.location[1])
                hs.inputs["Hue"].default_value = hue
                hs.inputs["Saturation"].default_value = saturation
                hs.inputs["Value"].default_value = value
                nt.links.new(src, hs.inputs["Color"])
                nt.links.new(hs.outputs["Color"], sock)
                done.append("%s:%s/%s" % (mn, nt.name, g.name))
    return done
