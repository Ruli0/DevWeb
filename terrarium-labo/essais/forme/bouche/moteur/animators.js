// animators.js — paramètres d'animation pour PhotoHead.update(t, params).
//  - testParams(t, seed)   : animateur d'essai sans audio (visèmes aa/O/mm/ee enchaînés, clignements, sourcils, yaw ±11°)
//  - PRESETS               : poses fixes pour les rendus de contrôle
//  - fromAnim(canaux, t, fps, opts) : adaptateur tolérant pour anim.json (un échantillon par image, canaux manquants ignorés)
(function (root) {
  const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const env = (t, a, b, att = 0.06, rel = 0.08) => sm(a, a + att, t) * (1 - sm(b - rel, b, t));   // enveloppe 0..1 sur [a,b]
  const PRESETS = {
    repos: {},
    aa: { jawOpen: 0.85, mouthClose: 0, mouthStretch: 0.1, lowerLipDown: 0.2 },
    O: { jawOpen: 0.5, mouthFunnel: 0.9, mouthPucker: 0.2 },
    mm: { jawOpen: 0.1, mouthClose: 1, mouthPucker: 0.15 },
    ee: { jawOpen: 0.22, mouthStretch: 0.8, mouthSmile: 0.3, upperLipUp: 0.3 },
    sourire: { mouthSmile: 1, jawOpen: 0.1 },
    blink0: { blink: 0 }, blink1: { blink: 0.5 }, blink2: { blink: 1 },
    yawP: { yaw: 12 }, yawM: { yaw: -12 }, pitchP: { pitch: 8 }, pitchM: { pitch: -8 }, roll: { roll: 6 },
    sourcils: { browUp: 1 }, froncer: { browDown: 1 }, regardG: { gazeX: -1 }, regardD: { gazeX: 1 },
  };
  // enchaînement de test (période 8 s)
  function testParams(t, seed = 0) {
    const u = (t + seed * 1.3) % 8, p = {};
    const syl = (a, b, f) => env(u, a, b) * (0.35 + 0.65 * Math.abs(Math.sin((u - a) * Math.PI * f)));
    let aa = syl(0.4, 1.4, 2.2), O = env(u, 1.6, 2.4) * 0.9, mm = env(u, 2.6, 3.2), ee = syl(3.4, 4.4, 2.8);
    p.jawOpen = 0.85 * aa + 0.5 * O + 0.1 * mm + 0.22 * ee + (u > 4.6 && u < 7 ? 0.4 * Math.abs(Math.sin((u - 4.6) * 6.1)) * sm(4.6, 4.8, u) * (1 - sm(6.8, 7, u)) : 0);
    p.mouthFunnel = 0.9 * O; p.mouthPucker = 0.15 * O + 0.15 * mm; p.mouthClose = mm; p.mouthStretch = 0.8 * ee + 0.1 * aa; p.mouthSmile = 0.3 * ee + 0.9 * env(u, 7, 8, 0.2, 0.4);
    p.lowerLipDown = 0.2 * aa; p.upperLipUp = 0.3 * ee;
    p.browUp = env(u, 1.5, 3, 0.3, 0.4) * 0.8; p.browDown = env(u, 5, 6.5, 0.3, 0.3) * 0.8;
    const bl = k => { const d = u - k; return d > 0 && d < 0.2 ? Math.sin(d / 0.2 * Math.PI) : 0; }; p.blink = Math.min(1, bl(1.0) + bl(3.4) + bl(5.9) + bl(7.5));
    p.gazeX = 0.8 * Math.sin(t * 0.9); p.gazeY = 0.4 * Math.sin(t * 0.6 + 1);
    p.yaw = 11 * Math.sin(2 * Math.PI * t / 6.5 + seed); p.pitch = 4 * Math.sin(2 * Math.PI * t / 5.1 + 1 + seed); p.roll = 2.5 * Math.sin(2 * Math.PI * t / 7.3 + seed);
    return p;
  }
  // anim.json : canaux {jawOpen:[..], ...}, tete:{rx,ry,rz}, regard:{x,y} ; échantillon i = round(t*fps).
  function fromAnim(pers, t, fps = 30, opts = {}) {
    if (!pers) return {}; const c = pers.canaux || {}, p = {}; const i = Math.max(0, Math.round(t * fps));
    const g = (a) => (a && a.length) ? a[Math.min(i, a.length - 1)] : undefined;
    for (const k of ['jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker', 'mouthSmile', 'mouthStretch', 'lowerLipDown', 'upperLipUp', 'browUp', 'browDown', 'browInnerUp', 'blink', 'blinkL', 'blinkR']) { const v = g(c[k]); if (v !== undefined && isFinite(v)) p[k] = v; }
    // alias ARKit de anim.json : eyeBlink -> blink, browOuterUp -> browUp, respiration -> breath ; sinon moyenne gauche/droite (…Left/…Right)
    for (const k of ['mouthSmile', 'mouthStretch', 'blink']) if (p[k] === undefined) { const l = g(c[k + 'Left']), r = g(c[k + 'Right']); if (l !== undefined && r !== undefined) p[k] = (l + r) / 2; }
    if (p.blink === undefined) { const v = g(c.eyeBlink); if (v !== undefined) p.blink = v; else { const l = g(c.eyeBlinkLeft), r = g(c.eyeBlinkRight); if (l !== undefined && r !== undefined) p.blink = (l + r) / 2; } }
    if (p.browUp === undefined) { const v = g(c.browOuterUp); if (v !== undefined) p.browUp = v; }
    const rs = g(c.respiration), sq = g(c.eyeSquint); if (rs !== undefined) p.breath = rs; if (sq !== undefined && p.blink !== undefined) p.blink = Math.min(1, p.blink + 0.25 * sq);
    if (p.mouthSmile !== undefined && c.mouthFrown) { const f = g(c.mouthFrown); if (f) p.mouthSmile -= 0.5 * f; }
    const te = pers.tete || {}, rx = g(te.rx), ry = g(te.ry), rz = g(te.rz), toDeg = opts.rad ? (v => v * 180 / Math.PI) : (v => v);   // anim.json : degres (|rx|,|ry|,|rz| <= 4)
    const k = opts.poseGain == null ? 1 : opts.poseGain;
    if (rx !== undefined) p.pitch = toDeg(rx) * k * (opts.pitchSign || 1); if (ry !== undefined) p.yaw = toDeg(ry) * k * (opts.yawSign || 1); if (rz !== undefined) p.roll = toDeg(rz) * k * (opts.rollSign || 1);
    const rg = pers.regard || {}, gx = g(rg.x), gy = g(rg.y); if (gx !== undefined) p.gazeX = gx; if (gy !== undefined) p.gazeY = gy;
    // post-traitement « bouche » : ouverture plafonnée (pas de bouche béante), fermeture nette sur p/b/m (mouthClose > 0.45 -> lèvres jointes)
    if (opts.viseme !== false && p.jawOpen !== undefined) { const mc = Math.min(1, (p.mouthClose || 0) * 1.25); p.jawOpen = Math.min(0.72, 0.75 * p.jawOpen) * (1 - 0.9 * mc); if (mc > 0.45) { p.mouthClose = 1; p.jawOpen = Math.min(p.jawOpen, 0.04); } if (p.mouthSmile) p.mouthSmile *= 0.85; }
    return p;
  }
  root.Anim = { testParams, PRESETS, fromAnim };
})(typeof window !== 'undefined' ? window : globalThis);
