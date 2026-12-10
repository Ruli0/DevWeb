"""Yeux de Phil (it.11, 3C 2e passe) : materiau d'iris/pupille lisible + sclerotique plus claire. Materiaux seulement.

Le materiau d'origine `phil.eyes_pupils` (parallaxe complexe) ne donne aucune pupille visible dans notre eclairage de nuit ;
on le remplace par un iris simple sur la couche UV `Iris` (disque centre en (0.5, 0.5), rayon max 0,474) :
pupille noire, iris noisette avec anneau clair puis anneau limbique sombre. `set_eyes(ns=None)` est idempotent.
"""
import bpy

PUPIL_R = 0.15          # fraction du rayon UV 0,474 : pupille noire (~ 1/3 du diametre de l'iris)
IRIS_COL = (0.30, 0.13, 0.045)      # noisette (lineaire), proche des yeux bruns de Mila
RING_COL = (0.55, 0.30, 0.10)       # anneau clair autour de la pupille


def _n(nt, typ, x, y, **kw):
    n = nt.nodes.new(typ)
    n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _iris_material():
    m = bpy.data.materials["phil.eyes_pupils"]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, "ShaderNodeOutputMaterial", 900, 0)
    bs = _n(nt, "ShaderNodeBsdfPrincipled", 600, 0)
    bs.inputs["Roughness"].default_value = 0.12
    bs.inputs["Specular IOR Level"].default_value = 0.6
    nt.links.new(bs.outputs[0], out.inputs[0])
    uv = _n(nt, "ShaderNodeUVMap", -700, 0, uv_map="Iris")
    sub = _n(nt, "ShaderNodeVectorMath", -500, 0, operation="SUBTRACT")
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    ln = _n(nt, "ShaderNodeVectorMath", -300, 0, operation="LENGTH")
    nt.links.new(uv.outputs[0], sub.inputs[0])
    nt.links.new(sub.outputs[0], ln.inputs[0])
    ramp = _n(nt, "ShaderNodeValToRGB", -80, 0)
    ramp.color_ramp.interpolation = 'LINEAR'
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.0, 0.0, 0.0, 1.0)                 # centre : pupille
    e[1].position, e[1].color = 0.474, (0.02, 0.01, 0.005, 1.0)           # bord : anneau limbique sombre
    p0 = PUPIL_R * 0.474
    for pos, col in ((p0, (0.0, 0.0, 0.0, 1.0)), (p0 + 0.02, (*RING_COL, 1.0)), (0.24, (*IRIS_COL, 1.0)),
                     (0.40, tuple(v * 0.45 for v in IRIS_COL) + (1.0,))):
        e.new(pos).color = col
    nt.links.new(ln.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    return m


def _sclera():
    m = bpy.data.materials["phil.eyes"]
    for n in m.node_tree.nodes:
        if n.type == "VALTORGB":
            e = n.color_ramp.elements
            if len(e) == 3:
                e[0].color = (0.45, 0.20, 0.17, 1.0)
                e[1].color = (0.80, 0.76, 0.70, 1.0)
                e[2].color = (0.93, 0.93, 0.91, 1.0)
    return m


IRIS_GROW = 1.5         # cle de forme `iris_grow.*` : iris plus grand (sinon la pupille reste cachee par le contour de l'oeil)


def _grow_iris(value=IRIS_GROW):
    n = 0
    for side in "RL":
        o = bpy.data.objects.get("GEO-phil_eye." + side)
        sk = o.data.shape_keys if o is not None else None
        if sk is None:
            continue
        if sk.animation_data:
            for d in list(sk.animation_data.drivers):       # valeurs pilotees par Properties_Character_Phil : on fixe
                sk.animation_data.drivers.remove(d)
        for k in sk.key_blocks:
            if k.name.startswith("iris_grow"):
                k.slider_max = max(k.slider_max, value)
                k.value = value
                n += 1
    return n


def set_eyes(ns=None):
    _iris_material()
    _sclera()
    n = _grow_iris()
    return {"iris": "phil.eyes_pupils", "pupil_r_uv": round(PUPIL_R * 0.474, 3), "iris_grow_keys": n}
