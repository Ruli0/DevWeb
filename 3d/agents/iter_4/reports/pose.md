# pose.md (it.4)
## Fait (MESURE)
- `studio_spring/pose.py` : `set_bone_world` (pb.matrix en monde), `apply(rig,'idle_stand')`, `POSES`, `look_at`. Retire l'action de repos, remet les os a zero, IK=0.0 (bras/jambes), FK=1.0 (torse/tete).
- rotation_mode : identique avant/apres sur les 2259 os (mesure). Jamais ecrit.
- hand_def_L/R en monde (+-0.24, 0.01, 0.50) : 0.349 m de la T-pose (>=0.10) ; z max mains 0.50 < ourlet du pull (0.516) : sous la taille, hors du pull.
- Bottes : z min -0.002 m (GEO_spring_boots.l/r) -> sol a +-1 cm. Pieds legerement desaxes (contrapposto : torse tourne de 2.5 deg, pied R recule de 2 cm).
- `look_at` : os `look` place a la camera (0,-3,1.2).
## VU (1 rendu 640x360, particules coupees, 13 s)
Debout, bras le long du corps, mains gantees sous le pull, regard vers la camera, pieds au sol. Chevelure absente car particules coupees.
## Imparfait
- Un seul pose ; contrapposto tres discret ; rotation de tete seulement via `look` (pas de head_fk explicite).
- Le BVH pull indique mains a 2 mm du pull (manchette), pas de penetration observee a l'oeil.
## Demandes
Aucune. Note : `mathutils.bvhtree` (pas bvh) dans ce Python.
