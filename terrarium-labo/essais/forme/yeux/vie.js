// vie.js — contrôleur de « vie » : regard (saccades, micro-saccades, regard vers l'interlocuteur / caméra), clignements asymétriques,
// micro-expressions pilotées par l'émotion des répliques. Déterministe (graine par personnage), précalculé à 30 i/s.
//  const V = Vie.build(animJson, {pos:{M:-1,O:0,L:1}, seed:1});   p = Vie.fromAnim(V, animJson, 'M', t, {poseGain:2.5})
(function (root) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  function rng(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
  // cibles d'expression par émotion (parleur / réaction). Canaux : browUp(R/L), browInnerUp, browDown, squint, eyeWide, smileR/smileL (coins), pupil
  const EMO = {
    neutre: { browInnerUp: 0.08, squint: 0 },
    doute: { browUpL: 0.65, browUpR: 0.05, browInnerUp: 0.35, browDownR: 0.35, squint: 0.18, smileL: 0.0, smileR: 0.22 },
    surpris: { browUp: 0.8, browInnerUp: 0.45, eyeWide: 0.85, squint: 0, smileL: 0, smileR: 0, pupil: 1.12 },
    sourire: { squint: 0.4, browInnerUp: 0.18, browUpR: 0.18, smileR: 0.62, smileL: 0.36, pupil: 1.06 },
    moquerie: { browUpR: 0.7, browInnerUp: 0.1, squint: 0.25, smileR: 0.55, smileL: 0.12 },
    ecoute: { browInnerUp: 0.22, browUp: 0.1, squint: 0.0 },
  };
  const KEYS = ['browUp', 'browUpL', 'browUpR', 'browInnerUp', 'browDown', 'browDownL', 'browDownR', 'squint', 'eyeWide', 'smileL', 'smileR', 'pupil'];
  function build(anim, o) {
    o = o || {}; const fps = anim.fps || 30, N = anim.nbImages || Math.round(anim.duree * fps), pos = o.pos || { M: -1, O: 0, L: 1 }, ids = Object.keys(anim.personnages), lines = anim.lignes || [];
    const out = {};
    ids.forEach((id, pi) => {
      const R = rng((o.seed || 1) * 977 + pi * 131 + 7), gx = new Float32Array(N), gy = new Float32Array(N), blk = new Float32Array(N), blkR = new Float32Array(N), ex = {}; KEYS.forEach(k => ex[k] = new Float32Array(N));
      // ---- qui parle à l'instant t, réplique courante / suivante ----
      const spk = t => { for (let i = 0; i < lines.length; i++) if (t >= lines[i].t0 - 0.05 && t <= lines[i].t0 + lines[i].d + 0.25) return i; return -1; };
      const lastEnd = lines.length ? lines[lines.length - 1].t0 + lines[lines.length - 1].d : 0;
      // ---- regard : segments de fixation ----
      const dirTo = other => clamp((pos[other] - pos[id]) * 0.5, -0.65, 0.65);
      const segs = []; let t = 0;
      const pick = (t0) => { const i = spk(t0), L = i >= 0 ? lines[i] : null, me = L && L.qui === id; let tg, dur;
        const r = R();
        if (L && !me) { // écoute : regarde le parleur (80 %), sinon détourne un instant
          if (r < 0.8) { tg = [dirTo(L.qui) * (0.85 + 0.3 * R()), 0.03 + 0.06 * R()]; dur = 0.9 + 1.6 * R(); } else { tg = [(R() - 0.5) * 0.5, 0.2 + 0.25 * R()]; dur = 0.25 + 0.4 * R(); } }
        else if (L && me) { // parle : début de réplique = regard « à penser » (haut/côté), puis interlocuteur, parfois caméra
          const frac = (t0 - L.t0) / L.d; const other = lines[(i + 1) % lines.length].qui !== id ? lines[(i + 1) % lines.length].qui : (ids.find(x => x !== id));
          if (frac < 0.15) { tg = [(R() < 0.5 ? -1 : 1) * 0.3, -0.25 - 0.15 * R()]; dur = 0.5 + 0.4 * R(); }
          else if (r < 0.7) { tg = [dirTo(other) * (0.7 + 0.3 * R()), 0.0 + 0.08 * R()]; dur = 0.8 + 1.4 * R(); }
          else if (r < 0.85) { tg = [0.0, 0.0]; dur = 0.5 + 0.7 * R(); }                          // caméra
          else { tg = [(R() - 0.5) * 0.7, 0.18 + 0.2 * R()]; dur = 0.4 + 0.5 * R(); } }
        else { tg = [dirTo(ids.find(x => x !== id)) * 0.6 * R(), 0.1 * R()]; dur = 0.8 + 1.2 * R(); }
        // regard caméra aux moments clés : dernière réplique (punchline), surprise
        if (L && L.emotion === 'sourire' && t0 > L.t0 + L.d * 0.55 && me) { tg = [0, 0]; dur = 0.9; }
        if (L && L.emotion === 'surpris' && me && t0 < L.t0 + 0.4) { tg = [0, -0.05]; dur = 0.7; }
        return { tg, dur }; };
      while (t < anim.duree + 2) { const p = pick(t); segs.push({ t0: t, tg: p.tg, d: p.dur }); t += p.dur; }
      // micro-saccades : petits sauts de fixation toutes les 0.25-0.7 s (+-0.035), amplitude plus grande au regard direct
      const micro = []; let tm = 0; while (tm < anim.duree + 2) { micro.push({ t: tm, x: (R() - 0.5) * 0.07, y: (R() - 0.5) * 0.05 }); tm += 0.25 + 0.45 * R(); }
      // ---- clignements ----
      const blinks = []; const addB = (tb, k = 1, dbl = false) => { blinks.push({ t: tb, k }); if (dbl) blinks.push({ t: tb + 0.28 + 0.1 * R(), k: 0.85 }); };
      let tb = 0.8 + 2 * R(); while (tb < anim.duree + 2) { addB(tb, 0.9 + 0.1 * R(), R() < 0.15); tb += 2.4 + 3.4 * R(); }
      for (const s of segs) if (Math.abs(s.tg[0]) > 0.5 && R() < 0.55) addB(s.t0 - 0.02, 0.8 + 0.2 * R());                // clignement au changement de regard
      for (const L of lines) { addB(L.t0 + L.d + 0.12 + 0.15 * R(), 1); if (R() < 0.5) addB(L.t0 - 0.1, 0.9); }
      // profil asymétrique : fermeture rapide (≈70 ms), maintien bref, ouverture lente (≈160 ms)
      const prof = (dt, k, dn, up) => dt < 0 || dt > dn + 0.03 + up ? 0 : k * (dt < dn ? Math.pow(sm(0, dn, dt), 0.8) : dt < dn + 0.03 ? 1 : 1 - Math.pow(sm(0, up, dt - dn - 0.03), 1.4));
      // ---- émotions : cible par instant (parleur / réaction à la prochaine réplique / écoute attentive) ----
      const tgt = t => { const i = spk(t), L = i >= 0 ? lines[i] : null, v = {}; KEYS.forEach(k => v[k] = 0);
        const add = (e, w) => { const E = EMO[e] || EMO.neutre; for (const k in E) v[k] += E[k] * w; };
        if (!L) { add('ecoute', 0.5); return v; }
        if (L.qui === id) add(L.emotion, 1); else { add('ecoute', 0.9); const nx = lines[i + 1]; if (nx && nx.qui === id && t > L.t0 + L.d * 0.55) add(nx.emotion, 0.55 * sm(L.t0 + L.d * 0.55, L.t0 + L.d + 0.3, t)); }
        return v; };
      const st = {}; KEYS.forEach(k => st[k] = 0);
      // lissage exponentiel (τ ≈ 0.28 s montée, 0.5 s descente) pour des transitions lentes
      let cgx = 0, cgy = 0, vx = 0, vy = 0;
      for (let n = 0; n < N; n++) { const tt = n / fps, v = tgt(tt);
        for (const k of KEYS) { const a = 1 - Math.exp(-(1 / fps) / (v[k] > st[k] ? 0.28 : 0.5)); st[k] += (v[k] - st[k]) * a; ex[k][n] = st[k]; }
        // regard : saccade rapide (minimum-jerk sur ≈ 70 ms) vers la cible du segment
        let si = 0; while (si + 1 < segs.length && segs[si + 1].t0 <= tt) si++; const sg = segs[si], pv = segs[Math.max(0, si - 1)], u = sm(0, 0.07 + 0.03 * Math.abs(sg.tg[0] - pv.tg[0]), tt - sg.t0);
        let mi = 0; while (mi + 1 < micro.length && micro[mi + 1].t <= tt) mi++;
        gx[n] = pv.tg[0] + (sg.tg[0] - pv.tg[0]) * u + micro[mi].x; gy[n] = pv.tg[1] + (sg.tg[1] - pv.tg[1]) * u + micro[mi].y;
        let b = 0, bR = 0; for (const e of blinks) { if (tt < e.t - 0.02 || tt > e.t + 0.5) continue; b = Math.max(b, prof(tt - e.t, e.k, 0.07, 0.16)); bR = Math.max(bR, prof(tt - e.t - 0.012, e.k * 0.97, 0.075, 0.17)); }
        blk[n] = b; blkR[n] = bR; }
      out[id] = { gx, gy, blkL: blk, blkR, ex, fps, N };
    });
    return out;
  }
  // fusionne avec l'adaptateur existant : regard / clignement / micro-expressions de Vie remplacent ceux d'anim.json, les sourcils d'anim.json restent (max)
  function fromAnim(V, anim, id, t, opts) {
    opts = opts || {}; const base = root.Anim.fromAnim(anim.personnages[id], t, anim.fps || 30, opts), v = V[id], i = clamp(Math.round(t * v.fps), 0, v.N - 1), p = Object.assign({}, base), ex = k => v.ex[k][i];
    p.gazeX = v.gx[i]; p.gazeY = v.gy[i]; p.blink = undefined; p.blinkL = v.blkL[i]; p.blinkR = v.blkR[i];
    const mx = (a, b) => Math.max(a || 0, b || 0), sc = opts.exGain == null ? 1 : opts.exGain;
    p.browUp = mx(base.browUp, ex('browUp') * sc); p.browInnerUp = mx(base.browInnerUp, ex('browInnerUp') * sc); p.browDown = mx(base.browDown, ex('browDown'));
    p.browUpL = p.browUp + ex('browUpL') * sc; p.browUpR = p.browUp + ex('browUpR') * sc; p.browDownL = p.browDown + ex('browDownL') * sc; p.browDownR = p.browDown + ex('browDownR') * sc;
    p.squint = clamp((base.squint || 0) + ex('squint') * sc, 0, 1); p.eyeWide = clamp(mx(opts.useWide === false ? 0 : (anim.personnages[id].canaux.eyeWide ? anim.personnages[id].canaux.eyeWide[Math.min(i, v.N - 1)] * 0.7 : 0), ex('eyeWide')), 0, 1); p.pupil = 1 + (ex('pupil') - 0) * 0.5 * (ex('pupil') > 0 ? 1 : 0);
    // sourire en coin : asymétrie sur la base de mouthSmile (le moteur de bouche lit mouthSmileA/B s'il existe)
    const sm0 = base.mouthSmile || 0; p.mouthSmileA = clamp(sm0 + ex('smileR') * sc * 0.5, 0, 1); p.mouthSmileB = clamp(sm0 + ex('smileL') * sc * 0.5, 0, 1);
    return p;
  }
  root.Vie = { build, fromAnim, EMO };
})(typeof window !== 'undefined' ? window : globalThis);
