# face-expressions, it.3

## Fait
- `face_expressions.py` reecrit : shape keys Head `jaw_open`, `smile`, `smirk` (L>R), `pucker`, `wide` (`frown` supprime, personne ne l'utilisait).
- `jaw_open` : fonction unique `jaw_move` (poids smoothstep 1 a z<=1.565, 0 a z>=1.595, masque avant du visage, rotation autour de `jaw_pivot`, angle `jaw_max_angle`, defaut 0.25). Appliquee a Head ET a Teeth_Lo / Tongue / Mouth_Cavity s'ils existent (shape key `jaw_open` + driver SINGLE_PROP sur `Head...key_blocks["jaw_open"].value`). Keyframes uniquement sur Head.
- Repos smile 0.35 + smirk 0.40 ; variations lentes smile 0.35-0.45, smirk 0.40-0.50, jaw 0.05-0.30.
- Landmarks lus avec valeurs par defaut du contrat (fallback si absents).

## Mesure
- Calcul (poids x rotation) : levre inferieure (z 1.5785) descend ~12 mm a jaw_open 1.0 (~6 mm a 0.5) ; levre superieure ~1 mm. Cible 10-12 mm : OK. Seuil z de 1.565 (spec 1.570) choisi pour tenir ce chiffre.
- Smile : coins +12.5 mm z / 8.5 mm x a 1.0 (>= 5 mm). Smirk : L seulement, donc coin L plus haut que R de 0.4*9 mm = 3.6 mm au repos.
- `--check` : BUILD OK.

## Vu (iter_75, frame 25, jaw ~0.3)
- face.png : la bouche s'ouvre visiblement (levre inferieure descend, fente plus epaisse) ; le sourire est lisible mais discret.
- Le visage rendu est tres sombre (materiaux/toon en cours chez un autre agent), donc l'evaluation fine est limitee.

## Reste faux / non verifie
- Au moment du test, `shapes_head.py` ne contenait pas encore Mouth_Cavity / Teeth_* / Tongue ni `jaw_max_angle` : l'ancien `Mouth_Slit` (rigide) ne suit pas la machoire ; les drivers dents/langue/cavite n'ont donc pas pu etre testes a l'image (criteres dents/levre <= 2 px, fente >= 12 px non mesures en px).
- Pas de mesure en px des frames 1/12/30.
- Demande : shapes-head doit publier `jaw_max_angle` et nommer exactement Teeth_Lo, Tongue, Mouth_Cavity ; mon module a l'ordre pipeline actuel s'applique apres lui.
