# MÉMOIRE DU PROJET (à lire en premier par tout agent ; à compléter à chaque itération)

Règle : à la fin de chaque itération, ajouter 3–8 lignes datées en bas (« Leçons »). Une leçon = erreur vue + règle qui l'évite. Ne rien supprimer ; marquer [OBSOLÈTE] si dépassé.

## A. Préférences de l'utilisateur
- Francophone ; vidéos TikTok verticales 9:16 ; ne répond pas la nuit → ne jamais bloquer sur une validation, décider avec défaut documenté.
- Aime : rue de nuit sous la pluie, ambiance bar cosy. Veut : cohérence avant tout (mains, objets, vêtements), son soigné, expressions du visage.
- Veut voir des images/vidéos régulièrement ; réponses courtes en français, sans jargon ; dire honnêtement les limites.
- Son PC (i5-10510U, UHD, 16 Go) n'accélère pas les rendus : le conteneur reste la machine de rendu.

## B. Machine et rendu
- Blender 5.3.1 en module bpy, Cycles CPU 4 cœurs, 15 Go ; UN rendu à la fois ; `render_queue.py` prend déjà `flock` par bloc : ne JAMAIS l'envelopper dans un `flock` externe (blocage vu).
- Coûts mesurés : 720x1280 ≈ 1 min/img ; hero 1080x1920 24 spp cheveux pleins ≈ 5 min/img (VmHWM 8 Go). Hero : blocs ≤ 3 images (watchdog 20 min).
- Redémarrage du conteneur tue les rendus : relancer le driver idempotent (`out/run_final9.sh`), effacer les `*.part`, lancer avec `(setsid nohup … < /dev/null &)`.
- Un seul build + un seul rendu pendant qu'un rendu final tourne ; agents en lecture seule sinon.
- Budget : toujours compter par plan (images × min/img) AVANT de promettre une durée ; le premier plan scénario 1 sous-estimait de 40 %.

## C. Rigs et animation (pièges déjà payés)
- Spring (Mila) : poses en coordonnées MONDE ; jamais `rotation_mode`, jamais bouger l'objet rig (os `master`) ; IK=0.0/FK=1.0 inversés ; animer `sole_ctrl_L/R` pour marcher.
- Yeux blancs = pupille à >70° de la tête : clamp ±26° (anim_gaze). Main qui « se retourne » : `hand_def_R` >45°.
- Saisie d'une tasse à pleine main : échec (doigts 20–42 mm dans la tasse) → ne pas montrer de prise ; poser la tasse sur le comptoir.
- Mains dans le corps : vérifier en mm ET sur image. Un chiffre OK ne prouve pas un geste lisible (S3a ressemblait à « pousse un mur »).
- Veste : ne jamais montrer la veste quitter les épaules en gros plan ; pendre sur patère à crochets, écharpe reste portée.
- Marche : cadence 98–125 pas/min à 24 img/s sur 0,4–0,6 m ; au-delà elle paraît pressée.

## D. Décor / lumière
- Un hook-up de mur = vérifier les coordonnées réelles (crochet patère dans le mur x=-3.6).
- Objets vus à travers une porte/fenêtre (EXT_window, EXT_facade) = masquer selon plan, par drapeau de plan, pas par nom de caméra.
- Flaques : adoucir (flaques miroir dures lues comme « objet brillant »).
- Défauts connus à corriger : tapis S0 trop grand/rayé, vitres trop sombres, Phil petit, sourire S5 = grimace, peau cireuse, mèches de cheveux.

## E. Son
- Tout synthétisé (numpy ; scipy absent ; ffmpeg OK ; pas de banques réseau). Cible −14 LUFS, TP ≤ −1 dBTP, voix ≥ 12 dB au-dessus du fond.
- Synchro labiale : corrélation mâchoire/enveloppe ≥ 0,7 ; à 12 img/s ça lit « parle vite » → 24 img/s sur les gros plans parlants si budget.
- La timeline sonore doit lire `anim_events.json` (vrais frames) ; constantes de repli = ±2 images.

## F. Méthode multi-agents (ce qui marche)
- Chaîne : architecte → critique (doit TROUVER des défauts sur images) → plan FINAL → ≤3 agents de production sur fichiers disjoints → QA sur images → coordinateur rend.
- Un agent = une liste de fichiers propres ; `git add <fichiers>` jamais `-A` ; rapport dans `agents/iter_N/reports/` ; journal partagé.
- Un plan est « prouvé » seulement après lecture d'une IMAGE ; « non vérifié » = échec.
- Limite de dépense API (429) a tué des agents : reprendre via SendMessage, ne pas relancer à zéro.
- Les agents de plan ne peuvent pas tester le rig : exiger une sonde réelle avant de bâtir sur une hypothèse.
- Le coordinateur doit répondre aux « Alors ? » par un état chiffré (images x/y, prochaine étape), pas du récit.

