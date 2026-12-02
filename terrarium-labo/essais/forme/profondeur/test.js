// Banc d'essai du relief : window.frame(opts) -> ms ; opts {yaw, pitch, mode:'flat'|'relief', who:'MOL', focus:'M', dist, fov, depth, relight, ...}
(async function () {
  const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 540), H = +(Q.get('h') || 960), PRESET = Q.get('preset') || 'rapide';
  try {
    const load = (u) => new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ko(new Error('image ' + u)); im.src = u; });
    const json = (u) => fetch(u).then((r) => r.json());
    const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, alpha: false }); renderer.setPixelRatio(1); renderer.setSize(W, H); document.body.appendChild(renderer.domElement);
    const meta = await json('/essais/2d5/decoupe2/meta2.json');
    const dec = RENDU2D5.plage(renderer, {});
    const ID = { M: 'michael', O: 'onyx', L: 'lewis' }, XS = { M: -0.8, O: 0, L: 0.8 }, cartons = {}, MODE = Q.get('mode') || 'relief';
    for (const k of (Q.get('who') || 'MOL').split('')) { const n = ID[k], [rgba, hd, lm] = await Promise.all([load(`/essais/2d5/decoupe2/${n}_rgba.png`), load(`/essais/2d5/decoupe2/${n}_hd.png`), json(`/essais/3d/landmarks/${n}.json`)]);
      const c = new RENDU.Carton({ THREE, renderer, scene: dec.scene, name: n, rgba, imageHD: hd, hd, landmarks: lm, meta: meta[n], x: XS[k], z: k === 'O' ? -0.012 : 0, tableY: dec.tableY });
      if (MODE === 'relief') { const h = await RELIEF.chargerCarte('/essais/forme/profondeur/cartes', n); const o = Q.get('opts') ? JSON.parse(Q.get('opts')) : {}; RELIEF.appliquer(c, h, o); }
      const u = c.mat.uniforms, cg = dec.carton; u.key.value.set(...cg.key); u.shade.value.set(...cg.shade); u.rimL.value.set(...cg.rimL); u.rimR.value.set(...cg.rimR);
      for (const nn of ['wrapL', 'wrapR', 'lift']) if (cg[nn]) u[nn].value.set(...cg[nn]); for (const nn of ['wrapK', 'rimK', 'rimW']) if (cg[nn] != null) u[nn].value = cg[nn];
      c.mat.uniforms.speak.value = 1; cartons[k] = c; }
    const post = new RENDU.Post(renderer, W, H, Object.assign({}, RENDU.PRESETS.apercu, dec.post, PRESET === 'final' ? { ss: 1.5, dofTaps: 24 } : { dofTaps: 12 }));
    const cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 200);
    renderer.toneMapping = THREE.NoToneMapping; renderer.outputEncoding = THREE.LinearEncoding;
    const bgRT = new THREE.WebGLRenderTarget(Math.round(W / 2), Math.round(H / 2), { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: true });
    const SS = post.o.ss || 1;
    for (const k in cartons) { const u = cartons[k].mat.uniforms; u.bgTex.value = bgRT.texture; u.invRes.value.set(1 / Math.round(W * SS), 1 / Math.round(H * SS)); }
    window.frame = function (o) {
      o = o || {}; const t0 = performance.now(), foc = o.focus || Q.get('focus') || 'O', cxp = XS[foc] + (o.dx || 0), yaw = (o.yaw || 0) * Math.PI / 180, pit = (o.pitch || 0) * Math.PI / 180, D = o.dist || 2.1;
      const tgt = new THREE.Vector3(cxp, o.ty || 1.22, 0); cam.fov = o.fov || 30; cam.updateProjectionMatrix();
      cam.position.set(tgt.x + D * Math.sin(yaw) * Math.cos(pit), tgt.y + D * Math.sin(pit), tgt.z + D * Math.cos(yaw) * Math.cos(pit)); cam.lookAt(tgt);
      for (const k in cartons) { const c = cartons[k]; c.place(XS[k], k === 'O' ? -0.012 : 0); c.body({ breath: 0, sway: 0, lean: 0.1, shrug: 0, hx: 0, hy: 0, hz: 0 });
        if (o.relief && c.reliefOpts) RELIEF.regler(c, o.relief); if (c.reliefOpts) RELIEF.actualiser(c, cam);
        const p = { }; c.renderHead(1.0, p, c.choisirNiveau(cam, W, H)); }
      if (dec.update) dec.update(1.0);
      for (const k in cartons) cartons[k].mesh.visible = cartons[k].mirror.visible = false;
      renderer.setRenderTarget(bgRT); renderer.clear(); renderer.render(dec.scene, cam);
      for (const k in cartons) cartons[k].mesh.visible = cartons[k].mirror.visible = true;
      renderer.setRenderTarget(null); post.render(dec.scene, cam, 1.0, o.dof != null ? o.dof : { focus: 2.1, amount: 0 });
      const px = new Uint8Array(4); renderer.getContext().readPixels(0, 0, 1, 1, renderer.getContext().RGBA, renderer.getContext().UNSIGNED_BYTE, px);
      return performance.now() - t0;
    };
    window.capture = (f, q) => renderer.domElement.toDataURL(f || 'image/png', q);
    window.info = () => Object.fromEntries(Object.entries(cartons).map(([k, c]) => [k, c.reliefN || 'plan']));
    window.pret = true;
  } catch (e) { window.erreur = e.stack || String(e); console.error(e); }
})();
