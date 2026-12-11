"""Palette BOITES v2 (B2) : UNE couleur plate par element, DeltaE (CIE Lab, D65) >= 25 entre toutes les paires (verifie par main()).
role -> (rgb 0-1, texte FR, texte EN). Les passes mask utilisent des couleurs distinctes generees (mask_colors)."""
import colorsys, itertools, json, os

BOX = {
    # Mila (ELLE, a gauche) : un volume par segment
    "mila_head":   ((1, 0.75, 0.76), "tete de Mila", "Mila's head (skin)"),
    "mila_nose":   ((0.95, 0.05, 0.6), "repere de visage de Mila : petit nez, pointe vers ou elle regarde", "Mila's face marker: small nose box pointing where she looks"),
    "mila_scarf":  ((0.89, 1, 0.24), "echarpe de Mila (autour du cou)", "Mila's scarf around the neck"),
    "mila_torso":  ((1, 0.39, 0.01), "buste/veste de Mila", "Mila's orange jacket torso"),
    "mila_pelvis": ((0.4, 0.16, 0.57), "bassin de Mila", "Mila's pelvis (jeans)"),
    "mila_uarm":   ((0.74, 0.0, 0.3), "bras de Mila (manche)", "Mila's upper arm (red sleeve)"),
    "mila_farm":   ((0.6, 0.07, 0.45), "avant-bras de Mila (manche)", "Mila's forearm (maroon sleeve)"),
    "mila_hand":   ((1, 0.52, 0.7), "main de Mila (petite boite)", "Mila's hand (small pink box)"),
    "mila_leg":    ((0.17, 0.25, 0.4), "cuisse et jambe de Mila", "Mila's thigh and shin (jeans)"),
    "mila_foot":   ((0.1, 0.1, 0.1), "pied/botte de Mila", "Mila's boot (black)"),
    # Phil (LUI, a droite)
    "phil_head":   ((0.1, 0.3, 0.95), "tete de Phil", "Phil's head (blue)"),
    "phil_nose":   ((0.0, 0.85, 0.6), "repere de visage de Phil : nez, pointe vers son regard", "Phil's face marker nose, points where he looks"),
    "phil_torso":  ((0.67, 0.95, 0.49), "ventre/chemise de Phil", "Phil's belly/shirt"),
    "phil_pelvis": ((0.61, 0.12, 0.09), "bassin/short de Phil", "Phil's pelvis (burgundy shorts)"),
    "phil_uarm":   ((0.65, 0.45, 0.95), "bras de Phil (boite mince)", "Phil's upper arm (lilac thin box)"),
    "phil_farm":   ((0.0, 0.64, 0.58), "avant-bras de Phil ", "Phil's forearm (teal)"),
    "phil_hand":   ((0.09, 0.68, 1), "main de Phil (petite boite)", "Phil's hand (small light-blue box)"),
    "phil_leg":    ((0.68, 0.64, 0.09), "cuisse et jambe de Phil", "Phil's thigh and shin (brown)"),
    "phil_foot":   ((1, 0.74, 0.37), "palme de Phil", "Phil's flipper (ochre)"),
    # objets
    "cup":    ((1.0, 1.0, 1.0), "tasse : boite creuse ouverte (fond + 4 parois + anse)", "cup: open hollow box (bottom + 4 walls + handle)"),
    "powder": ((0.25, 0.22, 0.01), "poudre : petites boites (tas, grains, miettes)", "powder: small boxes (pile, grains, crumbs)"),
    "paste":  ((0.24, 0.04, 0.25), "trace de pate", "paste smear"),
    "puff":   ((0.61, 0.5, 0.4), "nuage de poudre (boite grise-)", "powder cloud (grey- box)"),
    "pot":    ((0.1, 0.65, 0.25), "pot (boite)", "pot (box)"),
    "lid":    ((0.16, 0.35, 0.32), "couvercle (plaque)", "lid (slab)"),
    "sponge": ((1.0, 0.85, 0.0), "eponge (boite plate)", "sponge (flat box)"),
    "towel":  ((0.04, 0.98, 1), "torchon (plaque)", "towel (slab)"),
    "stool":  ((0.6, 0.15, 0.8), "tabouret violet (boite)", "purple stool (box)"),
    "stain":  ((0.53, 0.72, 0.49), "auréole sous la tasse", "ring stain under the cup"),
    "table":  ((1, 0.91, 0.68), "table (plateau + 4 pieds)", "table (top + 4 legs)"),
    "snake":  ((0.5, 0.9, 0.0), "serpent : chaine de 8 boites + tete", "snake: chain of 8 boxes + head"),
    # decor
    "floor":  ((0.7, 0.62, 0.83), "sol (plan)", "floor plane"),
    "deck":   ((0.87, 0.47, 0.31), "terrasse en bois (dalle)", "wooden terrace deck slab"),
    "rail":   ((0.54, 0.35, 0.07), "balustrade (lisses et poteaux)", "railing (rails and posts)"),
    "post":   ((0.34, 0.13, 0.09), "poteau du serpent et pilotis", "snake pole and piles"),
    "hill_far": ((0.19, 0.54, 0.66), "montagne lointaine (bloc)", "far mountain (block)"),
    "hill_mid": ((0.32, 0.44, 0.01), "colline proche (bloc)", "near hill (block)"),
    "river":  ((0.07, 0.4, 0.74), "riviere (plan )", "river (plane)"),
    "trunk":  ((0.02, 0.43, 0.24), "tronc de palmier/bananier (boite)", "palm/banana trunk (box)"),
    "crown":  ((0.75, 1, 0.86), "feuillage (bloc aplati)", "foliage (flat block)"),
}
SKY = (0.60, 0.85, 1.00)


def _lab(rgb):
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [f(c) for c in rgb]
    X = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    g_ = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = g_(X), g_(Y), g_(Z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def delta_e(a, b):
    return sum((x - y) ** 2 for x, y in zip(_lab(a), _lab(b))) ** 0.5


def too_close(minde=25.0):
    cols = {k: v[0] for k, v in BOX.items()}
    cols["(ciel/fond)"] = SKY
    return sorted([(a, b, round(delta_e(cols[a], cols[b]), 1)) for a, b in itertools.combinations(cols, 2) if delta_e(cols[a], cols[b]) < minde], key=lambda t: t[2])


def mask_colors():
    """Couleur pure distincte par role (teinte/luminosite etalees), noir (0,0,0) = fond."""
    ks = list(BOX)
    out = {}
    for i, k in enumerate(ks):
        h = (i * 0.381966) % 1.0
        v = 1.0 if i % 2 == 0 else 0.62
        s = 1.0 if (i // 2) % 2 == 0 else 0.55
        out[k] = tuple(round(c, 3) for c in colorsys.hsv_to_rgb(h, s, v))
    return out


if __name__ == "__main__":
    bad = too_close()
    print("paires DeltaE<25 :", bad or "aucune")
    mc = mask_colors()
    mb = sorted([(a, b, round(delta_e(mc[a], mc[b]), 1)) for a, b in itertools.combinations(mc, 2)], key=lambda t: t[2])[:3]
    print("masque : 3 paires les plus proches", mb)
