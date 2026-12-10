"""Cheveux de Mila : nettoyage it.11 (agent 3C), appele par build_night APRES set_particle_lod (fichier import_spring non modifie).

tune_mila_hair(ns, level) : retire le fragment de ruban (embout du bandeau), allege/regroupe la queue de cheval
(halo de poils gris), rayon de meche plus gros (meches lisibles, moins de duvet). Idempotent. Retourne un rapport.
"""
import bpy

HIDE_OBJS = ("GEO_spring_hairband_endpiece",)        # embout de ruban noir en pointe flottant derriere l'oreille
PONYTAIL = dict(children_mul=0.5, clump=0.75, root_radius=0.12, tip_radius=0.02)
SIDE = dict(children_mul=0.6, root_radius=0.09)


def tune_mila_hair(ns, level="full"):
    rep = dict(hidden=[], tuned=[])
    if level == "off":
        return rep
    for n in HIDE_OBJS:
        o = bpy.data.objects.get(n)
        if o is not None:
            o.hide_render = True
            rep["hidden"].append(n)
    for o in ns.hair_objs:
        for ps in o.particle_systems:
            s = ps.settings
            if ps.name == "hair_ponytail":
                cfg = PONYTAIL
            elif ps.name.startswith("hair_braids_locks"):
                cfg = SIDE
            else:
                continue
            s.rendered_child_count = max(1, int(s.rendered_child_count * cfg["children_mul"]))
            if "clump" in cfg:
                s.clump_factor = cfg["clump"]
            s.root_radius = cfg["root_radius"]
            if "tip_radius" in cfg:
                s.tip_radius = cfg["tip_radius"]
            rep["tuned"].append((ps.name, s.rendered_child_count))
    return rep
