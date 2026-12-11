# PLAN iter.12 — « La tasse » v3 : DEUX allers-retours, 20 s, 9:16, muet (architecte, lecture seule, rien rendu)
Lu : MEMOIRE.md, s2_la_tasse_en_chaine.md (v2), CRITIQUE_3.md, build_night/anim_scene/anim_hands/anim_cup/anim_walk/phil_*/cafe_*/sound_*. Aucune sonde rig faite (rendu en cours) : tout chiffre « sonde » = À MESURER (porte Q0).
Noms : ELLE = Mila (Spring, 1,37 m), LUI = Phil. Gaffe = geste fautif des personnages ; « hasard » = 1 seul (dénouement).

## 1. Chaîne de gaffes révisée (cause visible -> gaffe -> conséquence -> suivante)
| # | Cause visible (>= 1 s) | Gaffe de qui | Conséquence visible | Alimente |
|---|---|---|---|---|
| A0 | Amorces (0-2 s) : tasse en zone D (x+12), pot ouvert levé par LUI, éponge à plat côté ELLE, téléphone à x+55, miette sous la tasse | - | Le spectateur apprend « où verser » = D | F0 |
| F0 | Miette + auréole sous la tasse | **ELLE** : soulève la tasse, essuie, la repose en C (x-25), sans prévenir | Tasse hors zone, vue en plan large AVANT qu'il regarde ailleurs | H1 |
| H1 | Le téléphone vibre (son+lueur) ; la tasse est en C | **LUI** : tourne la tête vers le téléphone et verse « à l'aveugle » en D | Tas de poudre sur la table propre (lisible en 1 s) | F1 |
| F1 | ELLE entend le bruit, voit le tas et le pot encore penché | **ELLE** : « répare » d'un grand coup d'éponge MOUILLÉE vers le bord côté LUI | Poudre + eau = éclaboussure pâteuse sur le pull de LUI, nuage sur son visage | H2 |
| H2 | Poudre dans son nez / sur son pull (gros plan) | **LUI** : éternue SANS poser le pot (pot ouvert tenu en main) : bras qui part, jet de poudre sur ELLE, pot lâché sur la table | Visage/cheveux d'ELLE poudrés, yeux fermés ; pot couché roule lentement vers la gauche | F2 |
| F2 | ELLE aveugle (yeux serrés) ; éponge en main ; elle tâtonne vers la table | **ELLE** : frappe le pot du dos de la main en cherchant la tasse/serviette -> il roule plus vite vers C | Pot lancé vers la tasse (C, posée par F0) | Hasard |
| HZ | Pot roule vers C (cause : F0 + F2, montrée) | **HASARD UNIQUE** : le pot bascule du bord et tombe dans la tasse, sans la renverser | Poudre dans la tasse = but atteint par accident | fin |
| A9 | Ils se regardent, poudrés | - | Rire ; ELLE recale la tasse en D, LUI reprend le pot (début identique = boucle) | - |
Alternance respectée : F0 -> H1 -> F1 -> H2 -> F2 (aller-retour 1 = H1+F1 ; aller-retour 2 = H2+F2 ; F0 = amorce comptée en plus). Chaque flèche = cause montrée au plan précédent. Ironie : plan 3 montre C avant que LUI regarde ailleurs (plan 4).

