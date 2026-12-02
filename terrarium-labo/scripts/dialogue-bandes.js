#!/usr/bin/env node
// Dialogue en « bandes d'yeux » : un portrait par personnage réduit à la bande des yeux (empilées verticalement), clignements, et la bulle de dialogue du locuteur apparaît sous sa bande au moment où il parle.
//   node scripts/dialogue-bandes.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue-bandes.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
// Images : par personnage (clé de "personnages") un dossier avec base.png ; champs : bande {x,y,w,h} (zone du portrait 1080×1920 montrée), yeux [[x,y],[x,y]], peau [couleur,couleur] (paupières), couleur (bulle), nom.
// Voix (facultatif) : videos/dialogues/<id>/l1.wav … lN.wav (une par réplique) ; sinon durées estimées et vidéo muette.
// Rendu déterministe : l'image à l'instant t ne dépend que de t. Zone sûre TikTok : rien au-dessus de y 290 ni sous y 1480, x 80 → 900.
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), ID = spec.id;
const APERCU = process.argv.includes('--apercu'), FPS = 30;
const DIR = path.join(path.dirname(process.argv[2]), ID); fs.mkdirSync(DIR, { recursive: true });

// --- minutage ---
const lignes = spec.lignes; let t = 0.25;
lignes.forEach((l, i) => {
  const w = path.join(DIR, `l${i + 1}.wav`); l.wav = fs.existsSync(w) ? w : null;
  l.d = l.wav ? parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', w]).toString())
                : Math.max(1.1, l.texte.length * 0.062 + 0.3);
  l.t0 = +t.toFixed(3); t += l.d + (l.pause != null ? l.pause : spec.pause != null ? spec.pause : 0.28);
});
const TOTAL = +(t + 0.6).toFixed(2);


