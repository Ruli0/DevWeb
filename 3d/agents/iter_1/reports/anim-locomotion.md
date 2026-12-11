# anim-locomotion – iter 1
## (a) Changements
- Réécriture complète de `studio/anim_locomotion.py` : un keyframe par frame (48+1), boucle f1 = f49 exacte.
- IK analytique de jambe (loi des cosinus, plan sagittal), genou plié uniquement vers l'avant ; cycle 58 % appui / 42 % transfert,
  amplitude cheville ±0.18 m, attaque talon (-12°), pied à plat, déroulé jusqu'à +25° (pivot orteil), levée de pied 5.5 cm.
- Bassin : loc y (vertical) = -0.04 + 0.010·cos(2p) (bas aux contacts), loc x = -0.012·cos(p) (transfert de poids sur la jambe d'appui),
  rot y = -6°·sin(p) ; spine rot y = +7°·sin(p), chest +7°·sin(p) (torsion monde du chest ≈ +8°, opposée au bassin) ; spine x = +3° (lean avant).
- Signes MESURÉS par script (queue d'os en monde) : thigh/shin/foot rot x POSITIF = vers +Y (arrière), négatif = avant ; hips rot y positif =
  hanche gauche recule (donc l'inverse de FINAL : bassin = -6°·sin, torse = +7°·sin) ; hips loc y = vertical, loc z+ = avant ;
  spine x+ = penché vers l'avant. FINAL disait « thigh.L.x = A·sin(p), positif = genou vers -Y » : FAUX, c'est vers +Y.
  Pour anim_secondary : upperarm.L en opposition de la jambe gauche = même convention (x négatif = vers l'avant, jambe gauche avant à p=π/2) ;
  chest monde y ≈ +8°·sin(p) => neck y ≈ -4.5°·sin, head y ≈ -3.5°·sin pour stabiliser (signe inverse de FINAL).
- Mesures : fraction de jambe max 96.6 % de 0.86 m (< 98 %) ; genou toujours en avant (-0.11 à -0.22 m par rapport à la hanche-cheville) ; contacts : min z des os foot = 0.040 en appui.
## (b) Imparfait
- Min z des os foot en appui = 0.040 (critère visé ≤ 0.03) : le pied au repos a sa queue à z 0.04 avec cheville à 0.09 ; descendre la cheville
  enfoncerait la chaussure. À trancher selon la géométrie de chaussure de shapes_body (si la semelle est à z 0 en repos, c'est bon).
- Plan sagittal seulement : pas de correction latérale (les pieds restent à x = ±0.09 monde, le bassin dérive de ±1.2 cm, négligeable), pas d'inclinaison latérale du bassin.
- Bassin abaissé de 4 cm en moyenne par rapport au repos (nécessaire pour ne pas tendre les jambes) : le haut du corps est plus bas que la pose de repos.
## (c) Demandes
- anim_secondary : signes de torsion inversés par rapport à FINAL (voir ci-dessus). shapes_body : sole de chaussure à z = 0 quand foot est dans la pose de repos.
