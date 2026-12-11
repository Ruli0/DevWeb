# CRITIQUE it.10 - plan « La commande secrete » (lecture seule, aucun rendu lance)

## 1. Duree reelle vs 20 s
- La somme des 11 plans fait bien 20,0 s, mais elle suppose des mp3 sans respiration : 9,9 s de parole + 6 x 0,4 s de silence (0,2 s aux deux bouts) = ~12,3 s. Les repliques s'enchainent sans beat -> dialogue mitraillette. A trimer (ffmpeg, 0,05 s) ou a compenser par des beats explicites.
- P6 (2,3 s) et P7 (2,8 s) n'ont aucune marge pour mila_2 (~2,3 s) / phil_1 (~2,6 s) : si la voix reelle depasse de 0,3 s, tout le montage glisse. La timeline doit etre calculee depuis `len(envelope)` avant TOUT build (le plan le dit, mais SHOTS depend du JSON en aval : ordre fragile).
## 2. Budget rendu : irrealiste
- Le plan annonce ~4 h 25 de mur ; le reel est pire. Erreurs : (a) « P11 12 img reutilisees » est faux : S4 (visage muet, 12 img) ne sert pas une replique parlee, donc 24 img hero a 4,7 min = 113 min (pas 57) ; (b) « P5 36 img dont 12 reuse » : S0 n'est PAS dans out/spring/iter_9/final (seuls S1, S2, S4, S5 y sont) et Phil change (visage anime) -> 36 img neuves ; (c) P3/P4 (S3a/S3b) et S0 ne sont pas rendus non plus, contrairement a « deja rendus (a verifier) » : 0 pour S1/S2 seulement ; (d) mix 1080 + 720 non traite (reechelonnage).
- Recompte du plan tel quel : 26+36+44+68+12+113 + S3 ~16 = ~315 min x 1,15 = ~6 h. Hors budget de 3 h.
## 3. Coherence TikTok
- Hook : pull rouge sans veste, puis veste en S1/S2 : faux raccord. Mieux : hook avec veste `worn` (sinon justifier « flash-forward »). L'ecarpe n'est jamais retiree (jacket_prop), donc constante : OK.
- Apres la patere Mila est sans veste (S3b) : P6/P8/P11 doivent tous etre `jacket="off"` ; la veste-prop reste visible seulement en S3b (le plan l'omet dans le champ OTS : normal, hors cadre).
- Axe 180 deg : phil_spot (2,64 ; 1,25) yaw -90 ; Mila a x~1,9 : regarde +X. Un OTS « Phil a droite » exige la camera du cote -Y/+Y correct ; a verifier par un croquis (vue de dessus) avant de coder. Cle de lumiere : fenetre cote rue.
- Tasse : sur le comptoir a (2,05 ; 1,25) cote Phil ; dans le contrechamp elle est a l'arriere de Phil/en bas du cadre -> choisir 1 seul cadrage ou elle est lisible ; supprimer l'insert P10 si le budget manque (risque : vapeur, 2e build camera, aucun gain narratif car Phil dit « deja pret »).
- Mains : pas de saisie, OK ; mais P9 « mains a plat » = pose jamais cadree a 85 mm. Cadrer au buste.
## 4. Hypotheses non verifiees (rig de Phil)
- Aucune sonde des os/shape keys de bouche (le plan l'admet). Aucune garantie que Phil ait une machoire pilotable : le plan B (d) « machoire seule » doit etre le NOMINAL de budget (3 jours de debug de visage = hors budget).
- Mila/Phil dans la meme scene : `_base_scene` n'a jamais rendu les deux ; le masque `_mask_for_shot` masque tout « spring » pour `cam_bar_wide` (par nom de camera) : il faut un masque par plan (flag), pas par camera. Collision physique Mila (x~1,9)/comptoir non testee.
- Phones : S5_PHONES a ete aligne A LA MAIN pour 1 phrase ; 6 repliques sans aligneur -> `env_follow=1` uniquement (enveloppe), sinon c'est 1 h de travail manuel par phrase.
## 5. Ordre et parallelisme (4 coeurs)
- Le plan lance 3 agents `--threads 2` + rendus : 6 threads + builds Blender > 4 coeurs. Un rendu Cycles a la fois (4 threads), agents de dev en 540x960/8 spp avec 1 thread, nice 10.
- Le dialogue (le plus risque) est rendu en premier alors que le rig de Phil n'est pas pret. Inverser : rendre d'abord ce qui ne depend pas de Phil parle (hook, patere, champ Mila, S0), Phil CU en dernier.
- SHOTS depend du JSON de durees ET de phil_speak : mettre la timeline (30 min) en tache 0 par le coordinateur, pas dans un agent.
## 6. Coupes proposees
- 11 -> 8 plans : fusionner P6+P8 (Mila) en un cadrage, P7+P9+« Justement » en une prise continue de Phil (voix de Mila hors champ), supprimer l'insert tasse (bascule), garder S1/S2 deja rendus.
- 720x1280 partout, hero 1080 abandonne (113 min pour 2 s) ; 12 img/s sauf marche ; maintiens (images dupliquees) sur les fins de plan et les « Justement ».
- Cible : ~160 img neuves ~ 2 h 45-3 h.
