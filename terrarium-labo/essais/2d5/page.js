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
    // plans recalés sur anim.json
    const L = anim.lignes, total = +(Q.get('total') || (L[L.length - 1].t0 + L[L.length - 1].d + 0.9)), entr = PLANS_DIALOGUE.liste.map(([i, off, plan]) => ({ t: (i === 0 ? 0 : L[i - 1].t0) + off, plan })).sort((a, b) => a.t - b.t);
    const plans = entr.map((e, k) => Object.assign({}, e.plan, { d: ((k + 1 < entr.length ? entr[k + 1].t : total + 5) - e.t) })), debuts = entr.map((e) => e.t), seq = RENDU.Cine.sequence(plans);
    const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
    const speak = (k, t) => { let v = 0; for (const l of L) if (l.qui === k) v = Math.max(v, sm(l.t0 - 0.12, l.t0 + 0.1, t) * (1 - sm(l.t0 + l.d, l.t0 + l.d + 0.35, t))); return v; };
    window.PLAN_DEBUTS = debuts; window.TOTAL = total;
    window.frame = function (t) {
      const t0 = performance.now(), st = seq.at(t); RENDU.Cine.appliquer(cam, st);
      for (const k of ['M', 'O', 'L']) { const c = cartons[k]; c.mat.uniforms.speak.value = speak(k, t); if (!c.visible(cam)) { c.mesh.visible = false; continue; } c.mesh.visible = true;
        const p = Anim.fromAnim(anim.personnages[k], t, 30, { poseGain: GAIN }); c.renderHead(t, p, c.choisirNiveau(cam, W, H)); }
      if (dec.update) dec.update(t); renderer.setRenderTarget(null); post.render(dec.scene, cam, t, st.dof);
      const px = new Uint8Array(4); renderer.getContext().readPixels(0, 0, 1, 1, renderer.getContext().RGBA, renderer.getContext().UNSIGNED_BYTE, px);
      return performance.now() - t0;
    };
    window.capture = (f, q) => renderer.domElement.toDataURL(f || 'image/png', q);
    window.pret = true;
  } catch (e) { window.erreur = e.stack || String(e); console.error(e); }
})();
