"""tasse_set : decor + accessoires du film « La tasse » en CLAY (formes simples, couleurs plates, sans texture).

Agent T, iter.12 (pipeline B : la video clay sert de guide a un modele video-vers-video).
Unites : metres. Repere : x droite camera, y vers la camera (+y = sud, cote camera), z haut. cm du plan = metres / 100.
Noms d'objets du contrat : CUP, POT, LID, SPONGE, PILE, PASTE, PUFF_* (+ TABLE, MOTE, STAIN, STOOL, TOWEL, BEAD_###, BEADH_#).
Aucun fichier existant n'est modifie. `build_set()` vide la scene courante puis construit tout.

Test : .venv/bin/python studio_spring/tasse_set.py --check
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

from studio_spring import tasse_times as TT  # noqa: E402

# ----------------------------------------------------------------------------------------------- constantes §2 (cm -> m)
FPS = TT.FPS
TOTAL_FRAMES = TT.N
TOTAL_S = TT.N / TT.FPS
TABLE_W, TABLE_D, TABLE_Z, TABLE_T = 1.00, 0.60, TT.TABLE_Z / 100.0, 0.04     # table 100x60 cm, plateau z 0,72 (TT.TABLE_Z)
ELLE_FEET = tuple(c / 100.0 for c in TT.ELLE_FEET)
LUI_FEET = tuple(c / 100.0 for c in TT.LUI_FEET)
ZONE_D = tuple(c / 100.0 for c in TT.ZONE_D)                      # D (cible)
ZONE_C = tuple(c / 100.0 for c in TT.ZONE_C)                      # C (hors zone)
SPONGE_REST = tuple(c / 100.0 for c in TT.SPONGE_REST)
CRUMB = ZONE_D                                                    # miette sous la tasse en D
CUP_D_OUT, CUP_H, CUP_WALL = TT.CUP_OD / 100.0, TT.CUP_H / 100.0, 0.004
POT_D, POT_H = TT.POT_D / 100.0, TT.POT_L / 100.0
SPONGE_SIZE = tuple(c / 100.0 for c in TT.SPONGE_SIZE)
STOOL_XY, STOOL_D, STOOL_H = tuple(c / 100.0 for c in TT.STOOL["xy"]), TT.STOOL["diam"] / 100.0, TT.STOOL["h"] / 100.0
TOWEL_SIZE, TOWEL_TOP = tuple(c / 100.0 for c in TT.TOWEL["size"]), TT.TOWEL["top_z"] / 100.0
BEAD_R = 0.0015                                                   # billes de 3 mm
ELLE_HEAD_Z, LUI_HEAD_Z = TT.ELLE_HEAD[2] / 100.0, TT.LUI_HEAD[2] / 100.0
ELLE_H, LUI_H = 1.37, 1.50

# Plans : TT.shot_bounds() (images, 10 plans P1..P9b)
SHOTS = TT.shot_bounds()

# Palette clay : couleurs plates, tres distinctes (guide video-vers-video)
PALETTE = {
    "bg": (0.62, 0.66, 0.72), "floor": (0.50, 0.52, 0.55), "wall": (0.70, 0.72, 0.76),
    "table": (0.78, 0.60, 0.40), "cup": (0.20, 0.45, 0.90), "pot": (0.85, 0.18, 0.15), "lid": (0.95, 0.75, 0.10),
    "sponge": (0.95, 0.85, 0.20), "powder": (0.96, 0.93, 0.82), "paste": (0.72, 0.64, 0.50), "puff": (0.98, 0.98, 0.98),
    "mote": (0.22, 0.14, 0.08), "stool": (0.55, 0.40, 0.75), "towel": (0.10, 0.85, 0.85), "stain": (0.55, 0.38, 0.22), "elle": (0.95, 0.55, 0.65), "lui": (0.35, 0.65, 0.45),
}


# ----------------------------------------------------------------------------------------------- utilitaires
def W(p):
    """Plan (metres) -> monde Blender : = tasse_times.W_m (source unique, Y_b = -y) ; p en METRES, TT attend des cm."""
    return Vector(TT.W_m(tuple(c * 100.0 for c in p)))


def mat(name, rgb, rough=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
    m.diffuse_color = (*rgb, 1.0)          # couleur Workbench (MATERIAL)
    m.roughness = rough
    return m


SET_COLL = "TASSE_SET"


def _coll():
    c = bpy.data.collections.get(SET_COLL)
    if c is None:
        c = bpy.data.collections.new(SET_COLL)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def _link(obj):
    _coll().objects.link(obj)
    return obj


def _obj_from_bm(name, bm, material, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(material)
    return _link(bpy.data.objects.new(name, me))


def revolve(name, profile, material, segs=40, smooth=True):
    """Solide de revolution autour de Z ; profile = [(r, z), ...] (polyligne fermee par retour a l'axe)."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0.0, z)) for r, z in profile]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), dvec=(0, 0, 0), angle=2 * math.pi, steps=segs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _obj_from_bm(name, bm, material, smooth)


def box(name, size, material, loc=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = _obj_from_bm(name, bm, material, smooth=False)
    o.location = loc
    return o


def rounded_box(name, size, material, loc=(0, 0, 0), bevel=0.008):
    o = box(name, size, material, loc)
    bv = o.modifiers.new("bevel", "BEVEL")
    bv.width = bevel
    bv.segments = 3
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ico(name, radius, material, loc=(0, 0, 0), subdiv=2, scale=(1, 1, 1)):
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, diameter=radius)
    o = _obj_from_bm(name, bm, material)
    o.location = loc
    o.scale = scale
    return o


def _join_bm(name, parts, material):
    """Fusionne plusieurs spheres decalees (nuage) en un seul maillage."""
    bm = bmesh.new()
    for (cx, cy, cz, r) in parts:
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=[v for v in g["verts"]])
    return _obj_from_bm(name, bm, material)