## 2. Table vue de dessus (cm). Repère : x droite caméra, y vers la caméra (+y = côté caméra). Table 120 x 70, centre (0,0), plateau z=0,70 m (à ajuster à Mila : cible plateau = ceinture d'ELLE, sonde)
Personnages côte à côte au bord NORD (y=-48), face au plateau, caméra principale au SUD (y=+160, z 1,25 m, 3/4 légèrement à droite). Axe des 180 : droite caméra = PHIL ; ne jamais passer au nord.
Objets : tasse O 8 cm diam, pot P 7 cm diam / 11 cm h, éponge S 10x6, téléphone T 7x15, miette m. Zones : D (visée) x+12 ; C (hors zone) x-25.
| Temps clé (frame) | ELLE (pieds ; yaw) | LUI (pieds ; yaw) | Tasse | Pot | Éponge | Autre |
|---|---|---|---|---|---|---|
| 0 (A0) | (-40,-55) face sud | (+45,-55) face sud | (+12,-5) D | main D de LUI, à (+12,-5) h 30 au-dessus | (-48,-15) | T (+55,+10), m sous tasse |
| 54 (F0 : levée) | (-40,-55) buste pivot vers D | idem, regarde ELLE puis tasse | en main d'ELLE, de D vers (-6,-2) à h +6 | idem | pose (-48,-15) | m (+12,-5) bien visible |
| 84 (F0 : posée) | idem | idem | (-25,-5) C | idem | (-48,-15) | T vibre à f90 |
| 114 (H1 : regard) | idem | tête yaw +50 vers T ; reste (+45,-55) | C | incliné au-dessus de D | idem | lueur T |
| 168 (H1 fin) | idem | idem | C | pot incliné, main (+12,-5) h 18 | idem | tas P1 (+12,+2) 6 cm diam |
| 198 (F1) | (-40,-55), bras D tendu | idem, tête revient | C | (+12,-5) tenu | main D d'ELLE, de (-48,-15) à (+30,+2) | trace pâteuse |
| 252 (F1 fin) | idem | idem, poudre sur pull | C | tenu | (+34,+4) en main | nuage visage LUI |
| 290 (H2) | idem, recule 3 | éternue : pivot yaw -35, bras D part vers -x | C | main puis lâché (+3,-12) | (+34,+4) | jet sur ELLE |
| 330 | (-40,-55) yeux fermés | idem, honteux | C | couché, roule de (+3,-12) vers -x | main d'ELLE | - |
| 372 (F2) | main G tâtonne vers (-8,-10) | idem | C | frappé à (-8,-10), vitesse 20 cm/s | main D | - |
| 414 (HZ) | idem | idem | C | tombe à (-25,-5) dans la tasse | - | - |
| 480 | (-40,-55) | (+45,-55) | recalée D (+12,-5) | repris en main | (-48,-15) | = f0 (boucle) |
Le pot roule le long de y=-8 vers -x ; bord de table N = y -35 ; la tasse est à 3 cm du trajet (collision cinématique, pas de physique : trajectoire gardée à la main, vitesse Bézier).

## 3. Découpage (11 plans, 480 images, 24 img/s = 20,0 s ; 720x1280 puis hero 1080x1920 si portes OK)
| P | Images (début-fin) | Durée | Caméra / cadrage | Ce qui bouge |
|---|---|---|---|---|
| 1 | 0-30 | 1,25 s | Large 3/4 (hook : pot levé au-dessus de la tasse D) | LUI sourire sûr ; ELLE essuie loin ; vapeur |
| 2 | 30-84 | 2,25 s | Gros plan table (cadre sur tasse+miette, mains seules) | main d'ELLE soulève la tasse (parentée), essuie, repose en C |
| 3 | 84-114 | 1,25 s | Plan moyen LUI+téléphone puis insert T | T vibre ; tête de LUI tourne : cause du regard (ironie : C visible en fond flou) |
| 4 | 114-168 | 2,25 s | Large 3/4 vue haute (la table complète : C, D) | LUI verse à l'aveugle, billes en D, tas |
| 5 | 168-198 | 1,25 s | Gros plan ELLE (réaction) | yeux ronds, bouche en O, sourcils (voir §4) |
| 6 | 198-252 | 2,25 s | Moyen 2 pers., axe fixe | éponge mouillée : grand coup vers LUI, nuage sur pull |
| 7 | 252-290 | 1,6 s | Gros plan LUI | nez, plissement yeux, éternuement (tête en arrière, jaw ouvert) |
| 8 | 290-330 | 1,7 s | Large 3/4 | pot lâché, jet sur ELLE, pot roule vers la gauche |
| 9 | 330-372 | 1,75 s | Gros plan ELLE | yeux fermés, poudre, tâtonne ; main frappe le pot (entre dans le cadre) |
| 10 | 372-414 | 1,75 s | Insert table rasant, pot + tasse | roule, bascule, tombe dans la tasse (plouf, nuage) |
| 11 | 414-480 | 2,75 s | 2 pers. poudrés, puis retour large = P1 | regards, rire (sourire doux, pas de langue), ELLE recale la tasse en D |
Raccords : plans 5, 7, 9 = visages (champ-contrechamp) ; plans 1,4,8,11 = géographie. Aucune main dans la tasse (cadrage anse/dessus, voir §4).

