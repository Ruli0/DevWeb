#!/usr/bin/env node
// Assemble les images JPEG (dossier) + voix l1..lN.wav posées sur la timeline -> MP4 1080x1920, 30 i/s, H.264 high yuv420p, AAC 44,1 kHz, loudnorm -14 LUFS, faststart.
//   node assembler.js --dir /tmp/fr-hb --out haut-bas-3d.mp4 [--cover couverture-haut-bas.png] [--dialogue amis-legumes-hb]
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const A = (() => { const r = {}, v = process.argv.slice(2); for (let i = 0; i < v.length; i += 2) r[v[i].slice(2)] = v[i + 1]; return r; })();
const RACINE = path.resolve(__dirname, '../../..'), DIAL = A.dialogue || 'amis-legumes-hb', DOSSIER = path.join(RACINE, 'videos/dialogues', DIAL);
const L = JSON.parse(fs.readFileSync(path.join(DOSSIER, 'anim.json'), 'utf8')).lignes, FPS = 30;
const N = fs.readdirSync(A.dir).filter((f) => /^f\d+\.jpg$/.test(f)).length, dur = N / FPS;
const args = ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(A.dir, 'f%05d.jpg')];
L.forEach((l, i) => args.push('-i', path.join(DOSSIER, `l${i + 1}.wav`)));
const fc = L.map((l, i) => `[${i + 1}:a]adelay=${Math.round(l.t0 * 1000)}|${Math.round(l.t0 * 1000)}[a${i}]`).join(';') + ';' + L.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${L.length}:normalize=0,apad,atrim=end=${dur},loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100[a]`;
args.push('-filter_complex', fc + `;[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:5:5:0,format=yuv420p[v]`, '-map', '[v]', '-map', '[a]',
  '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-r', String(FPS), '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-t', String(dur), '-movflags', '+faststart', A.out);
execFileSync('ffmpeg', args, { stdio: 'inherit' }); console.log(A.out, N + ' images', dur.toFixed(2) + ' s');
if (A.cover) { const f = Math.round((L[0].t0 + 0.65) * FPS); execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(A.dir, 'f' + String(f).padStart(5, '0') + '.jpg'), '-vf', 'scale=1080:1920:flags=lanczos', '-frames:v', '1', A.cover]); console.log('couverture', A.cover); }
