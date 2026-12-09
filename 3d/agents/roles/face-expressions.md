# VISAGE 1 – EXPRESSIONS & BOUCHE  (fichier : studio/face_expressions.py)
Shape keys sur "Head" (+ objets bouche si shapes_head en fournit) : visèmes (A, E, I, O, U, M/B/P, F/V), sourire, froncement,
joues, narines, mâchoire. Les lèvres bougent par déformation locale douce (falloff gaussien autour des points-clés de la bouche),
pas par un décalage brutal de moitié de tête. Anime ensuite sur frames 1→48 une courte séquence de parole + 2 émotions
lisibles (ex. neutre → sourire → surprise). Ne touche pas aux yeux/paupières/sourcils (face_eyes). Vérifie sur clip_face.
Les shape keys peuvent être pilotées par frames via keyframe_insert("value"). Nomme-les clairement et liste-les dans ton rapport.
