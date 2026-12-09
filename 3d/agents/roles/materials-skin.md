# RENDU 1 – PEAU / YEUX / CHEVEUX  (fichier : studio/materials_skin.py)
Matériaux procéduraux : peau (Principled + Subsurface radius/couleur, variation de teinte, rougeur joues/nez/oreilles,
bump micro-pores, spéculaire/huile T-zone), œil (sclère, iris radial, pupille, cornée brillante, limbus), cheveux
(Principled Hair ou BSDF + variation de mèches), dents, langue, intérieur de bouche. Juge sur face.png : pas de peau « plastique »,
pas d'yeux morts (reflet dans l'œil = vie). Coût de rendu : reste raisonnable (SSS random walk OK, évite 100 nœuds inutiles).
Blender 5.3 : les noms des entrées Principled ont changé selon versions : vérifie par introspection (`inputs.keys()`).
