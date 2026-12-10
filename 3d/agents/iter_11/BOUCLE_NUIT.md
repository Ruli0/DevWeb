# BOUCLE DE NUIT (autorisée par l'utilisateur : « Oui lance la boucle de nuit »)
Relire agents/MEMOIRE.md à chaque réveil. État dans agents/iter_11/BOUCLE_ETAT.md (cycle, phase, notes). Aucune validation à demander.

## Cycle (phases)
1. ATTENTE_AGENTS : les agents de correction (3A', 3B', 3C') tournent. Si tous ont rendu leur rapport (agents/iter_11/reports/*'.md ou notifications) → phase 2. Sinon rendormir 20 min.
2. BUILD+TRI : `build_night.py --all` (nice), puis triptyques via out/run_tri11.sh (3 images par plan, 540x960 8 spp ; relancer le script en entier si besoin : ré-ajouter les 7 plans ; supprimer done.flag avant). Regarder soi-même la planche.
3. CRITIQUE : agent DA sévère (même prompt que CRITIQUE_2 → CRITIQUE_<n>.md) : notes /10 par plan.
4. DÉCISION : tous les plans ≥ 8 (ou cycle ≥ 4, ou dépense/limite API) → phase 5. Sinon cycle+1 : relancer 3 agents de correction sur le TOP 8 de la dernière critique (fichiers disjoints comme 3A'/3B'/3C') → phase 1.
5. RENDU FINAL : plans à rendre selon cadences de build_night (S1,S2,S3b 24 natives si 3C' l'a fait), driver idempotent out/run_final11.sh (adapter out/run_final9.sh, B=iter_11/shots, O=iter_11/final, hero blocs ≤2), un seul rendu à la fois, relancer en cas de mort (rm *.part). Surveiller avec Monitor/ScheduleWakeup 25 min.
6. MONTAGE : build_film.py (F = iter_11/final), son (sound_mix), ffprobe, check_audio avec la bonne durée, contact sheet ; envoyer la vidéo et la planche à l'utilisateur avec la liste HONNÊTE des défauts restants ; ajouter les leçons à MEMOIRE.md ; commit/push ; arrêter la boucle (ScheduleWakeup stop).

## Garde-fous
- Un seul build et un seul rendu à la fois. Jamais de `flock` autour de render_queue.
- Ne jamais livrer sans critique chiffrée ; ne pas écrire « c'est bien » : dire les défauts.
- Plafond : 4 cycles de correction ou ~10 h de mur ; au-delà, rendre la meilleure version avec ses défauts listés.
- Erreur API 429 : attendre 30 min, reprendre avec SendMessage ; ne pas relancer à zéro.
- Commit/push à chaque phase (git add des fichiers précis).
