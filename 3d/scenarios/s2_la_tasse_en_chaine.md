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
