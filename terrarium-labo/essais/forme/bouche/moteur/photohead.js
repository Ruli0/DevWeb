// photohead.js — moteur « photo-tête animée » (three.js r149, global THREE).
// Un portrait (base.png + portrait4x.png) + landmarks MediaPipe -> tête qui tourne avec volume, clignements, visèmes,
// intérieur de bouche peint, sourcils, regard, respiration. Voir README.md.
// Coordonnées : pixels du portrait 1080x1920, y vers le bas, z vers la caméra.
(function (root) {
  'use strict';
  const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;

  // contours MediaPipe (ordre fixe). « A » = côté image-gauche (œil droit du sujet), « B » = côté image-droite.
  const IDX = {
    eyeUp: { A: [33, 246, 161, 160, 159, 158, 157, 173, 133], B: [263, 466, 388, 387, 386, 385, 384, 398, 362] },
    eyeLo: { A: [33, 7, 163, 144, 145, 153, 154, 155, 133], B: [263, 249, 390, 373, 374, 380, 381, 382, 362] },
    iris: { A: 468, B: 473 },
    brow: { A: [70, 63, 105, 66, 107, 46, 53, 52, 65, 55], B: [300, 293, 334, 296, 336, 276, 283, 282, 295, 285] },
    inUp: [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308],
    inLo: [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308],
  };

  // ---------- points + poids épars des « bosses » de déformation ----------
  class Pts {
    constructor(x, y, yw) { this.n = x.length; this.x = x; this.y = y; this.yw = yw || y; this.dx = new Float32Array(this.n); this.dy = new Float32Array(this.n); this.L = []; this.touched = new Uint8Array(this.n); }
    build(bumps) {
      for (const b of bumps) {
        const idx = [], w = [];
        for (let i = 0; i < this.n; i++) { const v = b.wf(this.x[i], this.yw[i]); if (v > 0.004) { idx.push(i); w.push(v); this.touched[i] = 1; } }
        this.L.push({ idx: Int32Array.from(idx), w: Float32Array.from(w) });
      }
    }
    expr(amps) {
      this.dx.fill(0); this.dy.fill(0);
      for (let b = 0; b < this.L.length; b++) {
        const ax = amps[2 * b], ay = amps[2 * b + 1]; if (ax === 0 && ay === 0) continue;
        const { idx, w } = this.L[b], dx = this.dx, dy = this.dy;
        for (let k = 0; k < idx.length; k++) { const i = idx[k]; dx[i] += w[k] * ax; dy[i] += w[k] * ay; }
      }
    }
  }

  class PhotoHead {
    constructor(o) {
      const T = this.T = o.THREE; this.o = o; const W = this.W = 1080, H = this.H = 1920;
      this.lm = o.landmarks; const P = this.P = this.lm.points; this.cfg = Object.assign({}, o.config || {});
      const p = i => P[i];
      // ----- échantillonneur de pixels -----
      const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const cx0 = cv.getContext('2d', { willReadFrequently: true }); cx0.drawImage(o.image, 0, 0, W, H);
      this.sample = (x, y, r = 1) => { x = Math.round(x); y = Math.round(y); const d = cx0.getImageData(x - r, y - r, 2 * r + 1, 2 * r + 1).data; let R = 0, G = 0, B = 0, n = d.length / 4; for (let i = 0; i < d.length; i += 4) { R += d[i]; G += d[i + 1]; B += d[i + 2]; } return [R / n, G / n, B / n]; };
      // ----- géométrie de référence -----
      const oval = this.lm.indices.face_oval; let fx0 = 1e9, fx1 = -1e9; for (const i of oval) { fx0 = Math.min(fx0, P[i][0]); fx1 = Math.max(fx1, P[i][0]); }
      const G = this.G = { cx: (fx0 + fx1) / 2, Wf: fx1 - fx0, foreY: P[10][1], chinY: P[152][1] }; G.Hf = G.chinY - G.foreY;
      const A = p(61)[0] < p(291)[0] ? p(61) : p(291), B = A === p(61) ? p(291) : p(61);
      G.mA = A; G.mB = B; G.Wm = B[0] - A[0]; G.mcx = (A[0] + B[0]) / 2; G.mcy = (p(13)[1] + p(14)[1]) / 2;
      G.E = Math.hypot(p(468)[0] - p(473)[0], p(468)[1] - p(473)[1]);
      G.irisR = Math.hypot(p(469)[0] - p(471)[0], p(469)[1] - p(471)[1]) / 2 || 8;
      const ym = this.ymAt = x => { const m = [A[0], A[1]], c = [G.mcx, G.mcy], b = [B[0], B[1]]; return x < c[0] ? lerp(m[1], c[1], clamp((x - m[0]) / (c[0] - m[0]), 0, 1)) : lerp(c[1], b[1], clamp((x - c[0]) / (b[0] - c[0]), 0, 1)); };
      this.lowSide = (x, y) => sm(ym(x) - 1.2, ym(x) + 0.8, y);
      this.buildEyeGeometry(); this.buildHeight(); this.buildBumps(); this.buildMeshes();
      // couleurs
      const li = this.sample(G.mcx, (p(14)[1] + p(17)[1]) / 2 - 1, 2); this.lipC = li;
      this.skinC = this.sample(G.mcx - 30, G.mcy - 28, 3);
      this.lashC = [32, 22, 18];
      this.lidC = ['A', 'B'].map(s => { const u = IDX.eyeUp[s].map(i => P[i]), l = IDX.eyeLo[s].map(i => P[i]); return { top: this.sample(u[4][0], u[4][1] - 6, 1), mid: this.sample(u[4][0], u[4][1] - 3, 1), bot: this.sample(l[4][0], l[4][1] + 6, 1) }; });
      this.timing = { upd: 0, ov: 0, n: 0 };
    }

    // ----- yeux : contours, masque de protection, masque d'ouverture -----
    buildEyeGeometry() {
      const P = this.P; this.eyes = {};
      for (const s of ['A', 'B']) {
        const up = IDX.eyeUp[s].map(i => P[i]), lo = IDX.eyeLo[s].map(i => P[i]);
        const poly = up.concat(lo.slice(1, -1).reverse()); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const q of poly) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); }
        this.eyes[s] = { up, lo, poly, bb: [x0 - 10, y0 - 10, x1 + 10, y1 + 10], iris: P[IDX.iris[s]] };
      }
      // distance signée (négatif = dedans)
      this.eyeSD = (x, y) => { let best = 1e9; for (const s of ['A', 'B']) { const e = this.eyes[s], bb = e.bb; if (x < bb[0] || x > bb[2] || y < bb[1] || y > bb[3]) continue;
        const q = e.poly; let ins = false, d = 1e9; for (let i = 0, j = q.length - 1; i < q.length; j = i++) { const [xi, yi] = q[i], [xj, yj] = q[j]; if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) ins = !ins;
          const vx = xj - xi, vy = yj - yi, t = clamp(((x - xi) * vx + (y - yi) * vy) / (vx * vx + vy * vy || 1), 0, 1), dd = Math.hypot(x - (xi + t * vx), y - (yi + t * vy)); if (dd < d) d = dd; }
        best = Math.min(best, ins ? -d : d); } return best; };
      this.prot = (x, y) => { const d = this.eyeSD(x, y); return d > 1e8 ? 0 : 1 - sm(1, 6, d); };       // 1 dans l'œil, décroît en 5 px
      this.inEye = (x, y) => { const d = this.eyeSD(x, y); return d > 1e8 ? 0 : 1 - sm(-4, 0.5, d); };    // ouverture (pour le regard)
    }

    // ----- relief (carte de profondeur) : dôme crânien + cou + relief des landmarks -----
    buildHeight() {
      const { W, H, P, G } = this, cell = 4, nx = W / cell, ny = H / cell, m = new Float32Array(nx * ny), c = this.cfg;
      // plan moyen z = a*y+b retiré (inclinaison du modèle générique)
      let sy = 0, sz = 0, syy = 0, syz = 0, n = P.length; for (const q of P) { sy += q[1]; sz += q[2]; syy += q[1] * q[1]; syz += q[1] * q[2]; }
      const a = (n * syz - sy * sz) / (n * syy - sy * sy), b = (sz - a * sy) / n;
      const rel = P.map(q => -(q[2] - (a * q[1] + b)) * (c.reliefScale || 1));
      const rm = new Float32Array(nx * ny), rw = new Float32Array(nx * ny);
      for (const t of this.lm.triangles) { const v = t.map(i => P[i]); let x0 = Math.floor(Math.min(v[0][0], v[1][0], v[2][0]) / cell), x1 = Math.ceil(Math.max(v[0][0], v[1][0], v[2][0]) / cell), y0 = Math.floor(Math.min(v[0][1], v[1][1], v[2][1]) / cell), y1 = Math.ceil(Math.max(v[0][1], v[1][1], v[2][1]) / cell);
        const d = (v[1][1] - v[2][1]) * (v[0][0] - v[2][0]) + (v[2][0] - v[1][0]) * (v[0][1] - v[2][1]); if (Math.abs(d) < 1e-6) continue;
        for (let j = y0; j <= y1; j++) for (let i = x0; i <= x1; i++) { const px = i * cell, py = j * cell;
          const l1 = ((v[1][1] - v[2][1]) * (px - v[2][0]) + (v[2][0] - v[1][0]) * (py - v[2][1])) / d, l2 = ((v[2][1] - v[0][1]) * (px - v[2][0]) + (v[0][0] - v[2][0]) * (py - v[2][1])) / d, l3 = 1 - l1 - l2;
          if (l1 < -0.01 || l2 < -0.01 || l3 < -0.01 || i < 0 || j < 0 || i >= nx || j >= ny) continue;
          rm[j * nx + i] = l1 * rel[t[0]] + l2 * rel[t[1]] + l3 * rel[t[2]]; rw[j * nx + i] = 1; } }
      const blur = (arr, r, passes) => { const tmp = new Float32Array(arr.length); for (let ps = 0; ps < passes; ps++) { for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { let s = 0, k = 0; for (let u = -r; u <= r; u++) { const ii = i + u; if (ii >= 0 && ii < nx) { s += arr[j * nx + ii]; k++; } } tmp[j * nx + i] = s / k; }
        for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { let s = 0, k = 0; for (let u = -r; u <= r; u++) { const jj = j + u; if (jj >= 0 && jj < ny) { s += tmp[jj * nx + i]; k++; } } arr[j * nx + i] = s / k; } } };
      blur(rm, 2, 2); blur(rw, 2, 2);
      const head = Object.assign({ top: G.foreY - 0.55 * G.Hf, rx: 0.68 * G.Wf, bottom: G.chinY + 0.04 * G.Hf, dz: 0.52 * G.Wf }, c.head || {}); this.head = head;
      const hcy = (head.top + head.bottom) / 2, hry = (head.bottom - head.top) / 2;
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = i * cell, y = j * cell;
        const r2 = Math.pow((x - G.cx) / head.rx, 2) + Math.pow((y - hcy) / hry, 2), dome = head.dz * Math.sqrt(Math.max(0, 1 - r2));
        const nk = 0.5 * head.dz * Math.sqrt(Math.max(0, 1 - Math.pow((x - G.cx) / (0.36 * G.Wf), 2))) * (1 - sm(G.chinY + 0.3 * G.Hf, G.chinY + 0.9 * G.Hf, y)) * sm(hcy, G.chinY - 0.1 * G.Hf, y);
        m[j * nx + i] = Math.max(dome, nk) + rm[j * nx + i] * Math.min(1, rw[j * nx + i] * 1.0) * (c.reliefMix == null ? 1 : c.reliefMix); }
      blur(m, 1, 1);
      this.hmap = m; this.hnx = nx; this.hny = ny; this.hcell = cell;
      this.Zat = (x, y) => { const fx = clamp(x / cell, 0, nx - 1.001), fy = clamp(y / cell, 0, ny - 1.001), i = fx | 0, j = fy | 0, u = fx - i, v = fy - j; return (m[j * nx + i] * (1 - u) + m[j * nx + i + 1] * u) * (1 - v) + (m[(j + 1) * nx + i] * (1 - u) + m[(j + 1) * nx + i + 1] * u) * v; };
      this.pivot = [G.cx, G.chinY + 0.02 * G.Hf, 0.18 * head.dz];
      this.wHeadAt = (x, y) => { const r = Math.hypot((x - G.cx) / (head.rx * 1.0), (y - hcy) / (hry * 1.0)), hw = 1 - sm(1.0, 1.28, r) ;
        const neck = (1 - sm(G.chinY, G.chinY + 0.75 * G.Hf, y)) * (1 - sm(0.35, 1.1, Math.abs(x - G.cx) / (0.75 * G.Wf))); return Math.max(hw * (1 - sm(G.chinY + 0.5 * G.Hf, G.chinY + 1.0 * G.Hf, y)), neck * (y > hcy ? 1 : 0)); };
      this.wBodyAt = (x, y) => sm(G.chinY + 0.15 * G.Hf, G.chinY + 0.9 * G.Hf, y) * (1 - sm(1380, 1650, y));
    }

    // ----- bosses d'expression -----
    buildBumps() {
      const { P, G } = this, Wm = G.Wm, E = G.E, B = []; this.bumpNames = [];
      const g2 = (x, y, cx, cy, sx, sy) => Math.exp(-0.5 * (Math.pow((x - cx) / sx, 2) + Math.pow((y - cy) / sy, 2)));
      const add = (name, wf, prot = true) => { B.push({ name, wf: prot ? (x, y) => { const w = wf(x, y); return w > 0.004 ? w * (1 - this.prot(x, y)) : 0; } : wf }); this.bumpNames.push(name); };
      const jawW = (x, y) => { const d = y - this.ymAt(x); return this.lowSide(x, y) * (1 - sm(G.chinY + 6, G.chinY + 0.42 * G.Hf, y)) * Math.exp(-0.5 * Math.pow((x - G.cx) / (0.58 * G.Wf), 2)) * lerp(0.88, 1, clamp(d / (G.chinY - G.mcy), 0, 1)); };
      const band = y0 => y => 1 - sm(14, 28, y - y0);
      add('jaw', jawW);
      add('jawBand', (x, y) => jawW(x, y) * (1 - sm(12, 26, y - this.ymAt(x))));
      add('cornerA', (x, y) => g2(x, y, G.mA[0], G.mA[1], 0.33 * Wm, 0.33 * Wm));
      add('cornerB', (x, y) => g2(x, y, G.mB[0], G.mB[1], 0.33 * Wm, 0.33 * Wm));
      add('cheekA', (x, y) => g2(x, y, G.mA[0] - 0.12 * Wm, G.mA[1] - 0.6 * Wm, 0.4 * Wm, 0.3 * Wm));
      add('cheekB', (x, y) => g2(x, y, G.mB[0] + 0.12 * Wm, G.mB[1] - 0.6 * Wm, 0.4 * Wm, 0.3 * Wm));
      const uy = (P[0][1] + P[13][1]) / 2, ly = (P[14][1] + P[17][1]) / 2;
      add('upperLip', (x, y) => (1 - this.lowSide(x, y)) * g2(x, y, G.mcx, uy, 0.42 * Wm, 0.2 * Wm));
      add('lowerLip', (x, y) => this.lowSide(x, y) * g2(x, y, G.mcx, ly, 0.42 * Wm, 0.24 * Wm));
      for (const s of ['A', 'B']) { const br = IDX.brow[s].map(i => P[i]); let cx = 0, cy = 0, x0 = 1e9, x1 = -1e9; for (const q of br) { cx += q[0] / br.length; cy += q[1] / br.length; x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); }
        const len = x1 - x0; const inner = s === 'A' ? x1 : x0; this['brow' + s] = { cx, cy, len, inner };
        add('brow' + s, (x, y) => g2(x, y, cx, cy - 4, 0.55 * len, 0.3 * len)); add('browIn' + s, (x, y) => g2(x, y, inner, cy, 0.3 * len, 0.3 * len));
        const ir = this.eyes[s].iris; add('gaze' + s, (x, y) => g2(x, y, ir[0], ir[1], G.irisR * 1.1, G.irisR * 1.1) * this.inEye(x, y), false); }
      this.bumps = B; this.nB = B.length; this.amps = new Float32Array(2 * B.length); this.bi = {}; this.bumpNames.forEach((n, i) => this.bi[n] = i);
    }

    amplitudes(p) {
      const a = this.amps, bi = this.bi, { G } = this, Wm = G.Wm, E = G.E; a.fill(0);
      const set = (n, x, y) => { a[2 * bi[n]] = x; a[2 * bi[n] + 1] = y; };
      const jaw = p.jawOpen || 0, mc = p.mouthClose || 0, fu = p.mouthFunnel || 0, pu = p.mouthPucker || 0, sl = p.mouthSmile || 0, st = p.mouthStretch || 0, ll = p.lowerLipDown || 0, ul = p.upperLipUp || 0;
      const Aj = 0.45 * Wm, jd = Aj * jaw;
      set('jaw', 0, jd); set('jawBand', 0, -jd * clamp(mc, 0, 1));
      const inw = 0.2 * Wm * fu + 0.3 * Wm * pu, ox = 0.07 * Wm * sl + 0.13 * Wm * st;
      const sA = sl + (p.smileAsym || 0), sB = sl - 0.4 * (p.smileAsym || 0), oxA = 0.07 * Wm * sA + 0.13 * Wm * st, oxB = 0.07 * Wm * sB + 0.13 * Wm * st;
      set('cornerA', inw - oxA, -0.15 * Wm * sA + 0.01 * Wm * st); set('cornerB', -inw + oxB, -0.15 * Wm * sB + 0.01 * Wm * st);
      set('cheekA', 0, -0.07 * Wm * sA - 0.02 * Wm * (p.cheekUp || 0)); set('cheekB', 0, -0.07 * Wm * sB - 0.02 * Wm * (p.cheekUp || 0));
      set('upperLip', 0, -(0.14 * ul + 0.05 * fu + 0.03 * pu) * Wm); set('lowerLip', 0, (0.2 * ll + 0.05 * fu) * Wm);
      const bu = p.browUp || 0, bd = p.browDown || 0, bin = p.browInnerUp || 0, by = -0.08 * E * bu + 0.05 * E * bd;
      for (const s of ['A', 'B']) { set('brow' + s, 0, by - (s === 'A' ? 0.08 * E * (p.browUpA || 0) : 0)); set('browIn' + s, (s === 'A' ? 1 : -1) * 0.04 * E * bd, -0.16 * E * bin); }
      const gx = clamp(p.gazeX || 0, -1.5, 1.5), gy = clamp(p.gazeY || 0, -1.5, 1.5);
      set('gazeA', gx * 0.05 * E, gy * 0.04 * E); set('gazeB', gx * 0.05 * E, gy * 0.04 * E);
    }

    // ----- maillages -----
    makeGrid(rect, cell, alphaFn) {
      const [x0, y0, x1, y1] = rect, nx = Math.ceil((x1 - x0) / cell), ny = Math.ceil((y1 - y0) / cell), n = (nx + 1) * (ny + 1);
      const X = new Float32Array(n), Y = new Float32Array(n), uv = new Float32Array(2 * n), al = new Float32Array(n), idx = new Uint32Array(nx * ny * 6);
      const sx = (x1 - x0) / nx, sy = (y1 - y0) / ny;
      for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const k = j * (nx + 1) + i; X[k] = x0 + i * sx; Y[k] = y0 + j * sy; al[k] = alphaFn ? alphaFn(X[k], Y[k]) : 1; }
      let q = 0; for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; idx.set([a, c, b, b, c, d], q); q += 6; }
      return { rect, nx, ny, n, X, Y, uv, al, idx, pts: new Pts(X, Y) };
    }
    buildMeshes() {
      const T = this.T, { W, H, G } = this, o = this.o, hd = o.hdRect || { x: 360, y: 300, w: 360, h: 930 };
      const vs = 'attribute float alpha; varying vec2 vUv; varying float vA; void main(){ vUv=uv; vA=alpha; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }';
      const fs = 'uniform sampler2D map; uniform float premul; varying vec2 vUv; varying float vA; void main(){ vec4 c=texture2D(map,vUv); gl_FragColor = premul>0.5 ? vec4(c.rgb*vA,c.a*vA) : vec4(c.rgb, c.a*vA); }';
      const mat = (tex, blend) => new T.ShaderMaterial({ uniforms: { map: { value: tex }, premul: { value: blend === 'pre' ? 1 : 0 } }, vertexShader: vs, fragmentShader: fs, transparent: blend !== 'opaque', side: T.DoubleSide, depthTest: true, depthWrite: true,
        blending: blend === 'opaque' ? T.NoBlending : T.CustomBlending,
        blendSrc: blend === 'pre' ? T.OneFactor : T.SrcAlphaFactor, blendDst: T.OneMinusSrcAlphaFactor,
        // 2d5 : la couche B (visage HD) ne modifie PAS le canal alpha du RT (l'alpha vient de la découpe, déformée avec la couche A)
        blendSrcAlpha: blend === 'pre' ? T.OneFactor : T.ZeroFactor, blendDstAlpha: blend === 'pre' ? T.OneMinusSrcAlphaFactor : T.OneFactor });
      const tex = img => { const t = new T.Texture(img); t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; };
      this.texA = tex(o.image);
      const A = this.gA = this.makeGrid([0, 0, W, H], this.cfg.cellA || 10, null);
      const ramp = 36, hx0 = hd.x, hy0 = hd.y, hx1 = hd.x + hd.w, hy1 = hd.y + hd.h;
      const B = this.gB = o.imageHD ? this.makeGrid([hx0, hy0, hx1, hy1], this.cfg.cellB || 4, (x, y) => sm(0, ramp, Math.min(x - hx0, hx1 - x, y - hy0, hy1 - y))) : null;
      const R = this.R = { x0: 0, y0: 0, x1: 0, y1: 0, S: this.cfg.overlayScale || 2 };
      { let x0 = 1e9, x1 = -1e9, y0 = 1e9; for (const s of ['A', 'B']) for (const q of this.eyes[s].poly) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); }
        R.x0 = Math.floor(Math.min(x0, G.mA[0]) - 0.35 * G.Wf); R.x1 = Math.ceil(Math.max(x1, G.mB[0]) + 0.35 * G.Wf); R.y0 = Math.floor(y0 - 18); R.y1 = Math.ceil(G.chinY + 0.22 * G.Hf); }
      const C = this.gC = this.makeGrid([R.x0, R.y0, R.x1, R.y1], 4, null);
      const mkUV = (g, x0, y0, w, h) => { for (let k = 0; k < g.n; k++) { g.uv[2 * k] = (g.X[k] - x0) / w; g.uv[2 * k + 1] = 1 - (g.Y[k] - y0) / h; } };
      mkUV(A, 0, 0, W, H); if (B) mkUV(B, hd.x, hd.y, hd.w, hd.h); mkUV(C, R.x0, R.y0, R.x1 - R.x0, R.y1 - R.y0);
      this.ovC = document.createElement('canvas'); this.ovC.width = Math.round((R.x1 - R.x0) * R.S); this.ovC.height = Math.round((R.y1 - R.y0) * R.S); this.ovX = this.ovC.getContext('2d');
      this.texC = new T.CanvasTexture(this.ovC); this.texC.premultiplyAlpha = true; this.texC.generateMipmaps = false; this.texC.minFilter = T.LinearFilter; this.texC.magFilter = T.LinearFilter;
      const bias = { A: 0, B: 1, C: 6 };
      for (const [k, g, bz] of [['A', A, bias.A], ['B', B, bias.B], ['C', C, bias.C]]) { if (!g) continue;
        if (k !== 'C') g.pts.build(this.bumps);
        g.Z = new Float32Array(g.n); g.wH = new Float32Array(g.n); g.wB = new Float32Array(g.n); g.act = [];
        for (let i = 0; i < g.n; i++) { g.Z[i] = this.Zat(g.X[i], g.Y[i]) + bz; g.wH[i] = this.wHeadAt(g.X[i], g.Y[i]); g.wB[i] = this.wBodyAt(g.X[i], g.Y[i]); if (g.wH[i] > 0.001 || g.wB[i] > 0.001 || (k !== 'C' && g.pts.touched[i])) g.act.push(i); }
        g.act = Int32Array.from(g.act); g.pos = new Float32Array(3 * g.n); for (let i = 0; i < g.n; i++) { g.pos[3 * i] = g.X[i]; g.pos[3 * i + 1] = g.Y[i]; g.pos[3 * i + 2] = g.Z[i]; }
        const geo = new T.BufferGeometry(); g.posAttr = new T.BufferAttribute(g.pos, 3); g.posAttr.setUsage(T.DynamicDrawUsage); geo.setAttribute('position', g.posAttr); geo.setAttribute('uv', new T.BufferAttribute(g.uv, 2)); geo.setAttribute('alpha', new T.BufferAttribute(g.al, 1)); geo.setIndex(new T.BufferAttribute(g.idx, 1));
        g.mesh = new T.Mesh(geo, mat(k === 'A' ? this.texA : k === 'B' ? (this.texB = tex(o.imageHD)) : this.texC, k === 'A' ? 'opaque' : k === 'B' ? 'alpha' : 'pre')); if (k === 'C') { g.mesh.material.depthTest = false; g.mesh.material.depthWrite = false; } g.mesh.frustumCulled = false; g.scene = new T.Scene(); g.scene.add(g.mesh); }
      // sondes : positions déformées des contours bouche/yeux (même champ que le maillage)
      const probe = [], nud = [], P = this.P; this.probeIdx = {};
      const addP = (key, ids, nd = 0) => { this.probeIdx[key] = [probe.length, ids.length]; ids.forEach((i, k) => { probe.push(P[i]); nud.push(nd && k > 0 && k < ids.length - 1 ? nd : 0); }); };
      addP('inUp', IDX.inUp, -1.5); addP('inLo', IDX.inLo, 1.5); addP('outUp', [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]); addP('outLo', [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291]);
      for (const s of ['A', 'B']) { addP('eu' + s, IDX.eyeUp[s]); addP('el' + s, IDX.eyeLo[s]); }
      this.probe = new Pts(Float32Array.from(probe.map(q => q[0])), Float32Array.from(probe.map(q => q[1])), Float32Array.from(probe.map((q, i) => q[1] + nud[i]))); this.probe.build(this.bumps);
      // caméra orthographique : vue = zone du portrait affichée
      const v = this.view = o.view || { x: 0, y: 0, w: W, h: H };
      this.camera = new T.OrthographicCamera(v.x, v.x + v.w, v.y, v.y + v.h, -2000, 2000); this.camera.position.set(0, 0, 1000); this.camera.lookAt(0, 0, 0);
    }
    pp(key) { const [s, n] = this.probeIdx[key], pr = this.probe, out = []; for (let i = 0; i < n; i++) out.push([pr.x[s + i] + pr.dx[s + i], pr.y[s + i] + pr.dy[s + i]]); return out; }

    // ----- boucle de pose -----
    pose(g, p, ex) {
      const { pivot, G } = this, d2r = Math.PI / 180, yaw = (p.yaw || 0) * d2r, pit = (p.pitch || 0) * d2r, rol = (p.roll || 0) * d2r;
      const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pit), sp = Math.sin(pit), cr = Math.cos(rol), sr = Math.sin(rol);
      const br = ex.breath, pos = g.pos, act = g.act, X = g.X, Y = g.Y, Z = g.Z, dx = ex.useExpr ? g.pts.dx : null, dy = ex.useExpr ? g.pts.dy : null, wH = g.wH, wB = g.wB, px = pivot[0], py = pivot[1], pz = pivot[2];
      const bob = (p.bob || 0) - 1.6 * br;
      for (let a = 0; a < act.length; a++) { const i = act[a]; let x = X[i] + (dx ? dx[i] : 0), y = Y[i] + (dy ? dy[i] : 0), z = Z[i];
        const w = wH[i];
        if (w > 0) { let u = x - px, v = y - py, q = z - pz;
          let u1 = u * cy + q * sy, q1 = -u * sy + q * cy; u = u1; q = q1;
          let v1 = v * cp + q * sp; q1 = -v * sp + q * cp; v = v1; q = q1;
          u1 = u * cr - v * sr; v1 = u * sr + v * cr; u = u1; v = v1;
          x += w * (px + u - x); y += w * (py + v - y + bob); z += w * (pz + q - z); }
        const wb = wB[i]; if (wb > 0) { y += -5 * br * wb; x += (X[i] - G.cx) * 0.006 * br * wb; }
        pos[3 * i] = x; pos[3 * i + 1] = y; pos[3 * i + 2] = z; }
      g.posAttr.needsUpdate = true;
    }

    update(t, p) {
      p = p || {}; const t0 = performance.now();
      const ex = { breath: p.breath != null ? p.breath : 0.5 + 0.5 * Math.sin(2 * Math.PI * t / 4.3), useExpr: true };
      this.amplitudes(p);
      this.gA.pts.expr(this.amps); this.pose(this.gA, p, ex);
      if (this.gB) { this.gB.pts.expr(this.amps); this.pose(this.gB, p, ex); }
      this.probe.expr(this.amps);
      const t1 = performance.now(); this.paintOverlay(p); const t2 = performance.now();
      this.pose(this.gC, p, { breath: ex.breath, useExpr: false });
      const tm = this.timing; tm.upd += (t1 - t0) + (performance.now() - t2); tm.ov += t2 - t1; tm.n++;
    }
    render(renderer, viewport) {
      const r = renderer, ac = r.autoClear; r.autoClear = false;
      if (viewport) { r.setViewport(viewport.x, viewport.y, viewport.w, viewport.h); r.setScissor(viewport.x, viewport.y, viewport.w, viewport.h); r.setScissorTest(true); }
      r.clearDepth(); r.render(this.gA.scene, this.camera);
      if (this.gB) { r.clearDepth(); r.render(this.gB.scene, this.camera); }
      r.render(this.gC.scene, this.camera);
      if (viewport) r.setScissorTest(false); r.autoClear = ac;
    }

    // ----- overlay dynamique : paupières + intérieur de bouche (espace « expression », avant pose) -----
    paintOverlay(p) {
      const ctx = this.ovX, R = this.R, S = R.S, G = this.G; let dirty = false;
      const bl = { A: clamp(p.blinkR != null ? p.blinkR : (p.blink || 0), 0, 1), B: clamp(p.blinkL != null ? p.blinkL : (p.blink || 0), 0, 1) };
      const inUp = this.pp('inUp'), inLo = this.pp('inLo'), h = inLo[5][1] - inUp[5][1];
      const wantMouth = h > 2.2, wantEye = bl.A > 0.01 || bl.B > 0.01;
      if (!(wantMouth || wantEye || this.ovDirty)) return;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, this.ovC.width, this.ovC.height); ctx.setTransform(S, 0, 0, S, -R.x0 * S, -R.y0 * S);
      if (wantEye) for (const s of ['A', 'B']) if (bl[s] > 0.01) this.paintEye(ctx, s, bl[s]);
      if (wantMouth) { this.paintLips(ctx, this.pp('outUp'), this.pp('outLo'), inUp, inLo, h, p); this.paintMouth(ctx, inUp, inLo, h, p); }
      this.ovDirty = wantMouth || wantEye; this.texC.needsUpdate = true;
    }
    paintEye(ctx, s, b) {
      const U = this.pp('eu' + s), L = this.pp('el' + s), n = U.length, c = this.lidC[s === 'A' ? 0 : 1], lash = this.lashC;
      const E = []; const be = Math.pow(b, 0.9); for (let i = 0; i < n; i++) { const open = L[i][1] - U[i][1]; E.push([U[i][0], U[i][1] + (open + 2.2) * be - (i === 0 || i === n - 1 ? 0 : 0)]); }
      const top = Math.min(...U.map(q => q[1])) - 7, bot = Math.max(...L.map(q => q[1]));
      const gr = ctx.createLinearGradient(0, top, 0, bot); const col = (c2, k, a) => `rgba(${Math.round(c2[0] * k)},${Math.round(c2[1] * k)},${Math.round(c2[2] * k)},${a})`;
      gr.addColorStop(0, col(c.top, 1.08, 1)); gr.addColorStop(0.45, col(c.mid, 1, 1)); gr.addColorStop(1, col(c.bot, 1, 1));
      ctx.save(); ctx.fillStyle = gr; ctx.shadowColor = col(c.mid, 1, 1); ctx.shadowBlur = 2.5; ctx.beginPath(); ctx.moveTo(U[0][0] - 1.5, U[0][1] - 1);
      const curve = (pts, dy) => { for (let i = 1; i < pts.length - 1; i++) { const m = [(pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2 + dy]; ctx.quadraticCurveTo(pts[i][0], pts[i][1] + dy, m[0], m[1]); } ctx.lineTo(pts[pts.length - 1][0], pts[pts.length - 1][1] + dy); };
      curve(U, -3); ctx.lineTo(U[n - 1][0] + 1.5, U[n - 1][1] + 0.5); const Er = E.slice().reverse(); ctx.lineTo(Er[0][0], Er[0][1]); curve(Er, 0); ctx.closePath(); ctx.fill(); ctx.shadowBlur = 0;
      // cil + ombre sous la paupière
      ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = `rgba(${lash[0]},${lash[1]},${lash[2]},${0.55 + 0.45 * Math.min(1, b * 1.4)})`; ctx.lineWidth = 1.5 + 0.9 * b;
      ctx.beginPath(); ctx.moveTo(E[0][0], E[0][1]); for (let i = 1; i < n - 1; i++) { const m = [(E[i][0] + E[i + 1][0]) / 2, (E[i][1] + E[i + 1][1]) / 2]; ctx.quadraticCurveTo(E[i][0], E[i][1], m[0], m[1]); } ctx.lineTo(E[n - 1][0], E[n - 1][1]); ctx.stroke();
      ctx.restore();
    }
    // ----- lèvres peintes : bande de lèvre (couleur échantillonnée) entre contour externe et interne, volume + liseré + reflet -----
    paintLips(ctx, oU, oL, iU, iL, h, p) {
      const { G } = this, Wm = G.Wm, lc = this.lipC, lip = [lc[0] * 0.92, lc[1] * 0.78, lc[2] * 0.78], k = clamp((h - 1.5) / (0.04 * Wm), 0, 1); if (k <= 0) return;   // fondu avec l'ouverture
      const sm = (a) => { const y = a.map(q => q[1]); return a.map((q, i) => [q[0], i && i < a.length - 1 ? 0.25 * y[i - 1] + 0.5 * y[i] + 0.25 * y[i + 1] : q[1]]); };
      oU = sm(oU); oL = sm(oL); iU = sm(iU); iL = sm(iL);
      const rgb = (c, m, a = 1) => `rgba(${Math.round(Math.min(255, c[0] * m))},${Math.round(Math.min(255, c[1] * m))},${Math.round(Math.min(255, c[2] * m))},${a})`;
      const path = (A, B) => { ctx.beginPath(); ctx.moveTo(A[0][0], A[0][1]); for (let i = 1; i < A.length - 1; i++) ctx.quadraticCurveTo(A[i][0], A[i][1], (A[i][0] + A[i + 1][0]) / 2, (A[i][1] + A[i + 1][1]) / 2); ctx.lineTo(A[A.length - 1][0], A[A.length - 1][1]);
        for (let i = B.length - 1; i > 0; i--) ctx.quadraticCurveTo(B[i][0], B[i][1], (B[i][0] + B[i - 1][0]) / 2, (B[i][1] + B[i - 1][1]) / 2); ctx.lineTo(B[0][0], B[0][1]); ctx.closePath(); };
      const yTop = Math.min(...oU.map(q => q[1])), yBot = Math.max(...oL.map(q => q[1]));
      ctx.save(); ctx.globalAlpha = k;
      // lèvre haute (un peu plus sombre) puis basse (plus claire, reflet)
      let g = ctx.createLinearGradient(0, yTop, 0, Math.max(...iU.map(q => q[1]))); g.addColorStop(0, rgb(lip, 0.92)); g.addColorStop(1, rgb(lip, 0.70)); ctx.fillStyle = g; path(oU, iU); ctx.fill();
      g = ctx.createLinearGradient(0, Math.min(...iL.map(q => q[1])), 0, yBot); g.addColorStop(0, rgb(lip, 0.80)); g.addColorStop(0.5, rgb(lip, 1.02)); g.addColorStop(1, rgb(lip, 1.08)); ctx.fillStyle = g; path(iL, oL); ctx.fill();
      // reflet doux sur la lèvre basse
      { const mx = (oL[0][0] + oL[oL.length - 1][0]) / 2, hw = (oL[oL.length - 1][0] - oL[0][0]) / 2, yy = (iL[5][1] + oL[5][1]) / 2; ctx.save(); ctx.translate(mx, yy); ctx.scale(1, 0.16); const r = ctx.createRadialGradient(0, 0, 0, 0, 0, hw * 0.4); r.addColorStop(0, 'rgba(255,235,228,0.35)'); r.addColorStop(1, 'rgba(255,235,228,0)'); ctx.fillStyle = r; ctx.beginPath(); ctx.arc(0, 0, hw * 0.4, 0, 6.3); ctx.fill(); ctx.restore(); }
      // liseré sombre fin sur le contour externe (définit la forme des lèvres)
      ctx.strokeStyle = rgb(lip, 0.50, 0.38); ctx.lineWidth = 0.9; ctx.lineJoin = 'round';
      for (const A of [oU, oL]) { ctx.beginPath(); ctx.moveTo(A[0][0], A[0][1]); for (let i = 1; i < A.length - 1; i++) ctx.quadraticCurveTo(A[i][0], A[i][1], (A[i][0] + A[i + 1][0]) / 2, (A[i][1] + A[i + 1][1]) / 2); ctx.lineTo(A[A.length - 1][0], A[A.length - 1][1]); ctx.stroke(); }
      ctx.restore();
    }
    paintMouth(ctx, up, lo, h, p) {
      { const sm1 = (a) => { for (let pass = 0; pass < 2; pass++) { const y = a.map((q) => q[1]); for (let i = 1; i < a.length - 1; i++) a[i][1] = 0.25 * y[i - 1] + 0.5 * y[i] + 0.25 * y[i + 1]; } return a; }; up = sm1(up.map((q) => q.slice())); lo = sm1(lo.map((q) => q.slice())); }   // contours lissés (plus de lobes)
      const { G } = this, Wm = G.Wm, lip = this.lipC, S = this.R.S; const x0 = up[0][0], x1 = up[up.length - 1][0], hw = (x1 - x0) / 2, mx = (x0 + x1) / 2;
      const yAt = (poly, x) => { for (let i = 0; i < poly.length - 1; i++) if (x >= poly[i][0] && x <= poly[i + 1][0]) { const t = (x - poly[i][0]) / (poly[i + 1][0] - poly[i][0] || 1); return lerp(poly[i][1], poly[i + 1][1], t); } return x < poly[0][0] ? poly[0][1] : poly[poly.length - 1][1]; };
      const upS = up.slice().sort((a, b) => a[0] - b[0]), loS = lo.slice().sort((a, b) => a[0] - b[0]);
      const rgb = (c, k, a = 1) => `rgba(${Math.round(c[0] * k)},${Math.round(c[1] * k)},${Math.round(c[2] * k)},${a})`;
      const outline = () => { const sp = (pts, first) => { if (first) ctx.moveTo(pts[0][0], pts[0][1]); else ctx.lineTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length - 1; i++) ctx.quadraticCurveTo(pts[i][0], pts[i][1], (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2); ctx.lineTo(pts[pts.length - 1][0], pts[pts.length - 1][1]); };
        ctx.beginPath(); sp(up, true); sp(lo.slice().reverse(), false); ctx.closePath(); };
      ctx.save(); outline(); ctx.clip();
      const yTop = Math.min(...up.map(q => q[1])) - 1, yBot = Math.max(...lo.map(q => q[1])) + 1;
      // cavité : sombre, dégradée (rouge-brun profond), plus claire vers le bas
      const cav = ctx.createLinearGradient(0, yTop, 0, yBot); cav.addColorStop(0, 'rgb(34,10,12)'); cav.addColorStop(0.55, 'rgb(58,18,20)'); cav.addColorStop(1, 'rgb(84,28,30)');
      ctx.fillStyle = cav; ctx.fillRect(x0 - 2, yTop - 2, x1 - x0 + 4, yBot - yTop + 4);
      // langue discrète (bouche bien ouverte seulement)
      if (h > 0.22 * Wm && (p.mouthFunnel || 0) < 0.5) { const tw = hw * 0.5, th = Math.min(h * 0.38, 0.16 * Wm), ty = yAt(loS, mx) + 1; const tg = ctx.createRadialGradient(mx, ty - th * 0.5, 1, mx, ty, tw);
        tg.addColorStop(0, 'rgba(170,84,84,0.85)'); tg.addColorStop(0.7, 'rgba(130,56,58,0.8)'); tg.addColorStop(1, 'rgba(70,24,26,0.3)');
        ctx.fillStyle = tg; ctx.beginPath(); ctx.ellipse(mx, ty, tw, th, 0, Math.PI, 2 * Math.PI); ctx.fill(); }
      const prof = x => 1 - 0.5 * Math.pow((x - mx) / hw, 2);
      // dents du haut : rangée régulière de dents individuelles blanc chaud, liseré d'ombre fin, ombre de la lèvre, gencive à peine visible, spéculaire doux
      const fu = p.mouthFunnel || 0, thU = Math.min(0.40 * h, 0.085 * Wm) * (1 - 0.75 * fu) * Math.min(1, Math.max(0, (h - 0.07 * Wm) / (0.05 * Wm)));   // dents du haut : seulement bouche assez ouverte, jamais en bloc
      if (thU > 1.2) {
        const xa = x0 + 0.08 * hw, xb = x1 - 0.08 * hw, span = xb - xa, B = [-1, -0.66, -0.43, -0.22, 0, 0.22, 0.43, 0.66, 1];  // limites des dents (fraction de la demi-largeur)
        const gumH = Math.min(thU * 0.16, 2.6);
        for (let i = 0; i < B.length - 1; i++) {
          const ua = (B[i] + 1) / 2, ub = (B[i + 1] + 1) / 2, ta = xa + ua * span + 0.5, tb = xa + ub * span - 0.5, tm = (ta + tb) / 2, cen = 1 - Math.abs(B[i] + B[i + 1]) * 0.5 * 0.35;
          const yA = yAt(upS, tm) - 0.8, len = thU * prof(tm) * cen, yB = yA + len, r = Math.min((tb - ta) * 0.45, len * 0.5);
          const tg = ctx.createLinearGradient(0, yA, 0, yB); tg.addColorStop(0, 'rgb(236,220,204)'); tg.addColorStop(0.28, 'rgb(255,250,240)'); tg.addColorStop(1, 'rgb(246,234,218)');
          ctx.fillStyle = tg; ctx.beginPath(); ctx.moveTo(ta, yA); ctx.lineTo(tb, yA); ctx.lineTo(tb, yB - r); ctx.quadraticCurveTo(tb, yB, tb - r, yB); ctx.lineTo(ta + r, yB); ctx.quadraticCurveTo(ta, yB, ta, yB - r); ctx.closePath(); ctx.fill();
          const sg = ctx.createLinearGradient(ta, 0, tb, 0); sg.addColorStop(0, 'rgba(150,108,96,0.38)'); sg.addColorStop(0.22, 'rgba(150,108,96,0)'); sg.addColorStop(0.78, 'rgba(150,108,96,0)'); sg.addColorStop(1, 'rgba(150,108,96,0.38)'); ctx.fillStyle = sg; ctx.fill();
          if (i === 3 || i === 4) { ctx.fillStyle = 'rgba(255,255,255,0.55)'; ctx.beginPath(); ctx.ellipse(i === 3 ? tb - (tb - ta) * 0.35 : ta + (tb - ta) * 0.35, yA + len * 0.45, Math.max(0.8, (tb - ta) * 0.12), Math.max(1, len * 0.2), 0, 0, 2 * Math.PI); ctx.fill(); } }
        ctx.strokeStyle = 'rgba(120,80,70,0.30)'; ctx.lineWidth = 0.6; for (let i = 1; i < B.length - 1; i++) { const x = xa + (B[i] + 1) / 2 * span; ctx.beginPath(); ctx.moveTo(x, yAt(upS, x)); ctx.lineTo(x, yAt(upS, x) + thU * prof(x) * 0.95); ctx.stroke(); }
        // gencive rosée à peine visible + ombre portée de la lèvre haute sur les dents
        const gg = ctx.createLinearGradient(0, yTop, 0, yTop + gumH + 2); gg.addColorStop(0, 'rgba(196,96,100,0.55)'); gg.addColorStop(1, 'rgba(196,96,100,0)'); ctx.fillStyle = gg; ctx.fillRect(xa, yTop - 1, span, gumH + 2);
        const ls = ctx.createLinearGradient(0, yTop, 0, yTop + thU * 0.55); ls.addColorStop(0, 'rgba(70,28,26,0.45)'); ls.addColorStop(1, 'rgba(70,28,26,0)'); ctx.fillStyle = ls; ctx.fillRect(xa, yTop - 1, span, thU * 0.55 + 1);
        ctx.fillStyle = 'rgba(255,255,255,0.14)'; ctx.fillRect(xa + span * 0.08, yTop + thU * 0.5, span * 0.84, Math.max(0.6, thU * 0.06));
      }
      // dents du bas : seulement bouche très ouverte, dans l'ombre
      const thL = Math.min(0.3 * Math.max(0, h - 0.3 * Wm), 0.065 * Wm) * (1 - fu);
      if (thL > 1.2) { const xa = x0 + 0.2 * hw, xb = x1 - 0.2 * hw; const pth = new Path2D(); for (let i = 0; i <= 20; i++) { const x = lerp(xa, xb, i / 20), y = yAt(loS, x) - thL * prof(x); i ? pth.lineTo(x, y) : pth.moveTo(x, y); } for (let i = 20; i >= 0; i--) { const x = lerp(xa, xb, i / 20); pth.lineTo(x, yAt(loS, x) + 0.8); } pth.closePath();
        const gr = ctx.createLinearGradient(0, yBot - thL - 2, 0, yBot); gr.addColorStop(0, 'rgb(214,196,178)'); gr.addColorStop(1, 'rgb(140,112,100)'); ctx.fillStyle = gr; ctx.fill(pth); }
      // ombres : bords de bouche + coins + dessous de la lèvre haute
      const sh = ctx.createLinearGradient(x0, 0, x1, 0); sh.addColorStop(0, 'rgba(10,2,2,0.75)'); sh.addColorStop(0.16, 'rgba(10,2,2,0)'); sh.addColorStop(0.84, 'rgba(10,2,2,0)'); sh.addColorStop(1, 'rgba(10,2,2,0.75)'); ctx.fillStyle = sh; ctx.fillRect(x0 - 2, yTop - 2, x1 - x0 + 4, yBot - yTop + 4);
      const sv = ctx.createLinearGradient(0, yTop, 0, yTop + Math.max(3, h * 0.3)); sv.addColorStop(0, 'rgba(10,2,2,0.5)'); sv.addColorStop(1, 'rgba(10,2,2,0)'); ctx.fillStyle = sv; ctx.fillRect(x0 - 2, yTop - 2, x1 - x0 + 4, Math.max(3, h * 0.3) + 2);
      ctx.strokeStyle = rgb(lip, 0.32, 0.4); ctx.lineWidth = 1.3; ctx.lineJoin = 'round'; outline(); ctx.stroke();
      ctx.restore();
      // ombre douce sous la lèvre inférieure
      { ctx.save(); const sy = yAt(loS, mx) + 0.028 * Wm; ctx.translate(mx, sy); ctx.scale(1, 0.22); const sg2 = ctx.createRadialGradient(0, 0, 0, 0, 0, hw * 0.7); sg2.addColorStop(0, 'rgba(70,30,22,0.30)'); sg2.addColorStop(1, 'rgba(70,30,22,0)'); ctx.fillStyle = sg2; ctx.beginPath(); ctx.arc(0, 0, hw * 0.7, 0, 2 * Math.PI); ctx.fill(); ctx.restore(); }
      // reflets doux sur les lèvres
      ctx.save(); const ly = yAt(loS, mx) + 0.03 * Wm; ctx.translate(mx, ly); ctx.scale(1, 0.12); const lg = ctx.createRadialGradient(0, 0, 0, 0, 0, hw * 0.45); lg.addColorStop(0, 'rgba(255,240,235,0.30)'); lg.addColorStop(1, 'rgba(255,240,235,0)'); ctx.fillStyle = lg; ctx.beginPath(); ctx.arc(0, 0, hw * 0.45, 0, 2 * Math.PI); ctx.fill(); ctx.restore();
    }
  }
  root.PhotoHead = PhotoHead;
})(typeof window !== 'undefined' ? window : globalThis);