def cylinder_between(name, radius, h, material, loc):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=radius, radius2=radius, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    o = _obj_from_bm(name, bm, material, smooth=False)
    o.location = loc
    return o


# ----------------------------------------------------------------------------------------------- objets
def _handle_mesh(name, material, side=-1.0):
    """Anse : tore dans le plan XZ, centre sur la paroi (cote ELLE = -x)."""
    R, r, nu, nv = 0.024, 0.0055, 28, 10
    cx, cz = side * (CUP_D_OUT / 2), CUP_H * 0.55
    verts, faces = [], []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        d = Vector((math.cos(u), 0, math.sin(u)))
        for j in range(nv):
            v = 2 * math.pi * j / nv
            p = Vector((cx, 0, cz)) + d * R + (d * math.cos(v) + Vector((0, 1, 0)) * math.sin(v)) * r
            verts.append(tuple(p))
    for i in range(nu):
        for j in range(nv):
            a, b = i * nv + j, i * nv + (j + 1) % nv
            c, d2 = ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j
            faces.append((a, b, c, d2))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    return _link(bpy.data.objects.new(name, me))


def make_cup(m):
    ro, ri, h = CUP_D_OUT / 2, CUP_D_OUT / 2 - CUP_WALL, CUP_H
    prof = [(0, 0), (ro - 0.004, 0), (ro, 0.004), (ro, h), (ri, h), (ri, 0.008), (0, 0.008)]
    cup = revolve("CUP", prof, m, 40)
    cup.location = W((*ZONE_D, TABLE_Z))
    hd = _handle_mesh("CUP_HANDLE", m)
    hd.parent = cup
    return cup


def make_pot(m_pot, m_lid):
    r, h = POT_D / 2, POT_H
    pot = revolve("POT", [(0, 0), (r - 0.003, 0), (r, 0.003), (r, h), (r - 0.003, h), (r - 0.003, 0.006), (0, 0.006)], m_pot, 36)
    lid = revolve("LID", [(0, 0), (r + 0.002, 0), (r + 0.002, 0.008), (0.009, 0.008), (0.009, 0.018), (0, 0.018)], m_lid, 36)
    return pot, lid


def make_puff(name, m, seed):
    rnd = random.Random(seed)
    parts = [(0, 0, 0, 0.032)]
    for k in range(5):
        a = 2 * math.pi * k / 5 + rnd.uniform(-0.3, 0.3)
        parts.append((0.032 * math.cos(a), 0.032 * math.sin(a) * 0.8, rnd.uniform(-0.012, 0.02), rnd.uniform(0.020, 0.028)))
    parts.append((0, 0, 0.03, 0.022))
    return _join_bm(name, parts, m)


