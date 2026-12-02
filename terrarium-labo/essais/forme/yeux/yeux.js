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
    specGain: 0.30,     // éclat de la peau (additif)
    light: { color: [255, 226, 186], dir: [-1, -1] },    // lumière du décor (soleil couchant par défaut) ; dir = côté du reflet
  };

  class Yeux {
    constructor(head, cfg) {
      this.h = head; this.cfg = cfg || {}; this.P = Object.assign({}, DEF, this.cfg.params || {}); this.P.browGain = Object.assign({}, DEF.browGain, (this.cfg.params || {}).browGain || {});
      const T = head.T, G = head.G; this.T = T;
      this.cal = {};
      for (const s of ['A', 'B']) {
        const e = head.eyes[s], U = e.up, L = e.lo, ir = e.iris, W = Math.hypot(U[8][0] - U[0][0], U[8][1] - U[0][1]);
        const o = (this.cfg.eyes && this.cfg.eyes[s]) || {};
        const rr = Math.hypot(head.P[s === 'A' ? 469 : 474][0] - head.P[s === 'A' ? 471 : 476][0], head.P[s === 'A' ? 469 : 474][1] - head.P[s === 'A' ? 471 : 476][1]) / 2 || G.irisR;
        const c = this.cal[s] = { W, r: (o.r || rr) * this.P.irisScale, cx: o.cx != null ? o.cx : ir[0], cy: o.cy != null ? o.cy : ir[1] + this.P.irisDy };
        // couleurs : échantillonnées sur l'image de base (œil encore intact), surchargeables
        const px = [], sc = [];
        const inEye = (x, y) => head.eyeSD(x, y) < -1.2;
        for (let y = Math.floor(c.cy - c.r); y <= c.cy + c.r; y += 1) for (let x = Math.floor(c.cx - c.r); x <= c.cx + c.r; x += 1) { if (!inEye(x, y)) continue; const d = Math.hypot(x - c.cx, y - c.cy); const v = head.sample(x, y, 0), l = 0.3 * v[0] + 0.59 * v[1] + 0.11 * v[2]; if (d < c.r * 0.9 && d > c.r * 0.45 && l > 55) px.push(v); }
        for (let y = Math.floor(c.cy - c.r * 1.3); y <= c.cy + c.r * 1.3; y++) for (let x = Math.floor(c.cx - 1.9 * c.r); x <= c.cx + 1.9 * c.r; x++) { if (!inEye(x, y)) continue; if (Math.hypot(x - c.cx, y - c.cy) < c.r * 1.05) continue; sc.push(head.sample(x, y, 0)); }
        const med = (a, i) => { const v = a.map(q => q[i]).sort((p, q) => p - q); return v.length ? v[Math.floor(v.length / 2)] : 128; };
        c.iris = o.iris || (px.length > 6 ? [med(px, 0), med(px, 1), med(px, 2)] : [110, 120, 130]);
        sc.sort((p, q) => (p[0] + p[1] + p[2]) - (q[0] + q[1] + q[2])); const top = sc.slice(Math.floor(sc.length * 0.6));
        c.sclera = o.sclera || (top.length ? [med(top, 0), med(top, 1), med(top, 2)] : [215, 215, 215]);
        c.sclera = mix(c.sclera, [238, 236, 234], 0.35);                 // un peu plus clair/neutre : l'œil du portrait est ombré par la paupière
        const m = (head.eyes[s].up[4]), lw = head.eyes[s].lo[4];
        c.lid = { mid: head.sample(m[0], m[1] - 9, 2), bot: head.sample(lw[0], lw[1] + 7, 2) };
        c.lid.top = c.lid.mid;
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
      const U0 = h.pp('eu' + s), L = h.pp('el' + s);
      const bell = i => Math.pow(Math.sin(Math.PI * i / (n - 1)), 0.8);
      // fermeture effective : le regard vers le bas abaisse la paupière, vers le haut la relève ; « écarquillé » la relève
      const lidDown = clamp(P.lidFollow * Math.max(0, st.gy), 0, 0.5), lidUp = 0.55 * Math.max(0, -st.gy);
      const wd = P.openRest + st.widen * 3.0 + lidUp * 1.6;
      const U = U0.map((q, i) => [q[0], q[1] - wd * bell(i)]);
      const bEff = clamp(1 - (1 - st.blink) * (1 - lidDown), 0, 1);
      // squint : paupière inférieure remontée
      const Lw = L.map((q, i) => [q[0], q[1] - st.squint * 1.8 * bell(i) * (U0[i][1] < q[1] ? 1 : 0)]);
      const open = Lw[4][1] - U[4][1];
      if (open < 0.8 && bEff > 0.9) { this.paintClosed(ctx, s, U, Lw, 1); return; }
      // --- globe oculaire, clippé à l'ouverture ---
      ctx.save(); ctx.beginPath(); this.curve(ctx, U, true); this.curve(ctx, Lw.slice().reverse(), false); ctx.closePath(); ctx.clip();
      const x0 = U[0][0], x1 = U[n - 1][0], y0 = Math.min(...U.map(q => q[1])) - 2, y1 = Math.max(...Lw.map(q => q[1])) + 2, wE = x1 - x0, hE = y1 - y0;
      const sg = ctx.createLinearGradient(x0, 0, x1, 0); const scl = c.sclera; sg.addColorStop(0, rgba(scl, 0.78)); sg.addColorStop(0.22, rgba(scl, 0.97)); sg.addColorStop(0.5, rgba(scl, 1.02)); sg.addColorStop(0.78, rgba(scl, 0.97)); sg.addColorStop(1, rgba(mix(scl, [200, 120, 110], 0.18), 0.8));
      ctx.fillStyle = sg; ctx.fillRect(x0 - 2, y0, wE + 4, hE);
      // iris + pupille (déplacement guidé par le regard ; raccourci horizontal en bord d'œil)
      const gx = st.gx, gy = st.gy, ox = gx * P.gx, oy = (gy > 0 ? gy * P.gy : gy * P.gy * 0.7);
      const ic = [c.cx + ox, c.cy + oy], r = c.r, fs = 1 - 0.1 * Math.pow(Math.min(1, Math.abs(gx)), 2), irisC = c.iris;
      ctx.save(); ctx.translate(ic[0], ic[1]); ctx.scale(fs, 1);
      const irg = ctx.createRadialGradient(0, 0, r * P.pupil, 0, 0, r); irg.addColorStop(0, rgba(irisC, 1.25)); irg.addColorStop(0.55, rgba(irisC, 1.0)); irg.addColorStop(0.88, rgba(irisC, 0.62)); irg.addColorStop(1, rgba(irisC, 0.28));
      ctx.fillStyle = irg; ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill();
      // fibres radiales (texture)
      ctx.lineWidth = 0.55; for (let k = 0; k < 34; k++) { const a = k * 2.399 + 0.7, l0 = r * (P.pupil + 0.04), l1 = r * (0.62 + 0.28 * ((k * 7) % 5) / 4); ctx.strokeStyle = rgba(irisC, (k % 2) ? 1.55 : 0.5, 0.35); ctx.beginPath(); ctx.moveTo(Math.cos(a) * l0, Math.sin(a) * l0); ctx.lineTo(Math.cos(a) * l1, Math.sin(a) * l1); ctx.stroke(); }
      // limbe sombre
      ctx.strokeStyle = rgba(irisC, 0.32, 0.9); ctx.lineWidth = r * 0.16; ctx.beginPath(); ctx.arc(0, 0, r * 0.93, 0, Math.PI * 2); ctx.stroke();
      // pupille (légère dilatation selon p.pupil)
      const pr = r * P.pupil * (st.pupil || 1); ctx.fillStyle = 'rgb(14,12,12)'; ctx.beginPath(); ctx.arc(0, 0, pr, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      // ombre portée de la paupière supérieure sur le globe + coins
      const sh = ctx.createLinearGradient(0, y0, 0, y0 + Math.max(4, hE * 0.62)); sh.addColorStop(0, 'rgba(25,12,8,0.62)'); sh.addColorStop(0.45, 'rgba(25,12,8,0.18)'); sh.addColorStop(1, 'rgba(25,12,8,0)'); ctx.fillStyle = sh; ctx.fillRect(x0 - 2, y0, wE + 4, hE);
      const cs = ctx.createLinearGradient(x0, 0, x1, 0); cs.addColorStop(0, 'rgba(30,14,10,0.32)'); cs.addColorStop(0.18, 'rgba(30,14,10,0)'); cs.addColorStop(0.82, 'rgba(30,14,10,0)'); cs.addColorStop(1, 'rgba(30,14,10,0.28)'); ctx.fillStyle = cs; ctx.fillRect(x0 - 2, y0, wE + 4, hE);
      // reflets (cornée) : fenêtre + petit contre-jour ; positionnés selon la lumière, légèrement décalés par le regard et la pose
      const yaw = (this.pose && this.pose.yaw) || 0, pit = (this.pose && this.pose.pitch) || 0, ld = lt.dir || [-1, -1], cc = lt.color;
      const lidY = U[4][1], cl = [ic[0] + ld[0] * r * 0.36 - yaw * 0.12 + ox * 0.1, Math.max(ic[1] + ld[1] * r * 0.26 + pit * 0.1, lidY + 1.6 + hE * 0.14)];
      const cA = P.catch; ctx.save(); ctx.shadowColor = rgba(cc, 1, 0.8); ctx.shadowBlur = 1.6;
      const cw = Math.max(2.2, r * 0.34), ch = Math.max(1.8, r * 0.26); ctx.fillStyle = rgba(mix(cc, [255, 255, 255], 0.55), 1, 0.92 * cA); ctx.beginPath(); ctx.roundRect ? ctx.roundRect(cl[0] - cw / 2, cl[1] - ch / 2, cw, ch, 0.7) : ctx.rect(cl[0] - cw / 2, cl[1] - ch / 2, cw, ch); ctx.fill();
      ctx.shadowBlur = 0; ctx.fillStyle = rgba(cc, 1, 0.38 * cA); ctx.beginPath(); ctx.arc(ic[0] - ld[0] * r * 0.38, ic[1] - ld[1] * r * 0.4 + 0.5, Math.max(1, r * 0.1), 0, Math.PI * 2); ctx.fill();
      // croissant de lumière bas de l'iris (rim)
      ctx.strokeStyle = rgba(cc, 1, 0.20 * cA); ctx.lineWidth = Math.max(0.9, r * 0.1); ctx.beginPath(); ctx.arc(ic[0], ic[1], r * 0.74, Math.PI * 0.18, Math.PI * 0.82); ctx.stroke(); ctx.restore();
      // humidité : liseré clair sur la paupière inférieure + ménisque rosé + caroncule
      const wet = P.wet;
      ctx.lineCap = 'round'; ctx.strokeStyle = rgba([228, 150, 140], 1, 0.5 * wet); ctx.lineWidth = 1.5; ctx.beginPath(); this.curve(ctx, Lw.slice(1, 8).map(q => [q[0], q[1] - 0.8]), true); ctx.stroke();
      ctx.strokeStyle = rgba(mix(cc, [255, 255, 255], 0.6), 1, 0.5 * wet); ctx.lineWidth = 0.7; ctx.beginPath(); this.curve(ctx, Lw.slice(2, 7).map(q => [q[0], q[1] - 1.5]), true); ctx.stroke();
      const inner = s === 'A' ? U[n - 1] : U[0]; const cg = ctx.createRadialGradient(inner[0], inner[1] + 2, 0, inner[0], inner[1] + 2, 3.6); cg.addColorStop(0, 'rgba(214,120,112,0.55)'); cg.addColorStop(1, 'rgba(214,120,112,0)'); ctx.fillStyle = cg; ctx.fillRect(inner[0] - 5, inner[1] - 3, 10, 10);
      ctx.restore();
      // --- cils : ligne supérieure épaisse + aile externe ; ligne inférieure fine ---
      const outer = s === 'A' ? 0 : n - 1, dirO = s === 'A' ? -1 : 1, la = P.lashes;
      ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      const up = U.map(q => [q[0], q[1] - 0.2]);
      ctx.strokeStyle = rgba(lash, 1, 0.92 * la); ctx.lineWidth = 2.5; ctx.beginPath(); this.curve(ctx, up, true); const w0 = U[outer]; ctx.lineTo(w0[0] + dirO * 3.2, w0[1] + 0.2); ctx.stroke();
      ctx.strokeStyle = rgba(lash, 1, 0.38 * la); ctx.lineWidth = 4.6; ctx.beginPath(); this.curve(ctx, up.map(q => [q[0], q[1] - 1.2]), true); ctx.stroke();
      ctx.strokeStyle = rgba(lash, 1, 0.5 * la); ctx.lineWidth = 1.1; ctx.beginPath(); this.curve(ctx, Lw, true); ctx.stroke();
      for (let k = 0; k < 6; k++) { const i = s === 'A' ? 1 + k : 7 - k, q = U[i], f = k / 5, lx = dirO * (1.4 + 1.2 * f), ly = -(2.3 - 0.9 * f); ctx.strokeStyle = rgba(lash, 1, (0.55 - 0.25 * f) * la); ctx.lineWidth = 0.9; ctx.beginPath(); ctx.moveTo(q[0], q[1] - 0.3); ctx.quadraticCurveTo(q[0] + lx * 0.4, q[1] + ly * 0.9, q[0] + lx, q[1] + ly); ctx.stroke(); }
      // --- paupière qui descend (clignement) ---
      if (bEff > 0.01) this.paintLid(ctx, s, U, Lw, bEff);
    }
    paintLid(ctx, s, U, L, b) {
      const c = this.cal[s], n = U.length, lash = this.lash, P = this.P, lid = c.lid;
      const be = Math.pow(b, 0.85), E = U.map((q, i) => [q[0], q[1] + (L[i][1] - q[1] + 1.8 * Math.sin(Math.PI * i / (n - 1))) * be]);
      const top = Math.min(...U.map(q => q[1])) - 4, bot = Math.max(...L.map(q => q[1]));
      const gr = ctx.createLinearGradient(0, top, 0, bot); gr.addColorStop(0, rgba(lid.mid, 0.93)); gr.addColorStop(0.5, rgba(lid.mid, 1)); gr.addColorStop(1, rgba(mix(lid.mid, lid.bot, 0.6), 0.97));
      ctx.save(); ctx.fillStyle = gr; ctx.beginPath(); ctx.moveTo(U[0][0] - 1.2, U[0][1] - 3.5); const Ut = U.map(q => [q[0], q[1] - 3.5]); this.curve(ctx, Ut, false);
      ctx.lineTo(U[n - 1][0] + 1.2, U[n - 1][1] + 0.5); this.curve(ctx, E.slice().reverse(), false); ctx.closePath(); ctx.shadowColor = rgba(lid.mid, 1, 1); ctx.shadowBlur = 2.2; ctx.fill(); ctx.shadowBlur = 0;
      // pli de paupière (léger) + bord cilié
      ctx.strokeStyle = rgba(lid.mid, 0.72, 0.35 * b); ctx.lineWidth = 1.2; ctx.beginPath(); this.curve(ctx, E.map((q, i) => [q[0], lerp(U[i][1] - 1.5, q[1], 0.45)]), true); ctx.stroke();
      ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = rgba(lash, 1, (0.5 + 0.5 * Math.min(1, b * 1.6)) * P.lashes); ctx.lineWidth = 1.6 + 1.1 * b; ctx.beginPath(); this.curve(ctx, E, true); ctx.stroke();
      ctx.restore();
    }
    paintClosed(ctx, s, U, L, b) { this.paintLid(ctx, s, U, L, 1); }
  }
  root.Yeux = Yeux; root.YeuxDEF = DEF;
})(typeof window !== 'undefined' ? window : globalThis);
