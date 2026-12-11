# SON_CRITIQUE it.9 - critique du plan sonore (SON_DIRECTION.md)

Base : lecture de SON_DIRECTION.md, `studio_spring/voice_mix.py` (41 l.), `assemble_video.py`, `build_film.py` (nb : tous sous `studio_spring/`, pas a la racine). Aucun rendu.

## 0. Verdict
Plan solide sur la structure (timeline en secondes -> mix numpy -> repli `voice_mix`), mais : trop large pour 1 h (14 sons + 3 agents), plusieurs recettes sonneront faux, un bug de fondu final coupe la voix, la cible -16 LUFS est trop basse pour TikTok, et la dependance a `build_night.py` est un risque de conflit. Corrections ci-dessous, appliquees dans SON_FINAL.md.

## 1. Constats sur le code reel
- `build_film.py` : liste de plans SANS crossfade (dicts `{name, dir}`), lit `out/spring/iter_8/final` (a passer en iter_9 par l'integrateur), `start[n]=t/24` calcule a la main, appelle `voice_mix.build_audio(start["S5"], voice, total, audio)`. La timeline sonore doit etre calculee a partir de CETTE meme liste `shots` (frames = `len(av.shot_frame_files(s))`), pas de constantes SHOTS ; `crossfade_in` doit etre lu dans les dicts (sinon la duree et les `t0` derivent de 4 images par fondu).
- `voice_mix.py` : loudnorm mono-passe sur une voix de 1,36 s = peu fiable (fenetre trop courte, gain imprevisible). A ne pas reproduire : normaliser la voix par pic/RMS en numpy. Garder le module intact comme repli.
- Voix 16 kHz mono, 1,36 s, offset 0,1 s -> fin a 1,46 s = exactement la fin de S5 (35 img = 1,458 s). Aucune marge.

## 2. Realisme des sons synthetises (ce qui sonnera faux -> remede numpy/ffmpeg)
| son | risque | remede |
|---|---|---|
| Pluie | bruit blanc passe-bande + gouttes Poisson 200/s uniformes = "friture"/souffle de TV ; trop periodique si la boucle est courte | bruit rose (pente -3 dB/oct) ou brun melange, bande 600-9000 Hz, modulation lente d'amplitude (+-2 dB, 0,3 Hz) ; gouttes = impacts de 3-8 ms a hauteur aleatoire 1,5-5 kHz, taux irregulier (gamma, 30-80/s) et amplitudes en loi de puissance (peu de fortes) ; stereo : 2 graines + decalage 7-15 ms ; pas de boucle : le film dure < 11 s, generer 12 s direct (pas de `loopify`, donc pas de fondu audible) |
| Pas mouilles | thump 90 Hz inaudible sur haut-parleur telephone (coupe ~150-200 Hz) -> pas "mous" ou absents | corps 150-300 Hz + claquement 1-3 kHz (5-10 ms) + chuintement eclaboussure 2-6 kHz, attaque < 3 ms ; ajouter une micro-variation de spectre G/D ; niveau relatif au bruit de pluie : crete du pas >= +10 dB au-dessus de la pluie sur 1-4 kHz sinon masque |
| Pas bois | 2 resonances propres = "bloc de bois" ; trop identique | toc 120-250 Hz amorti 40-80 ms + clic 1,5 kHz + 1 mode aleatoire 250-600 Hz par pas ; reverb cafe courte |
| Porte | gond "grincement" sinus + bruit glissant = sonne film d'horreur / synthe ; ouverture de porte vitree de cafe : surtout la clochette + un clic de poignee + un souffle d'air | priorite : clic de loquet (2 clics 1,2 et 2,8 kHz, 8 ms, 25 ms d'ecart) + "whoomp" d'air (bruit < 500 Hz, 150 ms) + clochette ; grincement seulement s'il reste < -30 dB ; pas de `door_close` (hors champ, non synchro) |
| Clochette | 3 partiels sinus purs = "sonnette de jouet" | partiels inharmoniques 1 : 2,76 : 5,40 : 8,93 (ratios cloche/tube), decroissances differentes (le grave dure, l'aigu 0,25 s), 2 frappes + battement (leger desaccord 2 Hz), bruit de frappe 3 ms |
| Tasse / cuiller | tintement trop pur | 3 modes ceramique 2,4/4,1/6,3 kHz, decay 80-200 ms, 1 transitoire bruit ; cuiller = 3-5 tintements irreguliers, tres bas |
| Murmure de cafe | bruit module a 3-5 Hz = "vent qui pulse" ; pire : intelligible par accident non, mais reconnaissable comme faux | source glottale : train d'impulsions (dent de scie) hauteur 90-250 Hz avec vibrato/jitter et glissandi lents, filtre formantique (2 formants, voyelle changeante toutes 120-250 ms), silences aleatoires (rythme de phrases 0,8-2 s) ; 6-8 voix, panoramique distinct, lowpass 3,5 kHz, reverb cafe wet fort ; ajouter 4-6 tintements/cliquetis rares (vaisselle) a -35 dB pour "fixer" l'oreille |
| Machine espresso | vapeur = bruit blanc, couvre la voix | optionnelle P2 : bruit 2-6 kHz module, 1 s, -30 dB, coupee pendant la voix |
| Nappe musicale | 4 accords en 9 s avec attaque 1,2 s = bouillie, pas de phrase musicale | 2 accords max (Am9 -> Fmaj7), 3-4 voix triangle + sinus, detune +-5 cents, attaque 0,8 s, lowpass 1,6 kHz, wow lent (vibrato 0,3 Hz, 3 cents), reverb ; harmoniques > 3 kHz absentes (phone) ; niveau tres bas, entree sur S3a, jamais devant le murmure |
| Reverb IR | IR de bruit exponentiel = "sale" si longue | RT60 <= 0,5 s, filtre l'IR (lowpass 6 kHz), pre-delai 10-20 ms, wet 8-15 % |
| Filtres | pas de scipy ; biquad par boucle python ~0,5 s/200 k echantillons, acceptable mais lent par pas | filtrer par FFT (reponse en amplitude de Butterworth appliquee en rfft, phase nulle) pour tout bruit continu ; pas d'IIR python ; ffmpeg `-af` possible mais eviter (non deterministe sur longueurs) |
| Determinisme | `hash_stable(nom)` : le `hash()` de str Python est ALEATOIRE par processus | `zlib.crc32(nom.encode())` ; graine `SEED + crc32` |
| Cas general | une synthese moyenne "fausse" plus qu'un silence | niveau bas + reverb commune = colle (le cerveau accepte du faux dans le fond). Regle : tout evenement non synchro-critique a <= -26 dB relatif voix |

Sons a COUPER (cout > benefice en 1 h) : `whoosh_cut` (les coupes S1->S2 sont des plans de meme scene, un whoosh sonne fake), `vinyl_crackle`, froissement de tissu, cintre, `door_close`, `wind_loop` (fusionne dans la pluie : un seul bus "meteo"), `espresso_machine` reduit a P2 optionnel.

## 3. Synchro
- Convention : le son COINCIDE avec la frame de contact, ou la precede de 0 a 20 ms (perception : son en retard choque, en avance de < 1 frame passe). Ne pas decaler au-dela.
- Plans a 12 img/s doubles (S2-S5) : evenements sur frames paires seulement ; la timeline arrondit `t` a la frame mais S1 est a 24 img/s natifs.
- AAC : amorce 1024 echantillons (21 ms) + decodeurs variables ; produire d'abord un WAV exact, encoder en AAC avec `-t`, puis verifier ; ne pas compenser l'amorce sauf si ffprobe `start_time` != 0 (alors `-af adelay` ou `-ss`). Mesurer, ne pas supposer.
- Timeline : `t0[i] = t0[i-1] + (n[i-1]-xf_i)/fps` OK ; mais `xf_i` n'existe que si le dict porte `crossfade_in` (True -> 4, entier -> N : lire exactement comme `assemble`, regarder `assemble_video.py` l.114).
- Source des evenements REELS (le point faible) : 
  1. `anim_events.json` ecrit par `build_night.py` = coordination avec l'agent d'integration qui edite ce fichier en parallele -> risque de conflit de merge/ecrasement. Decision : SON ne modifie JAMAIS `build_night.py`. L'integrateur peut ecrire le JSON s'il le souhaite (schema fige dans SON_FINAL), le son le lit s'il existe.
  2. Sinon : constantes de repli ET une verification par images : S2, premiere frame ou la difference d'image (moyenne |dI| sur miniature 64x114, zone du battant) depasse 3x le niveau median = debut de mouvement de porte ; S1 : periode des pas estimee par minima de la composante verticale du bruit de mouvement (peu fiable : n'utiliser que pour valider/logger, ne jamais piloter si ecart > 4 frames avec la constante).
  3. Pas via `plan_walk` : exige bpy ? Verifier `import` dans le venv ; si impossible hors Blender -> constante (112 pas/min).
- Voix : `VOICE_OFFSET_S` = 0,10 (valeur validee 0,77 de correlation levres). Ne pas refaire un correlateur (hors budget) sauf si `face_speak` cles disponibles.
- Fondu final de 0,25 s COUPE la voix (voix finit a 1,34 s utile dans un plan de 1,46 s : le fondu commence a 1,21 s). Fondu final 0,25 s uniquement sur les bus d'ambiance/musique ; voix et dernier foley : fondu de 20 ms. Si total_s est < t0_S5 + 1,46 s (plan rogne), rogner le silence final de la voix, pas la parole.

## 4. Mixage / loudness TikTok
- Cible : TikTok normalise peu ; la pratique est ~ -14 LUFS integre, crete <= -1 dBTP. -16 LUFS (plan) sonne faible face au flux. Cible retenue : -14 LUFS (tolerance -15..-13), TP <= -1,0 dBTP, parole prioritaire.
- Piege : film de ~9 s dont 1,2 s de voix en toute fin. La mesure integree (BS.1770) est dominee par pluie/murmure : atteindre -14 par l'ambiance force le fond trop haut, ou limiteur agressif. Ordre d'importance : (1) voix a ~ -10..-12 LUFS court-terme (la mesure `ebur128` momentary max), crete voix ~ -3 dBFS ; (2) integre >= -16 ; (3) -14 au mieux. Fond : -26..-22 LUFS par rapport voix. Ne pas ecraser.
- Mesurer avec `ffmpeg -af ebur128=peak=true` (parser le resume) plutot que K-weighting maison (risque d'erreur, temps) ; gain unique calcule apres mesure du mix non normalise (2 passes), puis limiteur numpy look-ahead 5 ms, verification crete vraie par sur-echantillonnage x4 (FFT).
- Voix 16 kHz : pas de normalisation `loudnorm` ; gain par RMS sur la partie parlee (0-1,24 s) + EQ presence +2 dB 2,5-3,5 kHz + reverb courte wet 0,10. Ne pas "synthetiser" de hautes frequences.
- Ducking : enveloppe voix (RMS 20 ms, attaque 15 ms, release 250 ms), -9 dB ambiance, -12 dB nappe ; commencer le ducking 80 ms AVANT l'attaque voix (look-ahead) pour eviter l'effet "pompe" ; coupures dures de la machine espresso a eviter. Mais le plan S5 = 1,46 s : la nappe doit deja etre a bas niveau avant -> ducking aussi legerement avant (courbe commencant a t0_S5).
- Telephone : mono-compatibilite (somme L+R ne perd pas > 3 dB, surtout murmure decorrelle) ; pas de contenu < 80 Hz ; evenements rares >= -30 dB (inaudibles sinon).
- Criteres Q2 a modifier : integre -14 +-1 (ou note), Q3 intelligibilite voix - fond >= 10 dB (le 12 dB est dur avec une voix etroite 16 kHz) ; ajouter Q12 mono : |L+R| / stereo >= -3 dB.

## 5. Duree / crossfade
- `total_s = (sum(n)-sum(xf))/24` ; n_samples = round(total_s*48000) exact. OK. Test avec et sans crossfade (le film actuel est sans crossfade ; l'integrateur peut en ajouter).
- Crossfades audio de bus : 8 frames sur fondu video de 4 frames est trop long ; egaliser = duree du fondu video (4 images = 0,17 s) aux crossfades, 3 images aux coupes. Bascule EXT -> INT 0,35 s centree sur la porte : coherent.
- Ne pas boucler (loopify) : generer des signaux de 12 s.
- S0 optionnel : la timeline lit la liste reelle ; ambiance = "INT" si premier plan est S0, "EXT" si S1.

## 6. Faisabilite ~1 h
3 agents (A synthese, B timeline+mix, C QA) pour 1 h : irrealiste (C commence a T+40, A/B s'attendent, B depend de stems). Scope reduit : 9 sons (pluie, pas mouilles, pas bois, porte/loquet, clochette, murmure, tasse, nappe, room tone + reverb), 2 agents, B travaille sur des stems placeholder des T+0 via une interface figee (noms de fichiers/fonctions), QA integree a B (boucle de regard sur spectrogrammes). Selftests courts.

## 7. Conflit de fichiers
- `build_night.py` : interdit au son (l'integrateur y travaille). Schema de `anim_events.json` fige ; son absence = repli constantes (par construction, pas une erreur).
- `build_film.py` : probable edition concurrente (chemin iter_8 -> iter_9, ajout S0/crossfade). Seule modification son : remplacer le bloc "audio = ... voice_mix.build_audio" par un appel `sound_mix.build_film_audio(shots, total, out, voice)` encapsule en try/except avec repli sur `voice_mix`. Relire le fichier juste avant l'edition (`git diff --stat build_film.py`), editer en `Edit` (remplacement local, pas de reecriture), commit immediat. Si le fichier a des modifications non committees d'un autre agent : ne PAS committer `build_film.py`, ecrire le patch dans `agents/iter_9/reviews/son_patch_build_film.diff` et le signaler.
- Les agents doivent committer avec `git add <fichiers>` explicite ; sinon un `-A` embarque le travail de l'autre agent.
- Sorties dans `out/spring/iter_9/sound/` (propre aux agents son : pas de collision).
