# DIRECTION it.3b « Mila d'après Spring » (une itération, CPU 4 coeurs, 640x360, <=2 rendus simultanés)
Lire CONTEXT.md + ce fichier. Mesures px sur face.png uniquement (visage). Rapport court dans agents/iter_3b/reports/<role>.md. Hors it. : doigts (it.4), café/tasse (it.5), serveur (it.6), animation finale/son (it.7), clips.

## 0. Constat it.3 (images vues) et cible
Cible (mila_reference.png) : visage rond, joues pleines, petit nez, menton court, grands yeux verts aux paupières marquées, sourcils sombres expressifs, cheveux noirs bouclés en chignon + mèches devant les oreilles, pull rouge avec poignets crème, col olive épais, peau rosée peinte.
Actuel : cel anime à aplats, cheveux « casquette » bruns, ombre mauve plaquée sur les joues/menton (lue comme BARBE), bouche en fente, cou = tube crème, corps en tubes rigides, blouson jaune, yeux ocre.
Palette sRGB : peau #E9B79C (joues #E5A08E), cheveux #1E1A20 (reflet #3A3440), yeux #4F9B5E/#2C6B45, pull #B8393B (ombre #7E2430), poignets #E8D9B8, col olive #6B6A45, jean #3C4F7A, baskets #E8E2D6 + semelle #BDB4A2, lèvres #C9707A.

