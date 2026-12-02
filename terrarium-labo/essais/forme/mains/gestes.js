// gestes.js : personnage « marionnette » par couches (torse+tête, avant-bras G/D, mains) pour three.js (r149).
//   const G = new RENDU.Gestes({ THREE, dir: '/essais/forme/mains/couches/', nom: 'michael', S: 0.85/1080 });
//   await G.ready; scene.add(G.group);            // groupe centré sur le centre du portrait 1080x1920, unités = mètres (S m/px), y vers le haut
//   G.play('explique', 3.2); G.update(t);          // déterministe en t (aucun état : somme de réponses indicielles du 2e ordre en forme fermée)
//   G.setTorsoMap(tex)                             // remplace la texture du torse par celle de PhotoHead (même canevas 1080x1920, alpha conservé)
//   G.opts.material = (tex, couche) => Material    // (avant construction) pour brancher le shader d'étalonnage de carton.js
// Gestes : 'explique', 'menton', 'haussement', 'frotte', 'pause' (retour au repos). Le repos = respiration + micro-mouvement des mains jointes.
(function (g) {
  const R = g.RENDU = g.RENDU || {};
  const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  // réponse indicielle d'un système du 2e ordre (omega rad/s, zeta) : 0 -> 1, avec léger dépassement si zeta < 1
  function step(t, w, z) {
    if (t <= 0) return 0;
    if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t);
    const wd = w * Math.sqrt(1 - z * z), e = Math.exp(-z * w * t);
    return 1 - e * (Math.cos(wd * t) + (z * w / wd) * Math.sin(wd * t));
  }
  // ddl : hx,hy (px), hr (deg), hs (échelle), clx,cly,crx,cry (coudes G/D, px), sh (épaules, px vers le haut), ped (déformation « plis » 0..1)
  const DOF = ['hx', 'hy', 'hr', 'hs', 'clx', 'cly', 'crx', 'cry', 'sh'];
  const RAIDEUR = { hx: [16, 0.62], hy: [14, 0.62], hr: [15, 0.55], hs: [14, 0.7], clx: [11, 0.7], cly: [11, 0.7], crx: [11, 0.7], cry: [11, 0.7], sh: [20, 0.5] };
  // gestes : liste d'étapes [dt, {ddl: valeur cible}] ; en fin de geste, retour au repos (étape finale auto)
  const GESTES = {
    explique: { d: 2.7, steps: [
      [0.00, { hy: -170, hs: 0.05, hr: -3, cly: -28, cry: -28, clx: 20, crx: -20, sh: 3 }],
      [0.38, { hy: -225, hr: 3 }],
      [0.70, { hx: 34, hy: -178, hr: 7 }],
      [1.05, { hx: -26, hy: -232, hr: -7 }],
      [1.45, { hx: 8, hy: -190, hr: -2 }],
      [1.80, { hy: -240, hr: 2, hs: 0.07 }],
      [2.15, { hx: 0, hy: 0, hr: 0, hs: 0, cly: 0, cry: 0, clx: 0, crx: 0, sh: 0 }]] },
    menton: { d: 3.6, steps: [
      [0.00, { hy: -190, hs: -0.03, hr: -4, cly: -60, cry: -60, clx: 40, crx: -40, sh: 6 }],
      [0.55, { hy: -495, hs: -0.07, hr: -9, hx: 6, cly: -150, cry: -150, clx: 70, crx: -70, sh: 10 }],
      [1.50, { hr: -6, hy: -503, hx: 10 }],
      [2.30, { hr: -11, hy: -493, hx: 4 }],
      [3.00, { hy: 0, hs: 0, hr: 0, hx: 0, cly: 0, cry: 0, clx: 0, crx: 0, sh: 0 }]] },
    haussement: { d: 1.5, steps: [
      [0.00, { sh: 58, hy: -26, cly: -26, cry: -26, hs: 0.02 }],
      [0.60, { sh: 62, hy: -30 }],
      [0.95, { sh: 0, hy: 0, cly: 0, cry: 0, hs: 0 }]] },
    // 'frotte' : mains qui se frottent (oscillation procédurale)
    frotte: { d: 2.4, steps: [
      [0.00, { hy: -75, hs: 0.03, cly: -20, cry: -20 }],
      [1.90, { hy: 0, hs: 0, cly: 0, cry: 0 }]],
      osc: (u) => { const a = sm(0.15, 0.4, u) * (1 - sm(1.5, 1.9, u)); return { hx: 13 * Math.sin(u * 2 * Math.PI * 3.2) * a, hr: 2.6 * Math.sin(u * 2 * Math.PI * 3.2 + 0.8) * a, hy: 4 * Math.sin(u * 2 * Math.PI * 6.4) * a }; } },
  };
  // tout geste est une tâche { nom, t0 } ; la pose = repos + somme des réponses indicielles des gestes joués
  function Gestes(o) {
    this.opts = o; const T = this.T = o.THREE; this.S = o.S || 0.85 / 1080; this.plan = []; this.torseMap = null;
    this.group = new T.Group(); this.layers = {}; this.meshes = {};
    const loader = new T.TextureLoader(), self = this;
    const get = (u) => new Promise((ok, ko) => loader.load(u, ok, undefined, ko));
    this.ready = fetch(o.dir + o.nom + '_meta.json').then((r) => r.json()).then(async (meta) => {
      self.meta = meta; const P = meta.pts;
      self.P0 = { c: P.mains_centre, eL: P.coudeG, wL: P.poignetG, eR: P.coudeD, wR: P.poignetD, mL: P.manchetteG, mR: P.manchetteD };
      const order = ['torse', 'avantbrasG', 'avantbrasD', 'mains'];
      for (let i = 0; i < order.length; i++) {
        const k = order[i], tex = await get(o.dir + o.nom + '_' + k + '.png'); tex.minFilter = T.LinearFilter; tex.generateMipmaps = false; if (T.sRGBEncoding) tex.encoding = T.sRGBEncoding;
        const bb = meta.couches[k], nx = k === 'torse' ? 24 : 28, ny = k === 'torse' ? 40 : 12;
        const geo = new T.PlaneGeometry(1, 1, nx, ny), rest = new Float32Array(geo.attributes.position.count * 2);
        const pos = geo.attributes.position; // coordonnées rest en px canevas (y vers le bas)
        for (let j = 0; j < pos.count; j++) { const u = pos.getX(j) + 0.5, v = 0.5 - pos.getY(j); rest[2 * j] = bb[0] + u * (bb[2] - bb[0]); rest[2 * j + 1] = bb[1] + v * (bb[3] - bb[1]); }
        const mat = o.material ? o.material(tex, k) : new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, depthTest: false });
        const m = new T.Mesh(geo, mat); m.renderOrder = 10 + i; m.frustumCulled = false; m.position.z = i * 0.001; self.group.add(m);
        self.layers[k] = { mesh: m, rest, geo, tex, bb }; self.meshes[k] = m;
      }
      self.update(0); return self;
    });
  }
  Gestes.prototype.setTorsoMap = function (tex) { const m = this.layers.torse.mesh.material; m.map = tex; m.needsUpdate = true; };
  Gestes.prototype.play = function (nom, t0) { if (nom === 'pause') nom = null; this.plan.push({ nom, t0 }); this.plan.sort((a, b) => a.t0 - b.t0); return this; };
  Gestes.prototype.clear = function () { this.plan.length = 0; return this; };
  Gestes.DUREES = Object.fromEntries(Object.keys(GESTES).map((k) => [k, GESTES[k].d]));
  // pose à l'instant t (objet ddl)
  Gestes.prototype.pose = function (t) {
    const p = {}; for (const k of DOF) p[k] = 0;
    // un geste qui en suit un autre repart de la pose courante : on les traite dans l'ordre, chaque étape ajoute Delta = cible - dernière cible
    let cur = {}; for (const k of DOF) cur[k] = 0;
    for (const e of this.plan) {
      const G = GESTES[e.nom]; if (!G) continue;
      for (const [dt, tg] of G.steps) {
        const ts = e.t0 + dt; if (ts > t + 4) { for (const k in tg) cur[k] = tg[k]; continue; }
        for (const k in tg) { const d = tg[k] - cur[k]; cur[k] = tg[k]; if (d !== 0) { const [w, z] = RAIDEUR[k]; p[k] += d * step(t - ts, w, z); } }
      }
      if (G.osc) { const o = G.osc(t - e.t0); if (t >= e.t0 && t <= e.t0 + G.d) for (const k in o) p[k] += o[k]; }
    }
    // repos : respiration + micro-mouvement des mains jointes (continu, déterministe)
    const b = Math.sin(t * 2 * Math.PI / 4.2), b2 = Math.sin(t * 2 * Math.PI / 6.9 + 1.3);
    p.sh += 2.2 * b; p.hy += -3.2 * b + 1.2 * b2; p.hx += 2.2 * Math.sin(t * 2 * Math.PI / 5.3 + 0.4); p.hr += 0.45 * Math.sin(t * 2 * Math.PI / 7.7); p.hs += 0.004 * b;
    p.cly += -1.5 * b; p.cry += -1.5 * b;
    return p;
  };
  // transformation d'un avant-bras : charnière coude -> poignet, manchette rigide
  function bras(rest, out, P, E0, W0, cuffX, E, W, hs, sideSign) {
    const ax = W0[0] - E0[0], ay = W0[1] - E0[1], L0 = Math.hypot(ax, ay), ux = ax / L0, uy = ay / L0, nx0 = -uy, ny0 = ux;
    const bx = W[0] - E[0], by = W[1] - E[1], L1 = Math.hypot(bx, by), vx = bx / L1, vy = by / L1, nx1 = -vy, ny1 = vx;
    const tc = ((cuffX - E0[0]) * ux + (W0[1] - E0[1]) * uy * 0 ) / L0;        // abscisse de la manchette le long de l'axe (0..1)
    const Lc0 = (1 - tc) * L0, Lc1 = Lc0 * hs, Ls1 = Math.max(L1 - Lc1, 10);
    const k = Math.max(0.8, Math.min(1.25, Math.pow(L1 / L0, 0.45)));         // épaisseur : suit un peu l'allongement
    const n = rest.length / 2;
    for (let i = 0; i < n; i++) {
      const rx = rest[2 * i] - E0[0], ry = rest[2 * i + 1] - E0[1];
      const t = (rx * ux + ry * uy) / L0, d = rx * nx0 + ry * ny0;
      let s; // position le long du nouvel axe en px
      if (t <= tc) s = t * (Ls1 / tc); else s = Ls1 + (t - tc) * L0 * hs;
      const dd = d * (t > tc ? hs : (1 + (k - 1) * sm(0, tc, t)) );
      out[2 * i] = E[0] + vx * s + nx1 * dd; out[2 * i + 1] = E[1] + vy * s + ny1 * dd;
    }
  }
  Gestes.prototype.update = function (t) {
    if (!this.P0) return; const p = this.pose(t), P = this.P0, S = this.S, L = this.layers, T = this.T;
    const c = P.c, hs = 1 + p.hs, cr = Math.cos(p.hr * Math.PI / 180), sr = Math.sin(p.hr * Math.PI / 180);
    const xf = (q) => { const dx = (q[0] - c[0]) * hs, dy = (q[1] - c[1]) * hs; return [c[0] + dx * cr - dy * sr + p.hx, c[1] + dx * sr + dy * cr + p.hy]; };
    const lift = p.sh * 0.55;
    const eL = [P.eL[0] + p.clx, P.eL[1] + p.cly - lift], eR = [P.eR[0] + p.crx, P.eR[1] + p.cry - lift];
    const wL = xf(P.wL), wR = xf(P.wR);
    const out = {}; const write = (k, fn) => { const Ly = L[k], pos = Ly.geo.attributes.position, n = pos.count, o = out[k] || (out[k] = new Float32Array(n * 2)); fn(Ly.rest, o); for (let i = 0; i < n; i++) pos.setXYZ(i, (o[2 * i] - 540) * S, (960 - o[2 * i + 1]) * S, 0); pos.needsUpdate = true; Ly.geo.computeBoundingSphere && 0; };
    write('avantbrasG', (r, o) => bras(r, o, P, P.eL, P.wL, P.mL, eL, wL, hs, 1));
    write('avantbrasD', (r, o) => bras(r, o, P, P.eR, P.wR, P.mR, eR, wR, hs, -1));
    write('mains', (r, o) => { for (let i = 0; i < r.length; i += 2) { const q = xf([r[i], r[i + 1]]); o[i] = q[0]; o[i + 1] = q[1]; } });
    // torse : épaules qui se lèvent (haussement), nuque et tête quasi fixes
    write('torse', (r, o) => { for (let i = 0; i < r.length; i += 2) { const x = r[i], y = r[i + 1]; const w = sm(1520, 1230, y) * (1 - sm(1230, 1000, y)) * (1 - 0.8 * Math.exp(-Math.pow((x - 540) / 170, 2)) * sm(1500, 1150, y) * 0);
      const side = 0.35 + 0.65 * sm(150, 380, Math.abs(x - 540)); o[i] = x; o[i + 1] = y - p.sh * w * side - (p.sh * 0.15) * sm(1000, 700, y) * 0; } });
  };
  R.Gestes = Gestes;
})(typeof window !== 'undefined' ? window : globalThis);
