# Landmarks faciaux des portraits (MediaPipe FaceMesh)

## Résultat
FaceMesh (468 points + 10 points d'iris = 478) détecte les 3 portraits en pleine image, du premier coup, sans recadrage (mode "full" dans les JSON). Aucun recalage manuel indispensable.

## Précision observée (overlays + zoom x3 sur les yeux)
- Yeux / paupières : très bonne (contours collés aux paupières, y compris derrière les lunettes de Lewis).
- Iris : bons centres (pupilles bien placées), rayon correct.
- Bouche / lèvres : bonne, lèvres bien suivies ; légère imprécision possible sur les commissures.
- Mâchoire / ovale : correcte, un peu large au niveau des tempes et trop haute au front (le maillage canonique s'arrête au milieu du front, les cheveux ne sont pas couverts).
- Sourcils : le plus faible. Les points sont décalés de quelques pixels (rangée basse un peu trop haute, extrémités externes approximatives). À corriger à la main si on veut animer finement les sourcils.
- Lunettes de Lewis : pas de perturbation de la détection ; les montures ne sont pas modélisées (elles resteront plaquées sur la texture et se déformeront avec le maillage).
- Oreilles, cheveux, cou : hors maillage (à traiter en plan séparé / fond).

## Fichiers
- `landmarks.py` : script reproductible (écrit `<perso>.json` et `overlay_<perso>.png`).
- `<perso>.json` : `points` = [x_px, y_px, z_px relatif] dans l'image 1080x1920 (z négatif = vers la caméra, échelle ~ pixels) ; `indices` (lips, left_eye, right_eye, left_eyebrow, right_eyebrow, left_iris, right_iris, face_oval ; gauche/droite au sens MediaPipe = côté du sujet) ; `triangles` (898, topologie canonique) ; `bbox` [x0,y0,x1,y1].
  Points 468-472 / 473-477 = iris (centre puis 4 points). UV canoniques : `canonical_face_model.obj` (colonnes vt) ; pour plaquer le portrait, utiliser plutôt u=x/1080, v=1-y/1920 par point.
- `overlay_<perso>.png` : maillage jaune + points colorés, recadré sur le visage.
- `canonical_face_model.obj` : topologie/UV de référence (GitHub google/mediapipe).

## Commandes
```
python3 -m venv /tmp/venv-landmarks && /tmp/venv-landmarks/bin/pip install uv
/tmp/venv-landmarks/bin/uv python install 3.12      # mediapipe 0.10.14 n'a pas de wheel 3.13
/tmp/venv-landmarks/bin/uv venv --python 3.12 /tmp/venv-lm312
/tmp/venv-landmarks/bin/uv pip install --python /tmp/venv-lm312/bin/python mediapipe==0.10.14 opencv-python-headless "numpy<2"
/tmp/venv-lm312/bin/python landmarks.py [michael onyx lewis]
```
(`UV_NATIVE_TLS=1` si besoin pour le proxy.) Tourne en quelques secondes sur CPU.

## Limites
- z est une estimation du modèle (profondeur d'un visage générique), pas une mesure.
- Pour une tête qui tourne, le plaquage de texture frontale s'étire sur les côtés : limiter à ±10-15 degrés.
- Bouche fermée dans les portraits : l'intérieur (dents, langue) n'existe pas dans la texture, à ajouter.
