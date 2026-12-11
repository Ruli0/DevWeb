# Scénario 1 — « La commande secrète » (≈20 s, vertical 9:16)

Choix retenu par défaut (recommandé) ; Phil doit parler → il faut animer son visage (pas encore fait).

## Découpage (24 img/s, plans courts, hook < 2 s)
| t (s) | Plan | Action | Son |
|---|---|---|---|
| 0–2 | Gros plan Mila, regard caméra, sourire complice | HOOK : « Chut… ne dis rien à Phil. » (chuchoté) | pluie, ambiance bar |
| 2–5 | S1 rue → S2 porte | Mila entre sous la pluie | pas, cloche de porte |
| 5–8 | S3 patère | Elle accroche sa veste, regarde le comptoir | frottement tissu |
| 8–11 | Bar large | Phil lève la tête, sourire en coin | musique douce |
| 11–15 | Dialogue champ/contrechamp | Mila : « Le d'habitude. » Phil : « Le… d'habitude ? » | voix, tasse |
| 15–18 | Gros plan Phil | Il comprend, sort une tasse déjà prête | machine espresso |
| 18–20 | Gros plan Mila | « Tu me connais trop bien. » sourire, fin sur boucle | cloche |

## Répliques (français)
1. MILA (chuchoté, complice) : « Chut… ne dis rien à Phil. »
2. MILA (joyeuse) : « Salut Phil ! Le d'habitude, s'il te plaît. »
3. PHIL (amusé, grave et chaud) : « Le d'habitude ? Tu viens à peine d'entrer… »
4. MILA (taquine) : « Justement. »
5. PHIL (sourire) : « Il est déjà prêt. »
6. MILA (touchée) : « Tu me connais trop bien. »

## Prompts ElevenLabs (à générer toi-même, mp3 → assets/audio/)
- **Mila** (voix « Hope – upbeat and clear », déjà utilisée) : réglages stability 40 %, similarity 75 %, style 30 %. Une phrase par fichier, nommer `mila_1.mp3` … `mila_4.mp3`. Phrase 1 : ajouter « (whispering) » ou la générer avec un ton bas.
- **Phil** : voix masculine française, grave, chaleureuse, calme, ~35 ans, légèrement amusée. Stability 50 %, style 25 %. Fichiers `phil_1.mp3`, `phil_2.mp3`.
- Garder 0,2 s de silence au début et à la fin de chaque fichier ; pas de musique, pas de bruit.

## À préparer côté technique (après la vidéo en cours)
- Animation faciale de Phil (jaw/lèvres sur sa voix, yeux, sourcils) — absente à ce jour.
- Plan champ/contrechamp bar : caméra côté client + côté comptoir.
- Tasse prête sur le comptoir (pas de prise en main : la saisie de tasse a échoué en it.9).
- Rendu estimé ~25 min de plus par plan hero ; budget total ≈ 3 h.
