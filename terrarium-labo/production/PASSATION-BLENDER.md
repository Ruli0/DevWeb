# Passation : reprendre le projet dans une session locale (PC + Blender)

_Écrit le 4 déc. 2026. Branche : `claude/terrarium-tiktok-videos-ar8yiy`. Dossier : `terrarium-labo/` (copie de `terrarium/`, jamais modifiée)._

## Où on en est
Vidéo test : dialogue « amis-legumes » (`videos/dialogues/amis-legumes-hb.json`, 3 personnages : Michael blond/costume rayé, Onyx brun, Lewis cheveux blancs + lunettes ; voix anglaises Kokoro ; décor plage au coucher de soleil). Plusieurs voies testées, toutes dans `essais/` :
- `essais/2d5/` : portraits IA découpés posés comme cartons dans un décor 3D + visages animés (V3 « plage » : la plus fidèle aux portraits, corps figé).
- `essais/lowpoly2/` : personnages low poly niveau PS2 (têtes texturées par les portraits). **L'utilisateur trouve ça « vraiment top » sur les têtes, mais n'aime pas les corps.** 10 variantes de bustes/bras dans `essais/lowpoly2/variantes/` : il n'a pas encore choisi.
- `essais/hybride/` : portrait en relief décimé (look PS2 facetté). `essais/forme/` : axes de qualité (netteté Real-ESRGAN, profondeur, yeux, mains par couches, bouche, voix).
- **Nouvelle piste (la plus prometteuse)** : modèles 3D générés par IA à partir des portraits (Tripo : très beau mais export payant ; alternatives gratuites : Hunyuan3D 2.1, TRELLIS, TripoSR sur Hugging Face). Un échantillon exporté de Michael (20 k triangles, texture 1024, sans rig) est dans `essais/tripo/michael-sample.glb` : look PS2 correct, visage trop grossier → idée : garder corps/costume/mains et **reprojeter le portrait** sur la face avant (comme dans lowpoly2), poser un squelette simple dans Blender, animer mâchoire/bouche par shape keys.

## Pourquoi une session locale
La session cloud n'a pas de GPU et ne voit pas le PC. Sur le PC de l'utilisateur (Windows, **pas de carte graphique dédiée**, puce graphique intégrée) : Blender est installé. Blender (EEVEE, puce intégrée) rendra bien plus vite que le rendu logiciel du cloud ; rendu par `blender -b -P script.py`.

## Ce qui est dans le dépôt / ce qui manque
Dans git : tout le code (`scripts/`, `essais/*/` sauf vidéos), les spécifications, les voix `videos/dialogues/amis-legumes-hb/l1..l11.wav` et `anim.json` si présents (vérifier avec `git ls-files`), `essais/tripo/michael-sample.glb`.
**Non versionnés (à fournir par l'utilisateur ou à régénérer) :**
- Portraits `videos/dialogues/images/{michael,onyx,lewis}/base.png` (1080×1920, images IA de l'utilisateur) et découpes (`essais/2d5/decoupe2/`, régénérables avec rembg).
- Agrandissements (`portrait4x.png`, `visage4x.png`) : régénérables (Real-ESRGAN, voir `essais/forme/nettete/`).
- Modèles lourds (ONNX, `.pth`, Kokoro dans /tmp/voix-modeles), vidéos MP4.
- Modèles 3D que l'utilisateur obtiendra de Tripo/Hunyuan3D (`.glb`).

## Règles de l'utilisateur (à respecter)
Réponses courtes en français ; ne rien publier soi-même ; ne jamais demander de mot de passe ; toute vidéo à voix générée : « contenu généré par IA » (légende + réglage TikTok, pas de texte à l'écran) ; zone sûre TikTok (rien au-dessus de y 290 ni sous y 1480, contenu entre x 80 et 900) ; commit + push après chaque changement sur sa propre branche ; plans lents, frontaux (≤ 8°) ; les personnages entrent un par un à leur première réplique ; plan final « aura » (les trois sourient, dents blanches, image figée) ; sous-titres jaunes petits en bas (y ~1380).

## Prompt à coller dans la session locale
> Lis `terrarium-labo/production/PASSATION-BLENDER.md`, puis fais l'inventaire de ce qu'il y a sur ce PC : version de Blender (`blender --version`), puce graphique, fichiers fournis. Ensuite : (1) importe `essais/tripo/michael-sample.glb` dans Blender, reprojette le portrait `videos/dialogues/images/michael/base.png` sur la face avant, pose un squelette simple (cou, épaules, bras), crée des shape keys pour la bouche (ouverte, fermée, sourire) et rends un test de 3 secondes avec EEVEE sur le décor plage au coucher de soleil. (2) Si le résultat est bon, applique la même chaîne à Onyx et Lewis à partir des modèles `.glb` que l'utilisateur te fournira, puis rends le dialogue complet (`amis-legumes-hb.json`) avec les voix, les sous-titres (`scripts/sous-titres.py`) et le sound design (`scripts/sound-design.py`). Montre les résultats à l'utilisateur au fur et à mesure.
