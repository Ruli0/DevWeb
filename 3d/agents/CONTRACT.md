# Contrat commun (lu par TOUS les agents) - itération 4+ (rig Spring)

Lis aussi `3d/CONTEXT.md` (section « PIVOT MAJEUR » : elle prime) et `agents/iter_4/FINAL.md` (ta tâche).
Projet « Mila au café » : Mila = **vrai rig Spring (Blender Studio, CC-BY)**, rendu Blender 5.3 / Cycles. **La fabrication procédurale
du personnage est TERMINÉE** : `studio/*.py` est obsolète, ne pas l'importer ni le modifier.

## Règles d'or
1. **Un agent = un fichier**, dans `3d/studio_spring/`. Tu ne modifies QUE ton fichier (pas `pipeline/*`, pas le fichier d'un autre,
   pas `build_spring.py` qui appartient à l'architecte). Besoin ailleurs : section « Demandes » de ton rapport.
2. **UN SEUL rendu à la fois.** La machine a 15 Go de RAM, 4 coeurs ; un rendu Spring prend 6,5-7,8 Go (3,1 Go sans particules).
   Verrou obligatoire : `flock /tmp/render.lock .venv/bin/python …` (ou `fcntl.flock` exclusif BLOQUANT sur `/tmp/render.lock`).
   Jamais deux Blender avec rendu en parallèle. Tests sans rendu (`check_spring.py`, ~secondes) : libres.
3. **Budget d'images** : max 3 images de rendu par agent et par cycle (≈21 s fixes chacune). Test rapide : 640x360, 16 spp,
   particules coupées (`show_render=False`, 8 s, 3,1 Go) ; particules actives seulement pour valider cheveux/fuzz. Pas de boucle de rendu.
4. **Preuve visuelle** : regarde tes images avec Read avant le rapport ; un module qui passe `--check` mais est laid n'est pas fini.
5. Ton fichier doit rester importable et fonctionnel ; changements incrémentaux. Rapport court : `agents/iter_N/reports/<agent>.md`
   (a) fait, (b) imparfait (honnête), (c) Demandes.
6. Blender 5.3 : actions à slots (pas `action.fcurves`), `media_type='IMAGE'` avant `file_format='PNG'`, `use_nodes` des mondes déprécié.
   Skills : `/home/user/DevWeb/.claude/skills/blender-*/SKILL.md`. Lance Python : `cd 3d && .venv/bin/python …`.

## Faits techniques (mesurés)
- Source : `3d/assets/spring_dl/spring/spring/spring.blend` (426 Mo, gitignoré ; textures en chemin absolu : ne pas déplacer).
  Import = **append** `bpy.data.libraries.load(SRC, link=False)` de la collection `CH-spring` (3,4 s ; PAS de lien/override).
- **Spring mesure 1,37 m** (z 0→1,37), regarde **-Y**, gauche = **+X**, unités m, **24 fps** (le .blend est à 60 : forcer).
- `hide_render` des collections déjà correct ; ne rendre jamais `spring.geo.hair_proxy` ni `spring.rig.*`.
- Armature `RIG-Spring` (2259 os BlenRig). Retirer l'action de repos `RIG-SpringAction` avant de poser. NE JAMAIS assigner/modifier les
  actions `zrig_*` (câblées dans des contraintes ACTION). Seule action utile : `Spring.facials_spread` (27 marqueurs, poses de visage).
- **Interdits** : écrire `pose_bone.rotation_mode` (piloté par driver `ROT_MODE`) ; poser avec des valeurs locales devinées
  (axes locaux roulés) : **positions MONDE**, vérifiées par `pb.matrix` mesurée.
- **IK/FK (BlenRig, inversé)** : `properties_arm_L/R['ik_arm_*']`, `properties_leg_L/R['ik_leg_*']` : **0.0 = IK, 1.0 = FK**.
  Défaut conservé : bras/jambes IK (0.0), torse (`properties_torso['ik_torso']`) et tête (`properties_head['ik_head']`) FK (1.0).
- Scripts du .blend désactivés et on ne les réactive pas : les 528 drivers scriptés sont des expressions simples ; seules 3 cibles
  de driver sont non résolues (`RIG-Spring.pass_index`, `hide_viewport` des 2 `SIM-Hair_sim.*`) : sans effet.
- Cheveux/fuzz = particules (≈62 % du coût fixe d'une image) ; exposer un LOD (`set_particle_lod`).
- **Assets tiers** : textures `TEX_spring_*` OK (Blender Studio, CC-BY). **Interdits** (licence non vérifiée) : HDRI `rocky_ridge`
  et textures `maps/fabrics/*`, `maps/grunge/*` : ne pas les utiliser dans nos rendus (les matériaux Spring qui les référencent restent
  tels quels en it.4 ; signaler dans le rapport lesquels). **Aucun téléchargement** en it.4.
- Crédit obligatoire (`credits.txt`) : « Spring - Blender Foundation | studio.blender.org | CC-BY 4.0 ».
- Rendu final : **1080p max, 24 spp, denoise, pas de 4K**, budget 3-5 h CPU au total.
