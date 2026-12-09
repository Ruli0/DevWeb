# CRITIQUE it.6 (Phil barista) - ce que l'architecte NE doit PAS demander

Vu : probe `wide_phil_tpose.png`, iter_5d wide/face/cup, `candidates/phil.png`. Faits relus dans `cafe_layout.py` (COUNTER_TOP=1.02 ; toutes les hauteurs du bar en derivent : tasse, soucoupe, expresso, anchors).

## 1. Mise en scene (Mila tete/yeux vers +X, Phil a -90 deg)
- Credible SI le plan large le montre de profil/3-4 et le comptoir perpendiculaire a la camera (c'est le cas : comptoir x 1,9-2,55, file en profondeur Y). Mila de face camera qui tourne la tete vers sa gauche (ecran droit) pour parler a un serveur sur le cote = geste naturel. MAIS dans le probe Phil n'est qu'une tete+epaule coupee au bord droit du cadre (x~570/640), sans mains visibles : le plan wide actuel ne montre pas "un serveur qui s'active". Il faut recadrer (camera decalee de +0,5 a +0,8 m en X, ou focale plus longue) ; ne PAS deplacer/tourner Mila (mesure : le rig se deforme).
- Ne pas demander : "Phil de face regardant -Y". Mila le regarderait alors en regardant la camera (pas de contact visuel) ; c'est la contradiction deja actee.
- Piege : yaw de tete de Mila ~90 deg depuis son axe : le plan visage actuel (iter_5d face) est deja un 3/4 les yeux vers l'ecran-gauche. Demander yeux + tete <= 45 deg et cadrer le visage en 3/4 ; regard "plein profil" = cou/ecaillage non teste. Valider par UN rendu de face avant tout le reste.
- Alternative sure si ca echoue : garder Phil a -90 mais deplacer CAMERA et comptoir (cote gauche impossible : porte), pas Mila.
- Piege geometrique : la zone derriere le comptoir (x>2,55, y proche de 0,6-1,5) est VISIBLE par le bout ouvert du comptoir depuis la camera (rayon camera->(3,0.6) passe devant l'extremite). Une estrade y serait vue ; le mur droit (X1) aussi.

## 2. Echelle
- Mesure DIRECTION : epaule Phil z=1,02 = comptoir 1,02. Rehausser Phil (estrade 0,12) porte le ratio a 1,26 : Phil ecrase Mila (deja 1,37 m pour un personnage de 16-24 ans) et ajoute un objet visible. A l'inverse ABAISSER Phil est faux : epaule < comptoir.
- Meilleure solution : **abaisser le comptoir a COUNTER_TOP=0,92** (valeur bar realiste), Phil au sol (z=0), ratio 1,17 conserve, epaule 1,02 = +0,10 > comptoir, tasse plus atteignable par Mila (1,37 m). Un seul changement de constante ; verifier par re-mesure que l'etagere/lampe/expresso suivent (ils derivent de COUNTER_TOP). Estrade seulement en repli. Comptoir 1,10 = pire pour Mila.
- Ne pas mettre Phil a l'echelle (<1) : particules de cheveux.

## 3. Habillage
- Union Jack : se remplace en pointant `Image Texture.002/.003` vers images generees ; le risque est la cle de couleurs (t-shirt bleu/rouge/jaune). Repli robuste = materiau coton neuf. Verifier qu'aucun nœud ne reference `phil_shirt_logo*`.
- Tablier : copie du shirt avec poids = faisable mais poke-through probable (corps 0,646 m de profondeur, ventre prominent, modificateurs sur le shirt). A COUPER en premier : recolorer le t-shirt (bavette peinte) = 0 geometrie. Derriere un comptoir a 0,92 le ventre est cache : le tablier se voit surtout au buste.
- Chaussures : pieds caches par le comptoir ; ne rien faire. Les shorts jeans + tongs arc-en-ciel ne se verront pas ; ne pas les demander.

## 4. Licence
- Phil = CC-BY 4.0 Blender Studio ; 8 textures embarquees, aucune texture tierce (fabrics/grunge/HDRI absents) : OK. A faire : `credits.txt` actuel ne contient que Spring et Poly Haven ; ajouter « Phil - Sprite Fright, Blender Studio | studio.blender.org | CC-BY 4.0 » + mention « modifie » (t-shirt, tablier). Ne pas oublier dans la video (generique) et le .glb.

## 5. RAM / temps
- Mesures iter_5d : wide 42 s/4,5 Go, face 61 s/6,2 Go (Spring seul, 1280x720, 16 spp). Probe Phil T-pose 640x360 : +11 s, 5,25 Go. Estimation 7 Go avec Phil visible (cheveux half) : VmHWM <= 10 Go realiste (15 Go dispo, 4 coeurs), mais NON mesure avec Phil pose + cheveux full : mesurer sur cup avant de promettre. Phil `hide_render=True` sur face (gain ~0,8 Go).
- Ne pas demander wide a 1080p ni plus de 16 spp pendant l'iteration.

## 6. Couper pour UNE iteration / ordre sur
1. Couper : agent E (expresso), chaussures, tablier geometrique (->bavette peinte), visage anime de Phil, doigts refermes, estrade (->comptoir 0,92).
2. Ordre : (a) import_phil + credits + t-shirt neutre ; (b) COUNTER_TOP 0,92 + deplacement MILA_SPOT/X1/table_cup ; (c) pose barista_idle (mains sur comptoir) + look_at ; (d) rendu wide recadre, Read ; (e) face (Phil cache) ; (f) cup ; (g) check_phil. Un rendu a la fois sous flock. Non negociable : pas d'Union Jack, credits, Phil sans intersection comptoir, VmHWM <= 10 Go.
