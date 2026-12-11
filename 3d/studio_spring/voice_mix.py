"""voice_mix : piste audio du film (ffmpeg). build_audio place la voix de Mila dans une piste stereo AAC.

  build_audio(shot_start_s, voice, total_s, out_path, ambience=None) -> out_path
    voice  : wav ou mp3 (mono ou stereo) ; posee a shot_start_s + VOICE_OFFSET_S (0,1 s : le plan commence ~0,1 s avant la voix)
    total_s: duree de la piste (silence avant/apres, coupee a total_s, fondu de sortie 0,05 s)
    ambience: chemin optionnel d'un fond sonore (boucle, -26 dB sous la voix, fondu entree/sortie 0,3 s)
  Normalisation douce : loudnorm mono-passe (I=-16 LUFS, TP=-1,5) sur la voix seule, puis limiteur ; sortie 48 kHz stereo AAC 192 kb/s.

CLI : python voice_mix.py SHOT_START_S VOICE TOTAL_S OUT.m4a [--ambience FILE]
"""
import subprocess, sys

FFMPEG = "/usr/bin/ffmpeg"
VOICE_OFFSET_S = 0.1


def build_audio(shot_start_s, voice_wav_or_mp3, total_s, out_path, ambience=None):
    delay_ms = max(0, int(round((float(shot_start_s) + VOICE_OFFSET_S) * 1000)))
    total_s = float(total_s)
    voice = ("[0:a]aformat=sample_rates=48000:channel_layouts=stereo,"
             "loudnorm=I=-16:TP=-1.5:LRA=7,"
             "adelay=%d|%d,apad=whole_dur=%.3f,atrim=0:%.3f[v]" % (delay_ms, delay_ms, total_s, total_s))
    cmd = [FFMPEG, "-y", "-v", "error", "-i", str(voice_wav_or_mp3)]
    if ambience:
        cmd += ["-stream_loop", "-1", "-i", str(ambience)]
        fc = (voice + ";[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-26dB,atrim=0:%.3f,"
              "afade=t=in:d=0.3,afade=t=out:st=%.3f:d=0.3[a];"
              "[v][a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89,afade=t=out:st=%.3f:d=0.05[o]"
              % (total_s, max(0.0, total_s - 0.3), max(0.0, total_s - 0.05)))
    else:
        fc = voice + ";[v]alimiter=limit=0.89,afade=t=out:st=%.3f:d=0.05[o]" % max(0.0, total_s - 0.05)
    cmd += ["-filter_complex", fc, "-map", "[o]", "-t", "%.3f" % total_s, "-ar", "48000", "-ac", "2",
            "-c:a", "aac", "-b:a", "192k", str(out_path)]
    subprocess.run(cmd, check=True)
    return out_path


if __name__ == "__main__":
    a = sys.argv[1:]
    amb = a[a.index("--ambience") + 1] if "--ambience" in a else None
    print(build_audio(float(a[0]), a[1], float(a[2]), a[3], amb))
