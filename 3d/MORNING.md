# Mila au café — livraison de la nuit

Vidéo : `3d/out/final/mila_cafe_tiktok.mp4` (1080x1920, 24 fps, 10 s, voix ElevenLabs de l'utilisateur). Crédits : `out/final/credits.txt`.
Plans : rue de nuit (S1) → porte (S2) → portemanteau (S3a) → veste accrochée (S3b) → visage et sourire (S4, 1080x1920) → « Un café, s'il vous plaît » (S5, lèvres sur la voix).
Rendu : Cycles CPU, 720x1280 (S4 en 1080x1920 à 24 échantillons), cheveux complets, débruitage OIDN, 12 images uniques par seconde doublées.

## Limites honnêtes
- Plan de la tasse supprimé (prise de la tasse non validée, doigts traversant) ; Phil n'apparaît pas dans la vidéo.
- Le geste de la veste (S3a) est un bras tendu vers le mur, pas un vrai déshabillage ; la veste n'est jamais vue quittant les épaules (coupe) ; écharpe gardée.
- Synchro labiale : corrélation 0,77 avec l'enveloppe de la voix, lisible comme « elle parle vite » à 12 images/s.
- Cadrage de la porte (S2) modifié à la main dans les .blend (non reproduit par build_night.py).
- Défauts vus : objet brillant non identifié sur le trottoir (S1), fond de bois rayé derrière Mila sur le seuil (S2).
