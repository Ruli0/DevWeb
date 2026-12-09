# anim-secondary iter 2 (rendu --iter 84)
Changé : cinématique §4 exacte, une clé par frame avec p = 2π·i/(f1-f0) (même phase que locomotion ; l'ancien pas de 2 laissait f48 non clé -> 1.05° de torsion tête).
upperarm.L x = +25°·sin p (R opposé), abduction L z -8° / R z +8°, forearm x = -(15° + 25°·fwd) (négatif = coude plié vers l'avant), shoulder ±3°, neck y = -4.5°·sin p, head y = -3.5°·sin p, head x = 1.5°·cos 2p, main retard 0.3 rad.
Mesures (script, monde) : torsion monde head en Z max 0.06° sur 48 frames (<1°). A p=π/2 (f13) : hand.L.tail.y = +0.228 > foot.L.tail.y = -0.342 (bras en arrière, jambe devant : contralatéral OK). hand.L.tail.x = 0.31-0.33 (> 0.23, min 0.309). Coude : forearm >= 15° en permanence.
Vu (three_quarter f13, full f1) : marche contralatérale, bras écartés et pliés, tête droite. En full f1 les bras restent proches du torse (jour estimé ~2-4 px, probablement < 6 px visé).
Reste faux : jour bras/torse en full probablement < 6 px (le torse/manches de shapes_body sont larges, l'abduction -8° est figée par FINAL) ; poignets très discrets ; respiration quasi invisible (neck/shoulders seulement).
Demandes : si le jour reste trop faible, shapes_body doit affiner la manche ou l'architecte autoriser abduction ±11°.
