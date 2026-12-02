// Page de démonstration : ?decor=bureau|tapis & preset=final|apercu|minimal & w=540 & h=960
// Expose window.pret, window.rendre(t, planNom|null) -> { ms, plan } ; window.dessiner(t) ; window.duree.
(function () {
  const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 540), H = +(Q.get('h') || 960), DEC = Q.get('decor') || 'bureau', PRE = Q.get('preset') || 'final';
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.autoClear = true;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.appendChild(renderer.domElement);
  const dec = (DEC === 'tapis' ? RENDU.decorTapisRouge : RENDU.decorBureau).construire(renderer, { reflet: Q.get('reflet') !== '0' });
  const post = new RENDU.Post(renderer, W, H, Object.assign({}, RENDU.PRESETS[PRE], Q.get('ss') ? { ss: +Q.get('ss') } : {}, Q.get('msaa') ? { msaa: +Q.get('msaa') } : {}, Q.get('dof') === '0' ? { dof: false } : {}));
  if (dec.reflet) dec.reflet.resize(W, H);
  const cam = new THREE.PerspectiveCamera(35, W / H, 0.1, 400);
  window.dec = dec; window.post = post; window.camera = cam;
  window.plansDemo = dec.plans;
  window.dessiner = function (t, plan, etatPerso) {
    const p = plan ? (Array.isArray(plan) ? plan : [plan]) : dec.sequence || null;
    const seq = RENDU.Cine.sequence(Array.isArray(p) ? p : [p]);
    const st = seq.at(t); RENDU.Cine.appliquer(cam, st);
    dec.update(t, etatPerso, st);
    if (dec.reflet) dec.reflet.render(renderer, cam);
    post.render(dec.scene, cam, t, st.dof);
    return st;
  };
  window.rendre = function (t, nom, etatPerso) {
    const t0 = performance.now(); const st = window.dessiner(t, nom ? (typeof nom === 'string' ? dec.plans[nom] : nom) : dec.plans[Object.keys(dec.plans)[0]], etatPerso);
    const gl = renderer.getContext(); const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); // force la fin du travail GPU/CPU
    return { ms: performance.now() - t0, plan: st.plan };
  };
  window.pret = true;
})();
