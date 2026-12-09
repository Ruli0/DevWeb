# shapes-head – iter 1
## (a) Fait
- Head : sphère UV 128x96 (~12 150 sommets) remappée par un profil de coupes (superellipses n=2.4, cardinal Hermite) puis
  déformations gaussiennes : arcades, orbites aplanies autour des globes, joues, arête/corps/pointe/ailes/narines du nez,
  philtrum, lèvres sup/inf, fente + commissures, creux sous la lèvre, menton. Anneaux réguliers autour de la bouche (pas ~4 mm).
- Objets : Head (skin), Eye_L/R (eye, r 0.018, pôle -Y, origine au centre), Brow_L/R (hair, arqués, origine au centre),
  Ear_L/R (skin), Hair_Cap (hair, coque en normales avec ligne d'implantation), Hair_Lock_F1/F2/F3 (frange asymétrique, raie +X),
  Hair_Lock_SL/SR, Hair_Lock_BL/BR (7 mèches, hair, subsurf 1). Tous dans ctx.meshes, rigides sur `head`. Pas de Mouth_*/Teeth/Tongue.
- ctx.landmarks (mesurés sur le maillage) : chin (0,-0.0753?,1.53) point bas, nose_tip (0,-0.122,1.639), mouth_center (0,-0.094,1.585) [fond de fente],
  lip_upper (0,-0.101,1.5925), lip_lower (0,-0.100,1.5785), mouth_corner_L/R (±0.027,-0.088,1.585), eye_L/R (±0.0375,-0.086,1.69),
  brow_L/R (±0.038,-0.099,1.728), ear_L/R (±0.093,0,1.665), jaw_pivot (0,-0.01,1.60), crown (0,0,1.80). Le print `[LANDMARKS]` les affiche au build.
- Validé : --check OK, materials_missing vide.
## (b) Imparfait
- Visage long (tête 0.27 m imposée) : front haut, menton encore un peu pointu ; pointe du nez 4 mm plus avancée que la cible.
- Mèches latérales/arrière peu lisibles en face (la frange est la seule bien visible) ; coque de cheveux lisse.
- Lèvres/bouche modelées mais lecture dépendante de la lumière (SSS plat). Oreilles = simples ellipsoïdes.
- Dans le rendu iter_0-style frame 12 le crâne est ~5 cm plus bas que la caméra face (animation/pose), à vérifier côté stage/anim.
## (c) Demandes
- materials_skin : Hair_Cap/Lock_* et Brow_* = label hair ; Ear/Lid = skin. Rendre les lèvres un peu plus rosées (zone z 1.575-1.595) aiderait la lecture.
- face_expressions : utiliser ctx.landmarks (mouth_corner_*, jaw_pivot) ; mouth_center est au fond de la fente (y -0.094), lèvres à -0.100.
