# shapes-head, it.3

## Change
- Crane rond: largeur 0.233, hauteur 0.2495 (z 1.5505-1.80), H/L 1.07 (mesure sur le maillage sans cheveux). Menton court arrondi, petit nez, grille a densite variable (0.5 mm a la bouche), 35.7k sommets.
- EYE_R 0.028, yeux x +-0.047, z 1.672 (globe traverse un plan de peau plat -> cercle net). Ecart interne 0.038.
- VRAIE bouche dans Head: boucle de levres ouverte (lentille 57 x 2 mm au repos, bouts soudes) + tube de 4.5 mm. Objets: Mouth_Cavity (mouth_in), Teeth_Up/Teeth_Lo (teeth), Tongue (tongue). Mouth_Slit supprime.
- Teeth_Up, Teeth_Lo, Tongue: shape key `tooth_show` pilotee par driver sur Head.jaw_open (dents sup. descendent, inf. et langue montent) : verifie, la valeur suit jaw_open. Tout est cache au repos.
- Landmarks: eye_*, brow_* (z 1.708), mouth_center/corner_*, lip_upper/lower, chin, ear_*, jaw_pivot (0,-0.06,1.597), jaw_max_angle 0.25 (float). lip_upper/lip_lower/lipmask conserves (lipmask = ellipse, plus un rectangle).

## Vu (face.png, 960x540, f12 ; tests jaw 0/0.5/1.0 en 900x900)
- Visage rond, grands yeux, sclere visible, regard mi-clos: lisible. Fente = ligne sombre au repos; ouverte: dents sup., cavite sombre, dents inf. visibles. Pas de penetration vue.

## Reste faux / Demandes
- **face_expressions doit utiliser `ctx.jaw_weight(co_monde)`** (poids z/x/y adaptes a la fente) pour jaw_open sur Head/dents/langue/cavite. Avec ses constantes (Z 1.565-1.595, sans falloff en x) les deux bords de la fente ont presque le meme poids : la bouche s'ouvre de 2-3 mm seulement. Avec ctx.jaw_weight (test par monkeypatch) ~11 mm a 1.0.
- Langue peu lisible (rose proche des levres). Dents = deux plaques blanches sans separation. Petits residus roses aux commissures quand smile actif.
- Non mesure en px: largeur d'oeil >= 21 % du visage (a l'oeil ~20 %), criteres dents/levre.
- Hair_Cap: derive du crane sans trou, pas de percee vue sur face.png/three_quarter.png.
