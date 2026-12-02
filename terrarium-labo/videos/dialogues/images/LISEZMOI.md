# Images des personnages (à générer avec un outil d'images IA)
Par personnage, dans `recruteur/` et `candidat/` (1080×1920, même cadrage, même fond, seule la bouche / les yeux changent) :
- `base.png` : bouche fermée, regard caméra (obligatoire)
- `m1.png` : même image, bouche mi-ouverte
- `m2.png` : même image, bouche grande ouverte
- `yeux.png` : même image, yeux fermés
Lancer : `node scripts/dialogue-images.js videos/dialogues/entretien-1.json` (`--apercu` pour la planche).