const ordre = Object.keys(spec.personnages);   // de haut en bas
const imgs = {}; for (const k of ordre) { const f = path.resolve(spec.personnages[k].dossier || `videos/dialogues/images/${k}`, 'base.png'); if (!fs.existsSync(f)) { console.error('Image manquante : ' + f); process.exit(1); } imgs[k] = 'file://' + f; }
const BW = 820, BH = 380, X0 = 80, TOP = 290, PAS = 405, S = BW / 320;   // trois bandes 820×380 qui occupent toute la zone sûre (x 80→900, y 290→1480) ; décor animé tout autour
const SYM = `
<symbol id="carotte" viewBox="0 0 100 100"><path d="M50 96 L33 40 Q50 28 67 40 Z" fill="#f28c28"/><path d="M40 52h14M44 66h10M46 80h6" stroke="#c9691a" stroke-width="3" stroke-linecap="round"/><ellipse cx="42" cy="24" rx="7" ry="16" fill="#4caf50" transform="rotate(-25 42 24)"/><ellipse cx="50" cy="20" rx="7" ry="18" fill="#66bb6a"/><ellipse cx="58" cy="24" rx="7" ry="16" fill="#43a047" transform="rotate(25 58 24)"/></symbol>
<symbol id="tomate" viewBox="0 0 100 100"><circle cx="50" cy="58" r="36" fill="#e53935"/><ellipse cx="38" cy="44" rx="9" ry="6" fill="#ff8a80" opacity=".7" transform="rotate(-30 38 44)"/><path d="M50 26l6 10 11-4-6 10 10 6-12 2 0 12-9-8-9 8 0-12-12-2 10-6-6-10 11 4z" fill="#43a047" transform="scale(.8) translate(12 6)"/></symbol>
<symbol id="brocoli" viewBox="0 0 100 100"><rect x="42" y="56" width="16" height="38" rx="6" fill="#9ccc65"/><g fill="#2e7d32"><circle cx="30" cy="48" r="20"/><circle cx="50" cy="32" r="22"/><circle cx="70" cy="48" r="20"/><circle cx="50" cy="54" r="18"/></g><g fill="#43a047"><circle cx="40" cy="30" r="9"/><circle cx="64" cy="40" r="8"/><circle cx="26" cy="46" r="8"/></g></symbol>
<symbol id="mais" viewBox="0 0 100 100"><path d="M26 90C10 70 14 40 36 24c-6 22 0 46 14 66z" fill="#66bb6a"/><path d="M74 90C90 70 86 40 64 24c6 22 0 46-14 66z" fill="#4caf50"/><ellipse cx="50" cy="52" rx="20" ry="40" fill="#fdd835"/><g fill="#f9a825"><circle cx="42" cy="30" r="4"/><circle cx="54" cy="30" r="4"/><circle cx="38" cy="44" r="4"/><circle cx="50" cy="44" r="4"/><circle cx="62" cy="44" r="4"/><circle cx="38" cy="58" r="4"/><circle cx="50" cy="58" r="4"/><circle cx="62" cy="58" r="4"/><circle cx="44" cy="72" r="4"/><circle cx="56" cy="72" r="4"/></g></symbol>
<symbol id="aubergine" viewBox="0 0 100 100"><path d="M52 24C82 26 92 60 70 84 60 96 42 92 35 80 27 64 33 34 52 24z" fill="#6a2c91"/><ellipse cx="46" cy="52" rx="6" ry="16" fill="#9c5bc4" opacity=".55" transform="rotate(12 46 52)"/><path d="M44 22l10-8 10 8-4 8h-12z" fill="#43a047"/></symbol>
<symbol id="salade" viewBox="0 0 100 100"><circle cx="50" cy="56" r="38" fill="#7cb342"/><circle cx="50" cy="56" r="28" fill="#9ccc65"/><circle cx="50" cy="56" r="17" fill="#c5e1a5"/><path d="M50 20V92M20 56H80M28 34L72 78M72 34L28 78" stroke="#558b2f" stroke-width="2.5" opacity=".5"/></symbol>
<symbol id="poivron" viewBox="0 0 100 100"><path d="M24 40C20 20 44 18 50 28 56 18 80 20 76 40 84 64 70 92 50 92 30 92 16 64 24 40z" fill="#fbc02d"/><path d="M42 30C40 50 40 74 46 88M58 30C60 50 60 74 54 88" stroke="#f9a825" stroke-width="3" fill="none"/><rect x="45" y="10" width="10" height="16" rx="4" fill="#43a047"/></symbol>
<symbol id="pomme" viewBox="0 0 100 100"><path d="M50 30C30 18 10 36 14 62 18 84 38 96 50 88 62 96 82 84 86 62 90 36 70 18 50 30z" fill="#d32f2f"/><ellipse cx="34" cy="48" rx="7" ry="11" fill="#ff8a80" opacity=".6"/><path d="M50 28q2-14 10-18" stroke="#6d4c41" stroke-width="5" stroke-linecap="round" fill="none"/><ellipse cx="66" cy="16" rx="12" ry="6" fill="#66bb6a" transform="rotate(-25 66 16)"/></symbol>
<symbol id="sac" viewBox="0 0 100 100"><path d="M20 36h60l6 58H14z" fill="#d7b98a"/><path d="M36 36V26a14 14 0 0128 0v10" fill="none" stroke="#a9875a" stroke-width="5"/><ellipse cx="38" cy="30" rx="6" ry="14" fill="#4caf50" transform="rotate(-18 38 30)"/><circle cx="60" cy="30" r="10" fill="#e53935"/><path d="M50 56h-0M30 60h40" stroke="#b79267" stroke-width="3" stroke-linecap="round"/></symbol>
<symbol id="caddie" viewBox="0 0 120 100"><path d="M4 12h20l14 52h56l14-38H34" fill="none" stroke="#cfd8dc" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M36 28h66l-10 30H44z" fill="#e53935" opacity=".9"/><path d="M48 34v18M62 34v18M76 34v18M90 34v18" stroke="#b71c1c" stroke-width="3"/><circle cx="46" cy="82" r="9" fill="#546e7a"/><circle cx="88" cy="82" r="9" fill="#546e7a"/></symbol>
<symbol id="etiquette" viewBox="0 0 100 100"><path d="M10 30l48-12 32 32-12 48-48 4z" fill="#ffd54f" transform="rotate(-6 50 50) scale(.9) translate(6 4)"/><circle cx="30" cy="34" r="6" fill="#263238"/><path d="M42 54l30 6M44 68l24 4" stroke="#e65100" stroke-width="5" stroke-linecap="round"/></symbol>`;
const OBJ = [   // [symbole, x, y, taille, amplitude x, amplitude y, vitesse, phase, rotation (°/s), z]  — arrière-plan (derrière les bandes) : marges, haut et bas
  ['tomate', 40, 470, 120, 10, 24, 0.9, 0.3, 14], ['brocoli', 1040, 560, 130, 12, 22, 0.8, 1.7, -10], ['carotte', 36, 780, 130, 9, 26, 1.0, 2.6, 18], ['aubergine', 1046, 860, 120, 10, 24, 0.7, 0.9, -16],
  ['mais', 40, 1090, 130, 10, 22, 0.85, 3.4, 12], ['poivron', 1044, 1170, 120, 12, 24, 0.95, 4.2, -12], ['pomme', 44, 1380, 110, 10, 20, 1.1, 5.1, 20], ['salade', 1040, 1420, 120, 9, 22, 0.75, 2.1, -9],
  ['carotte', 150, 120, 120, 16, 18, 0.8, 0.2, -14], ['tomate', 380, 90, 110, 14, 22, 1.0, 1.1, 16], ['brocoli', 600, 130, 120, 16, 18, 0.7, 2.4, -12], ['aubergine', 820, 100, 120, 14, 20, 0.9, 3.3, 14], ['mais', 960, 190, 110, 12, 18, 1.1, 4.4, -18],
  ['salade', 120, 1580, 130, 14, 20, 0.8, 0.8, 10], ['pomme', 330, 1700, 110, 16, 22, 1.0, 1.9, -15], ['poivron', 560, 1600, 120, 14, 20, 0.9, 3.0, 12], ['sac', 790, 1720, 130, 12, 18, 0.7, 4.1, -8], ['tomate', 960, 1600, 120, 14, 22, 1.1, 5.0, 16],
  ['etiquette', 250, 300 - 120, 90, 10, 14, 1.2, 0.5, -22], ['etiquette', 720, 250 - 110, 90, 10, 14, 1.1, 2.2, 20]];
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:linear-gradient(180deg,#123a3a 0%,#0c2a33 45%,#0a1f2a 100%)}
#fond{position:absolute;left:0;top:0}
.b{position:absolute;left:${X0}px;width:${BW}px;height:${BH}px;border-radius:26px;overflow:hidden;box-shadow:0 0 0 3px #ffffff22,0 16px 44px #000b;z-index:2}
.b .im{position:absolute;left:0;top:0;width:${BW}px;height:${BH}px;background-repeat:no-repeat}
.b .v{position:absolute;left:0;top:0;width:${BW}px;height:${BH}px;background:#000}
</style></head><body><div id="s">
<svg id="fond" width="1080" height="1920" viewBox="0 0 1080 1920"><defs>${SYM}
 <radialGradient id="lum"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
 <g id="rayons"></g><g id="plafond"></g><g id="halos"></g><g id="tapis"></g><g id="objets"></g><g id="caddie"></g></svg>
${ordre.map((k, i) => { const p = spec.personnages[k], c = p.bande || { x: 380, y: 706, w: 320, h: 148 }, y = TOP + i * PAS, sx = BW / c.w;
  return `<div class="b" id="b-${k}" style="top:${y}px"><div class="im" style="background-image:url('${imgs[k]}');background-size:${1080 * sx}px ${1920 * sx}px;background-position:${-c.x * sx}px ${-c.y * sx}px"></div><div class="v" id="v-${k}"></div></div>`; }).join('')}
</div>
<script>
const ORD=${JSON.stringify(ordre)}, COUL=${JSON.stringify(Object.fromEntries(ordre.map(k => [k, spec.personnages[k].couleur || '#ffffff'])))}, L=${JSON.stringify(lignes.map(l => ({ qui: l.qui, t0: l.t0, d: l.d })))}, OBJ=${JSON.stringify(OBJ)}, SOMBRE=${spec.sombre != null ? spec.sombre : 0.25}, TOP=${TOP}, PAS=${PAS}, BH=${BH};
const NS='http://www.w3.org/2000/svg', cl=(x)=>Math.max(0,Math.min(1,x)), el=(n,a,p)=>{const e=document.createElementNS(NS,n); for(const k in a) e.setAttribute(k,a[k]); (p||document.getElementById('fond')).appendChild(e); return e;};
// rayons de supermarché (étagères qui défilent lentement), néons du plafond, halos de couleur derrière chaque bande
const rayons=document.getElementById('rayons'); for(let r=0;r<5;r++){ const y=40+r*400; el('rect',{x:0,y:y,width:1080,height:10,fill:'#ffffff',opacity:.07},rayons); const g=el('g',{id:'ray'+r},rayons);
  for(let i=0;i<14;i++){ const c=['#e53935','#fdd835','#66bb6a','#ffa726','#8e24aa','#29b6f6'][(i*3+r)%6]; el('rect',{x:i*90+8,y:y-52,width:62,height:52,rx:8,fill:c,opacity:.16},g); } }
const plaf=document.getElementById('plafond'); const neons=[]; for(let i=0;i<4;i++) neons.push(el('rect',{x:70+i*260,y:12,width:170,height:14,rx:7,fill:'#e8fbff'},plaf));
const defs=document.querySelector('#fond defs'); ORD.forEach(k=>{ const g=el('radialGradient',{id:'g-'+k},defs); el('stop',{offset:0,'stop-color':COUL[k],'stop-opacity':.95},g); el('stop',{offset:1,'stop-color':COUL[k],'stop-opacity':0},g); });
const halos=ORD.map((k,i)=>el('ellipse',{cx:540,cy:TOP+i*PAS+BH/2,rx:640,ry:360,fill:'url(#g-'+k+')',opacity:0},document.getElementById('halos')));
// tapis roulant en bas : sacs et légumes qui défilent
const tapis=document.getElementById('tapis'); el('rect',{x:0,y:1560,width:1080,height:34,fill:'#263238'},tapis); el('rect',{x:0,y:1594,width:1080,height:300,fill:'#0b141a'},tapis);
const rouleaux=[]; for(let i=0;i<24;i++) rouleaux.push(el('rect',{x:0,y:1566,width:10,height:22,rx:4,fill:'#546e7a'},tapis));
const cargaison=['tomate','carotte','sac','brocoli','mais','pomme','salade','aubergine','poivron','sac'].map((s)=>el('use',{href:'#'+s,width:100,height:100},tapis));
const objets=OBJ.map(o=>el('use',{href:'#'+o[0],width:o[3],height:o[3]},document.getElementById('objets')));
const caddie=el('use',{href:'#caddie',width:260,height:216},document.getElementById('caddie'));
function maj(t){
  // lumière de chaque personnage
  ORD.forEach((k,i)=>{ let w=0; for(const l of L) if(l.qui===k) w=Math.max(w, cl((t-(l.t0-0.08))/0.15)*cl((l.t0+l.d+0.30-t)/0.25));
    document.getElementById('v-'+k).style.opacity=SOMBRE*(1-w); document.getElementById('b-'+k).style.transform='scale('+((1+0.010*w)*(1+0.004*Math.sin(t*1.9)))+')';
    halos[i].setAttribute('opacity',(0.30*w).toFixed(3)); });
  // décor : défilement des rayons (alternés), néons qui vibrent, objets qui flottent et tournent
  for(let r=0;r<5;r++) document.getElementById('ray'+r).setAttribute('transform','translate('+(((r%2?1:-1)*t*14)%90)+' 0)');
  neons.forEach((n,i)=>n.setAttribute('opacity',(0.85+0.15*Math.sin(t*3+i*1.7)).toFixed(3)));
  OBJ.forEach((o,i)=>{ const [,x,y,s,ax,ay,v,ph,rot]=o; const px=x+ax*Math.sin(t*v+ph), py=y+ay*Math.cos(t*v*1.3+ph); objets[i].setAttribute('transform','translate('+(px-s/2)+' '+(py-s/2)+') rotate('+(rot*t+ph*20)+' '+(s/2)+' '+(s/2)+')'); });
  rouleaux.forEach((r,i)=>r.setAttribute('x',(((i*46+t*120)%1100)-20).toFixed(1)));
  cargaison.forEach((c,i)=>{ const x=((i*220+t*120)%2300)-200; c.setAttribute('transform','translate('+x+' '+(1472+Math.sin(t*2+i)*4)+')'); });
  caddie.setAttribute('transform','translate('+(((t*170+300)%1500)-300)+' '+(1690+Math.sin(t*9)*5)+')');
}
</script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene-bandes.html'), html);

(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.resolve(DIR, 'scene-bandes.html'));
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}-bandes.mp4`), N = Math.round(TOTAL * FPS);
  const voix = lignes.filter(l => l.wav);
  const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-'];
  voix.forEach(l => args.push('-i', l.wav));
  if (voix.length) args.push('-filter_complex', voix.map((l, i) => `[${i + 1}:a]adelay=${Math.round(l.t0 * 1000)}|${Math.round(l.t0 * 1000)}[a${i}]`).join(';') + ';' + voix.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${voix.length}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100[a]`, '-map', '0:v', '-map', '[a]');
  args.push('-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18', '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-ar', '44100', '-movflags', '+faststart', '-t', String(TOTAL), sortie);   // TikTok : 1080×1920, 30 i/s, H.264 high, AAC stéréo 44,1 kHz, son à −14 LUFS, faststart
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < N; n++) { await pg.evaluate(t => maj(t), n / FPS); const png = await pg.screenshot({ type: 'png' }); if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  await pg.evaluate(t => maj(t), lignes[0].t0 + 0.65); await pg.screenshot({ path: path.join(DIR, 'couverture.png') });   // couverture : le premier locuteur éclairé
  await b.close();
  fs.writeFileSync(path.join(DIR, 'publication.txt'), (spec.publication || spec.titre || ID) + '\n\nÀ la publication : activer « Contenu généré par IA » dans les réglages TikTok (voix de synthèse + personnages générés).\nCouverture : couverture.png. Format : 1080×1920, 30 i/s, durée ' + TOTAL + ' s.\n');
  console.log('Vidéo :', sortie, TOTAL + ' s', voix.length ? 'avec voix' : '(muette : pas de voix)');
})();