## 4. Faisabilité par gag (honnête)
- **Saisie de tasse (échec connu, MEMOIRE C)** : ne PAS refaire la saisie complète. Tasse = objet parenté à un empty ; l'empty suit `hand_ik_ctrl` d'ELLE par Child-Of pondéré (poids 0 -> 1 sur 6 images à la prise, 1 -> 0 à la pose), tasse décalée de +3 cm devant les doigts. Cadrage P2 : caméra côté anse, paume cachée derrière la tasse, doigts semi-fermés `grip_pose cup_full` amount 0,5 (echelle hand_close >= 0,5). Porte : sonde de pénétration doigts/tasse <= 3 mm sur 3 images extraites + 1 image lue. Repli : la tasse « glisse » (poussée plate `push_flat`, validée it.8), 4 cm seulement.
- **Poudre en billes** : 80-150 sphères 3 mm (instances, emitter Python déterministe, balistique g=9,8 m/s², pas de physique Blender), clés posées à la main/au script toutes les 2 images ; tas = 40 billes qui s'arrêtent + cône mesh (lisible, hasard nul). Jet et nuage : 3 sprites (billes + disque alpha doux), pas de volume. Coût : ~0 min de rendu en plus (instances). Risque : billes qui lisent « sable » -> teinte brun clair mate, 2 tailles.
- **Éponge rigide** : cuboïde arrondi + matériau mouillé (rugosité 0,2), poignet d'ELLE keyframé (arc 25 cm), trace pâteuse = décalque texture animée (alpha) sur le plateau ; pas de tissu.
- **Pot** : cylindre + couvercle séparé tenu à l'autre main/posé (amorce), parenté main LUI (même Child-Of) puis libre ; roulis = rotation analytique (r=3,5 cm, v 20 cm/s -> 5,7 rad/s), basculement à y=-35 = bord (ou rebord intérieur de la tasse à 6 cm de la trajectoire).
- **Pot dans la tasse (hasard)** : tasse H 9 cm, ouverture O 8 > pot, pot qui entre avec un moitié de sa hauteur : fond de tasse masqué par la poudre (image de remplissage). Arrêt sur image 2 images avant le bruit.
- **Visage de Phil muet** : leviers existants vérifiés dans le code : paupières sup/inf (`ACT-Eyelid_*`), `Jaw`, `MSTR-Mouth`, yeux (`MSTR-TGT-Eyes`), tête (`FK-Head`). NON vérifié : sourcils/coins de bouche (sonde). Repli : expressions par paupières + mâchoire + inclinaison de tête ; éternuement = tête en arrière puis en avant 12 images, Jaw 40 %, yeux fermés. Risque (CRITIQUE_3 N1/N15, MEMOIRE E : visage Phil « cartoon » et bouche) : plans visage de Phil <= 1,6 s, pas de rire à dents.
- **Visage d'ELLE** : `anim_smile` (Smile 1, sûr) ; « O » de surprise = Spring `facials_spread`, poids <= 45 % (N15/N26) : sonde sur image.
- **Poses** : 2 personnages statiques au sol, pas de marche (anim_walk inutile) ; ELLE : os `master` fixé une fois (jamais l'objet rig) ; bras en monde. Clé unique A0 -> bras gauche d'ELLE en repos. Risques : mains dans le corps (vérifier mm + image), table à la bonne hauteur par rapport à 1,37 m, Phil (échelle 1,25 en S0) plus grand qu'ELLE -> garder l'écart côte à côte (comique).
- **Cadence** : clés tous les 2 images (Bézier, `_smooth_keys`) : natif 24 img/s sur P2,4,6,7,8,10 ; 12 img/s doublées interdit sur mouvement d'objet (leçon it.9) ; P1,3,5,9,11 en step=2 SEULEMENT si diff d'images <= 1 sinon natif.
- **Son** (stems existants : cup_clink, spoon ; à créer, numpy : vibreur, poudre, éponge mouillée, éternuement, plouf, rire doux) ; événements écrits dans `anim_events.json` par le script de chorégraphie (frames réelles).

## 5. Pipeline A vs B (budget, 4 cœurs, 1 rendu à la fois ; MEMOIRE B : ~1 min/img 720p, 5 min/img hero)
| | A rendu Blender complet | B clay + habillage vidéo externe |
|---|---|---|
| Rendu | 720x1280 14 spp : 378 img (step=2 sur P1,3,5,9,11) x 1 min = 6 h 20 ; plans visage (5,7,9 = ~72 img) à 1,6 min = +1 h ; = ~7 h 20 ; hero 1080 impossible (>20 h) | Clay Cycles 2 spp / EEVEE : 480 img x ~8 s = 65 min + passes profondeur/masque 480 x 4 s = 32 min : ~1 h 40 |
| Plus | Identité Mila/Phil exacte, cohérence tasse/pot garantie | 5x plus rapide ; itérations de gag rapides |
| Moins | Défauts connus (visage Phil, peau cireuse) ; long ; une erreur = 6 h perdues | Dépend d'un modèle externe NON disponible dans le conteneur (pas de réseau modèle) : à faire par l'utilisateur ; risque identité Mila, mains, scintillement tasse/pot |
Recommandation : **A en 2 temps** : (a) storyboard clay Blender (B sans habillage) 480 img à 360x640, 1 spp, ~25 min : sert de porte de lisibilité du gag ; (b) rendu A seulement des plans validés : d'abord P2+P4+P10 (gags objets, 144 img x 1 min = 2 h 25). Si l'utilisateur veut B : test sur P4 (54 img clay + profondeur, ~15 min) AVANT tout engagement ; 3 contrôles : visage de Mila, tasse en D/C stables, billes.
Budget total visé : clay 25 min + A 7 h 20 = ~7 h 45 ; 2 critiques sur triptyques (3 img/plan, 33 img x 1 min = 35 min chacune).

## 6. Production : 3 agents max, fichiers propres (aucune modification des fichiers existants)
- **Agent T (table/objets/poudre)** : `studio_spring/tasse_set.py` (table, tasse, pot, éponge, téléphone, billes, tas, trace, nuage), `studio_spring/tasse_trajectoires.py` (parentage Child-Of, roulis du pot, balistique), `studio_spring/tasse_cam.py` (11 caméras, schéma §2 en constantes). Test image : les 11 plans en clay 1 spp.
- **Agent P (personnages/jeu)** : `studio_spring/tasse_choreo.py` (poses ELLE/LUI aux temps du §2, regards, éternuement, sourire ; appelle `anim_hands`, `anim_gaze`, `anim_smile`, `phil_pose`, `phil_anim` sans les modifier), `studio_spring/tasse_faces.py` (expressions Phil par paupières/jaw ; sondes brows/coins).
- **Agent S (son + assemblage)** : `studio_spring/tasse_sound.py` (stems numpy + `out/.../anim_events.json`), `studio_spring/tasse_build.py` (shot driver idem build_night, `--shot P1..P11`, blocs <= 3 img hero), `out/run_tasse.sh`, `agents/iter_12/reports/{T,P,S}.md`.
Chaque prompt débute par « Lis agents/MEMOIRE.md ». Aucun agent ne lance un rendu pendant run_final11 ; les rapports vont dans `agents/iter_12/reports/`. `git add` par fichier.

## 7. Portes de qualité chiffrées (bloquantes)
- Q0 sondes (avant tout plan) : pénétration doigts/tasse <= 3 mm ; mains/corps >= 5 mm de dégagement ; plateau à hauteur ceinture d'ELLE +/- 5 cm ; Phil/ELLE à 30 cm écart.
- Q1 lisibilité : 3 relecteurs/critiques sans texte décrivent les 5 gaffes (F0,H1,F1,H2,F2) + hasard sur le storyboard clay : >= 5/6 compris ; chaque cause visible >= 24 images.
- Q2 géographie : position tasse/pot/éponge par plan = tableau §2 (écart <= 2 cm, script d'état par image) ; axe des 180 respecté 11/11.
- Q3 fluidité : diff moyenne d'images consécutives > 0,5 sur P2,4,6,7,8,10 (24 img/s natifs) ; aucun doublon sur mouvement d'objet.
- Q4 visage : aucune image de bouche/langue sur planche HQ (1 img/plan, 33 img) : moyenne critique >= 8/10, aucun plan < 7 ; yeux sans fantôme (pupille <= 26 deg).
- Q5 son : -14 LUFS +/- 1, TP <= -1 dBTP, 6 événements objets calés <= +/-2 images sur `anim_events.json`.
- Q6 boucle : image 480 ~ image 0 (diff <= 3 % ; tasse en D, pot en main).
- Q7 durée : 480 images +/- 6 ; format 1080x1920 (ou 720x1280 documenté).
- Q8 limites annoncées à l'utilisateur AVANT livraison (visage Phil, billes, saisie cadrée) ; coordinateur répond par état chiffré (images x/y).
