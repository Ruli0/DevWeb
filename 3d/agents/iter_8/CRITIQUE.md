# CRITIQUE it.8-10 (sans rendu) - verdict point par point

Légende : OK / A CORRIGER / BLOQUANT. Les corrections sont reprises dans FINAL.md.

## 1. Faisabilité 8 h, 4 cœurs, sans GPU, un rendu à la fois - A CORRIGER (plan trop gros)
- Le tableau §3 totalise 300 min, puis annonce « cible 12-13 s » sans refaire le tableau. Les chiffres min/image (1,2-3,0) sont des HYPOTHÈSES non mesurées ; le contrat dit « ~21 s fixes par image » (chargement .blend 426 Mo + particules) : un Blender par image est interdit, il faut un process par bloc d'images.
- La fenêtre de rendu réelle est plus courte que 225 min : le rendu ne peut pas commencer à H3h30 (voir §2), les tests des agents (Blender 3-4 Go chacun) volent des cœurs, et la dernière heure est gelée. Fenêtre honnête : H4h -> H7h = 180 min, dont ~25 % perdus à la contention => ~135 min utiles.
- Correction : (a) MESURER d'abord (lot 0) ; (b) durée du film déduite par une formule : N_images = (135 min) / coût moyen ; (c) cible de départ 10 s (~120 images uniques) et non 15 s ; (d) film « v0 brouillon » complet livré dès ~H5h30 pour ne jamais arriver au matin sans vidéo.

## 2. Dépendances entre agents - BLOQUANT
- Le plan S4 (hero, sourire) est déclaré « statique, rendu dès H3h30 » alors que le sourire/regard (agents 4, 6) n'existent qu'en it.9 : incohérent. Et rendre avant le gel du décor/éclairage (agent 1) = rendre deux fois.
- L'agent 5 (chorégraphie) dépend de 2, 3, 4, 7 (4 agents) : c'est le chemin critique, il est placé comme les autres. L'agent 7 (mains) dépend de `anim_cup` ; l'agent 8 (QA) dépend de tout.
- Correction : gel décor + éclairage à la fin du lot 1 (aucun changement de lumière ensuite) ; hero rendu seulement après validation sourire (1 image test) ; ordre en lots (FINAL.md) : outillage/mesures -> briques indépendantes -> chorégraphie + assemblage + QA -> rendu continu. L'architecte « agent A » (`build_night.py`) n'existe pas à l'exécution : assigner `build_night.py` à un vrai agent (lot 2).

## 3. Conflits de fichiers - A CORRIGER
- Le CONTRACT dit « un agent = un fichier » ; la direction donne 2 fichiers à plusieurs agents et fait modifier `cafe_lighting.py` (propriétaire précédent) par l'agent 1 : OK si cession explicite écrite dans le prompt, sinon conflit.
- `anim_speak.py` (agent 6) et `anim_gaze.py` (agent 4) écrivent tous deux les clés de `look` : conflit de données dans l'action. Correction : `anim_gaze` est seul propriétaire de `look` ; `anim_speak.build_speech` reçoit `animate_look=False` (demande à l'agent 6) ; ordre d'appel imposé dans `build_night` : walk -> speak(bouche/sourcils) -> smile -> gaze (en dernier, écrase look uniquement).
- `anim_hands` « recalcule la prise de `anim_cup` sans l'éditer » : fragile. Correction : l'agent mains est propriétaire de `anim_cup.py` (cession), pas de contournement.
- Git : plusieurs agents commitent en parallèle sur la même branche -> `index.lock`, rebase refusé. Correction : chaque agent fait `git add <ses fichiers explicites>` puis `git commit <mêmes fichiers> -m ...` puis `git pull --rebase origin claude/busy-newton-adcoav && git push` avec 3 essais ; jamais `git add -A`. `out/` est gitignoré : les MP4/PNG ne sont PAS poussés (le coordinateur copie `out/final/` ; sauf petites planches si on veut les voir).
- QA : « contact-sheets 6x4 frames par plan » = 24 rendus x ~8-20 s : viole la règle « 3 images max par agent ». Correction : planches par un rendu en 1 process Blender lancé par le coordinateur (queue), pas par l'agent QA ; l'agent QA ne fait que des mesures numériques.

