# fix_hands (anim_scene.py)
Defaut : hand_body (bouts de doigts jusqu'a 28 mm dans le pull, S3a frames 26-28 ; S3b R frame 22 15 mm).
Fait : build_rack_approach : mains plus ecartees/en avant (x 0,34, reach_fwd 0,36), paume tournee vers l'interieur (ndl), doigts plus vers l'avant, ouverture 0,3 (pouce ne plonge plus dans la manche), pole_x 0,55. build_after_rack : etape 1 de recul L1 = (-0,30,-0,12,0,98) au lieu de (-0,22,0,0,0,95).
Mesure (check_it8, reconstruit en *_new puis remplace) : S3a hand_body_overlap [] (profondeur max 2,5 mm, dist min 1,0 mm), blocking [] ; S3b overlap [] (0 mm), blocking [].
Remplace atomiquement S3a.blend, S3a_draft.blend, S3b.blend, S3b_draft.blend (final/S3a et final/S3b inexistants, aucun PNG).
Imparfait : pas de rendu de test (render.lock tenu par le rendu final, rendu en attente annule) ; geste non regarde sur image : mains plus ecartees, a verifier sur la planche.