## G. Qualité TikTok (check final)
- Hook < 2 s ; plans courts ; contraste de cadrage ; pas de main/objet étrange ; raccords de vêtements ; axe des 180° ; crédits (Spring Rig CC-BY Blender Foundation, Phil CC-BY 4.0 modifié, Poly Haven CC0).

## H. Journal des leçons
- 2026-12 it.9 : rendu final lancé avant la fin des critiques DA/QA → risque de re-rendus ; prochain cycle : faire passer 2C (DA+QA) AVANT le rendu final, sur triptyques HQ de 1 image par plan.
- 2026-12 scénario 1 : plan initial non chiffré par plan ; toujours demander la critique budget avant de lancer.
- 2026-12 it.9 livrée (7,75 s, 1080x1920, −13,9 LUFS). Vu sur planche : S0 tapis encore grand/rayé et Phil petit ; S5 bouche ouverte avec langue (expression peu flatteuse) ; S3a geste « mains au mur » ; marche S1 ok. `check_audio` doit être lancé avec la durée du film (sinon faux ROUGE Q7/Q9/Q10 sur 10 s par défaut).
- 2026-12 it.9 retour utilisateur : « très déçue : pas fluide et ça bugue ». Cause : 12 img/s doublées (saccadé) + bugs visibles (fantôme S1, deux vestes, Phil gelé). Règles : (1) tout mouvement de personnage à 24 img/s natifs OU interpolation validée à l'œil ; (2) aucun plan livré sans critique sévère notée ≥ 8/10 sur images ; (3) la critique passe AVANT le rendu final ; (4) ne pas livrer en disant « c'est bien » : dire les défauts connus.
- 2026-12 it.11 (3C) : ne jamais copier un .blend dans un dossier de profondeur différente : les chemins `//` des textures cassent → rendu rose magenta. Construire avec `build_night --shot X` (ou `--save` dans un dossier de même profondeur que `shots`).
- 2026-12 it.11 (3C) : Phil reste cartoon (tête ovoïde large, yeux = ovales blancs sans pupille, nez rose) : à refaire proprement avant le scénario 1 (parlant en gros plan).
- 2026-12 it.11 (3B' 2e passe) : les controles de main/coude du rig sont en MONDE : si on tourne `master` apres coup (tour de buste statique), il faut re-cler ces controles dans le repere du corps sinon bras tendu derriere. Gros plans : point de fixation commun >= 2,5 m + clamp yeux 20 deg evite le strabisme. Une image d'un plan peut tomber sur un clignement : verifier 2 frames.
- 2026-12 it.11 (3A') : « disque gris flou » dans la rue = verifier par rendu avec/sans l'objet suspect (le ray_cast Python compte les objets masques au rendu). Les spheres de halo emissives defocalisees lisent comme des soucoupes : preferer lanterne emissive seule. Une tache lumineuse vue dans une vitre peut etre le reflet d'une lumiere interieure.
- 2026-12 it.11 (3C') : (1) les cles anim_* sont CONSTANT sur les paires : un plan step=1 donne des doublons tant que build_night._smooth_keys n'est pas applique (mesurer diff images consecutives > 0,5). (2) assemble_video traitait mal step=1 (impaires -> paire voisine) : corrige. (3) cheveux de Phil : emetteur sans armature (script .blend desactive) -> parent a l'os FK-Head, sinon ils flottent des que le corps bouge/change d'echelle. (4) Yeux Phil : l'iris est cache si le regard est tres excentre par rapport a la tete : faire porter le regard par la tete (head_strength ~0,9) et regarder l'axe avant de la tete.
- 2026-12 it.11 (4A) : materiau interieur de bouche = langue + cavite (un seul materiau) : le multiplier par un rouge tres sombre cache la langue. render_queue --frames-list ne rend que les frames dans la plage : preferer --frames f:f. Ne jamais pkill render_queue (tue les rendus des autres). Jupon blanc S1 : ce n'est ni pull, ni pantalon, ni fourrure de bottes (sondes par rendu) ; liseré bleu S4 = lumiere LR_rim.
- 2026-12 scénario « La tasse » : un gag en chaîne doit avoir UN SEUL hasard (le dénouement) ; un déclencheur arbitraire (téléphone qui vibre) = second hasard → le remplacer par une cause humaine (couvercle coincé, sourire de l'autre). Vérifier l'atteignabilité physique (portée des bras, distances en cm) et que l'éponge peut atteindre la cible. Exigence utilisateur : ≥ 2 allers-retours, une gaffe de chaque personnage par aller-retour, causes visibles.
- 2026-12 : un plan à 24 img/s natifs sur 20 s = 480 images = ~7 h : toujours chiffrer ; viser 12 img/s interpolés + maintiens, 24 natifs seulement pour les gestes rapides (vol du pot).
- 2026-12 « La tasse » (agent T) : repère (x droite, y vers caméra, z haut) du plan est main gauche → centraliser une conversion unique (`tasse_set.W(p) = (x,-y,z)`) et vérifier par image qu'ELLE est à gauche. Ne jamais calculer `matrix_parent_inverse` avant `view_layer.update()` (pieds de table qui flottent). Une clé LINEAR par image = positions exactes + état JSON fiable.
- RÈGLE ABSOLUE (utilisateur, 2026-12) : format VERTICAL 9:16 partout (720x1280 ou 1080x1920). Tout script de rendu/assemblage doit asserter le ratio et finir par un ffprobe qui échoue si ce n'est pas 9:16. Composition lisible en vertical (sujets centrés, marges TikTok).
- 2026-12 (utilisateur) : le clay doit rester COHÉRENT avec les images demandées au modèle vidéo-vers-vidéo : mêmes silhouettes (cheveux, vêtements, anse de tasse en volumes simples), une couleur plate fixe par élément avec légende, prompts par plan, image de référence de Mila/Phil, test d'IoU de silhouette ≥ 0,9. Le v2v dérive : prévoir force de dénoise faible, image de référence, images clés.
- 2026-12 (utilisateur) : l'agent vidéo-vers-vidéo SUIT le timing de la vidéo clay ; le son se cale ensuite dessus → la vidéo clay est le montage final en timing (24 img/s natifs, durées exactes), une seule source de vérité des instants (`timeline.json`, `decoupage.csv`), clips par plan à durée exacte, variante avec timecode, test des événements ±2 images.
- 2026-12 (agent D) : un fond vu par-dessus une balustrade plus basse que l'œil n'est visible qu'à grande distance : calculer l'angle de rayon avant de modeler la vallée ; clip_end 20 m coupe un fond lointain (compresser la profondeur ou monter à 60 m) ; corps de serpent = courbe + Hook par empty + une clé LINEAR/image avec résolution par bissection → longueur constante ; vérifier qu'un personnage secondaire est dans le cadre de chaque plan où il agit.
- 2026-12 (agent S) : Workbench/Eevee peuvent planter sans libEGL : `apt` a installé libegl1, libegl-mesa0, libgl1-mesa-dri, libgbm1 dans le conteneur (à refaire si le conteneur est recréé). Les vrais rigs en clay : cheveux/pull plus volumineux que les volumes clay → IoU 0,86 (<0,9) ; construction de la chorégraphie > 15 min (cloth des cheveux) → bâtir une base `tasse_base.blend` une seule fois. Timeline.json est la source unique ; vérifier TABLE_Z (plateau 0,70 vs 0,74 de P).
- 2026-12 (agent P) : portée bras d'ELLE vers D à 113 % (hors portée) et pénétration doigts/tasse 26 mm pendant la glissade → décaler la tasse le long de la main (+2,5 cm) et rapprocher ELLE ; l'axe écran (T : ELLE à gauche ; P : x +0,32 à gauche) doit être tranché par UNE conversion commune (tasse_times.py/tasse_set.W) ; un build avec palmiers prend ~16 min (30 appels place_palm) → mettre le décor en cache dans une base .blend ; les changements de consigne en cours de route font exploser les durées d'agent : figer le plan avant de lancer la production.

- [it.13] Film "La tasse" clay : 456 img 720x1280 en ~65 min quand le rendu Mila est mis en pause (kill -STOP/-CONT sur run_final11 + render_queue). Partager le CPU = x3 plus lent. Quand l'utilisateur dit "tasse en priorité" : SIGSTOP l'autre rendu. Défauts livrés : torchon sans main (piste ignorée), visage LUI 3,33 s, IoU 0,73 sur P5/P8 (chignon Phil, fourrure Mila), P7 tête coupée.

- [it.12 B1] Version boites : bake par `COPY_TRANSFORMS` sur os evalues (`rig.evaluated_get(dg)`) = zero derive de timing (mesure 0,000 m). Boite par segment = AABB dans le repere de l'os, sommets habilles assignes au segment le plus proche (ALLOW par mesh) ; Phil (ventre geant) avale ses bras : donner un biais de rayon et une couleur distincte aux bras. `apply_clay` rend visibles les collections des volumes de cheveux (SHOW_FOR_CLAY) : masquer la collection des sources APRES apply_clay. Un script ajoute apres le bloc `if __name__` n'est pas defini a l'appel. Rendu boites Workbench 720x1280 : 456 images en 571 s (~1,25 s/img) quand les meshes detailles sont hors viewport.

- [it.12 B2] Boites v2 : (1) pour les membres, une boite ORIENTEE par axe d'os (A->B + section fixe) est bien plus lisible qu'une AABB de sommets ; pour le ventre de Phil, reduire l'epaisseur (x0,5) sinon il avale les bras. (2) Eevee depth : 8 ech. = 5,4 s/img ; 2 ech. + ombres/raytracing coupes = ~1,8 s/img. (3) Convention timing : debut de mouvement = DERNIERE image au repos, arret = derniere image en mouvement, sinon +1 systematique. (4) IoU vs clay : classer par couleur la plus proche echoue (cavite, feuillage) : utiliser la couche `mask` exacte du clay ; certains masques d'essai sont en 360x640. (5) Palette a DeltaE>=25 : recherche aleatoire seedee sur HSV (40 couleurs en ~2000 pas).