## 4. Budget rendu - A CORRIGER
- Volumétrie (`volume_scatter`) sur tout le monde : en Cycles CPU c'est un multiplicateur x1,5-3 du coût. Correction : volume uniquement dans une boîte/cône autour de la vitrine et du lampadaire (domain cube), ou fausses « god rays » par cartes émissives ; décision après mesure (lot 0 mesure volume ON/OFF).
- Rue mouillée réfléchissante + lampadaire + vitrine chaude = fireflies à 16 spp : activer OpenImageDenoise, `sample_clamp_indirect` 3-5, caustiques off, rugosité >= 0,15 sur la chaussée. Budget lumières : <= 8 sources émissives par plan.
- Particules (62 % du coût) : `set_particle_lod` par plan ; S1 (rue, Mila loin) cheveux `half` ; le hero seul en `full`.
- Plusieurs rendus 1080p « 24 spp, 3 min » : un seul plan 1080p, 18 images max (60 min). Le hero de 36 images (108 min) est irréaliste -> 18-24 images.
- Contention : rendu final `-t 3` (threads=3), tests des agents `-t 1` et `nice -n 10` ; RAM : rendu <= 7 Go + au plus 2 Blender de test (3-4 Go) = ~14 Go : trop juste. Règle : pendant un rendu final, UN seul Blender de test à la fois (flock `/tmp/test.lock`).

