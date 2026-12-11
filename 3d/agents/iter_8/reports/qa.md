# C3 QA numerique (LOT 2) - `studio_spring/check_it8.py`
## Fait (mesure)
- `check(shot_blend, out_dir=None, meta=None, only=None) -> dict` + CLI (`.venv/bin/python studio_spring/check_it8.py out/spring/iter_8/shots/S*.blend`, code retour 0/1), 0 rendu, ~20-30 s et 1,1-1,8 Go par plan. JSON `out/spring/iter_8/qa_<Plan>.json` (`ok`, `blocking`, `warn`, `metrics`, `vmhwm_gb`). `--stub X.blend` fabrique un plan factice.
- Criteres : cles impaires/actions zrig (hors animation interne GEO* Spring), rig non deplace, glissement semelle (sommets semelle, appui z<12 mm), pied z<-5 mm, vitesse (pic lisse <= 0,70 m/s), cadence (>=4 pas, 100-140), mains (flip, echelle<0 de hand_ik_ctrl, bouts de doigts enfonces >5 mm dans pull/pantalon, paume-battant [0,8] mm + enfoncement <3 mm), prop vs murs/patere (BVH, >5 mm), exclusion veste/prop (jamais les deux, pas de bascule dans un plan, ecarpe visible), regard (pupille vs cible), acceleration tete (pic > 3 sigma), clignements (5-7 frames, >=1 hero), cadrage (centre bbox dans le tiers central), RAM <= 7,5 Go.
- Valide sur plans factices (marche + regard + prop + faux battant) ET mutations : cle impaire, veste+prop visibles, main R retournee, glissement 57 mm, marche trop rapide -> tous detectes ; plan sain passe. Contact paume-battant mesure 3,0 mm (cible 3 mm). Puis sur les vrais `shots/*.blend` de C2.
## Resultats sur les plans actuels (blends de C2, etat en mouvement)
- S4 : OK (0 defaut ; regard median 2,0 deg, max 2,7 ; 1 clignement de 6 frames ; sourire non mesure ici).
- S1 : seulement `framing` (centre x 0,56-0,72 > tiers central) ; marche 0,62 m/s, glissement 0,009 mm.
- S2 : `hand_door` (aucune frame paume-battant dans 0-8 mm, min 126 mm : pas de contact) + `framing` (x 0,33-0,36, limite).
- S3a : `speed`/`cadence` (3 m/s, 720 pas/min : build en echec, ZeroDivisionError dans C1/C2) + framing (x jusqu'a 1,58 = sort du cadre).
- S3b : `feet_slide` 250 mm/frame, `speed` 2,8 m/s (stub : anim_scene absent) + framing.
- S5 : `eye_angle` (median 3,4 deg vs PHIL_HEAD 2.24,0.35,1.15 par defaut, max 3,7 : cible possiblement differente) + framing (x=0,30, limite).
## Imparfait / choix
- « mains/corps >= 5 cm » : litteral impossible (bras le long du corps : bouts de doigts a ~49 mm de la cuisse en permanence) -> bloquant = bout de doigt enfonce > 5 mm ; distance < 50 mm = avertissement seulement.
- Regard : cible requise (`scene['it8_meta']['gaze_targets']`, hero S4 -> camera, S5 -> PHIL_HEAD par defaut) ; sinon « non verifie » (avertissement, non bloquant). Saccades voulues (<=6 deg) toleres : bloquant = median > 3 deg ou pic > 7,5 deg.
- Particules de veste `show_render=True` alors que la veste est cachee (S3b, S4, S5) : avertissement (objet cache = non rendu) ; `set_particle_lod` les reactive probablement.
- `framing` applique litteralement (tiers central) : bloque la marche S1 ; `meta center_x` permet d'elargir.
## Demandes
- C2 : ecrire `scene['it8_meta']=json.dumps(dict(shot, jacket, hero, door, gaze_targets=[[f,[x,y,z]]], door_contact_frames))` avant la sauvegarde, pour un regard verifiable sur tous les plans.
- Coordinateur : relancer apres C1/C2 (`check_it8.py out/spring/iter_8/shots/S*.blend`, sous `flock /tmp/test.lock`).
