# Scénario « La tasse » — couple, une tasse, une chaîne d'erreurs (≈20 s, 9:16, SANS dialogue)

Idée de l'utilisateur : un couple et une tasse. Lui veut verser du café en poudre dans la tasse ; elle l'a déplacée une seconde plus tôt pour essuyer la table dessous ; lui avait tourné la tête → il verse à côté, et les erreurs s'enchaînent.

## Pourquoi c'est adapté à nos contraintes
- Muet : pas de synchro labiale (point faible actuel) ; sons (cuillère, poudre, éponge, soupir) = notre chaîne son procédurale.
- Gag lisible sans texte (TikTok, son coupé possible) ; boucle possible (fin = début).
- Un seul décor (table de cuisine, vue de dessus/3/4) : coûts de rendu bas.

## Chaîne de causalité (chaque erreur déclenche la suivante)
| t (s) | Plan | Action | Erreur |
|---|---|---|---|
| 0–2 | Table 3/4, tasse au centre | LUI arrive avec le pot de poudre, sourire sûr de lui. Hook : il lève le pot au-dessus de la tasse | — |
| 2–4 | Gros plan ELLE | Elle essuie l'autre bout, voit une miette SOUS la tasse | — |
| 4–6 | Plan table | Elle soulève la tasse, essuie dessous, la repose 20 cm à GAUCHE (hors de la zone où il vise) | E1 : tasse déplacée |
| 6–7 | Gros plan LUI | Il tourne la tête vers elle pour un sourire/bisou, sans regarder la table | E2 : il ne voit pas |
| 7–9 | Plan table zoom | Il verse : la poudre tombe sur la table propre, un tas parfait | E3 : poudre à côté |
| 9–11 | ELLE | Elle se retourne, voit le tas, fait « oh non » (pas de parole : yeux/bouche) | — |
| 11–14 | Plan table | Elle attrape l'éponge, balaie : la poudre vole sur LUI (visage, chemise) | E4 : elle l'enfarine |
| 14–16 | LUI | Il éternue, le pot lui échappe | E5 : pot qui tombe |
| 16–18 | Plan table | Le pot roule, la tasse (déplacée) bascule, le pot tombe… DANS la tasse sans la renverser | Retournement : tout rentre dans l'ordre par hasard |
| 18–20 | Plan 2 personnes | Ils se regardent, éclatent de rire ; fin = elle rapproche la tasse, il reverse (boucle) | — |