def build_set(proxies=True, clear="set"):
    """Construit tout le decor. Retourne un dict nom -> objet."""
    sc = bpy.context.scene
    if clear == "set":          # n'efface que la collection du decor (les rigs, le serpent, les cameras restent)
        for o in list(_coll().objects):
            bpy.data.objects.remove(o, do_unlink=True)
    elif clear:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    O = {}
    M = {k: mat("CLAY_" + k, v) for k, v in PALETTE.items()}
    # salle : sol + mur de fond (plats)
    O["FLOOR"] = box("FLOOR", (4, 4, 0.02), M["floor"], (0, 0, -0.01))     # pas de mur : vue degagee (v4)
    # table 100x60, plateau z 0,70 (face superieure)
    top = box("TABLE", (TABLE_W, TABLE_D, TABLE_T), M["table"], (0, 0, TABLE_Z - TABLE_T / 2))
    O["TABLE"] = top
    for i, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        leg = box("TABLE_LEG%d" % i, (0.05, 0.05, TABLE_Z - TABLE_T), M["table"],
                  W((sx * (TABLE_W / 2 - 0.05), sy * (TABLE_D / 2 - 0.05), (TABLE_Z - TABLE_T) / 2)))
        O[leg.name] = leg
    # tabouret + torchon (v4) : le torchon est pris par LUI a TOWEL_GRAB
    O["STOOL"] = cylinder_between("STOOL", STOOL_D / 2, STOOL_H, M["stool"], W((*STOOL_XY, 0)))
    O["TOWEL"] = rounded_box("TOWEL", TOWEL_SIZE, M["towel"], W((*STOOL_XY, TOWEL_TOP - TOWEL_SIZE[2] / 2)), bevel=0.003)
    O["CUP"] = make_cup(M["cup"])
    O["CUP_HANDLE"] = O["CUP"].children[0]
    O["POT"], O["LID"] = make_pot(M["pot"], M["lid"])
    O["SPONGE"] = rounded_box("SPONGE", SPONGE_SIZE, M["sponge"], W((*SPONGE_REST, TABLE_Z + SPONGE_SIZE[2] / 2)))
    # tas de poudre (cone) en D, pate (galette) sur le pull de LUI, remplissage de la tasse
    O["PILE"] = revolve("PILE", [(0, 0), (0.032, 0), (0.026, 0.008), (0.014, 0.019), (0, 0.026)], M["powder"], 24)
    O["PILE"].location = W((*ZONE_D, TABLE_Z))
    O["PASTE"] = ico("PASTE", 0.03, M["paste"], W((LUI_FEET[0] - 0.02, LUI_FEET[1] + 0.115, 0.98)), 2, (1.5, 0.45, 1.2))
    # miette + auréole sous la tasse en D (plates)
    O["STAIN"] = revolve("STAIN", [(0, 0.0005), (0.050, 0.0005), (0.050, 0.0016), (0.041, 0.0016), (0.041, 0.0005)], M["stain"], 40)
    O["STAIN"].location = W((*ZONE_D, TABLE_Z))
    O["MOTE"] = ico("MOTE", 0.006, M["mote"], W((CRUMB[0] + 0.01, CRUMB[1] + 0.012, TABLE_Z + 0.002)), 1, (1.0, 1.0, 0.35))
    # nuages (sprites 3D simples, blancs plats)
    for k, nm in enumerate(["PUFF_POP", "PUFF_WIPE", "PUFF_NOSE", "PUFF_SNEEZE"]):
        O[nm] = make_puff(nm, M["puff"], 10 + k)
        O[nm].scale = (0.0, 0.0, 0.0)
    # billes de 3 mm : un maillage partage, pool BEAD_### (tas D + tasse) et BEADH_# (poudre des cheveux)
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=BEAD_R)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=1, diameter=BEAD_R)
    bead_mesh = bpy.data.meshes.new("BEAD_MESH")
    bm.to_mesh(bead_mesh)
    bm.free()
    bead_mesh.materials.append(M["powder"])
    for i in range(120):
        o = _link(bpy.data.objects.new("BEAD_%03d" % i, bead_mesh))
        o.scale = (0, 0, 0)
        O[o.name] = o
    for i in range(4):
        o = _link(bpy.data.objects.new("BEADH_%d" % i, bead_mesh))
        o.scale = (0, 0, 0)
        O[o.name] = o
    if proxies:   # silhouettes de controle (remplacees par les vrais rigs de l'agent P) : capsules + tete
        for nm, (fx, fy), h, hz, col in (("PROXY_ELLE", ELLE_FEET, ELLE_H, ELLE_HEAD_Z, "elle"), ("PROXY_LUI", LUI_FEET, LUI_H, LUI_HEAD_Z, "lui")):
            body = cylinder_between(nm, 0.13, hz - 0.05, M[col], W((fx, fy, 0)))
            head = ico(nm + "_HEAD", 0.095 if nm == "PROXY_ELLE" else 0.105, M[col], W((fx, fy, hz)), 2)
            O[nm], O[nm + "_HEAD"] = body, head
    # reglages scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, TOTAL_FRAMES
    sc.unit_settings.system = "METRIC"
    return O


def setup_render(scene=None, engine="WORKBENCH", res=(360, 640)):
    """Rendu de controle : Workbench (defaut) ou Eevee ; 1 thread ; fond uni."""
    sc = scene or bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    sc.render.image_settings.file_format = "PNG"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = PALETTE["bg"]
    if engine == "WORKBENCH":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_shadows = True
        sh.show_cavity = False
        sc.display.render_aa = "FXAA"
        sc.view_settings.view_transform = "Standard"
    else:
        for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                sc.render.engine = name
                break
            except TypeError:
                continue
        sc.view_settings.view_transform = "Standard"
        try:
            sc.eevee.taa_render_samples = 1
        except Exception:
            pass
    return sc


if __name__ == "__main__":
    O = build_set()
    need = ["CUP", "POT", "LID", "SPONGE", "PILE", "PASTE", "STOOL", "TOWEL"] + ["PUFF_" + s for s in ("POP", "WIPE", "NOSE", "SNEEZE")]
    bad = [n for n in need if n not in O]
    print("objets :", len(O), "manquants :", bad)
    for n in ("CUP", "POT", "LID", "SPONGE", "TABLE"):
        d = O[n].dimensions
        print(n, "dim cm = %.1f x %.1f x %.1f" % (d.x * 100, d.y * 100, d.z * 100), "loc cm", tuple(round(c * 100, 1) for c in O[n].location))
