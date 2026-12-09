# face-eyes (it.3) - rapport
## Change (studio/face_eyes.py)
- Rayon du globe lu sur Eye_* (defaut 0.028), LID_R = 1.055 x rayon : s'aligne tout seul quand shapes_head passe a EYE_R 0.028.
- Regard mi-clos : bord de paupiere sup. a ~72 deg (iris 53..127) = ~27 % d'iris couvert ; nouvelle paupiere inf. relevee Lid_Lo_L/R (calotte statique, label skin, prefixe Lid_ donc sans contour).
- LidRim_* epaissi (demi-largeur 4 deg, r+0.8 mm) = trait de cils ; label hair (voir demandes).
- Sourcils : decalage de repos bas/relaches/asymetriques (L -4 mm, R -5.8 mm, rot +3/+1 deg), micro-relevage reduit. Regard camera : excursion reduite a 1.8 deg yaw / 1 deg pitch (<= 2). Clignement f20-25 conserve.
## Vu (iter_76 face.png f12 et f22, shapes_head/materials encore ancien/en cours)
- f12 : regard pose mi-clos net, trait de cils sombre continu, paupiere inf. relevee, sourcils bas et asymetriques, 2 catchlights. Sclere visible aux coins.
- f22 : yeux fermes, disque de paupiere propre, clignement visible (>= 1 frame sur 6 sur la sheet).
## Reste faux / non mesure
- Globe encore r 0.018 dans shapes_head (yeux petits) tant que l'agent tete n'a pas livre 0.028 ; ratio hauteur/largeur et distance oeil-sourcil non verifies chiffres sur la geometrie finale.
- Trait de cils en couleur hair (brun fonce), pas noir pur : lum < 0.2 non garanti.
- Le rendu de la peau etait noir sur un de mes rendus intermediaires (materials en cours d'edition par d'autres), OK au dernier.
## Demandes
- materials_skin : label dedie (ex. `lash`, #2A1A2E aplat) pour LidRim_*, ou traiter les objets LidRim_* en noir ; je peux passer le label si l'architecte le confirme.
- shapes_head : EYE_R 0.028 et landmarks eye_*/brow_* (je les lis avec defauts).
