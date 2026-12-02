#!/usr/bin/env python3
"""
Incruste des sous-titres jaunes, petits, en bas (hors zone TikTok) sur une vidéo de dialogue déjà rendue (pas de nouveau rendu 3D).
  python3 scripts/sous-titres.py videos/dialogues/<id>.json <video.mp4> <sortie.mp4> [taille=44] [y_bas=1380]
Timing identique au rendu : t0 = 0,25 + somme des (durée wav + pause) ; la durée de chaque sous-titre = celle de la voix (+0,15 s).
Style : DejaVu Sans Bold jaune #FFE94A, contour noir, centré, marges x 80 → 900 (zone sûre).
"""
import sys, json, os, subprocess
spec = json.load(open(sys.argv[1])); video, sortie = sys.argv[2], sys.argv[3]
taille = int(sys.argv[4]) if len(sys.argv) > 4 else 44; ybas = int(sys.argv[5]) if len(sys.argv) > 5 else 1380
d = os.path.join(os.path.dirname(sys.argv[1]), spec['id'])
def t(s): h = int(s // 3600); m = int(s % 3600 // 60); return f"{h}:{m:02d}:{s % 60:05.2f}"
ev = []; cur = 0.25
for i, l in enumerate(spec['lignes']):
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{d}/l{i+1}.wav']))
    txt = l['texte'].replace('\n', ' ').replace('{', '(').replace('}', ')')
    ev.append(f"Dialogue: 0,{t(cur)},{t(cur + dur + 0.15)},Jaune,,0,0,0,,{txt}")
    cur += dur + l.get('pause', spec.get('pause', 0.28))
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Jaune,DejaVu Sans,{taille},&H004AE9FF,&H004AE9FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3.2,1,2,80,180,{1920 - ybas},1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""" + "\n".join(ev) + "\n"
a = sortie + '.ass'; open(a, 'w').write(ass)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-vf', f"ass={a}", '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-c:a', 'copy', '-movflags', '+faststart', sortie], check=True)
print('Vidéo sous-titrée :', sortie)
