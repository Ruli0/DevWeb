// planche.js — planches avant/après en gros plan (yeux) : node planche.js ; sortie planches/yeux-<perso>.png (haut = ancien moteur, bas = nouveau)
const H = require('./harness'), { execFileSync } = require('child_process');
const POSES = [['repos', {}], ['regard G', { gazeX: -1 }], ['regard D', { gazeX: 1 }], ['regard bas', { gazeY: 1 }], ['clin 0.35', { blink: 0.35 }], ['clin 0.7', { blink: 0.7 }], ['clin 1', { blink: 1 }],
  ['sourcils haut', { browUp: 1, browInnerUp: 0.3 }], ['froncé', { browDown: 1 }], ['asym (doute)', { browUpL: 0.8, browUpR: 0, browDownR: 0.4, browInnerUp: 0.3 }], ['sourire', { mouthSmile: 0.5, mouthSmileA: 0.7, mouthSmileB: 0.35, squint: 0.4, browInnerUp: 0.15 }], ['surprise', { browUp: 0.8, browInnerUp: 0.4, eyeWide: 0.9, jawOpen: 0.2 }]];
(async () => {
  for (const k of ['michael', 'onyx', 'lewis']) for (const yx of [false, true]) {
    const h = await H.open({ keys: [k], canvas: { w: 600, h: 300 }, view: { x: 410, y: 700, w: 260, h: 130 }, yeux: yx });
    for (let i = 0; i < POSES.length; i++) { const P = Object.assign({ breath: 0.5 }, POSES[i][1]); if (!yx) { if (P.browUpL != null) P.browUp = 0.4; if (P.squint) P.blink = 0.15; } await h.png(`/tmp/pl-${k}-${yx ? 'n' : 'o'}-${i}.png`, { [k]: P }); }
    await h.close();
  }
  const py = `
from PIL import Image, ImageDraw
poses=${JSON.stringify(POSES.map(p => p[0]))}
for k in ['michael','onyx','lewis']:
    cw,ch=300,150; W=Image.new('RGB',(cw*4,ch*6+0)); d=ImageDraw.Draw(W)
    for i,n in enumerate(poses):
        for r,m in enumerate(['o','n']):
            im=Image.open(f'/tmp/pl-{k}-{m}-{i}.png').resize((cw,ch),Image.LANCZOS); x=(i%4)*cw; y=((i//4)*2+r)*ch; W.paste(im,(x,y)); d.text((x+4,y+3),('avant ' if m=='o' else 'apres ')+n,fill=(255,255,0))
    W.save(f'planches/yeux-{k}.png')
`; execFileSync('python3', ['-c', py]);
})();
