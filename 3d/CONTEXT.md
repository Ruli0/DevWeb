# CONTEXT – Projet « Mila au café » (source de vérité pour tous les agents)

> Lire aussi `agents/MEMOIRE.md` (mémoire d'alignement, à relire régulièrement).

Décisions prises avec l'utilisateur (séance de « grilling », itération 2 terminée). Les agents lisent ce fichier
EN PLUS de leur FINAL.md. En cas de contradiction, ce fichier gagne ; l'architecte peut le faire évoluer avec accord de l'utilisateur.

## Livrable
- **Vidéo ~15 s, 1080p**, 3 plans (large / gros plan visage / plan serré main-tasse) + **`.glb`** du personnage animé.
- Rendu final : à la fin, en arrière-plan, plusieurs heures. Pendant les itérations : brouillons 640×360.

## Histoire
Mila entre dans un café en marchant, va jusqu'au bar, dit **« Un café, s'il vous plaît. »** au serveur
(en le regardant). Le serveur, qui s'active derrière le bar, pose la tasse ; Mila l'attrape.
- Plan 1 (large) : entrée et marche. Plan 2 (gros plan visage) : la phrase, bouche synchronisée sur le son.
- Plan 3 (serré) : la main de Mila attrape la tasse (5 doigts qui se referment).

## Personnages
- **Mila** (REDESSINÉE sur demande de l'utilisateur : « refais la fille de la capture » = `3d/refs/mila_reference.png`, héroïne de Spring, film Blender Studio sous licence CC-BY ; on s'en inspire fortement, on ne copie pas sa géométrie) : jeune fille, ~16-24 ans, **visage rond et doux, joues pleines, petit nez, grands yeux verts** aux paupières marquées, **sourcils sombres expressifs**, **cheveux noirs bouclés/tressés relevés en chignon avec mèches libres devant les oreilles**, **gros pull rouge usé aux poignets crème, écharpe/col olive** autour du cou (finit le « cou-tube »), jean, baskets. Remplace le blouson moutarde.
- Ancien descriptif (obsolète) : blouson jaune moutarde, jean, baskets. À rendre **plus expressive** : tête plus ronde,
  **grands yeux** (style anime), visage « beau et cool ». Attitude : **calme, cool, séductrice**, mouvements **lents et
  assurés**, regard posé un peu mi-clos, léger sourire, légère inclinaison de tête. (« Aura farming » = attitude seulement :
  PAS de halo, PAS de particules.)
- **Serveur** (hypothèse : barista homme décontracté, à confirmer si besoin) : même squelette, autre habillage/tête,
  animation simple (préparer des cafés, poser la tasse). Aucun autre personnage dans le café.
- Exigence forte : **pas d'épaule ni de bras étranges**, déformations propres dans toutes les poses.
- **Mains à 5 doigts** (squelette à compléter par le chef de projet : os de doigts).

## Style visuel (RÉVISÉ avec l'utilisateur, référence « Spring », Blender Studio)
- **Abandon du cel anime** : cible = **film d'animation 3D stylisé** comme Spring : shading **doux**, textures **peintes**
  (tissu, peau avec légères rougeurs), cheveux en **mèches/tresses volumineuses**, sourcils et paupières expressifs,
  **grands yeux** conservés, silhouette de **fille** (pas de barbe, pas de cou-tube). Fond légèrement flou (profondeur de champ).
- Contour : seulement une **ligne très fine et douce** si utile (pas de trait noir épais). `toon.py` reste utilisable (2 niveaux
  adoucis) mais le rendu final doit lire comme Spring, pas comme un aplat anime.
- Lecture avant tout : plans clairs, silhouettes nettes.

## Méthode de rig (RÉVISÉE, inspirée de Spring et de la page blender.org/features/animation)
- **Skinning lissé** (poids peints, miroir G/D) au lieu du rigide par os. IK jambes et bras (FK/IK), contraintes.
- **Visage à contrôleurs** : bouche haute/basse, coins, joues, narines/nez, langue (3 os), sourcils, paupières ;
  shape keys pilotées par drivers ; **poses d'expression nommées** (marqueurs : calme, sourire léger, regard posé, parole).
- **Os à ressort** (cheveux/tresses, manches, col) ; accessoires (tasse) pris par contraintes.
- **Animation** en clips NLA (marche, parole, saisie), synchro son, motion paths pour vérifier les trajectoires.
- Pas de rig à 2 000 os : viser ~150-250 os utiles. Honnêteté : on approche Spring, on ne l'égale pas.

## Décor
- Café intime et chaleureux, **en soirée** : bois, lumière orangée intérieure, extérieur bleu nuit derrière une grande fenêtre
  (contre-jour). Comptoir/bar, machine à espresso, étagères, 2-3 tables, tasse et soucoupe. **Pas d'autres clients.**

## Son
- Phrase en **français**, fichier audio **fourni par l'utilisateur** (3-6 s, wav/mp3). Aucun TTS disponible ici (vérifié).
  Synchronisation de la bouche à partir du son (enveloppe pour la mâchoire + visèmes). Son de test en attendant.

## Contraintes techniques (vérifiées)
- CPU 4 cœurs, pas de GPU. Mesuré : **~70 s/image en 1080p** (24 échantillons, scène simple) ; le café coûtera plus.
- **Animation « sur deux »** : 12 images différentes/s, chacune montrée 2 fois (24 fps de sortie) = ~180 images pour 15 s.
- Ne pas lancer plus de 2-3 rendus en parallèle (8 agents en même temps saturaient le CPU en itération 2).
- Blender 5.3.1 (`bpy`), skills Blender dans `.claude/skills/blender-*`.

## Critères « terminé » (vérifiés à l'image avant chaque pause)
1. Aucune déformation visible aux épaules, coudes, genoux, dans toutes les poses.
2. Chaque main : 5 doigts lisibles ; elle referme les doigts autour de la tasse.
3. Bouche ouverte/fermée en rythme avec le son, sans décalage visible.
4. Expression lisible à chaque plan (sourire, regard posé).
5. Pas de glissement de pieds.
6. Café cohérent : échelle, lumière, ombres, contours.

## Plan : 8 itérations, pause après chacune (l'utilisateur juge)
| It. | Contenu |
|---|---|
| 1-2 | FAIT : socle, visage cadré, yeux/iris, lèvres, sol propre, marche contralatérale |
| 3 | FAIT (cel anime, jugé insuffisant : visage barbu, cou-tube) |
| 3b | **Mila « Spring »** : visage de fille, cheveux à mèches, shading doux/peint, **skinning lissé**, rig visage à contrôleurs |
| 4 | **Doigts et mains** (os de doigts, 5 doigts, IK/poses de saisie), os à ressort cheveux/manches |
| 5 | **Café et accessoires** (décor, tasse, soucoupe) |
| 6 | **Serveur** |
| 7 | **Animation** : marche lente, parole sur le son, saisie de la tasse, serveur actif |
| 8 | **Plans, lumière, finitions**, puis rendu final 1080p en arrière-plan |

## Équipe (12 agents + architecte + critique)
formes ×2 (corps, tête) · animation ×2 (locomotion, secondaire) · rendu ×2 (peau, vêtements+scène) · visage ×2 (expressions, yeux)
**+ 2 nouveaux** : décor café · accessoires & serveur. Méthode : architecte → critique → architecte (FINAL) → agents → build → pause.
Règle : chaque agent REGARDE ses images (`--stills`) avant de rapporter ; un module qui passe `--check` mais est moche n'est pas fini.

## Défauts connus à la fin de l'itération 2
Visage figé (expression quasi invariante), bouche en deux lèvres floues et rigide, visage long/yeux écartés,
chaussures minuscules + semelle corail, bas de pantalon évasé, manches épaisses (écart bras/torse faible),
locomotion non vérifiée à l'image sur plusieurs poses.


## PIVOT MAJEUR (it.4) : on utilise le VRAI rig Spring (CC-BY) au lieu de fabriquer Mila en code
- Constat : 3 itérations de fabrication procédurale n'atteignent pas la qualité demandée (l'utilisateur : « des gens arrivent à faire beaucoup mieux »).
- Découverte : le rig de production **Spring** (Blender Foundation, licence **CC-BY**) est téléchargeable sans compte sur
  https://studio.blender.org/characters/spring/ ; fichier extrait dans `3d/assets/spring_dl/spring/spring/spring.blend` (gitignoré, 426 Mo).
  Vérifié : s'ouvre dans Blender 5.3 headless, rendu Cycles CPU d'un gros plan ≈ 25 s à 16 samples, visage/yeux/cheveux/pull corrects.
  Contenu : armature `RIG-Spring` (2259 os, BlenRig), 510 meshes, cheveux en particules, actions de visage (zrig_*), faces/mains/doigts.
- **Mila = Spring** (la fille de la capture). Mention obligatoire dans le générique : « Spring Rig (CC-BY) Blender Foundation | studio.blender.org ».
- Serveur : chercher un autre rig CC-BY du Blender Studio (personnage masculin : Einar, Phil, Vincent…).
- Les modules procéduraux `studio/*.py` (it.1-3c) deviennent obsolètes pour le personnage (on garde pipeline de rendu, caméras, clips).
- Pas d'activation automatique des scripts du .blend (scripts disabled) ; si des drivers Python en ont besoin, on les remplace.
- Hôtes réseau autorisés dans l'environnement `devweb-blender-web` : studio.blender.org, extensions.blender.org, docs.blender.org, github.com, huggingface.co…
