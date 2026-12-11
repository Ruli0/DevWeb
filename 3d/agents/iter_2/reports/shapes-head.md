# shapes-head iter 2 (rendu --iter 82)
## Change
- Crâne élargi ±0.102, menton arrondi (largeur menton 0.076 = 50 % de la mâchoire), maillage 144x160 (~23k sommets).
- Nez réduit (pointe y -0.1122), orbites aplanies à y -0.0985 (globe affleurant), Brow_* 0.045x0.010, oreilles recalées x 0.101.
- Bouche : lèvres + sillon + coins dans Head ; vertex groups `lip_upper`/`lip_lower`, attribut `lipmask` (repos) ; objet `Mouth_Slit` (label tongue, rigide sur head) comme fente.
- Hair_Lock_SL/SR/BL/BR à 3.2 mm de la peau. ctx.landmarks à jour (chin, nose_tip, mouth_*, lip_*, eye_*, brow_*, ear_*, jaw_pivot, crown).
- Noms créés : Head, Eye_L/R, Brow_L/R, Ear_L/R, Hair_Cap, Hair_Lock_F1-3/SL/SR/BL/BR, Mouth_Slit. Labels : skin, eye, hair, tongue.
## Vu (face.png, caméra attachée à la tête OK)
- Tête entière dans le cadre, large et arrondie ; ratio hauteur/largeur ~282/240 = 1.18 (<= 1.32). Pas de bande sombre à gauche. Sourcils ~40 px chacun.
- Lèvres sup./inf. distinctes et rosées ; mais la fente est PÂLE (matériau tongue clair), pas une ligne foncée nette : critère "ligne foncée >= 40 px" non atteint.
## Reste faux
- Fente de bouche peu contrastée ; Mouth_Slit est rigide (ne suit pas smile/jaw_open). Visage un peu large/plat, yeux = disques blancs sans iris (materials-skin), paupières absentes.
## Demandes
- materials-skin : matériau foncé (#3A1512) pour `tongue`/Mouth_Slit ou lipmask plus sombre à z 1.585 ; face_expressions : parenter/animer Mouth_Slit avec la mâchoire.