## 5. Veste-prop - A CORRIGER (le principe est bon)
- « Veste évaluée figée » : OK techniquement (`evaluated_get(depsgraph).to_mesh()`), mais le mesh évalué dépend de la pose du rig à ce frame ; une veste figée « bras le long du corps » avec manches étirées pendra mal sur un portemanteau (manches raides, forme de corps). Le squash Z 5-8 % ne suffit pas à masquer. Correction : prop vue de pas trop près, accrochée par le col (patère/crochet ; pas de cintre), cadrée en second plan ou en plan moyen ; contrôle visuel obligatoire 1 rendu 360x640 par l'agent.
- L'écharpe : la cacher sur la coupe crée un second « pop » (écharpe + prop). Correction : GARDER l'écharpe portée (objet séparé, mais cages distinctes : vérifier qu'elle ne traverse pas le pull une fois la veste retirée = 1 rendu). Seule la veste + stitches + leurs 2 systèmes de particules passent en `hide_render`. Moins de pops, moins de prop.
- Pop de visibilité : interdit sauf sur coupe ; or le geste « enlever » vu en continu est irréalisable proprement. Correction : S3 en DEUX plans séparés par une coupe franche : (S3a) Mila arrive au portemanteau, dos/3/4 arrière, mains qui montent vers les épaules - fin de plan sur le mouvement ; (S3b) plan suivant, Mila déjà sans veste (pull rouge), prop pendue au crochet, la main relâche/s'éloigne du col. La veste n'est jamais visible quittant les épaules : c'est une ellipse de montage classique, zéro risque de pénétration.
- Particules du mesh évalué : `jacket_particle_ends` coûte cher ; prop SANS particules (bump/roughness du matériau suffit à distance).
- Vérifier (1 rendu 640x360) que le pull est complet sans veste (épaules, dos, manches) avant tout le reste : si trou -> repli « écharpe seule » ou « veste portée, pas de geste ».

## 6. Porte - A CORRIGER
- Prise de poignée à 5 doigts avec pénétration <= 3 mm : l'échelle Y de `hand_close` est un unique degré de liberté, aucune prise de doigts mesurée n'existe ; seuil 3 mm sans moyen de mesure fiable (BVH sur mesh Spring déformé = lourd).
- Correction : NE PAS saisir la poignée. Geste : paume ouverte à plat sur la plaque/le battant (« poussée »), doigts fermés légèrement en `open` ; la poignée est décorative, vue de l'extérieur on ne montre pas la main sur la poignée mais sur le bois. Critère : distance paume-surface 0-8 mm (contact visuel sans pénétration) ; l'intérieur de la paume n'a pas besoin de BVH, seulement la distance paume -> plan du battant (mesure analytique).
- Porte : battant en plan simple (boîte biseautée + vitre + poignée barre) avec pivot sur un gond ; ouvrir vers l'INTÉRIEUR (poussée), 0 -> 70 deg en 24 images. Le corps de Mila ne doit pas traverser le battant : la trajectoire passe dans l'encadrement avec marge >= 12 cm de chaque côté (largeur épaules ~0,35 m, porte >= 0,8 m).
- Repli intégré : porte déjà entrouverte en début de S2 (plus de problème de contact initial).

## 7. Extérieur - A CORRIGER
- Le café existe comme intérieur (`cafe_layout`) : l'extérieur doit être construit AU-DELÀ du mur Y1, vu en plan d'entrée ET par la vitrine ; deux caméras différentes mais une scène unique : coût mémoire/lumière doublé. Correction : un seul `build_exterior` simple (sol trottoir + chaussée + 1 façade d'en face plate et floue + lampadaire + 3-4 bokeh sphères émissives) ; pas de 3D d'immeubles ; textures Poly Haven déjà téléchargées uniquement (aucun téléchargement après H3h, comme prévu) ; le monde HDRI `pond_bridge_night` sert de ciel et de reflets.
- Marche dehors : Mila sur trottoir : plan de sol plat suffisant ; `master` doit respecter le yaw (+90 = +X) ; l'extérieur est du côté -Y (à valider sur layout) : l'agent doit imprimer l'orientation avant de construire.

## 8. Qualité 1080p - A CORRIGER
- Un seul plan 1080p : OK. Mais « démontrer ce que Blender sait faire » = DOF, bokeh, reflets, lueurs : tout cela sur le hero seulement, donc le décor (agent 1) doit livrer un preset `hero` (DOF f/2, focus sur l'œil, bokeh lampes) au lieu de décorer tout le café à la même finition.
- 24 spp + denoise OIDN suffisent ; plus de spp = coût sans gain. Cheveux `full` seulement ici. Prévoir 1 image test avant de lancer le lot (3-4 min).
- Mission littérale « 1920x1080 » vs. §9 ci-dessous (9:16) : voir point suivant.

## 9. Recadrage 9:16 - BLOQUANT (erreur d'analyse)
- Recadrer un 1280x720 en 9:16 donne 405x720 puis upscale x2,7 vers 1080x1920 : flou visible, et c'est exactement ce que le plan « cohérence/qualité » veut éviter. Même le 1080p cadré donne 607x1080 (x1,8).
- Erreur de la direction : « ne jamais rendre en 9:16 natif (budget) ». 720x1280 = 921 600 px = 1280x720 ; 1080x1920 = 1920x1080. Le coût de rendu est IDENTIQUE. Un plan vertical convient d'ailleurs à un personnage debout (porte, portemanteau, visage).
- Correction : rendre NATIVEMENT en 9:16 (720x1280 standard ; 1080x1920 pour le hero), master = TikTok. Plus d'export 16:9 (aucun budget). Pour la demande « 1920x1080 » : le hero fait 1080x1920 (même résolution) + UNE image fixe 1920x1080 de démonstration (le keyframe du hero, ~3 min) livrée à part. Mentionner dans MORNING.md.
- Conséquence : les caméras `cafe_lighting` actuelles sont 16:9 ; l'agent décor/caméras redéfinit toutes les caméras avec `resolution_x < y` et vérifie le cadrage (personnage dans le tiers central, tête non coupée).

## 10. Marche et cadence - A CORRIGER (contradictions)
- Critère « 100-120 pas/min ET vitesse <= 0,7 m/s » avec pas <= 0,26 m (limite IK) : à 110 pas/min, v = 0,26x110/60 = 0,48 m/s. Un trajet de 3,2 m dure 6,7 s : incompatible avec S1 = 3 s. Correction : S1 = 2,2 m maximum en 4 s à 0,52 m/s environ, OU l'agent marche essaie pas 0,30 m (crouch 6 cm) ; critère retenu : cadence 100-125 pas/min, vitesse <= 0,65 m/s ; plans coupés pour que la marche visible soit <= 2 m ; Mila peut déjà marcher à l'entrée du plan (pas de démarrage).
- Contradiction de la direction : It.9 veut « talon-pointe » ; les pièges disent « pied plat, roulis <= 12 deg via `sole_ctrl` ». Retenu : roulis <= 8 deg sur `sole_ctrl`, seulement si le glissement reste <= 1 mm/frame ; sinon pied plat.
- Fluidité « on twos » : 12 images uniques/s sur une marche peut sembler saccadé alors que la demande est « plus fluide ». Correction : garder twos (budget), mais tester `ffmpeg minterpolate` en lot 0/2 sur un brouillon 360x640 ; si pas d'artefact visible, l'appliquer au seul plan S1 ; sinon on garde twos (déjà jugé « pas mal »).
- `build_walk` ~90 s : acceptable une fois par plan ; la queue doit sérialiser l'animation dans un `.blend` préparé (`save_as_mainfile` de la scène animée par plan) pour que chaque bloc de rendu n'appelle que `frame_set`. Sinon 90 s x blocs = coût caché.

## 11. Yeux / tête / sourire - OK avec réserves
- Critères mesurables bons. Réserve : saccades sur frames paires, clignements 12-20/min sur un film de 10 s = 2-3 clignements, donc ne pas surcharger ; 1 clignement obligatoire dans le hero.
- Regard : recalibrage du biais `GAZE_BIAS` mesuré par angle oeil-cible < 3 deg : OK ; si impossible, repli du tableau (look fixe vers la caméra).
- Sourire : intensité <= 0,35 est le bon repli ; commencer par le micro-sourire fermé (dents inférieures non fiables). Valider sur 1 image 360x640.

## 12. Mains / tasse - A CORRIGER
- La « prise par l'anse » n'a pas de solution outillée (un seul DOF de fermeture, anse à 100 deg). Correction : prise PLEINE MAIN (cup_full), tasse tenue de profil, doigts couverts par la tasse ; plan jamais serré sur les doigts ; tasse déjà en main au début de S5 (supprime le temps de mise en prise, économise ~30 images). `anim_cup.build_cup_grasp` n'est utilisé que si l'agent le valide visuellement.
- S5 est le plan le plus risqué pour un gain faible : priorité la plus basse (premier sacrifié).

## 13. Plan de repli - A CORRIGER (sacrifices mal ordonnés)
- La direction sacrifie « durée de S1 » puis spp : mais S1 (marche/entrée) est exigé par la mission. Nouvel ordre de sacrifice : S5 (café) -> durée S2 (fusion S1+S2 en un plan) -> spp 16 -> 12 -> durée S3b -> `on threes` S1. Jamais : hero, S3 en deux plans, porte, extérieur.
- Chaque repli doit avoir un critère numérique de bascule (voir FINAL.md : checkpoints H3h, H4h30, H5h30, H6h30).

## 14. Risque de limite de dépense API - A CORRIGER
- 9 agents + architecte avec itérations multiples : trop. Correction : max 3 agents simultanés (lots), chaque agent ≤ 1 cycle (pas de relance « pour polir »), prompt court, rapport ≤ 25 lignes, pas de lecture de fichiers énormes (`spring.blend` interdit à lire hors bpy), pas de boucle de rendu par les agents. Rendus longs lancés par le coordinateur (`nohup`, pas d'agent qui attend/poll). Total prévu : 8 agents de construction + 2 de correction possibles, jamais plus de 3 en même temps. Si une erreur 429/limite apparaît : pause, relancer 1 seul agent à la fois, couper S5 puis S1.

## 15. Autres trous
- Pas de « film v0 brouillon » : ajouté (H5h30).
- Pas de point d'intégration avant la fin : `build_night.py` testé seulement à H2h40 ; ajouter smoke test (frames 0 et milieu) à chaque lot.
- `assemble_video.py` : crossfade interdit autour de la veste (OK) mais aussi autour de la coupe S3a/S3b : coupe franche (cut) partout sauf éventuellement S1->S2.
- Audio : piste silencieuse, API `envelope_from_wav` déjà prête ; ne pas dépenser un agent dessus.
- Critères « 0 pic > 3 sigma » : acceptable ; garder.
