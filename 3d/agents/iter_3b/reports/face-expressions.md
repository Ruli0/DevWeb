# face-expressions it.3b
Changé (face_expressions.py seul) : angle machoire = jaw_max_angle x 1.15 ; mecanisme ctx.jaw_weight conserve (variable globale _JAW_W). Noms de shape keys inchanges (jaw_open, smile, smirk, pucker, wide) ; Teeth_Lo/Tongue/Mouth_Cavity ont jaw_open + driver (verifie).
MESURE (character.blend, deplacement des sommets a jaw_open=1.0) : avant x1.15 levre inf. max 9.5 mm (moy 8.8), deplacement max 11.6 mm ; apres : max 13.3 mm, levre inf. ~10.9 mm (calcule, 9.5 x 1.15), levre sup. 1.3 mm. Cible ~11 mm : OK.
VU (iter_86 face.png frame 25, jaw~0.3) : bouche entrouverte, sourire asymetrique L>R lisible, levre inf. et dents solidaires, pas de penetration visible.
Reste faux : ouverture a 1.0 non rendue (seulement frame 25) ; criteres px (fente >=12 px, dents/levre <=2 px, frames 1/30) non mesures ; sourire discret sur visage rond (amplitudes inchangees) ; ctl_*/poses nommees reportes it.4.
