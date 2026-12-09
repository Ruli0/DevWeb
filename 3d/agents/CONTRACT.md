# Contrat commun (lu par TOUS les agents)

**LIS AUSSI `3d/CONTEXT.md`** : décisions validées par l'utilisateur (projet « Mila au café » : style anime, ombrage cel,
décor café, 5 doigts, bouche synchronisée sur un son, 8 itérations). Il prime sur les directions précédentes.
**Rendus** : une file d'attente limite à 2 rendus simultanés (`[QUEUE]` s'affiche si tu attends). Reste en 640×360 pour tes
tests ; ne contourne pas la file ; ne lance jamais de rendu en boucle (>3 images) : choisis tes frames clés.

Projet : un personnage 3D stylisé, humanoïde, animé et rendu avec Blender (bpy 5.3, Cycles). Code dans `3d/studio/`.
Objectif final : **un rendu le plus proche possible de la perfection** (forme, mouvement, matière, visage).

## Règles d'or
1. **Tu possèdes UN fichier** (voir ton rôle). Tu ne modifies QUE ce fichier. Jamais `common.py`, `skeleton.py`,
   `pipeline/*`, ni le fichier d'un autre agent. Si tu as besoin d'un changement ailleurs : écris-le dans ton rapport
   (section « Demandes »), l'architecte tranchera.
2. Tu écris du Python Blender (`bpy`, `bmesh`, `mathutils`) ; Blender 5.3 : actions à slots (utilise `key_rot`/`key_loc`
   de `common.py`), pas de `action.fcurves`.
3. Tu lis `agents/iter_N/FINAL.md` (direction de l'architecte, déjà challengée par le critique) et les images
   `out/studio/iter_{N-1}/` (sheet.png, full.png, three_quarter.png, face.png, clip_*.mp4 frames dans clip_full/, clip_face/).
   **Regarde les images avec l'outil Read** avant de coder : juge le résultat réel, pas ton intention.
4. **PREUVE VISUELLE OBLIGATOIRE** (leçon de l'itération 1 : des modules « OK au check » avaient des défauts visibles) :
   avant de rendre ton rapport, lance `cd 3d && .venv/bin/python pipeline/build_character.py --iter <ton n° 8x> --stills`
   (~30 s, 3 images : out/studio/iter_<n°>/{full,three_quarter,face}.png ; `--frame N` pour une autre pose),
   REGARDE les images avec Read, corrige, recommence. Ton rapport cite ce que tu as vu et ce qui reste faux.
   Un module qui passe `--check` mais est moche à l'image n'est PAS terminé.
   Skills Blender disponibles à lire (SKILL.md) : `/home/user/DevWeb/.claude/skills/blender-*/SKILL.md`
   (blender-core d'abord ; facial-shapekeys, character-rigging, animation, pbr-materials, hair-grooming,
   lighting-lookdev, clothing selon ton rôle). Ce sont des conseils d'API Blender 5 : applique-les à NOTRE structure.
   Check seul (sans rendu) : `cd 3d && .venv/bin/python pipeline/build_character.py --iter 99 --check` (~6 s, sans rendu).
   Tu peux rendre UNE image pour vérifier ton travail : ajoute `--iter 90<N°agent>` et regarde `out/studio/iter_xxx/*.png`
   (le rendu complet prend ~4 min, évite-le ; préfère `--check`). Plusieurs agents travaillent en parallèle :
   un module cassé d'un autre n'empêche pas ton check (erreurs isolées) — ne le « répare » pas.
5. Ton fichier doit TOUJOURS rester fonctionnel : un échec de ton module = ton travail est ignoré pour l'itération.
   Fais des changements incrémentaux et teste après chaque étape importante.
6. Termine par un rapport court dans `agents/iter_N/reports/<ton_role>.md` : (a) ce que tu as changé et pourquoi,
   (b) ce qui reste imparfait (honnête, précis), (c) Demandes aux autres/à l'architecte.
7. Pas de dépendance réseau, pas d'assets externes : tout est procédural.

## Conventions techniques
- Z haut, le personnage regarde -Y, +X = gauche. Hauteur 1.8 m. Unités = mètres. Frames 1→48, 24 fps, un cycle bouclable.
- Squelette (voir `studio/skeleton.py`, `BONES`) : root, hips, spine, chest, neck, head, thigh/shin/foot.L/R,
  shoulder/upperarm/forearm/hand.L/R. Rotation autour de X local = balancer avant/arrière.
- Objets liés aux os par `bind_rigid` (rigide) ou `bind_weights` (skin lisse) puis `finish(ctx, obj, '<mat>')`.
- Étiquettes matériau `obj['mat']` : skin, hair, eye, teeth, tongue (→ materials_skin.py) ; cloth, shoe, accent (→ materials_outfit.py).
  Les agents formes peuvent créer de nouvelles étiquettes ; ils les listent dans leur rapport, un agent rendu les gère.
- Contrat facial : `Head` (dense), `Eye_L/Eye_R`, shape keys sur `Head` ; voir en-têtes de `shapes_head.py`, `face_*.py`.
- **Style anime (itération 3)** : `studio/toon.py` (ombrage cel + contours, écrit et testé par le chef de projet) est possédé par
  materials-stage (qui possède donc 3 fichiers : toon.py, materials_outfit.py, stage.py). Les autres modules l'importent en lecture
  seule (`from . import toon`, en try/except avec log `[TOON-FALLBACK] <module>`). **Couleurs : sRGB pour tint/rim/outline/cel_material ; LINÉAIRE
  pour color_socket (utiliser `toon.lin(hex_srgb)`)** : une couleur sRGB passée telle quelle en linéaire sort délavée (bug trouvé et corrigé).
- Propriété des os animés : anim_locomotion = root,hips,spine,chest,thigh*,shin*,foot* ; anim_secondary = shoulder*,upperarm*,forearm*,hand*,neck,head.

## Qualité attendue
Précis, mesuré, vérifié visuellement. Pas de gadgets : chaque ajout doit améliorer ce qu'on VOIT à l'image.
