# Orchestration – 10 agents, 5 itérations

```
              ┌────────────────────── itération N ──────────────────────┐
 rendus N-1 → │ ARCHITECTE → DIRECTION.md                                │
              │ CRITIQUE   → CRITIQUE.md  (ce qu'il ne faut PAS faire)   │
              │ ARCHITECTE → FINAL.md     (direction révisée)            │
              │ 8 AGENTS EN PARALLÈLE (1 fichier chacun) :               │
              │   formes ×2 · animation ×2 · rendu/texture ×2 · visage ×2 │
              │ BUILD + RENDU (build_character.py) → out/studio/iter_N/  │
              │ QA + revue visuelle → envoyée à l'utilisateur            │
              └──────────────────────────────────────────────────────────┘
```
| Équipe | Agent | Fichier possédé |
|---|---|---|
| Formes | shapes-body | `studio/shapes_body.py` |
| Formes | shapes-head | `studio/shapes_head.py` |
| Animation | anim-locomotion | `studio/anim_locomotion.py` |
| Animation | anim-secondary | `studio/anim_secondary.py` |
| Rendu | materials-skin | `studio/materials_skin.py` |
| Rendu | materials-stage | `studio/materials_outfit.py` + `studio/stage.py` |
| Visage | face-expressions | `studio/face_expressions.py` |
| Visage | face-eyes | `studio/face_eyes.py` |
| Direction | architect / critic | `agents/iter_N/DIRECTION.md`, `CRITIQUE.md`, `FINAL.md` |

Rôles détaillés : `agents/roles/*.md`. Contrat : `CONTRACT.md`.
Dossier d'itération : `agents/iter_N/{DIRECTION,CRITIQUE,FINAL}.md` + `reports/<agent>.md`.

Le critique ne vise PAS à bloquer : il liste les décisions risquées, les pièges (régressions, coût, incohérences
entre équipes, perfectionnisme à fort coût / faible gain visible) et ce que l'architecte ne doit pas demander.
L'architecte doit répondre point par point dans FINAL.md (« retenu / rejeté + pourquoi »).
Les itérations : 1 socle propre → 2 anatomie & matière → 3 mouvement & visage vivants → 4 cohérence & détails → 5 polish.
(C'est l'architecte qui peut réajuster ce plan selon ce que montrent les images.)
