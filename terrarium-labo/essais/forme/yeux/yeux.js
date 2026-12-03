// yeux.js — « vie du visage » pour PhotoHead : yeux (iris mobile, reflets, humidité, paupières asymétriques, cils),
// sourcils en sprite (mouvement libre, sans traînée), éclat spéculaire de la peau. Branché par photohead.js (voir README.md).
// Les coordonnées sont celles du portrait 1080x1920 ; le dessin des yeux va dans le calque overlay (canvas 2x), les sourcils
// et l'éclat sont des maillages séparés posés avec la même rotation de tête que le reste (méthode head.pose).
(function (root) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t;
  const sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const rgba = (c, k = 1, a = 1) => `rgba(${Math.round(clamp(c[0] * k, 0, 255))},${Math.round(clamp(c[1] * k, 0, 255))},${Math.round(clamp(c[2] * k, 0, 255))},${a})`;
  const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

  // Paramètres par défaut (tous surchargeables par cfg.yeux.params ou par personnage)
  const DEF = {
    gx: 7.5,            // px de déplacement horizontal de l'iris pour gazeX = 1
    gy: 3.4,            // px vertical pour gazeY = 1 (bas) ; vers le haut c'est 0.7x (la paupière gêne)
    irisScale: 0.95,    // rayon de l'iris par rapport au rayon MediaPipe
    irisDy: 1.5,        // décalage vertical de l'iris par rapport au point MediaPipe (le point est trop haut)
    pupil: 0.36,        // rayon de pupille / rayon d'iris
    openRest: 1.2,      // px dont on relève la paupière supérieure au repos (yeux moins plissés)
    lidFollow: 0.30,    // fraction de gazeY>0 qui abaisse la paupière
    catch: 1.0,         // intensité des reflets
    wet: 1.0,           // humidité du bord de paupière
    lashes: 1.0,        // intensité des cils
    browLift: [2.0, 3.2],   // relèvement de repos du sourcil [bout externe, bout interne] (px) -> moins « méchant »
    browGain: { up: 12, inner: 9, down: 5, pinch: 4 },   // px pour param = 1
    specGain: 0.13,     // éclat de la peau (additif)
    light: { color: [255, 226, 186], dir: [-1, -1] },    // lumière du décor (soleil couchant par défaut) ; dir = côté du reflet
  };

  class Yeux {
    constructor(head, cfg) {
      this.h = head; this.cfg = cfg || {}; this.P = Object.assign({}, DEF, this.cfg.params || {}); this.P.browGain = Object.assign({}, DEF.browGain, (this.cfg.params || {}).browGain || {});
      const T = head.T, G = head.G; this.T = T;
      this.cal = {}; const S2 = 2;
      for (const s of ['A', 'B']) {
        const e = head.eyes[s], U = e.up, L = e.lo, ir = e.iris, W = Math.hypot(U[8][0] - U[0][0], U[8][1] - U[0][1]);
        const o = (this.cfg.eyes && this.cfg.eyes[s]) || {};
        const c = this.cal[s] = { W, r: o.r || G.irisR * 0.7, cx: o.cx != null ? o.cx : ir[0], cy: o.cy != null ? o.cy : ir[1] + 3, top: o.top != null ? o.top : U[4][1] + 3 };
        c.shift = c.top - U[4][1];
        const lowY = x => { for (let i = 0; i < 8; i++) if (x >= L[i][0] && x <= L[i + 1][0] || x <= L[i][0] && x >= L[i + 1][0]) { const t = (x - L[i][0]) / ((L[i + 1][0] - L[i][0]) || 1); return lerp(L[i][1], L[i + 1][1], clamp(t, 0, 1)); } return L[4][1]; };
        // profil radial de l'iris (couleurs médianes des pixels visibles de l'image), sprite de l'iris, fond de globe « guéri » (iris effacé)
        const NB = 26, bins = Array.from({ length: NB }, () => []); const cxv = head.cx0;
        const x0 = Math.floor(Math.min(U[0][0], U[8][0])) - 3, x1 = Math.ceil(Math.max(U[0][0], U[8][0])) + 3, y0 = Math.floor(c.top - 7), y1 = Math.ceil(Math.max(...L.map(q => q[1]))) + 3;
        const bw = x1 - x0 + 1, bh = y1 - y0 + 1, id = cxv.getImageData(x0, y0, bw, bh), D = id.data; const px = (x, y) => { const k = 4 * ((y - y0) * bw + (x - x0)); return [D[k], D[k + 1], D[k + 2]]; };
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const d = Math.hypot(x - c.cx, y - c.cy) / c.r; if (d > 1.0) continue; if (y < c.top + 1.2 || y > lowY(x) - 1.2 || head.eyeSD(x, y) > -0.5) continue; bins[Math.min(NB - 1, Math.floor(d * NB))].push(px(x, y)); }
        const prof = bins.map(b => { if (b.length < 2) return null; const ch = i => { const v = b.map(q => q[i]).sort((p, q) => p - q); return v[Math.floor(v.length * 0.5)]; }; return [ch(0), ch(1), ch(2)]; });
        for (let i = 0; i < NB; i++) if (!prof[i]) { let j = i; while (j < NB && !prof[j]) j++; let k = i; while (k >= 0 && !prof[k]) k--; prof[i] = prof[j < NB ? j : k] || prof[k] || [90, 90, 90]; }
        for (let i = 0; i < NB; i++) { const f = i / NB, k = 0.74 * (f > 0.8 ? 1 - 0.45 * sm(0.8, 1, f) : 1); const q = prof[i], lu = 0.3 * q[0] + 0.59 * q[1] + 0.11 * q[2]; prof[i] = q.map(v => clamp((lu + (v - lu) * 1.55) * k, 0, 255)); }
        c.prof = o.prof || prof; const mid = prof[Math.floor(NB * 0.62)]; c.iris = o.iris || mid;
        // sprite (4x supersample)
        const SS = 4, sz = Math.ceil((c.r + 2) * 2), sp = document.createElement('canvas'); sp.width = sp.height = sz * SS; const sx = sp.getContext('2d'), im = sx.createImageData(sz * SS, sz * SS), dd = im.data;
        for (let j = 0; j < sz * SS; j++) for (let i = 0; i < sz * SS; i++) { const X = (i + 0.5) / SS - sz / 2, Y = (j + 0.5) / SS - sz / 2, d = Math.hypot(X, Y) / c.r; if (d > 1.04) continue; const f = clamp(d * NB - 0.5, 0, NB - 1.001), i0 = f | 0, t = f - i0, c0 = prof[i0], c1 = prof[i0 + 1], k = 4 * (j * sz * SS + i);
          const an = Math.atan2(Y, X), fib = 1 + 0.07 * Math.sin(23 * an + 2.2 * Math.sin(7 * an)) * sm(0.38, 0.55, d) * (1 - sm(0.85, 0.97, d)), low = 1 + 0.07 * (Y / c.r);
          dd[k] = clamp(lerp(c0[0], c1[0], t) * fib * low, 0, 255); dd[k + 1] = clamp(lerp(c0[1], c1[1], t) * fib * low, 0, 255); dd[k + 2] = clamp(lerp(c0[2], c1[2], t) * fib * low, 0, 255); dd[k + 3] = 255 * (1 - sm(0.93, 1.04, d)); }
        sx.putImageData(im, 0, 0); c.sprite = sp; c.spz = sz;
        // fond de globe : on recopie l'image, puis on remplace le disque de l'iris par une interpolation horizontale de la sclère (par ligne)
        const bg = document.createElement('canvas'); bg.width = bw * S2; bg.height = bh * S2; const bx = bg.getContext('2d'), bim = bx.createImageData(bw, bh), BD = bim.data; BD.set(D);
        for (let y = y0; y <= y1; y++) { const rowd = Math.sqrt(Math.max(0, 1.14 * 1.14 * c.r * c.r - (y - c.cy) * (y - c.cy))); if (rowd <= 0) continue; const xa = Math.floor(c.cx - rowd - 1.5), xb = Math.ceil(c.cx + rowd + 1.5);
          const grab = xx => { let R = 0, Gc = 0, B = 0; for (let t = -1; t <= 1; t++) { const q = px(clamp(xx + t, x0, x1), y); R += q[0]; Gc += q[1]; B += q[2]; } return [R / 3, Gc / 3, B / 3]; };
          let cl = grab(xa - 1), cr = grab(xb + 1); const bri = q => 0.3 * q[0] + 0.59 * q[1] + 0.11 * q[2];
          if (bri(cl) < 70 && bri(cr) >= 70) cl = cr; else if (bri(cr) < 70 && bri(cl) >= 70) cr = cl;
          for (let x = xa; x <= xb; x++) { const t = (x - xa) / ((xb - xa) || 1), k = 4 * ((y - y0) * bw + (x - x0)); const w = 1 - Math.pow(Math.abs(2 * t - 1), 6) * 0; BD[k] = lerp(cl[0], cr[0], t); BD[k + 1] = lerp(cl[1], cr[1], t); BD[k + 2] = lerp(cl[2], cr[2], t); } }
        const tmp = document.createElement('canvas'); tmp.width = bw; tmp.height = bh; tmp.getContext('2d').putImageData(bim, 0, 0); bx.imageSmoothingEnabled = true; bx.imageSmoothingQuality = 'high'; bx.drawImage(tmp, 0, 0, bw * S2, bh * S2); c.bg = bg; c.bgBox = [x0, y0, bw, bh];
        const sm_ = head.lidC ? null : null; const m = head.eyes[s].up[4], lw = head.eyes[s].lo[4];
        const ch0 = head.sample(lw[0], lw[1] + 14, 3); c.lid = { mid: ch0.map(v => v * 0.96), bot: head.sample(lw[0], lw[1] + 7, 2) }; c.lid.top = c.lid.mid;
      }
      this.lash = this.cfg.lash || [34, 22, 18];
      this.st = { A: {}, B: {} }; this.t = 0;
      this.buildBrows(); this.buildSpec();
    }

    // ---- calques maillés ----
    layer(rect, cell, material, bias) {
      const h = this.h, T = this.T, g = h.makeGrid(rect, cell, null), [x0, y0, x1, y1] = rect, w = x1 - x0, hh = y1 - y0;
      for (let k = 0; k < g.n; k++) { g.uv[2 * k] = (g.X[k] - x0) / w; g.uv[2 * k + 1] = 1 - (g.Y[k] - y0) / hh; }
      g.Z = new Float32Array(g.n); g.wH = new Float32Array(g.n); g.wB = new Float32Array(g.n); const act = [];
      for (let i = 0; i < g.n; i++) { g.Z[i] = h.Zat(g.X[i], g.Y[i]) + bias; g.wH[i] = h.wHeadAt(g.X[i], g.Y[i]); g.wB[i] = h.wBodyAt(g.X[i], g.Y[i]); if (g.wH[i] > 0.001 || g.wB[i] > 0.001) act.push(i); }
      g.act = Int32Array.from(act); g.pos = new Float32Array(3 * g.n); for (let i = 0; i < g.n; i++) { g.pos[3 * i] = g.X[i]; g.pos[3 * i + 1] = g.Y[i]; g.pos[3 * i + 2] = g.Z[i]; }
      const geo = new T.BufferGeometry(); g.posAttr = new T.BufferAttribute(g.pos, 3); g.posAttr.setUsage(T.DynamicDrawUsage); geo.setAttribute('position', g.posAttr); geo.setAttribute('uv', new T.BufferAttribute(g.uv, 2)); geo.setAttribute('alpha', new T.BufferAttribute(g.al, 1)); geo.setIndex(new T.BufferAttribute(g.idx, 1));
      g.mesh = new T.Mesh(geo, material); g.mesh.frustumCulled = false; g.scene = new T.Scene(); g.scene.add(g.mesh); return g;
    }
    texOf(img, premul) { const T = this.T, t = new T.Texture(img); t.premultiplyAlpha = !!premul; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; }

    buildBrows() {
      const b = this.cfg.brows; this.brows = null; if (!b || !b.image) return;
      const T = this.T, vs = 'attribute float alpha; varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }';
      const fs = 'uniform sampler2D map; varying vec2 vUv; void main(){ gl_FragColor=texture2D(map,vUv); }';
      const mat = new T.ShaderMaterial({ uniforms: { map: { value: this.texOf(b.image, true) } }, vertexShader: vs, fragmentShader: fs, transparent: true, side: T.DoubleSide, depthTest: false, depthWrite: false,
        blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, blendSrcAlpha: T.OneFactor, blendDstAlpha: T.OneMinusSrcAlphaFactor });
      const g = this.brows = this.layer(b.rect, 3, mat, 7); g.pts.dx = new Float32Array(g.n); g.pts.dy = new Float32Array(g.n);
      // bornes des sourcils (bbox de l'alpha > 0.3 par moitié) : bout interne / externe
      const cv = document.createElement('canvas'), W = b.image.width, H = b.image.height; cv.width = W; cv.height = H; const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(b.image, 0, 0); const d = cx.getImageData(0, 0, W, H).data;
      const midX = this.h.G.cx, sc = (b.rect[2] - b.rect[0]) / W, info = { A: { x0: 1e9, x1: -1e9, y: 0, n: 0 }, B: { x0: 1e9, x1: -1e9, y: 0, n: 0 } };
      for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) if (d[4 * (j * W + i) + 3] > 80) { const X = b.rect[0] + i * sc, s = X < midX ? 'A' : 'B', q = info[s]; q.x0 = Math.min(q.x0, X); q.x1 = Math.max(q.x1, X); q.y += b.rect[1] + j * sc; q.n++; }
      for (const s of ['A', 'B']) { const q = info[s]; q.cy = q.y / q.n; q.inner = s === 'A' ? q.x1 : q.x0; q.outer = s === 'A' ? q.x0 : q.x1; q.len = Math.abs(q.outer - q.inner); }
      this.bi = info; g.sideA = new Uint8Array(g.n); for (let i = 0; i < g.n; i++) g.sideA[i] = g.X[i] < midX ? 1 : 0;
    }
    buildSpec() {
      const s = this.cfg.spec; this.spec = null; if (!s || !s.image) return; const T = this.T, h = this.h, G = h.G;
      const vs = 'attribute float alpha; varying vec2 vUv; uniform vec2 uvOff; void main(){ vUv=uv+uvOff; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }';
      const fs = 'uniform sampler2D map; uniform vec3 tint; varying vec2 vUv; void main(){ float a=texture2D(map,vUv).r; gl_FragColor=vec4(tint*a,0.0); }';
      this.specU = { map: { value: this.texOf(s.image, false) }, tint: { value: new T.Vector3(1, 1, 1) }, uvOff: { value: new T.Vector2(0, 0) } };
      const mat = new T.ShaderMaterial({ uniforms: this.specU, vertexShader: vs, fragmentShader: fs, transparent: true, side: T.DoubleSide, depthTest: false, depthWrite: false,
        blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor });
      this.spec = this.layer(s.rect, 5, mat, 8); this.spec.pts.dx = new Float32Array(this.spec.n); this.spec.pts.dy = new Float32Array(this.spec.n);
    }

    // ---- mise à jour par image : sourcils (déplacement des sommets) + éclat ----
    update(t, p) {
      this.t = t; const P = this.P, h = this.h, g = this.brows;
      const lt = p.light || P.light; this.light = lt;
      if (g) {
        const gn = P.browGain, bu = p.browUp || 0, bd = p.browDown || 0, bin = p.browInnerUp || 0;
        const asym = { A: (p.browUpR != null ? p.browUpR : bu), B: (p.browUpL != null ? p.browUpL : bu) };   // A = image-gauche = œil droit du sujet
        const dyA = [], dxA = [], pc = {};
        for (const s of ['A', 'B']) { const i = this.bi[s], up = asym[s], bdn = p['browDown' + (s === 'A' ? 'R' : 'L')] != null ? p['browDown' + (s === 'A' ? 'R' : 'L')] : bd, sgn = s === 'A' ? 1 : -1;
          pc[s] = { up, bdn, i, sgn }; }
        const pcAll = pc, dx = g.pts.dx, dy = g.pts.dy, X = g.X, Y = g.Y;
        for (let k = 0; k < g.n; k++) {
          const s = g.sideA[k] ? 'A' : 'B', q = pcAll[s], i = q.i; let u = clamp((X[k] - i.inner) / (i.outer - i.inner), 0, 1.1);   // 0 interne -> 1 externe
          const arch = Math.sin(Math.PI * clamp(u, 0, 1));
          const lift = P.browLift[0] * u + P.browLift[1] * (1 - u) + (p.browLiftBase || 0);
          let yy = -(lift + q.up * gn.up * (0.35 + 0.65 * u) + (q.up * 2.6 * arch) + bin * gn.inner * Math.pow(1 - clamp(u, 0, 1), 1.2)) + q.bdn * gn.down * (0.45 + 0.55 * (1 - clamp(u, 0, 1)));
          // les sourcils montent plus pour les gros sourcils ; l'écart au repos du bord interne contre l'interne de l'autre : froncement -> bout interne vers le centre
          dy[k] = yy; dx[k] = q.sgn * q.bdn * gn.pinch * (1 - clamp(u, 0, 1)) - q.sgn * bin * 1.5 * (1 - clamp(u, 0, 1));
        }
        h.pose(g, p, { breath: h._breath, useExpr: true });
      }
      if (this.spec) {
        const sp = this.spec, yaw = p.yaw || 0, pit = p.pitch || 0;
        this.specU.tint.value.set(lt.color[0] / 255 * P.specGain, lt.color[1] / 255 * P.specGain, lt.color[2] / 255 * P.specGain);
        this.specU.uvOff.value.set(-yaw * 0.0016, pit * 0.0012);
        h.pose(sp, p, { breath: h._breath, useExpr: false });
      }
      // états d'œil
      const g0 = clamp(p.gazeX || 0, -1.5, 1.5), g1 = clamp(p.gazeY || 0, -1.5, 1.5), bw = p.eyeWide || 0, sq = p.squint || 0;
      for (const s of ['A', 'B']) {
        const b = clamp(p[s === 'A' ? 'blinkR' : 'blinkL'] != null ? p[s === 'A' ? 'blinkR' : 'blinkL'] : (p.blink || 0), 0, 1);
        this.st[s] = { gx: g0, gy: g1, blink: b, widen: bw, squint: sq };
      }
    }

    // ---- dessin des yeux dans le contexte overlay (espace expression) ----
    paintEyes(ctx, p) { for (const s of ['A', 'B']) this.paintEye(ctx, s); }
    curve(ctx, pts, move) { if (move) ctx.moveTo(pts[0][0], pts[0][1]); else ctx.lineTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length - 1; i++) ctx.quadraticCurveTo(pts[i][0], pts[i][1], (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2); ctx.lineTo(pts[pts.length - 1][0], pts[pts.length - 1][1]); }
    paintEye(ctx, s) {
      const h = this.h, P = this.P, c = this.cal[s], st = this.st[s], n = 9, lash = this.lash, lt = this.light || P.light;
      const U0 = h.pp('eu' + s), L = h.pp('el' + s), bell = i => Math.pow(Math.sin(Math.PI * i / (n - 1)), 0.8);
      const lidDown = clamp(P.lidFollow * Math.max(0, st.gy), 0, 0.5), lidUp = 0.55 * Math.max(0, -st.gy);
      const wd = P.openRest + st.widen * 3.4 + lidUp * 1.6;                  // relèvement de la paupière supérieure (px)
      const Um = U0.map((q, i) => [q[0], q[1] + c.shift * bell(i)]);            // marge palpébrale réelle de l'image (sous la bande de cils)
      const U = Um.map((q, i) => [q[0], q[1] - wd * bell(i)]);                   // ouverture effective
      const bEff = clamp(1 - (1 - st.blink) * (1 - lidDown), 0, 1);
      const Lw = L.map((q, i) => [q[0], q[1] - st.squint * 1.8 * bell(i)]);
      const wide = U.map((q, i) => [q[0], q[1] - 0.5]);
      if (bEff < 0.97) {
        // --- globe : fond guéri + iris + ombres + reflets, clippé à l'ouverture ---
        ctx.save(); ctx.beginPath(); this.curve(ctx, U, true); this.curve(ctx, Lw.slice().reverse(), false); ctx.closePath(); ctx.clip();
        const [bx, by, bw, bh] = c.bgBox; ctx.drawImage(c.bg, bx, by - 0, bw, bh);
        const x0 = U[0][0], x1 = U[n - 1][0], y0 = Math.min(...U.map(q => q[1])) - 2, y1 = Math.max(...Lw.map(q => q[1])) + 2, hE = y1 - y0, wE = x1 - x0, r = c.r;
        const gx = st.gx, gy = st.gy, ox = gx * P.gx, oy = (gy > 0 ? gy * P.gy : gy * P.gy * 0.7), ic = [c.cx + ox, c.cy + oy], fsx = 1 - 0.1 * Math.pow(Math.min(1, Math.abs(gx)), 2);
        ctx.save(); ctx.translate(ic[0], ic[1]); ctx.scale(fsx, 1); ctx.drawImage(c.sprite, -c.spz / 2, -c.spz / 2, c.spz, c.spz);
        const pl = st.pupil || 1; if (Math.abs(pl - 1) > 0.02) { const pr = r * P.pupil * pl; if (pl > 1) { ctx.fillStyle = 'rgba(12,10,10,0.9)'; ctx.beginPath(); ctx.arc(0, 0, pr, 0, 6.2832); ctx.fill(); } else { ctx.fillStyle = rgba(c.iris, 1, 0.9); ctx.beginPath(); ctx.arc(0, 0, r * P.pupil * 1.0, 0, 6.2832); ctx.fill(); ctx.fillStyle = 'rgba(12,10,10,0.95)'; ctx.beginPath(); ctx.arc(0, 0, pr, 0, 6.2832); ctx.fill(); } }
        ctx.restore();
        // ombre portée de la paupière sur le globe (plus marquée quand elle descend) ; assombrissement des coins
        const sh = ctx.createLinearGradient(0, y0, 0, y0 + Math.max(4, hE * 0.6)); sh.addColorStop(0, 'rgba(22,10,6,0.36)'); sh.addColorStop(0.5, 'rgba(22,10,6,0.08)'); sh.addColorStop(1, 'rgba(22,10,6,0)'); ctx.fillStyle = sh; ctx.fillRect(x0 - 2, y0, wE + 4, hE); ctx.fillStyle = 'rgba(40,28,26,0.14)'; ctx.fillRect(x0 - 2, y0, wE + 4, hE);
        const cs = ctx.createLinearGradient(x0, 0, x1, 0); cs.addColorStop(0, 'rgba(30,14,10,0.30)'); cs.addColorStop(0.16, 'rgba(30,14,10,0)'); cs.addColorStop(0.84, 'rgba(30,14,10,0)'); cs.addColorStop(1, 'rgba(30,14,10,0.26)'); ctx.fillStyle = cs; ctx.fillRect(x0 - 2, y0, wE + 4, hE);
        // reflets de cornée
        const yaw = (this.pose && this.pose.yaw) || 0, pit = (this.pose && this.pose.pitch) || 0, ld = lt.dir || [-1, -1], cc = lt.color, cA = P.catch;
        const lidY = Um[4][1] - wd, cl = [ic[0] + ld[0] * r * 0.34 - yaw * 0.12 + ox * 0.12, Math.max(ic[1] + ld[1] * r * 0.2 + pit * 0.1, lidY + 1.9)];
        ctx.save(); ctx.shadowColor = rgba(cc, 1, 0.9); ctx.shadowBlur = 1.4; const cw = Math.max(2.4, r * 0.3), ch = Math.max(1.8, r * 0.22);
        ctx.fillStyle = rgba(mix(cc, [255, 255, 255], 0.6), 1, 0.95 * cA); ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(cl[0] - cw / 2, cl[1] - ch / 2, cw, ch, 0.8); else ctx.rect(cl[0] - cw / 2, cl[1] - ch / 2, cw, ch); ctx.fill();
        ctx.shadowBlur = 0; ctx.fillStyle = rgba(cc, 1, 0.45 * cA); ctx.beginPath(); ctx.arc(ic[0] - ld[0] * r * 0.4, ic[1] - ld[1] * r * 0.32 + 0.4, Math.max(0.9, r * 0.08), 0, 6.2832); ctx.fill();
        ctx.strokeStyle = rgba(cc, 1, 0.22 * cA); ctx.lineWidth = Math.max(0.9, r * 0.1); ctx.beginPath(); ctx.arc(ic[0], ic[1], r * 0.72, Math.PI * 0.2, Math.PI * 0.8); ctx.stroke(); ctx.restore();
        // humidité : ménisque rosé + liseré brillant sur le bord de la paupière inférieure + caroncule
        const wet = P.wet; ctx.lineCap = 'round';
        ctx.strokeStyle = rgba([200, 120, 110], 1, 0.35 * wet); ctx.lineWidth = 1.5; ctx.beginPath(); this.curve(ctx, Lw.slice(1, 8).map(q => [q[0], q[1] - 0.9]), true); ctx.stroke();
        ctx.strokeStyle = rgba(mix(cc, [255, 255, 255], 0.6), 1, 0.3 * wet); ctx.lineWidth = 0.75; ctx.beginPath(); this.curve(ctx, Lw.slice(2, 7).map(q => [q[0], q[1] - 1.6]), true); ctx.stroke();
        const inn = s === 'A' ? U[n - 1] : U[0], cg = ctx.createRadialGradient(inn[0], inn[1] + 3, 0, inn[0], inn[1] + 3, 3.6); cg.addColorStop(0, 'rgba(214,120,112,0.5)'); cg.addColorStop(1, 'rgba(214,120,112,0)'); ctx.fillStyle = cg; ctx.fillRect(inn[0] - 6, inn[1] - 3, 12, 12);
        ctx.restore();
        // cils : fine ligne sur la marge supérieure (épaisse seulement quand la paupière est relevée) + cils externes
        const dirO = s === 'A' ? -1 : 1, la = P.lashes; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
        ctx.strokeStyle = rgba(lash, 1, (0.85 + 0.15 * sm(0, 1.5, wd)) * la); ctx.lineWidth = 1.7 + 0.35 * wd; ctx.beginPath(); this.curve(ctx, wide, true); ctx.stroke();
        for (let k = 0; k < 5; k++) { const i = s === 'A' ? 1 + k : 7 - k, q = U[i], f = k / 4, lx = dirO * (1.2 + 1.0 * f), ly = -(2.2 - 0.8 * f) * (0.6 + 0.4 * sm(0, 1.5, wd)); ctx.strokeStyle = rgba(lash, 1, (0.45 - 0.2 * f) * la); ctx.lineWidth = 0.8; ctx.beginPath(); ctx.moveTo(q[0], q[1] - 0.3); ctx.quadraticCurveTo(q[0] + lx * 0.4, q[1] + ly * 0.9, q[0] + lx, q[1] + ly); ctx.stroke(); }
      }
      if (bEff > 0.01) this.paintLid(ctx, s, U, Lw, bEff, Um);
    }
    paintLid(ctx, s, U, L, b, Um) {
      const c = this.cal[s], n = U.length, lash = this.lash, P = this.P, lid = c.lid, ramp = sm(0, 0.12, b);
      const be = Math.pow(b, 0.85), E = U.map((q, i) => [q[0], q[1] + (L[i][1] - q[1] + 1.6 * Math.sin(Math.PI * i / (n - 1))) * be]);
      const top = Math.min(...U.map(q => q[1])) - 5, bot = Math.max(...L.map(q => q[1]));
      const gr = ctx.createLinearGradient(0, top, 0, bot); gr.addColorStop(0, rgba(lid.mid, 0.95)); gr.addColorStop(0.5, rgba(lid.mid, 1)); gr.addColorStop(1, rgba(mix(lid.mid, lid.bot, 0.55), 0.97));
      ctx.save(); ctx.globalAlpha = ramp; ctx.fillStyle = gr; ctx.beginPath(); ctx.moveTo(U[0][0] - 1.2, Um[0][1] - 1.5); this.curve(ctx, Um.map(q => [q[0], q[1] - 4.5]), false);
      ctx.lineTo(U[n - 1][0] + 1.2, U[n - 1][1] + 0.5); this.curve(ctx, E.slice().reverse(), false); ctx.closePath(); ctx.shadowColor = rgba(lid.mid, 1, 1); ctx.shadowBlur = 2.2; ctx.fill(); ctx.shadowBlur = 0; ctx.globalAlpha = 1;
      ctx.strokeStyle = rgba(lid.mid, 0.72, 0.3 * b); ctx.lineWidth = 1.2; ctx.beginPath(); this.curve(ctx, E.map((q, i) => [q[0], lerp(Um[i][1] - 2, q[1], 0.45)]), true); ctx.stroke();
      ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = rgba(lash, 1, (0.5 + 0.5 * Math.min(1, b * 1.6)) * P.lashes); ctx.lineWidth = 1.4 + 1.2 * b; ctx.beginPath(); this.curve(ctx, E, true); ctx.stroke();
      ctx.restore();
    }
  }
  root.Yeux = Yeux; root.YeuxDEF = DEF;
})(typeof window !== 'undefined' ? window : globalThis);
