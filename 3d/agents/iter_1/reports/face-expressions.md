# face-expressions (iter 1)
(a) Réécrit face_expressions.py : shape keys sur Head uniquement : `jaw_open` (rotation locale autour de jaw_pivot, poids smoothstep z 1.60->1.53 x y<-0.02, crâne intact, animée 0.04-0.20), `smile` (gaussienne sigma 0.03 autour des coins : +0.008 z, +0.004 x, + léger lift de pommette; tenu 0.45-0.55), `frown` (valeur 0). Repères lus dans ctx.landmarks avec défauts du contrat.
(b) Non vérifié visuellement (check seul, build OK) ; sans dents/langue l'ouverture montre le creux de bouche de shapes_head ; effet dépend de la densité du maillage Head autour des coins.
(c) Demandes : shapes_head doit publier mouth_corner_*/jaw_pivot et avoir des sommets denses autour de la bouche.