## 1. Proportions mesurables (shapes_head, tête 3/4 de fille, jamais de relief mâchoire)
- Crâne (sans cheveux) largeur 0.150-0.158 m, hauteur menton-sommet 0.190-0.200 m (H/L géométrique 1.22-1.30 ; Spring est plus rond que adulte, NE PAS rester à l'ancien 1.06 qui donnait une tête de bonhomme-ballon).
  Correction : on veut visage rond lu à l'image : largeur du visage à la ligne des joues / hauteur menton-sourcils = 0.95-1.05 (face.png).
- Joues : largeur max à z des narines >= 0.97 x largeur max aux tempes ; mâchoire arrondie, angle mandibulaire >= 120 deg, menton court (distance bouche-menton <= 0.30 x hauteur du visage).
- Yeux : GRANDS, largeur d'oeil visible >= 22 % de la largeur du visage ; écart interne = 0.9-1.1 x largeur d'oeil ; globe EYE_R 0.026-0.028 ; centre à 52-56 % de la hauteur tête depuis le menton ; hauteur/largeur de l'oeil ouvert 0.55-0.70.
- Nez : petit, bout arrondi ; largeur d'ailes <= 0.9 x largeur d'un oeil ; saillie <= 0.020 m ; pas de rebord sous le nez.
- Zéro ombre/teinte sur menton et joues inférieures (voir 4) ; visage ne doit pas porter de masse sombre sous la bouche (test : lum moyenne zone menton >= 0.85 x lum zone front).
- Cou : rayon 0.040-0.045 m, longueur visible 0.05-0.07 m, caché partiellement par le col olive (épais, 0.04 m, remonte sous le menton) ; plus de tube crème.

## 2. Cheveux (shapes_head + materials_skin ; géométrie = mèches mesh, PAS de particules/curves hair : Cycles CPU trop lent)
- Chignon : sphère aplatie rayon ~0.055 au sommet arrière (z tête +0.10), composée de 6-8 boucles/tresses torsadées (tubes enroulés, rayon 0.012-0.015, 3 segments de torsion) ; volume total cheveux >= 1.25 x crâne vu de profil.
- Raie centrale ou légère, bandeau de cheveux plaqué sur les tempes (calotte, bord à 2 cm au-dessus des sourcils, pas de trou).
- Mèches libres : 2 boucles par côté devant les oreilles (tubes en S/spirale, 0.4-0.6 de longueur oreille-épaule, rayon 0.007-0.010), 3-5 mèches fines front ; chaque mèche skinnée sur head (it.4 : os à ressort ; ici rigide acceptable).
- Matériau : noir doux #1E1A20, 2 valeurs + reflet doux large (spec 0.25, rugosité 0.55), pas de bruit « taches ».
Critère face.png/full : silhouette de tête >= 25 % plus large que le visage seul grâce aux cheveux+chignon ; >=6 boucles distinctes visibles en three_quarter ; pas de bonnet lisse.

## 3. Tenue
- Pull rouge : corps ample (ease torse +0.035, ease manche +0.025 m au-dessus du corps), hem à z hanche, bords de manche avec poignet crème côtelé (anneau rayon +0.006, hauteur 0.04, label cloth_cuff), épaule arrondie, 3-4 plis simples (bosses aplaties de 3 mm) aux coudes.
- Col olive : tube épais plissé (loft 3 anneaux, rayon 0.060-0.068, hauteur 0.07) + pointe de foulard qui pend (plan courbe, 0.10 m) devant ; label cloth_scarf.
- Jean : droit, bas non évasé (ankle <= 1.10 x knee), revers 0.03 m ; baskets >= 0.27 m, bout arrondi, semelle distincte, lacets non modélisés (ligne peinte).
- Critères full.png : rouge dominant du torse = #B8393B +-12 % en lumière ; poignets crème visibles ; col olive distinct (>=10 % de pixels olive dans la zone cou) ; jean/baskets séparés.

## 4. Shading doux/peint (materials_skin, materials_outfit + stage) — fin du cel dur
- Remplacer toon.cel par un **dégradé doux** : Principled à faible spec (0.15-0.25, rugosité 0.5-0.6) ou Diffuse + Lambert lissé (smoothstep large 0.35-0.65) ; rendu Cycles 12-24 échantillons avec denoise (OpenImageDenoise) ; 1 key + 1 fill + rim chaud faible. `toon.py` conservé en fallback, non supprimé. Contour : coque inversée optionnelle <= 1 px, couleur teinte sombre du matériau (pas noir), OFF par défaut.
- Peau : subsurface radius (1,0.35,0.2) scale 0.01, mix de rougeur (#E5A08E) sur joues/nez/oreilles via masque procédural (gradient radial sur coordonnées objet, jamais sur menton), pores nuls ; bruit peint basse fréquence 5 % d'amplitude.
- Tissus : bruit/ondulation basse fréquence (trame douce <=8 %), ombre = teinte plus saturée (pas violet plaqué) ; pas de reflet métal.
- Critères : <= 6 % des pixels du torse en deux seuls plateaux (pas de bandes) ; gradient de luminance continu sur le visage (écart type local >= 0.02) ; aucune ligne noire épaisse ; temps de rendu <= 40 s/image en 640x360.

## 5. Skinning lissé corps (shapes_body, SANS toucher skeleton.py)
`bind_weights` (poids par z/x) existe déjà ; on l'étend : poids par distance aux segments d'os avec dégradé de 0.08-0.12 m aux épaules/coudes/genoux/hanche, normalisé (somme=1, max 3-4 os/sommet), miroir G/D par x -> -x. Aucun os ajouté. Vérification : 3 poses extrêmes (bras 90 deg devant, 70 deg latéral, genou 70 deg) ; critère : pas de volume perdu > 20 % de la section au coude/épaule, aucun sommet à poids nul (check script), pas de « pastille ».
Rig mains/doigts/springs : it.4.

## 6. Contrôleurs visage minimaux (face_expressions + face_eyes, sur l'existant)
Pas de 150 os. Ajouter sur le squelette de l'armature UN groupe d'os visage créés dans le module face_* (pas dans skeleton.py) ou, si risque, empties pilotes : `ctl_brow.L/R` (z), `ctl_lid.L/R` (z), `ctl_mouth_corner.L/R` (xz), `ctl_jaw` (z). Chaque contrôleur pilote par driver SINGLE_PROP/transform des shape keys Head existantes (brow_up/down, blink, smile, jaw_open, wide). Poses nommées en marqueurs : `calme`, `sourire_leger`, `regard_pose`, `parole`. Critères : bouger chaque contrôleur de 1 unité change la forme (>=2 px en face.png) ; 4 poses nommées visuellement différentes ; jaw_open 0.5 -> fente >= 12 px ; coin gauche plus haut que droit au repos >= 3 px ; pas de pénétration dents/lèvres.
Langue 3 os : IRRÉALISTE ici (une shape key suffit).

## 7. Répartition des 8 fichiers (critères mesurables ; chaque agent regarde ses images)
1. shapes_body : skinning §5, pull/col/jean/baskets §3 (géométrie), cou §1. Critères : poses extrêmes propres ; ankle<=1.10 x knee ; chaussure >= 0.27 m ; poignets et col modélisés.
2. shapes_head : crâne/joues/nez/menton §1, oreilles petites, chignon + mèches §2, bouche (cavité, dents, langue, lèvres pleines, SANS fente de barbe), landmarks publiés (jaw_pivot, jaw_max_angle). Critères : tous les chiffres §1-2.
3. materials_skin : peau rosée SSS §4, cheveux noirs §2, yeux verts (iris 2 tons #4F9B5E/#2C6B45, anneau limbal sombre, 2 catchlights), lèvres, sourcils sombres. Critères : ombre jamais sur menton/joues basses ; iris vert dominant (G > R+20) ; sclère visible aux coins >= 8 %.
4. materials_outfit + stage : tissus peints rouge/olive/crème/jean, lumières key/fill/rim, fond flou (DOF f/2.8 face cam), denoise ; toon en fallback. Critères §4.
5. face_expressions : shape keys jaw_open/smile/smirk/pucker/wide + contrôleurs §6, poses nommées. 
6. face_eyes : paupières épaisses marquées (supérieure couvre ~25 % de l'iris), cils en trait doux, sourcils expressifs, clignement, ctl_brow/ctl_lid. Critères : hauteur/largeur oeil 0.55-0.70 ; distance oeil-sourcil <= 0.9 x hauteur d'oeil ; sourcils sombres (lum < 0.25).
7. anim_locomotion : ne casse rien ; test marche 24 poses sans pénétration pied/sol, aucun glissement > 2 cm ; aucune modification des contrats d'angles.
8. anim_secondary : bras légèrement fléchis, pas de torsion ; vérifie que le nouveau skinning ne casse pas coude/épaule sur les 6 phases du sheet ; tête inclinée ~4 deg.
Ordre : shapes_* d'abord, puis materials/face, puis anim (check à chaque étape ; ne pas casser common.py/skeleton.py).

## 8. IRRÉALISTE vs Spring (à dire à l'utilisateur)
Spring = ~2 000 os, rig visage Blender Studio, sculpt manuel, cheveux en curves avec simulation, textures peintes à la main, rendu Cycles GPU plusieurs minutes/image. Ici : tout procédural, ~20 os + contrôleurs minimaux, cheveux en tubes rigides, visage ~ proche (pas égal), peau SSS simple sans texture peinte, pas de simulation. Ressemblance visée : silhouette/palette/proportions reconnaissables, pas la finesse. Acceptable après ce jalon : « fille ronde aux grands yeux verts, chignon bouclé, pull rouge, col olive ».
