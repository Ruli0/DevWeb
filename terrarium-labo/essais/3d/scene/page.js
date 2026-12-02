// Page de rendu : window.frame(t) dessine l'image à l'instant t (déterministe) ; window.capture(q) -> dataURL JPEG/PNG.
// Mises en page : hb = trois panneaux (moitié haute) + supermarché (moitié basse) ; cine = champ/contre-champ plein cadre.
(async function () {
  const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 1080), H = +(Q.get('h') || 1920), LAYOUT = Q.get('layout') || 'hb', DIAL = Q.get('dialogue') || 'amis-legumes-hb';
  const PRE = Q.get('preset') || 'rapide', ORD = ['M', 'O', 'L'], R = RENDU;
  const num = (k, d) => Q.get(k) != null ? +Q.get(k) : d;
  const [anim, gestes, spec] = await Promise.all([fetch('/videos/dialogues/' + DIAL + '/anim.json').then((r) => r.json()), fetch('/essais/3d/animation/gestes.json').then((r) => r.json()), fetch('/videos/dialogues/' + DIAL + '.json').then((r) => r.json())]);
  const COUL = {}; for (const k of ORD) COUL[k] = new THREE.Color(spec.personnages[k].couleur || '#ffffff');
  const L = anim.lignes;
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.autoClear = true; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.appendChild(renderer.domElement);
  // préréglages : 'rapide' = bokeh léger, ss 1, MSAA 4 ; 'final'/'apercu' = ceux de RENDU
  R.PRESETS.rapide = Object.assign({}, R.PRESETS.apercu, { dofTaps: 12, dofRayon: 11, bloomMip: 4 });
  const P = Object.assign({}, R.PRESETS[PRE] || R.PRESETS.rapide, Q.get('ss') ? { ss: +Q.get('ss') } : {}, Q.get('msaa') ? { msaa: +Q.get('msaa') } : {}, Q.get('dof') === '0' ? { dof: false } : {});
  // personnages
  const rigs = {};
  for (const k of ORD) {
    const rig = await RigAnimator.charger('/essais/3d/personnages/' + { M: 'michael', O: 'onyx', L: 'lewis' }[k] + '.glb', { graine: ORD.indexOf(k) + 1 });
    rig.definirGestes(gestes).regler(anim.personnages[k], anim.fps);
    const evts = [], plan = gestes.planning[DIAL] || {};
    for (const l of L) { const pl = plan[String(l.i)] && plan[String(l.i)][k]; for (const e of pl || []) evts.push(Object.assign({}, e, { t: l.t0 + (e.at != null ? e.at : (e.atPct || 0) * l.d) })); }
    rig.planifier(evts); rig.evts.sort((a, b) => a.t0 - b.t0); rigs[k] = rig;
  }
  const studio = Studio.construire(renderer, { persos: rigs, layout: LAYOUT, ombres: num('ombres', 1024) });
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 80);
  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  // enveloppe « locuteur » de chaque personnage à l'instant t
  const parle = (k, t) => { let w = 0; for (const l of L) if (l.qui === k) w = Math.max(w, clamp01((t - (l.t0 - 0.08)) / 0.15) * clamp01((l.t0 + l.d + 0.30 - t) / 0.25)); return w; };
  const montrer = (liste) => { for (const k of ORD) { const v = liste.includes(k); rigs[k].groupe.visible = v; studio.dalles[k].visible = v; studio.chaises[k].visible = false; } };
  // regard « sûr de lui / moqueur » : sourcils bas (AK_BrowDown) + plissement des yeux (AK_EyeSquint), ajoutés après la pose
  const DUR = { M: [0.22, 0.16], O: [0.30, 0.24], L: [0.14, 0.10] };
  const poser = (k, t) => { const rig = rigs[k]; rig.poser(t); const [b, s] = DUR[k]; const k2 = Q.get('dur') != null ? +Q.get('dur') : 1;
    for (const [nom, a] of [['AK_BrowDownLeft', b], ['AK_BrowDownRight', b], ['AK_EyeSquintLeft', s], ['AK_EyeSquintRight', s]]) for (const [m, i] of rig.morphIdx[nom] || []) m.morphTargetInfluences[i] = Math.min(1, m.morphTargetInfluences[i] + a * k2); };
  const mkGl = () => { const gl = renderer.getContext(); const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
  let render;

  if (LAYOUT === 'hb') {
    const hh = Math.round(H / 2), pw = Math.round(W / 3), S = W / 1080;
    const posts = ORD.map(() => new R.Post(renderer, pw, hh, P));
    const sm = Supermarche.construire(W, hh, { ombres: num('ombresSM', 1024) });
    const PB = Object.assign({}, R.PRESETS.apercu, { dof: false, bloom: 0.4, bloomSeuil: 1.2, halation: 0.1, ca: 0, vignette: 0.25, grain: 0.03, nettete: 0.2, chaud: [1.02, 1.0, 0.97], ombres: [1, 1, 1.03], lumieres: [1.02, 1, 0.98], saturation: 1.1, contraste: 1.05, expo: num('expoSM', 1.0) }, Q.get('ssSM') ? { ss: +Q.get('ssSM') } : {});
    const postB = new R.Post(renderer, W, hh, PB);
    const DY = num('dy', 1.12), DD = num('dd', 2.3), FOV = num('fov', 30);
    render = function (t) {
      renderer.setScissorTest(true);
      let wmax = 0, coul = new THREE.Color(1, 1, 1), tot = 0;
      for (const k of ORD) { const w = parle(k, t); if (w > 0) { coul.lerp(COUL[k], w / (tot + w)); tot += w; } wmax = Math.max(wmax, w); }
      ORD.forEach((k, i) => {
        const w = parle(k, t), x0 = i * pw, y0 = H - hh; montrer([k]); poser(k, t);
        const g = rigs[k].groupe, cx = g.position.x;
        studio.eclairer(cx, 0, w, COUL[k], 0);
        cam.fov = FOV; cam.aspect = pw / hh; cam.updateProjectionMatrix();
        const yaw = (i - 1) * -0.10 - (k === 'M' ? 0 : 0);
        cam.position.set(cx + Math.sin(yaw) * DD, DY + 0.12 + 0.01 * Math.sin(t * 0.7 + i), Math.cos(yaw) * DD - 0.02 * Math.sin(t * 0.3)); cam.lookAt(cx, DY - 0.05, 0); cam.updateMatrixWorld();
        renderer.setViewport(x0, y0, pw, hh); renderer.setScissor(x0, y0, pw, hh);
        posts[i].render(studio.scene, cam, t, { focus: cam.position.distanceTo(new THREE.Vector3(cx, 1.2, 0.1)), aperture: num('ouv', 1.0) });
      });
      renderer.setClearColor(0x000000, 1); for (const x of [pw, 2 * pw]) { const sw = Math.max(2, Math.round(4 * S)); renderer.setScissor(x - (sw >> 1), H - hh, sw, hh); renderer.clear(); }
      renderer.setViewport(0, 0, W, hh); renderer.setScissor(0, 0, W, hh);
      sm.update(t, coul, wmax);
      postB.render(sm.scene, sm.cam, t, null);
      renderer.setScissorTest(false); mkGl();
    };
  } else {
    // ---- cinéma : plans de champ/contre-champ
    const post = new R.Post(renderer, W, H, P);
    const TOTAL = +(Q.get('total') || (L[L.length - 1].t0 + L[L.length - 1].d + 0.9));
    const pos0 = { M: [-1.25, 0.35, 0.62], O: [0, -0.2, 0], L: [1.25, 0.35, -0.62] };
    // (rig groupe place déjà par Studio.place('cine'))
    const shot = (k, dd, o) => { o = Object.assign({ yaw: 0, dy: 1.3, ty: 1.08, fov: 28, dd2: 0, d: 2, aperture: 1.1, hh: 0.3, lat: 0 }, o || {});
      const p = pos0[k], ry = p[2], a = ry + o.yaw, tx = p[0], tz = p[1];
      const f = (d) => [tx + Math.sin(a) * d + o.lat, o.dy, tz + Math.cos(a) * d];
      const cible = [tx, o.ty, tz];
      return { d: o.d, de: { pos: f(dd), cible, fov: o.fov }, vers: { pos: f(dd - (o.dd2 || 0.22)), cible, fov: o.fov }, ease: 'lin', handheld: 0.35, focusSur: [tx, 1.25, tz], ouverture: o.aperture, _k: k }; };
    const cuts = []; // [t début, perso, options]
    const YAW = { M: -0.3, O: 0.4, L: 0.45 };
    L.forEach((l, i) => {
      const deb = i === 0 ? 0 : Math.max(L[i - 1].t0 + L[i - 1].d + 0.08, l.t0 - 0.15);
      if (l.i === 7) { cuts.push([deb, l.qui, { yaw: YAW[l.qui], dd2: 0.12 }]); cuts.push([l.t0 + 2.3, 'O', { yaw: 0.3, dd2: 0.08, fov: 26, dy: 1.35 }]); cuts.push([l.t0 + 3.9, l.qui, { yaw: YAW[l.qui] * 0.8, dd2: 0.2, fov: 25 }]); }
      else cuts.push([deb, l.qui, { yaw: YAW[l.qui] * (i % 2 ? 0.85 : 1), dd2: 0.2 + 0.05 * (i % 3), fov: 28 - (i % 3) * 1.5 }]);
    });
    const plans = cuts.map((c, i) => { const fin = i + 1 < cuts.length ? cuts[i + 1][0] : TOTAL, p = shot(c[1], 2.6, Object.assign({ d: fin - c[0] }, c[2])); return p; });
    const seq = R.Cine.sequence(plans);
    window.plans = plans; window.cuts = cuts;
    render = function (t) {
      const st = seq.at(t), k = plans[st.plan]._k;
      const vis = k === 'M' ? ['M', 'O'] : k === 'L' ? ['L', 'O'] : ['M', 'O', 'L']; montrer(vis);
      for (const v of vis) poser(v, t);
      let wmax = parle(k, t);
      R.Cine.appliquer(cam, st); cam.aspect = W / H; cam.updateProjectionMatrix();
      // lumière du locuteur : clé sur le sujet filmé
      const p = pos0[k]; studio.eclairer(p[0], p[1], 1, COUL[k], 0);
      post.render(studio.scene, cam, t, st.dof); mkGl();
    };
  }
  window.frame = (t) => { const a = performance.now(); render(t); return performance.now() - a; };
  window.capture = (fmt, q) => renderer.domElement.toDataURL(fmt || 'image/jpeg', q || 0.95);
  window.rigs = rigs; window.cam = cam; window.studio = studio; window.pret = true;
})().catch((e) => { console.error('ERREUR', e && e.stack || e); window.erreur = String(e && e.stack || e); });
