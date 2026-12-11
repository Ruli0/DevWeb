# Critique visuelle it.8 -> it.9 (vue sur S1 0002/0016/0030, S2 0004/0022/0040, S3a 0006/0024, S3b 0006/0034, S4 0002/0016/0030, S5 0004/0016/0030)
Chemins images : out/spring/iter_8/final/<plan>/<n>.png. Gravite : B bloquant, G genant, M mineur.

## 1. Defauts par plan
### S1 rue
1. B - Objet brillant non identifie (debris metallique/verre) au premier plan, bas droite (0002/0016/0030, ~x1750,y900). Prop de sol mal materialise (metal sans environnement). Cause : build_night.py / door_street.py (props trottoir) ; supprimer ou remplacer par poubelle/flaque.
2. B - Fond (haut droite) = pixels mosaique/blocs grossiers flous (HDRI basse resolution ou arbre en carte). Lit comme du bruit/JPEG. Cause : world HDRI trop petit/mal filtre (lighting.py) ; remplacer par vraie geometrie lointaine + brume, ou HDRI >=4k flou net.
3. G - Mila en silhouette sombre quasi illisible (0016, 0030) : aucun rim/fill, visage non eclaire, pas de reflet sur sol sous elle. Cause : lighting.py (pas de key chaude type lampadaire sur le perso).
4. G - Marche : pose 0002 genoux plies/pieds ecartes puis 0030 profil quasi fige ; hanches qui flottent, pas de contact ombre pieds. Cause : anim_walk.py, 12 img/s doublees.
5. G - Facades pauvres : murs plats unis violet-gris, zero detail (briques, enduit, gouttieres, tuyaux, volets, pas de numeros, affiches). Fenetres hautes = rectangles lumineux sans rideaux/profondeur. Cause : build_night.py (facade = boites + 1 materiau).
6. G - Perspective ecrasee : rue en couloir sans point de fuite lisible, pas de vie (aucun passant, voiture, fumee, vapeur de bouche d'egout), velo et bouche d'incendie rouge seuls. Pluie : sol mouille OK mais pas de pluie visible dans l'air ni gouttes/anneaux dans les flaques.
7. G - Vitrine du cafe (gauche) : grand rectangle blanc surexpose a droite de la porte (0002) = fenetre/vitrine vide sans interieur ; lit comme un trou. Enseigne CAFE neon propre mais sans halo volumetrique.
8. M - Lampadaires bokeh nets en cercles translucides, plats ; halos non volumetriques.
9. M - Trottoir : pavage en grille trop regulier, repetition, bordure plane.
### S2 porte
1. B - Raccord/cadrage : Mila est derriere la porte vitree sombre (0004/0022) = silhouette bruitee a peine visible ; la porte s'ouvre sans que la main soit vue (qa : hand_door, contact paume-battant non mesure, min 126 mm). Le spectateur ne voit pas la main prendre la poignee. Cause : modif manuelle du .blend (non reproduite par build_night.py), anim_hands.py.
2. B - Plan 0040 : Mila entre sans que la lumiere de rue raccorde ; elle est eclairee de face comme en studio, sol interieur sombre vs. S1 bleu-violet ; fond de bois raye derriere elle (planches verticales etirees) + carton beige flottant (rectangle) au mur.
3. G - Rectangle blanc/bleu de la vitre de la porte = ciel plat sans reflet ni pluie, surexpose ; vitre sans reflet de la rue.
4. G - Porte : battant s'ouvre en tournant mais sans mouvement de poignee, battant tres propre (aucune usure), charniere invisible ; la 2e poignee apparait cote interieur (0040) a position differente.
5. G - Interieur du seuil vide (sol gris tache, pas de tapis/paillasson) ; planche en bois clair a gauche (mur) = objet etrange non identifie.
6. G - Mains de Mila : mitaines beiges, poing vague (0040), doigts non lisibles ; pose rigide, pieds en V cote a cote.
7. M - Sol bois : reflets ok mais texture etiree ; cadre de porte bois rayé trop contraste.
### S3a portemanteau
1. B - Mila s'approche en PROFIL tournee vers le mur mais reste a 30 cm devant la patere sans aucun contact ; geste = bras dans le dos ou tendu (0024 mains derriere le dos). Pas de vrai deshabillage. Cause : anim_scene.py/jacket_prop.py.
2. G - Patere (3 crochets) trop petite et haute ; Mila la depasse mal : echelle perso/decor incoherente.
3. G - Eclairage plat : mur gris-brun uni, tableau tres propre, applique sans vrai pool de lumiere sur le mur ; lampe eteinte/pas d'effet.
4. G - Cheveux en queue lisse "plastique" sur profil, tresse aliasee.
5. M - Plante a droite coupee, pot trop propre.
### S3b veste accrochee
1. B - 0034 : yeux BLANCS VIDES (globes oculaires sans iris/pupille) = plan creepy, visible plein cadre. Cause probable : etat des yeux/gaze (anim_gaze.py) ou material des yeux manquant a ce plan ; un seul frame suffit a ruiner TikTok.
2. B - 0006 : la veste est accrochee dans le vide a gauche de la patere (pas sur un crochet, pas de cintre), forme rigide plate, plus pres du mur que le crochet ; pas de pesanteur. Cause : jacket_prop.py (position/rotation fixes).
3. B - 0006 : main droite au niveau du front (doigts en V) devant le visage = geste incomprehensible ; ressemble a un salut.
4. G - Mila ne porte plus la veste mais garde le meme pull rouge : continuite vestimentaire ambigue (on ne voit jamais la veste quitter les epaules).
5. G - Pieds : bottes chevauchantes / un pied souleve sans appui credible (0006).
### S4 visage hero
1. G - Peau trop lisse/cire, pas de pores, SSS uniforme ; joues rose plat ; oreille couleur differente (trop rose) du visage.
2. G - Regard : pupille tres dilatee, iris vert acide tres sature ; regard fige hors-champ (0002/0030), pas de reflet cornee vivant ; yeux asymetriques en taille a 0016 (S5).
3. G - Sourire peu credible : bouche reste fermee/pincee, pas de plissement joue ni yeux qui sourient. Clignement unique (0016) ok mais paupiere = fine ligne noire.
4. G - Cheveux : meches fines claires en aureole (bruit), a droite meche pendante qui traverse le foulard ; cheveux sur oreille irreguliers. Aliasing visible sur frange.
5. G - Pull rouge : texture feutre fort contraste "poil" excessif, coutures noires parasites sur l'epaule gauche ; foulard marron plat avec bord effiloche non realiste.
6. M - Fond flou sans interet (rectangles beiges) : manque de bokeh chaud.
### S5 voix/levres
1. G - Visemes exageres/rigides ; dents du haut visibles en bloc blanc plat ; langue rouge flat (0030) ; bouche asymetrique grimace plutot que sourire.
2. G - Corrélation 0,77 seulement ; a 12 img/s la bouche saute entre formes.
3. G - Regard dirige vers Phil absent ; les pupilles divergent (0004 yeux legerement loucheurs).
4. M - Eclairage lateral plus sombre qu'en S4 : changement de key entre S4 et S5 (raccord).

## 2. Montage/rythme/son
1. G - 10 s pour 6 plans (S1 ~1.7 s, S2 ~2 s...) : plans trop courts pour lire la porte et la veste ; pas de plan d'ensemble de l'interieur du cafe (jamais on ne voit le comptoir/bar : le "cafe" n'est pas etabli) ; Phil absent.
2. G - 12 img/s doublees : tout saccade (marche, porte, levres), surtout visible sur les plans lents.
3. G - Rupture lumiere : rue froide bleu-violet -> interieur brun chaud sans transition (pas de lumiere de la porte sur Mila, pas d'ambiance sonore de porte/clochette). Verifier audio : voix ElevenLabs sur S5 seulement ; manque bruit de pas, pluie, porte, clochette, ambiance cafe (amb.wav present).
4. M - Cadrage 9:16 : Mila decentree sur S1 (centre x 0,56-0,72), perso coupe a droite sur S3a (x jusqu'a 1,58 selon qa).

## 3. A ne pas casser
- Atmosphere de la rue : enseigne neon CAFE, sol pave mouille avec reflets, lampadaires bokeh, boucle chaud/froid (S1).
- Porte S2 : ouverture lisible, vitre, poignee laiton, cadre bois, plan 0040 (visage/pull/bottes/cheveux de bonne qualite).
- Qualite S4 : oeil, cils, sourcil, freckles, hair strands, DOF ; c'est le meilleur plan.
- Decor S3 : tableau, applique, etagere et plante donnent de la chaleur.

## 4. Top 10 priorites (impact decroissant)
1. Corriger les yeux blancs (S3b 0034) et verifier TOUTES les frames de chaque plan (script : detecter frames ou les yeux sont sans iris) -- anim_gaze.py / material oeil. Mesure : 0 frame sans iris sur 240.
2. Refaire S3b/S3a : veste vraiment retiree (2-3 frames bras->epaule->crochet), veste pendue sur un crochet reel avec drape (cloth sim bakee), main sans geste parasite au front -- jacket_prop.py, anim_hands.py. Mesure : distance veste-crochet <5 mm, qa mains vertes.
3. A. RUE : supprimer l'objet brillant ; remplacer HDRI pixelise par fond reel (immeubles lointains + brume volumetrique) ; ajouter detail facade (briques bump, gouttieres, volets, affiches, rideaux) ; pluie visible (strias en contre-jour + anneaux), vapeur, 1-2 passants/voiture floues ; ajouter un key chaud sur Mila (rim lampadaire) -- build_night.py, lighting.py. Mesure : 6+ materiaux differents sur facade, luminance moyenne visage Mila >= 0,15 (aujourd'hui ~0,05).
4. S2 : montrer la main sur la poignee (cadrer de l'interieur ou lateral), contact paume-battant 0-8 mm sur 6+ frames ; eliminer carton beige et planche, ajouter paillasson ; reflets/gouttes sur vitre -- door_street.py, anim_hands.py (+ reporter les modifs .blend dans build_night.py).
5. B. DECOR CAFE : ajouter plan d'ensemble (comptoir bar zinc/bois, machine a cafe, tabourets, etageres bouteilles, tasses empilees, plantes suspendues, ardoise menu, ampoules filament cote Edison), desordre naturel (livres, tasses, journaux), lumiere chaude multi pool + volumetrie legere ; textures PBR Poly Haven bois/briques/carrelage -- cafe_decor.py, cafe_assets.py, cafe_materials.py, cafe_lighting.py. Mesure : >=15 objets distincts visibles par plan, 3+ sources chaudes visibles.
6. C. PERSONNAGE : peau (SSS radius par canal, micro-bump pores, variation de rougeur), reduire la saturation iris + reflets cornee, cheveux (clumping, supprimer meches parasites, rim light), pull (reduire poils, supprimer coutures noires) -- import_spring.py / lighting.py. Mesure : comparaison S4 avant/apres.
7. Sourire credible : bouche s'ouvre, plissement joues, paupieres basses, ratio sourire/pause -- anim_smile.py, face_speak.py. Eviter le pincement de S5.
8. E. FLUIDITE : rendre a 24 img/s reels au minimum sur S1/S2/S5 (ou motion blur + interpolation) ; lisser la marche (anim_walk.py cadence 100-140, pied planter) -- render_queue.py.
9. Raccord lumiere S1->S2->S3->S4->S5 : meme key/couleur, transition via la lumiere de la porte ; harmoniser S4/S5 -- lighting.py, cafe_lighting.py.
10. Montage : allonger S2/S3 (+0.5 s), ajouter plan large interieur + Phil, sons (pas, porte, clochette, pluie, ambiance) -- assemble_video.py, voice_mix.py.
