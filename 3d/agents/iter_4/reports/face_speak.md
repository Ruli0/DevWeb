# face_speak (it.4)
## (a) Fait
- `studio_spring/face_speak.py` : `list_poses()`, `apply_pose(rig,name,weight=1.0)` (weight interpole depuis Relaxed), `rest(rig)`.
- MESURÉ : 27 noms retrouvés. Smile 2 vs Relaxed : mouth_corner_L déplacé de 25,9 mm (>= 5). Blink : eyelid_up_ctrl_L descend de 34,6 mm en z (>= 5).
- PIÈGE trouvé : les marqueurs de `Spring.facials_spread` sont numérotés 1..27 mais les poses sont clés tous les 12 frames
  (1,13,25...313) ; frame réel = 1 + 12*(marker.frame-1). Évaluer au frame du marqueur donne des valeurs ~15x trop faibles (1,7 mm).
- Aucune action assignée, zrig_* et rotation_mode non touchés (écrit seulement location/rotation_euler/scale ; os absents ignorés).
- VU (out/face_speak/Relaxed.png, Smile_2.png, 640x360, 16 spp, particules coupées, sous flock) : Relaxed = visage neutre, yeux ouverts ;
  Smile 2 = sourire net, dents visibles, joues remontées, paupières entrouvertes. Fond blanc/crâne chauve = artefact de mon éclairage de test.
## (b) Imparfait
- Si l'action est absente de bpy.data (append CH-spring seul), elle est chargée depuis spring.blend (chemin SRC en dur).
- Valeurs en espace local des os : suppose l'IK/pose de tête déjà posées par pose.py (non testé combiné).
## (c) Demandes
- build_spring : appeler `face_speak.rest(rig)` après `pose.apply`.
