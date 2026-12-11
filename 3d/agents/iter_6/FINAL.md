# FINAL it.6 - reponse a CRITIQUE.md (retenu / rejete) + consignes par agent

Remplace DIRECTION.md en cas de conflit (DIRECTION reste la reference pour les FAITS mesures). Contrat : `agents/CONTRACT.md` ; **un seul rendu a la fois sous `flock /tmp/render.lock`**, 3 images max par agent, tests <= 640x360, un agent = un fichier dans `3d/studio_spring/`.

## 1. Decisions imposees
- `COUNTER_TOP = 0,92` (constante `cafe_layout.py`) ; **Phil au sol (z=0), pas d'estrade**, ratio Phil/Mila 1,17 ; Phil `rot_z = -90 deg` (regarde -X).
- **Mila JAMAIS deplacee ni tournee** ; regard vers Phil : **tete + yeux, yaw <= 45 deg** (yeux seuls au-dela).
- Union Jack -> **materiau coton neuf uni** (pas de remplacement d'image). Tablier = **bavette peinte** (pas de geometrie). Chaussures/shorts non traites.
- `credits.txt` : + « Phil - Sprite Fright, Blender Studio | CC-BY 4.0, modifie ».
- VmHWM mesure avec Phil pose et **cheveux full** (sur `cup`). Plan large recadre : Phil entier, mains visibles.

## 2. Point par point
| # | Point CRITIQUE | Verdict | Reponse |
|---|---|---|---|
| 1a | Plan large : Phil coupe au bord, sans mains | RETENU | camera `wide` decalee de +0,5 a +0,8 m en X ou focale 28 -> 35 mm ; critere : tete, buste et 2 mains de Phil dans le cadre avec marge >= 3 % ; Mila entiere |
| 1b | Ne pas deplacer/tourner Mila ; ne pas demander Phil de face (-Y) | RETENU | contradiction actee ; Phil a -90 deg |
| 1c | Yaw tete Mila ~90 deg risque | RETENU | tete+yeux <= 45 deg, plan visage en 3/4 ; rendu `face` valide EN PREMIER (Phil masque) |
| 1d | Zone derriere le comptoir visible par le bout ouvert ; estrade/mur vus | RETENU | estrade supprimee ; le mur droit (X1) est repousse et teste en projection camera (le mur visible derriere Phil doit etre plein) |
| 1e | Alternative : deplacer camera/comptoir, pas Mila | RETENU comme repli | si le 3/4 echoue : camera, jamais Mila |
| 2a | Estrade 0,12 porte le ratio a 1,26 et s'ajoute a l'image | REJETE (mon choix DIRECTION) | remplace par comptoir 0,92 : epaule 1,02 = comptoir + 0,10 |
| 2b | Ne pas mettre Phil a l'echelle | RETENU | echelle 1,0 imposee, pas de repli <1 |
| 3a | Union Jack : repli matériau neuf | RETENU en premiere intention | pas d'essai image ; test : 0 noeud `phil_shirt_logo*` |
| 3b | Tablier geometrique a couper | RETENU | bavette peinte = ajout d'un masque/couleur dans le materiau t-shirt (zone poitrine/ventre via coordonnees objet) |
| 3c | Chaussures/shorts non demandes | RETENU | `hide_render` jamais touche ; verif par projection que les pieds sont derriere le comptoir |
| 4 | Credits Phil + « modifie » | RETENU | critere de `check_phil` ; rappel generique video + .glb (it.8) |
| 5 | RAM : mesurer pose + cheveux full ; pas de 1080p/spp>16 | RETENU | VmHWM <= 10 Go sur `cup` cheveux full (si > 10 : half) ; Phil masque sur `face` |
| 6 | Couper : espresso, chaussures, tablier geo, visage anime, doigts refermes, estrade | RETENU en entier | agent E supprime ; doigts : mains semi-ouvertes posees ; visage Phil neutre |
| - | Ordre | RETENU, fusion avec l'ordre imposé | voir 4 |

## 3. Ce que JE modifie (architecte)
- `cafe_layout.py` : **constantes seulement** : `COUNTER_TOP` 1,02 -> **0,92** (tasse, soucoupe, expresso, bouteilles, anchors en derivent : re-mesure), `MILA_SPOT.x` -0,3 -> +0,7, `X1` 3,2 -> 3,6 (dos de Phil >= 0,3 m du mur), `table_cup.x` ~ 1,65 ; + anchor `phil_spot` ((2,24 ; 0,35 ; 0) a re-mesurer). Rien d'autre dans ce fichier.
- `build_cafe.py` : import Phil (`import_phil`, `phil_outfit`, `phil_pose`), garde `__main__`, 3 plans, LOD cheveux par plan (wide half, face full avec Phil masque, cup full pour la mesure RAM puis half si > 10 Go), `report.json` (temps, VmHWM par plan, `phil_height`, `forbidden_assets` Spring+Phil), `credits.txt` (+ ligne Phil).
- `cafe_lighting.py` : **uniquement si necessaire** (apres le wide) : camera `wide` (position +0,5..+0,8 m en X ou 35 mm), rim/key sur Phil ; sinon intact. L'architecte est le seul a le modifier.

## 4. Ordre de build
1. `import_phil` + credits + t-shirt (A, B) ; 2. architecte : constantes layout (COUNTER_TOP 0,92...) ; 3. **1 rendu `face` 640x360 (Phil masque, Mila tete+yeux vers +X)**, Read : go/no-go du regard ; 4. `phil_pose` (C) ; 5. wide recadre ; 6. face 1280x720 ; 7. cup ; 8. `check_phil` (D).

## 5. Agents
### A. `import_phil.py` (1er)
- **Tache** : append `CH-phil` seulement (`libraries.load(link=False)`), pas de monde/scene ; `place` ; LOD cheveux ; masquage ; propriete `Quality` ; credit. Ne touche jamais Spring.
- **Signatures** : `append_phil(scene) -> SimpleNamespace(rig, geo_objs, hair_objs, height, forbidden_assets: list[str], unresolved_drivers: list[str], root)` ; `place(ns, loc: tuple, yaw_deg: float) -> None` ; `set_hair_lod(ns, level: str) -> None` ('full'|'half'|'off', sur `rendered_child_count` des systemes `base`/`thin`/`loose`) ; `set_visible(ns, visible: bool) -> None` ; `set_quality(ns, q: int) -> None` ; `credit_line() -> str`.
- **Criteres** : append < 5 s (mesure 1,3 s) ; hauteur 1,60 +- 0,03 ; 0 objet Spring renomme ; `forbidden_assets == 0` ; 0 image manquante (8 packed) ; apres `place(.., (3,0,0), -90)` `IK-Wrist.L` monde = rotation attendue a 1 mm ; `set_visible(False)` -> 0 objet Phil rendu ; `credit_line()` contient « Sprite Fright » et « CC-BY 4.0, modifie ».

### B. `phil_outfit.py` (apres A)
- **Tache** : `neutralize_shirt` : remplacer `phil.shirt` par un Principled coton neuf (creme #E6DCC8, roughness >= 0,6, bump tissu discret) ; **bavette peinte** : meme materiau, melange par coordonnees objet (z 0,62-1,15, y avant) vers brun cafe #4A3326 / vert profond, bord doux 2 cm ; sans image, sans copie de geometrie. Shorts, chaussures, peau, cheveux : intacts.
- **Signatures** : `neutralize_shirt(ns) -> dict` (`{'logo_nodes_left': int}`) ; `paint_apron(ns, color=(0.29,0.2,0.15)) -> dict` ; `dress(ns) -> dict`.
- **Criteres** : **0 noeud image `phil_shirt_logo*`** et 0 pixel Union Jack ; materiaux ajoutes sans image externe ; rugosite >= 0,6 ; 0 nouvel objet ; 1 rendu 640x360 du buste (Read) : t-shirt creme + bavette lisibles, pas de bruit.

### C. `phil_pose.py` (apres layout et test face)
- **Tache** : poses `barista_idle` (leger penche, mains posees sur le comptoir a 0,92) et `place_cup` (main droite pose/tient la tasse a `table_cup`) en **positions MONDE** (`pb.matrix`), IK bras actif (`ik_*_arm = 1.0`), `IK-POLE-Arm.*` vers l'arriere-exterieur, `MSTR-Spine_Chest` penche 8-15 deg, `FK-Head`, regard `MSTR-TGT-Eyes` -> tete de Mila ; jamais `rotation_mode` ; jamais actions `RIG.*`. Visage neutre.
- **Signatures** : `apply(ns, name: str = 'barista_idle', **kw) -> None` ; `look_at(ns, world_point) -> None` ; `POSES: dict`.
- **Criteres** : poignets <= 2 cm de la cible ; longueurs de bras +-2 % ; **0 intersection > 5 mm avec le comptoir** (sommets evalues vs boite) ; epaule >= comptoir + 0,10 ; angle regard-Mila < 5 deg ; pieds inchanges ; temps de pose < 2 s.

### D. `check_phil.py` (dernier, sans rendu, < 40 s, sous flock s'il ouvre Spring)
- **Signature** : `check(images_dir: str | None = None) -> dict` ; CLI `python studio_spring/check_phil.py [--images out/spring/iter_6] [--report path.json]`, JSON, code 0/1.
- **Criteres** : ratio Phil/Mila 1,10-1,32 ; Phil dos >= 0,3 m du mur ; Phil entier + 2 mains dans le cadre `wide` (projection camera) ; **Mila non deplacee** (`rig.location`/`rotation` = 0 et bounds identiques a iter_5) ; yaw tete Mila <= 45 deg ; 0 asset interdit (Spring + Phil) ; 0 noeud logo ; credits.txt contient Spring, Poly Haven ET Phil « CC-BY 4.0, modifie » ; **VmHWM <= 10 Go (mesure cup, cheveux full)** ; wide <= 120 s a 1280x720 ; 3 PNG presents.

## 6. Non negociable
Pas d'Union Jack, credits complets, Phil sans intersection avec le comptoir, Mila intacte, VmHWM <= 10 Go.
