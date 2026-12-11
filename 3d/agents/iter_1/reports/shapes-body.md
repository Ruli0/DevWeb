# shapes-body, iter 1
(a) Réécriture de shapes_body.py : tubes lofts elliptiques (fonction tube + calottes hémisphériques), plus de cônes pointus.
Pièces : blouson Body_Jacket (hem z0.925, col 1.535, demi-largeur 0.172), t-shirt crème Body_Shirt (cloth_shirt) au col, bassin et
jambe pantalon continue hanche->cheville (cloth_pants, skin lisse bind_weights : hanche/cuisse/genou/tibia), cheville peau r0.04,
cou (1.43->1.58) skinné chest/neck/head, épaule sphère r0.058 + manche continue épaule->poignet (r 0.056/0.047/0.0405, lissée
upperarm/forearm au coude), main (paume + poignet + pouce, rigide hand), chaussure = baskets + Foot_Sole (shoe_sole) + Foot_Stripe (accent).
Étiquettes utilisées : skin, cloth, cloth_shirt, cloth_pants, shoe, shoe_sole, accent. 16 840 tris, check OK, materials_missing vide.
(b) Imparfait : aucun rendu vérifié visuellement (check seulement) ; pas de doigts (paume en palette + pouce) ; pas de zip/poches/cargo ;
manche et torse se recoupent au flanc (même matière, peu visible) ; test à 28 deg cuisse / 22 deg bras non fait visuellement ;
le col du blouson (rx 0.066) laisse ~1.8 cm autour du cou, rempli par le t-shirt (à juger au rendu face).
(c) Demandes : materials_outfit doit gérer cloth_shirt, cloth_pants, shoe_sole (fallback cloth sinon, pantalon jaune).
