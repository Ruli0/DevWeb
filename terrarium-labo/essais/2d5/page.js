// page.js : scène « cartons » : window.frame(t) (déterministe) et window.capture(). Paramètres d'URL : w h preset dialogue decor gain
(async function () {
  const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 720), H = +(Q.get('h') || 1280), DIAL = Q.get('dialogue') || 'amis-legumes-hb', DEC = Q.get('decor') || 'bureau', GAIN = +(Q.get('gain') || 1.6), PRESET = Q.get('preset') || 'rapide';
  try {
    const load = (u) => new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ko(new Error('image ' + u)); im.src = u; });
    const json = (u) => fetch(u).then((r) => r.json());
    const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, alpha: false }); renderer.setPixelRatio(1); renderer.setSize(W, H); document.body.appendChild(renderer.domElement);
    const anim = await json(`/videos/dialogues/${DIAL}/anim.json`), meta = await json('/essais/2d5/decoupe2/meta2.json');
    const dec = (RENDU2D5[DEC] || RENDU2D5.bureau)(renderer, {});
    const ID = { M: 'michael', O: 'onyx', L: 'lewis' }, XS = { M: -0.8, O: 0, L: 0.8 }, cartons = {};
    for (const k of ['M', 'O', 'L']) { const n = ID[k], [rgba, hd, lm] = await Promise.all([load(`/essais/2d5/decoupe2/${n}_rgba.png`), load(`/essais/2d5/decoupe2/${n}_hd.png`), json(`/essais/3d/landmarks/${n}.json`)]);
      const c = new RENDU.Carton(Object.assign({ THREE, renderer, scene: dec.scene, name: n, rgba, imageHD: hd, hd, landmarks: lm, meta: meta[n], x: XS[k] + (k === 'O' ? 0 : 0), z: k === 'O' ? -0.012 : 0, tableY: dec.tableY }, {}));
      const u = c.mat.uniforms, cg = dec.carton; u.key.value.set(...cg.key); u.shade.value.set(...cg.shade); u.rimL.value.set(...cg.rimL); u.rimR.value.set(...cg.rimR);
      cartons[k] = c; }
    const presetBase = Object.assign({}, RENDU.PRESETS.apercu, dec.post), PRE = { rapide: { dofTaps: 12 }, apercu: {}, final: { ss: 1.5, dofTaps: 24 } };
    const post = new RENDU.Post(renderer, W, H, Object.assign(presetBase, PRE[PRESET] || {}));
    const cam = new THREE.PerspectiveCamera(36, W / H, 0.1, 200);
    renderer.toneMapping = THREE.NoToneMapping; renderer.outputEncoding = THREE.LinearEncoding;
    const bgRT = new THREE.WebGLRenderTarget(Math.round(W / 2), Math.round(H / 2), { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: true });
    const SS = post.o.ss || 1, cg = dec.carton;
    for (const k of ['M', 'O', 'L']) { const u = cartons[k].mat.uniforms; u.bgTex.value = bgRT.texture; u.invRes.value.set(1 / Math.round(W * SS), 1 / Math.round(H * SS));
      for (const n of ['wrapL', 'wrapR', 'lift']) if (cg[n]) u[n].value.set(...cg[n]); for (const n of ['wrapK', 'rimK', 'rimW']) if (cg[n] != null) u[n].value = cg[n];
      cartons[k].base = { wrapK: u.wrapK.value, rimK: u.rimK.value, expo: u.expo.value }; const m = cartons[k].matMir.uniforms; if (cg.reflet != null) m.alpha.value = cg.reflet; if (cg.reach != null) m.reach.value = cg.reach; }
    // plans v2 : temps absolus (plans.js), durée = jusqu'au plan suivant
    const L = anim.lignes, total = +(Q.get('total') || PLANS_DIALOGUE.fin), SH = PLANS_DIALOGUE.shots, FREEZE = PLANS_DIALOGUE.freeze || 1e9, AUX = PLANS_DIALOGUE.auraX || 0.62;
    const plans = SH.map((e, k) => Object.assign({}, e.plan, { d: (k + 1 < SH.length ? SH[k + 1].t0 : Math.min(FREEZE, total) ) - e.t0 })), debuts = SH.map((e) => e.t0), seq = RENDU.Cine.sequence(plans);
    const IMP = SH.filter((e) => e.impact).map((e) => ({ t: e.impactT != null ? e.impactT : e.t0, amp: e.impact }));
    const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
    const speak = (k, t) => { let v = 0; for (const l of L) if (l.qui === k) v = Math.max(v, sm(l.t0 - 0.12, l.t0 + 0.1, t) * (1 - sm(l.t0 + l.d, l.t0 + l.d + 0.35, t))); return v; };
    window.PLAN_DEBUTS = debuts; window.TOTAL = total;
    const TAU = Math.PI * 2, PH = { M: 0.3, O: 2.1, L: 4.4 }, ENV = (t, a, b) => sm(a, a + 0.4, t) * (1 - sm(b - 0.45, b, t));
    const REA = PLANS_DIALOGUE.reactions, GES = PLANS_DIALOGUE.gestes;
    // état du corps et surcouche d'expression d'un personnage à l'instant t
    function corps(k, t, sp) {
      const ph = PH[k]; let lean = 0.22 * sp, shrug = 0, r = { smile: 0, brow: 0, browDown: 0, roll: 0, pitch: 0, gaze: 0, browA: 0, squint: 0, jaw: 0, upLip: 0, asym: 0, cheek: 0 };
      for (const e of REA) if (e.k === k && t > e.t0 - 0.1 && t < e.t1 + 0.1) { const v = ENV(t, e.t0, e.t1); for (const n in r) r[n] += (e[n] || 0) * v; lean += (e.lean || 0) * v; }
      for (const g of GES) if (g.k === k) { const x = t - g.t; if (x < 0 || x > g.d * 2) continue; const v = sm(0, 0.18, x) * (1 - sm(g.d * 0.45, g.d * 1.6, x)); lean += (g.lean || 0) * v; shrug += (g.shrug || 0) * v; }
      // énergie d'accent : locuteur = ouverture de bouche moyenne sur 0,4 s (anim.json) ; écouteur = réaction en cours
      let en = 0; const PJ = anim.personnages[k]; if (sp > 0.05) { for (let i = 0; i < 5; i++) en += Anim.fromAnim(PJ, t - 0.1 * i, 30).jawOpen || 0; en = Math.min(1, en / 5 * 1.6) * sp; }
      let er = 0; for (const e of REA) if (e.k === k && !e.aura) er = Math.max(er, ENV(t, e.t0, e.t1)); en = Math.max(en, 0.9 * er);
      const lis = (x) => Math.max(-1, Math.min(1, x));
      const b = { breath: (0.75 + 0.5 * sp) * Math.sin(TAU * t / 3.9 + ph), sway: 0.007 * Math.sin(TAU * t / 7.3 + ph * 1.3) + 0.003 * Math.sin(TAU * t / 3.1 + ph), lean: Math.min(1.2, lean), shrug: Math.min(1, shrug),
        hs: 0.006 * Math.sin(TAU * t / 3.1 + ph) + 0.009 * en * (0.5 + 0.5 * Math.sin(TAU * t / 1.15 + ph * 2)) * (1 + 0.5 * er),
        hr: 0.0175 * lis(0.4 * Math.sin(TAU * t / 4.3 + ph) + 0.6 * en * Math.sin(TAU * t / 1.4 + ph)),
        hx: 0.002 * Math.sin(TAU * t / 2.7 + ph) + 0.003 * en * Math.sin(TAU * t / 1.7 + ph * 2), hy: 0.0015 * Math.sin(TAU * t / 3.3 + ph) + 0.0025 * en * Math.sin(TAU * t / 1.9 + ph),
        cx: 0.0015 * Math.sin(TAU * t / 2.2 + ph + 1) + 0.0025 * en * Math.sin(TAU * t / 1.6 + ph), cy: 0.0012 * Math.sin(TAU * t / 2.9 + ph) + 0.0018 * en * Math.sin(TAU * t / 1.3 + ph) };
      return { b, r };
    }
    // bouche : anim.json lissée (noyau causal ~ ressort critique, léger avance) ; fermeture p/b/m (mouthClose) laissée brute = rapide
    const SMK = ['jawOpen', 'mouthFunnel', 'mouthPucker', 'mouthStretch', 'lowerLipDown', 'upperLipUp', 'mouthSmile'], KW = [0.34, 0.27, 0.18, 0.12, 0.09];
    function animLisse(k, t) { const P0 = anim.personnages[k], p = Anim.fromAnim(P0, t, 30, { poseGain: GAIN }), acc = {};
      KW.forEach((w, i) => { const q = Anim.fromAnim(P0, t + 0.03 - i / 30, 30, { poseGain: GAIN }); for (const n of SMK) acc[n] = (acc[n] || 0) + w * (q[n] || 0); });
      for (const n of SMK) if (p[n] !== undefined || acc[n]) p[n] = acc[n]; const qc = Anim.fromAnim(P0, t + 0.02, 30); if (qc.mouthClose !== undefined) p.mouthClose = qc.mouthClose; return p; }
    function formeBouche(p) { if (p.jawOpen) p.jawOpen *= 0.65; if (p.mouthStretch) p.mouthStretch *= 0.75; if (p.mouthFunnel) p.mouthFunnel *= 0.85; if (p.upperLipUp) p.upperLipUp *= 0.4; if (p.lowerLipDown) p.lowerLipDown *= 0.8; }
    function secousse(st, t) {   // coup de caméra à l'impact : oscillation amortie (yaw/pitch/roulis/recul), déterministe
      let ya = 0, pi = 0, ro = 0, pu = 0;
      for (const m of IMP) { const dt = t - m.t; if (dt < 0 || dt > 1.2) continue; const d = Math.exp(-dt / 0.16);
        ya += m.amp * 0.012 * d * Math.cos(TAU * 11 * dt); pi += m.amp * 0.010 * d * Math.cos(TAU * 8.3 * dt + 1.2); ro += m.amp * 0.012 * d * Math.cos(TAU * 6.5 * dt + 0.5); pu += m.amp * 0.035 * d * Math.cos(TAU * 5 * dt); }
      if (!ya && !pi && !ro) return;
      const dir = st.cible.clone().sub(st.pos), Ld = dir.length(); dir.normalize(); const right = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(right, dir).normalize();
      st.cible.addScaledVector(right, ya * Ld).addScaledVector(up, pi * Ld); st.pos.addScaledVector(dir, pu); st.roll += ro;
    }
    window.frame = function (tReel) {
      const t = Math.min(tReel, FREEZE), t0 = performance.now(), st = seq.at(t), sh = SH[st.plan];
      if (sh.plan.zoom) { const z = sh.plan.zoom, u = Math.min(1, st.tl / z.dur); st.fov /= 1 + (z.k - 1) * (1 - (1 - u) * (1 - u) * (1 - u)); }   // punch-in sec
      if (Q.get('close')) { const kk = Q.get('close'), xx = { M: -AUX, O: 0, L: AUX }[kk]; st.pos.set(xx, 1.46, 0.95); st.cible.set(xx, 1.40, 0); st.fov = 22; }
      secousse(st, t); RENDU.Cine.appliquer(cam, st);
      const TA = SH[SH.length - 1].t0, aura = sm(TA, TA + 0.9, t), isAura = t >= TA, XN = { M: -0.8, O: 0, L: 0.8 }, XA = { M: -AUX, O: 0, L: AUX };
      const KS = ['M', 'O', 'L']; KS.forEach((k, i) => { const c = cartons[k], x = isAura ? XA[k] : XN[k], z = k === 'O' ? (isAura ? 0.05 : -0.012) : 0; c.place(x, z); const om = dec.ombres && dec.ombres[i]; if (om) { om[0].position.x = x + 0.16; om[1].position.x = x + 0.02; } const u = c.mat.uniforms, b = c.base; u.wrapK.value = b.wrapK * (1 + 1.3 * aura); u.rimK.value = b.rimK * (1 + 1.0 * aura); });
      const vis = {}, ENT = PLANS_DIALOGUE.entrees, ED = PLANS_DIALOGUE.entreeDur || 0.9;
      const eb = (u) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
      KS.forEach((k, i) => { const en = ENT.find((e) => e.k === k), c = cartons[k], u = c.mat.uniforms; let ap = 1, rs = 0, pulse = 0;
        if (en && !en.present) { const x = t - en.t0; if (x < 0) ap = 0; else { const uu = Math.min(1, x / ED); ap = sm(0, 0.9, uu); rs = -0.12 * Math.pow(1 - uu, 3); pulse = 0.25 * Math.exp(-Math.pow((x - 0.45) / 0.35, 2)); } }
        if (Q.get('close')) ap = 1; c.U.appear.value = ap; c.mat.transparent = ap > 0 && ap < 1; c.mat.alphaToCoverage = ap >= 1; c.U.rise.value = rs; c.absent = ap <= 0; const om = dec.ombres && dec.ombres[i]; if (om) om[0].visible = om[1].visible = ap > 0.4;
        u.wrapK.value *= 1 + 2.6 * pulse; u.rimK.value *= 1 + 2.2 * pulse; u.expo.value = (c.base.expo || 1.25) * (1 + 0.35 * pulse); });
      for (const k of ['M', 'O', 'L']) { const c = cartons[k], sp = speak(k, t); c.mat.uniforms.speak.value = sp; vis[k] = !c.absent && c.visible(cam); c.mesh.visible = c.mirror.visible = vis[k]; if (!vis[k]) continue;
        const { b, r } = corps(k, t, sp); c.body(b);
        const p = animLisse(k, t);
        p.mouthSmile = (p.mouthSmile || 0) + r.smile; p.browUpA = r.browA; p.jawOpen = (p.jawOpen || 0) + r.jaw; if (r.jaw > 0.05) { p.mouthClose = 0; p.mouthPucker = 0; p.mouthFunnel = 0; } p.upperLipUp = (p.upperLipUp || 0) + r.upLip; p.smileAsym = r.asym; p.cheekUp = r.cheek; if (r.squint) p.blink = Math.max(p.blink || 0, r.squint); p.browUp = (p.browUp || 0) + r.brow; p.browDown = (p.browDown || 0) + r.browDown;
        p.roll = (p.roll || 0) + r.roll + 0.7 * Math.sin(TAU * t / 5.3 + PH[k]); p.pitch = (p.pitch || 0) + r.pitch + 0.6 * Math.sin(TAU * t / 6.7 + PH[k] * 2); p.gazeX = Math.max(-1, Math.min(1, (p.gazeX || 0) + r.gaze));
        if (Q.get('close') && k === Q.get('close')) console.warn('P', JSON.stringify(p), JSON.stringify(r)); if (Q.get('dbg')) { const d = JSON.parse(Q.get('dbg')); if (d._raw) for (const kk in p) delete p[kk]; Object.assign(p, d); } formeBouche(p); c.renderHead(t, p, c.choisirNiveau(cam, W, H)); }
      if (dec.update) dec.update(t);
      // fond seul (sans cartons ni reflets) : sert au light wrap
      for (const k of ['M', 'O', 'L']) cartons[k].mesh.visible = cartons[k].mirror.visible = false;
      renderer.setRenderTarget(bgRT); renderer.clear(); renderer.render(dec.scene, cam);
      for (const k of ['M', 'O', 'L']) cartons[k].mesh.visible = cartons[k].mirror.visible = vis[k];
      renderer.setRenderTarget(null); post.render(dec.scene, cam, tReel, st.dof);
      const px = new Uint8Array(4); renderer.getContext().readPixels(0, 0, 1, 1, renderer.getContext().RGBA, renderer.getContext().UNSIGNED_BYTE, px);
      return performance.now() - t0;
    };
    window.capture = (f, q) => renderer.domElement.toDataURL(f || 'image/png', q);
    window.pret = true;
  } catch (e) { window.erreur = e.stack || String(e); console.error(e); }
})();
