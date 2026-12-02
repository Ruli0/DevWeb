// Page de démonstration du moteur d'animation. Paramètres d'URL :
//   mode = solo (un personnage plein cadre) | cote (trois bandes côte à côte, comme dialogue-haut-bas.js) | cc (champ/contre-champ : coupe sur le locuteur)
//   perso = M|O|L (solo) ; w, h = taille du canvas ; dialogue = id (videos/dialogues/<id>/anim.json + gestes.json) ; glbM, glbO, glbL = chemins GLB
//   bande = hauteur (px) de la zone des trois panneaux en mode cote (défaut h/2) ; camera = portrait|plan (solo) ; rendu=1 → branche ../rendu si dispo
// Expose : window.pret, window.maj(t) -> {ms_anim, ms_rendu}, window.info
(async function () {
  const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 540), H = +(Q.get('h') || 960);
  const MODE = Q.get('mode') || 'solo', PERSO = Q.get('perso') || 'M', DIAL = Q.get('dialogue') || 'amis-legumes-hb';
  const ORD = ['M', 'O', 'L'], GLB_DEF = '/essais/3d/assets/models/Business_Male_01_rocketbox.glb';
  const glbDe = (k) => { const p = Q.get('glb' + k) || ['/essais/3d/personnages/' + { M: 'michael', O: 'onyx', L: 'lewis' }[k] + '.glb']; return p; };
  const existe = async (u) => { try { const r = await fetch(u, { method: 'HEAD' }); return r.ok; } catch (e) { return false; } };
  const anim = await (await fetch('/videos/dialogues/' + DIAL + '/anim.json')).json();
  const gestes = await (await fetch('/essais/3d/animation/gestes.json')).json();

  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.outputEncoding = THREE.sRGBEncoding; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.autoClear = false;
  document.body.appendChild(renderer.domElement);

  // ---- décor sommaire : fond dégradé, bureau clair
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x8fa6c0);
  const fond = (() => { const c = document.createElement('canvas'); c.width = 4; c.height = 256; const x = c.getContext('2d'), gr = x.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, '#5f86b3'); gr.addColorStop(0.6, '#b9cde0'); gr.addColorStop(1, '#e8d9c4'); x.fillStyle = gr; x.fillRect(0, 0, 4, 256); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; return t; })();
  const mur = new THREE.Mesh(new THREE.PlaneGeometry(12, 4.5), new THREE.MeshBasicMaterial({ map: fond })); mur.position.set(0, 1.6, -2.6); scene.add(mur);
  const TABLE_Y = 0.75, BORD_Z = 0.12;
  const bureau = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.05, 1.2), new THREE.MeshStandardMaterial({ color: 0xd8d2c8, roughness: 0.45 })); bureau.position.set(0, TABLE_Y - 0.025, BORD_Z + 0.6); bureau.receiveShadow = true; bureau.castShadow = true; scene.add(bureau);
  const jupe = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.7, 0.04), new THREE.MeshStandardMaterial({ color: 0xbfb8ac, roughness: 0.6 })); jupe.position.set(0, TABLE_Y - 0.4, BORD_Z + 0.03); scene.add(jupe);
  const sol = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.MeshStandardMaterial({ color: 0x3a3733, roughness: 0.8 })); sol.rotation.x = -Math.PI / 2; scene.add(sol);
  scene.add(new THREE.HemisphereLight(0xcfdcff, 0x6a5a4a, 0.75));
  const cle = new THREE.DirectionalLight(0xfff1e0, 2.2); cle.position.set(1.4, 2.6, 2.6); cle.target.position.set(0, 1, 0); cle.castShadow = true; cle.shadow.mapSize.set(1024, 1024);
  Object.assign(cle.shadow.camera, { left: -2.5, right: 2.5, top: 2, bottom: -1, near: 0.5, far: 9 }); cle.shadow.bias = -0.0004; cle.shadow.normalBias = 0.02; scene.add(cle, cle.target);
  const rim = new THREE.DirectionalLight(0x9fc0ff, 1.4); rim.position.set(-2, 2, -2); scene.add(rim);
  const rempl = new THREE.DirectionalLight(0xffffff, 0.45); rempl.position.set(-2, 1, 2.5); scene.add(rempl);

  // ---- personnages
  const persos = MODE === 'solo' ? [PERSO] : ORD, X = { M: -1.15, O: 0, L: 1.15 };
  const rigs = {};
  for (const k of persos) {
    let url = glbDe(k); url = Array.isArray(url) ? url[0] : url; if (!(await existe(url))) url = GLB_DEF;
    const rig = await RigAnimator.charger(url, { graine: ORD.indexOf(k) + 1 });
    rig.definirGestes(gestes).regler(anim.personnages[k], anim.fps);
    rig.groupe.position.x = MODE === 'solo' ? 0 : X[k]; scene.add(rig.groupe); rigs[k] = rig;
    // planning des gestes
    const evts = [], plan = (gestes.planning[DIAL] || {});
    for (const l of anim.lignes) { const pl = plan[String(l.i)] && plan[String(l.i)][k]; for (const e of pl || []) evts.push(Object.assign({}, e, { t: l.t0 + (e.at != null ? e.at : (e.atPct || 0) * l.d) })); }
    rig.planifier(evts); rig.evts.sort((a, b) => a.t0 - b.t0);
  }
  // ---- caméras
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 50);
  function visee(k, o) { // portrait d'un personnage : tête à ~30 % du haut, mains jointes dans le bas
    o = Object.assign({ d: 2.0, yaw: 0, y: 1.0, fov: 30, ratio: W / H }, o || {}); const x = rigs[k].groupe.position.x;
    cam.fov = o.fov; cam.aspect = o.ratio; cam.updateProjectionMatrix();
    cam.position.set(x + Math.sin(o.yaw) * o.d, o.y + 0.22, Math.cos(o.yaw) * o.d); cam.lookAt(x, o.y, 0); cam.updateMatrixWorld();
  }
  const qui = (t) => { let k = anim.lignes[0].qui; for (const l of anim.lignes) if (t >= l.t0 - 0.05) k = l.qui; return k; };
  const ligneDe = (t) => { let r = anim.lignes[0]; for (const l of anim.lignes) if (t >= l.t0 - 0.05) r = l; return r; };
  // panneau sombre pour les non-locuteurs (mode cote)
  const ombreScene = new THREE.Scene(), ombreCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const ombre = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.3, depthTest: false })); ombreScene.add(ombre);

  window.maj = function (t, opts) {
    opts = opts || {}; const a0 = performance.now();
    for (const k in rigs) rigs[k].poser(t);
    const a1 = performance.now();
    renderer.setScissorTest(false); renderer.setViewport(0, 0, W, H); renderer.setClearColor(0x14161c, 1); renderer.clear();
    if (MODE === 'solo') {
      const p = Q.get('camera') === 'plan' ? { d: 3.4, y: 1.0 } : Q.get('camera') === 'visage' ? { d: 0.8, y: 1.2 } : Q.get('camera') === 'profil' ? { d: 1.5, y: 0.95, yaw: 1.5, fov: 34 } : {}; visee(PERSO, Object.assign(p, { d: (p.d || 2.0) - 0.02 * Math.sin(t * 0.3) })); renderer.render(scene, cam);
    } else if (MODE === 'cote') {
      const bh = +(Q.get('bande') || H / 2), pw = W / 3, sp = qui(t);
      renderer.setScissorTest(true);
      ORD.forEach((k, i) => {
        const x0 = Math.round(i * pw), w = Math.round((i + 1) * pw) - x0, y0 = H - bh;   // origine GL en bas
        renderer.setViewport(x0, y0, w, bh); renderer.setScissor(x0, y0, w, bh);
        visee(k, { d: 2.35, y: 1.07, fov: 30, ratio: w / bh, yaw: (i - 1) * -0.0 });
        renderer.render(scene, cam);
        if (k !== sp) { ombre.material.opacity = 0.35; renderer.autoClear = false; renderer.render(ombreScene, ombreCam); }
      });
      renderer.setScissorTest(false);
    } else { // cc : plan sur le locuteur, coupe à chaque réplique ; léger travelling avant pendant la réplique
      const l = ligneDe(t), u = Math.max(0, Math.min(1, (t - l.t0) / Math.max(0.5, l.d)));
      const i = ORD.indexOf(l.qui), yaw = (i === 0 ? 0.30 : i === 2 ? -0.30 : (l.i % 2 ? 0.25 : -0.25));
      visee(l.qui, { d: 2.05 - 0.18 * u, yaw, y: 1.01, fov: 30 }); renderer.render(scene, cam);
    }
    const gl = renderer.getContext(), px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
    return { ms_anim: a1 - a0, ms_rendu: performance.now() - a1 };
  };
  // test d'un geste isolé : planifie (sur tous les personnages affichés) et renvoie sa durée
  window.planGeste = function (nom, t, o) { o = o || {}; let d = 0; for (const k in rigs) { rigs[k].planifier([Object.assign({ t, geste: nom }, o)]); d = rigs[k].evts[0] ? rigs[k].evts[0].dur : 0; } return d; };
  window.rigs = rigs; window.anim = anim; window.THREE_cam = cam; window.scene = scene;
  window.info = { morphs: Object.values(rigs)[0].morphNoms.length, lignes: anim.lignes };
  window.pret = true;
})().catch((e) => { console.error('ERREUR demo', e && e.stack || e); window.erreur = String(e); });