## Défis techniques (honnêtes)
1. **Saisie de la tasse** : notre saisie complète a échoué (doigts dans la tasse). Contournements : tasse en parentage cinématique à la main (contact paume/doigts approximé), cadrage qui cache les doigts (anse, gros plan table), ou main « posée » sur la tasse sans prise. Valider sur image AVANT tout rendu.
2. **Poudre** : particules/volume simplifié (petits cubes/sphères, simulation baked) ; coût CPU élevé → 24 images utiles seulement, 12 img/s.
3. **Éponge/essuyage** : mouvement de bras répétitif facile ; pas de tissu simulé (éponge rigide).
4. **Deux personnages** : Mila (Spring) + Phil (barista) font le couple ; Phil doit bouger/réagir (bouche fermée suffit : pas de parole).
5. **Cohérence** : tasse identique à chaque plan, même position de table en continuité (script d'état de la tasse par frame).

## Pipeline possible
A) Rendu Blender complet (actuel, ~5 h) — fidèle mais lent.
B) Rendu « clay » (formes simples, profondeur/contours/masques, quelques secondes par image) + habillage par un modèle vidéo externe (idée de l'utilisateur) : test sur 1 plan d'abord (identité de Mila, mains, scintillement).

---
# VERSION 2 — « que ça se goupille bien » : règles de gag et chaîne resserrée

## Règles (à appliquer par l'architecte et vérifier par le critique)
1. **Ironie dramatique** : le spectateur VOIT chaque information que le personnage rate (la tasse déplacée est montrée en plan large AVANT que lui regarde ailleurs). Sans ça, pas de gag.
2. **Chaque erreur a une cause visible et une conséquence visible** ≥ 1 s à l'écran ; pas d'effet sans cause montrée.
3. **Un seul hasard autorisé** (le dénouement) ; tout le reste vient d'un geste logique des personnages.
4. **Géographie fixe** : table, tasse, pot, éponge, positions de LUI/ELLE ne changent pas d'un plan à l'autre (schéma vue de dessus + axe des 180° dessiné avant de coder).
5. **Un gag = un plan de réaction** (visage) puis le suivant ; pas de dialogue ; max 2 objets en mouvement en même temps.
6. **Les amorces sont posées dans les 3 premières secondes** (éponge visible sur la table, tasse placée à droite, pot dans la main de lui, téléphone posé à gauche) ; tout élément utilisé plus tard doit avoir été vu avant.

## Chaîne resserrée (cause → effet → conséquence suivante)
| # | Cause (visible) | Effet | Alimente |
|---|---|---|---|
| A0 | Amorces : éponge, téléphone, tasse à DROITE (zone verte), pot en main de lui | Spectateur connaît la zone « où verser » = tasse à droite | tout |
| A1 | Miette sous la tasse (gros plan, couleur contrastée) | Elle soulève la tasse pour essuyer | A2 |
| A2 | Elle repose la tasse un peu plus à GAUCHE (hors zone) : la main hésite puis s'en va satisfaite | **E1** : tasse hors zone — le spectateur le voit, lui non | A4 |
| A3 | Le téléphone (posé à droite de lui) vibre : bruit + lueur | Il tourne la tête vers la fenêtre/le téléphone en continuant son geste (cause du regard détourné, pas arbitraire) | A4 |
| A4 | Il verse « à l'aveugle » vers l'ancienne zone | **E2/E3** : tas de poudre sur la table propre | A5 |
| A5 | Elle se retourne en entendant le bruit de la poudre | Elle voit le tas | A6 |
| A6 | Elle prend l'éponge et balaie d'un grand geste vers le bord (côté lui) | **E4** : la poudre part sur son pull | A7 |
| A7 | La poudre atteint son nez | Éternuement : le pot lui échappe, bras qui part à GAUCHE | A8 |
| A8 | Pot lancé vers la gauche (conséquence de A2 : la tasse y est) | **Hasard unique** : le pot retombe dans la tasse | A9 |
| A9 | Ils se regardent, rient ; elle remet la tasse à droite, il la reverse (boucle) | Fin / boucle (début identique) | — |

## Vérifications avant production (portes de qualité)
- [ ] Schéma vue de dessus (cm) des positions de chaque objet à chaque temps clé.
- [ ] Storyboard 9 images dessiné en formes simples (rendu clay) ; le critique doit COMPRENDRE le gag sans texte.
- [ ] Test de saisie : tasse déplacée par la main d'Elle (contact crédible sur image).
- [ ] Test de versement : trajectoire de poudre plausible (billes) ; tas lisible en 1 s.
- [ ] Critique sévère sur 3 points : lisibilité du gag, cohérence des positions, fluidité 24 img/s sur mouvements d'objets.

---
# VERSION 3 — décor tropical (Colombie/jungle), serpent, style dessin animé (demande utilisateur)

## Décor
Terrasse en bois sur pilotis, table et deux chaises/tabourets, vue DÉGAGÉE derrière eux : vallée de jungle colombienne, montagnes lointaines, palmiers/bananiers, ciel clair, rivière. En clay : grands volumes simples (collines, troncs-cylindres, feuilles = plans courbes), profondeur lisible pour le modèle vidéo, rien de texturé. Vertical 9:16 : horizon bas, ciel en haut (place pour le serpent à l'arrière-plan).

## Style
Dessin animé d'animation (cartoon) : c'est le rôle du modèle vidéo-vers-vidéo (prompts « cartoon 3D animation, cel-shaded, couleurs vives, jungle tropicale »). Le clay doit donc avoir des silhouettes expressives/simples, poses claires et exagérées (anticipation, rebond), pas de réalisme.

## Le serpent (menace comique, jamais gore)
- Ironie dramatique : le spectateur VOIT le serpent derrière le couple (hors de leur regard), eux ne le voient jamais.
- Il se glisse sur le tronc/la balustrade, se dresse, « se prépare à mordre » (balancement, langue) pendant les gaffes ; chaque gaffe du couple le dérange par hasard sans qu'ils le sachent (poudre qui retombe, éponge qui éclabousse = il glisse/recule) : jamais de victoire volontaire du couple.
- DÉNOUEMENT = l'unique hasard : à l'instant où il fonce, l'éternuement de LUI lance le pot vers la GAUCHE (là où ELLE a déplacé la tasse : cause F1) : le pot (ou le nuage de poudre) frappe le serpent en pleine tête, il bascule la tête la première DANS LA TASSE posée en C, tête coincée (dans la tasse), queue qui s'agite puis il s'éloigne groggy ; le couple, toujours de dos, ne remarque rien, se regarde et rit. Fin : ELLE soulève la tasse (le serpent glisse hors champ en bas) = boucle.
- Pas de morsure, pas de sang ; lisible muet < 1 s.

## Chaîne (serpent intégré, mêmes 2 allers-retours)
F1 ELLE déplace la tasse en C (côté du serpent) → H1 LUI verse à côté → F2 ELLE éponge, éclaboussure vers l'arrière : le serpent glisse (1er recul) → H2 LUI éternue, lance le pot à gauche : touche le serpent qui attaquait → serpent dans la tasse (hasard unique) → ils rient sans rien voir.

## Contraintes de production
- Serpent : chaîne d'os/courbe simple (Hook ou armature), clay vert/jaune bien distinct, ~1,2 m de long, cadré dans le tiers haut/arrière du 9:16, silhouette lisible en profondeur.
- Chronologie du serpent inscrite dans timeline.json (apparition, dressage, attaque, impact, chute dans la tasse, départ).
- Mêmes règles : 24 img/s natifs, durées exactes, format 9:16, couleurs plates uniques (serpent = couleur propre), légende et prompts v2v mis à jour (cartoon, jungle).
