// lowpoly2 : assemblage (scène, caméra, états de visage, post). Déterministe : l'image à l'instant t ne dépend que de t.
//   init(PLAN) -> Promise ; frame(t, ov) ; capture()
(function () {
  const { W, H, Q, clamp, mat, mesh, rng } = LP; const C = LP.Char;
  let renderer, rt, scene, camera, postScene, postCam, postMat, PLAN, SK; const CH = {}; let sparkles = [], SEQ = {}, FRAMEI = 0;
  const TRIO = { M: { x: -0.40, z: -0.10, yaw: 0.2 }, O: { x: 0, z: 0.08, yaw: 0 }, L: { x: 0.40, z: -0.10, yaw: -0.2 } };
  function buildSeq() {
    SEQ = { M: [{ t: -1, name: 'rest' }], O: [{ t: -1, name: 'rest' }], L: [{ t: -1, name: 'rest' }] };
    for (const l of PLAN.lignes) { const cut = Math.max(0, l.t0 - 0.13); l.poses.forEach(([f, n], k) => SEQ[l.qui].push({ t: k === 0 ? cut + 0.22 : l.t0 + f * l.d, name: n })); }
    SEQ.M.push({ t: PLAN.trio + 0.05, name: 'joined' }); SEQ.O.push({ t: PLAN.trio + 0.05, name: 'crossed' }); SEQ.L.push({ t: PLAN.trio + 0.05, name: 'proud' });
  }
  function poseAt(key, t) {
    const s = SEQ[key]; let k = 0; for (let i = 0; i < s.length; i++) if (s[i].t <= t) k = i;
    const cur = C.resolve(s[k].name), prev = C.resolve(k > 0 ? s[k - 1].name : s[k].name); const p = clamp((t - s[k].t) / 0.35, 0, 1), e = p * p * (3 - 2 * p);   // transition douce (30 i/s, sans paliers)
    return C.blend(prev, cur, p >= 1 ? 1 : e);
  }
  function mouthState(key, f, line) {
    const Cn = PLAN.canaux[key], F = Math.min(f, Cn.jawOpen.length - 1), F1 = Math.max(0, F - 1);
    const jaw = 0.6 * Cn.jawOpen[F] + 0.4 * Cn.jawOpen[F1], smile = Cn.mouthSmile[F], close = Cn.mouthClose[F], fun = Cn.mouthFunnel[F];
    const sm = line && line.emotion === 'sourire' ? 0.9 : 0;
    let m = jaw < 0.10 ? 0 : jaw < 0.26 ? 1 : jaw < 0.5 ? 2 : 3; if (close > 0.7 && jaw < 0.3) m = 0; if (fun > 0.55 && jaw > 0.1 && jaw < 0.6) m = 6;
    if (sm > 0.5 || smile > 0.45) m = m === 0 ? 4 : (m === 6 ? 2 : 5);
    return { m, jaw, smile: Math.max(smile, sm), fun };
  }
  function faceState(key, t, line, speaking, grinK) {
    const f = Math.round(t * 30), Cn = PLAN.canaux[key], F = Math.min(f, Cn.jawOpen.length - 1);
    const st = { mouth: 0, blink: Cn.eyeBlink[F] > 0.55 ? 1 : 0, brow: 'n', jaw: 0, smile: 0, fun: 0 };
    if (grinK != null) { const u = t - (PLAN.trio + grinK); st.mouth = u < 0 ? 0 : u < 0.22 ? 4 : 5; st.brow = u < 0.1 ? 'n' : 'happy'; st.smile = clamp(u / 0.25, 0, 1) * 0.95; st.jaw = st.mouth === 5 ? 0.38 + 0.06 * Math.sin(u * 3) : 0; st.blink = (u > 0.35 && u < 0.45) ? 1 : 0; return st; }
    if (speaking) { const ms = mouthState(key, f, line); st.mouth = ms.m; st.jaw = ms.jaw; st.smile = ms.smile * (ms.m >= 4 ? 0.9 : 0.3); st.fun = ms.m === 6 ? 1 : 0; }
    else { st.smile = Cn.mouthSmile[F] > 0.45 ? 0.7 : 0; st.mouth = st.smile > 0 ? 4 : 0; }
    const em = line ? line.emotion : 'neutre';
    if (em === 'doute') st.brow = 'doubt'; else if (em === 'surpris') st.brow = 'wide'; else if (em === 'sourire') st.brow = 'happy'; else if (Cn.browInnerUp[F] > 0.35) st.brow = 'up';
    if (key === 'L' && line && line.i === 9) st.brow = 'n';
    if (Cn.eyeWide[F] > 0.45 && st.brow === 'n') st.brow = 'up';
    return st;
  }
  const ease = u => u * u * (3 - 2 * u);
  function loadImgs() {
    const jobs = []; for (const k of ['M', 'O', 'L']) { const A = ASSETS[k]; A.img = {}; for (const v of Object.keys(A.tex)) jobs.push(new Promise((ok) => { const im = new Image(); im.onload = () => { A.img[v] = im; ok(); }; im.src = A.tex[v]; })); }
    return Promise.all(jobs);
  }
  async function init(plan) {
    PLAN = plan; LP.TRIS = 0; await loadImgs();
    renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, alpha: false }); renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.outputEncoding = THREE.LinearEncoding; document.body.appendChild(renderer.domElement);
    rt = new THREE.WebGLRenderTarget(W, H, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, samples: Q.msaa || 0 });
    scene = new THREE.Scene(); scene.background = new THREE.Color(0x201030); camera = new THREE.PerspectiveCamera(Q.fov, W / H, 0.1, 800);
    SK = LPDecor.build(scene); window.TRIS_DECOR = LP.TRIS;
    for (const k of ['M', 'O', 'L']) { CH[k] = C.buildChar(k); scene.add(CH[k].root); }
    const sm = mat(SK.sparkTex, null, { lit: 0 }); for (let i = 0; i < 6; i++) { const q = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.2), sm); q.visible = false; q.frustumCulled = false; scene.add(q); sparkles.push(q); }
    buildSeq();
    const B = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22, 3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
    const bd = new Uint8Array(64 * 4); B.forEach((v, i) => { const x = Math.round((v + 0.5) / 64 * 255); bd[i * 4] = bd[i * 4 + 1] = bd[i * 4 + 2] = x; bd[i * 4 + 3] = 255; });
    const bt = new THREE.DataTexture(bd, 8, 8, THREE.RGBAFormat); bt.magFilter = bt.minFilter = THREE.NearestFilter; bt.wrapS = bt.wrapT = THREE.RepeatWrapping; bt.needsUpdate = true;
    postMat = new THREE.ShaderMaterial({ uniforms: { tDiffuse: { value: rt.texture }, tBayer: { value: bt }, uLev: { value: new THREE.Vector3(...Q.levels) }, uAmt: { value: Q.dither }, uGrain: { value: Q.grain }, uSeed: { value: 0 }, uAura: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }',
      fragmentShader: `uniform sampler2D tDiffuse, tBayer; uniform vec3 uLev; uniform float uAmt, uGrain, uSeed, uAura; varying vec2 vUv;
float hash(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+uSeed*1.7)*43758.5453); }
void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb;
  c = pow(c, vec3(0.92)); c = clamp((c-0.5)*1.08+0.5, 0.0, 1.0); float l = dot(c, vec3(0.3,0.5,0.2)); c = mix(vec3(l), c, 1.12); c += vec3(0.02,0.0,-0.015)*(1.0-l);
  vec2 q = vUv-0.5; c *= 1.0 - 0.38*dot(q,q)*1.6; vec2 qa=(vUv-vec2(0.5,0.60))*vec2(1.0,0.62); c += vec3(1.0,0.74,0.40)*uAura*pow(max(1.0-length(qa)*1.7,0.0),2.0)*0.42;
  float b = texture2D(tBayer, gl_FragCoord.xy/8.0).r; vec3 L = uLev-1.0; c += (hash(gl_FragCoord.xy)-0.5)*uGrain;
  c = floor(c*L + 0.5 + (b-0.5)*uAmt)/L; gl_FragColor = vec4(c,1.0); }` });
    postScene = new THREE.Scene(); postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));
    window.TRIS_CHARS = { M: CH.M.tris, O: CH.O.tris, L: CH.L.tris }; window.pret = true; return true;
  }
  function frame(t0, ov) {
    ov = ov || {}; const T = Math.min(t0, PLAN.freeze), T8 = Math.floor(T * 8) / 8, T4 = Math.floor(T * 4) / 4; FRAMEI = Math.round(T * 30);
    let shot = PLAN.plans[0]; for (const p of PLAN.plans) if (T >= p.t0) shot = p; if (ov.shot) shot = ov.shot; const trio = shot.qui === 'trio';
    const line = shot.ligne ? PLAN.lignes[shot.ligne - 1] : null;
    for (const k of ['M', 'O', 'L']) {
      const A = CH[k], vis = ov.who ? ov.who === k : (trio || shot.qui === k); A.root.visible = vis; if (!vis) continue;
      const e = PLAN.entrees[k]; let rise = 0; if (e > 0) { const u = clamp((T - e - 0.02) / 0.5, 0, 1); rise = u >= 1 ? 0 : -0.95 * (1 - ease(u)); if (u <= 0) rise = -0.95; }
      const pz = trio ? TRIO[k] : { x: 0, z: 0, yaw: 0 }; A.root.position.set(pz.x, rise, pz.z); A.root.rotation.set(0, pz.yaw, 0);
      const pose = ov.pose ? C.resolve(ov.pose) : poseAt(k, T);
      const sp = !trio && line && line.qui === k, br = Math.sin(T * 2.2 + k.charCodeAt(0)) * 0.006, sway = Math.sin(T * 0.9 + k.charCodeAt(0) * 2) * 0.018;
      pose.lean += br * 1.5; pose.yaw += sway * 0.5; pose.roll += sway * 0.3;
      const f = Math.min(Math.round(T * 30), PLAN.canaux[k].tete[0].length - 1), tt = PLAN.canaux[k].tete; const jawNow = PLAN.canaux[k].jawOpen[f];
      pose.head = [pose.head[0] + tt[0][f] * 0.012 + (sp ? jawNow * 0.03 : 0), pose.head[1] + tt[1][f] * 0.012, pose.head[2] + tt[2][f] * 0.012];
      if (trio) { const u = clamp((T - PLAN.trio) / 0.6, 0, 1); pose.head[2] += (k === 'M' ? 0.05 : k === 'L' ? -0.06 : 0) * ease(u); pose.head[0] -= 0.04 * ease(u); }
      C.applyPose(A, pose); A.root.position.y += br;
      const grinK = trio ? { M: 0.25, O: 0.5, L: 0.75 }[k] : null;
      const st = ov.state ? Object.assign({ mouth: 0, blink: 0, brow: 'n', jaw: 0, smile: 0, fun: 0 }, ov.state) : faceState(k, trio ? T : t0 > PLAN.freeze ? PLAN.freeze : T, trio ? null : (sp ? line : null), sp, grinK);
      C.composeFace(A, st); C.morphHead(A, st);
    }
    // caméra : frontale, poussée douce, un coup sec à l'impact
    const u = clamp((T - shot.t0) / Math.max(0.1, shot.t1 - shot.t0), 0, 1), dist = shot.d * (trio ? Q.dkTrio : Q.dk) * (1 - shot.push * ease(u)); let shake = 0;
    const ti = T - PLAN.impact; if (ti >= 0 && ti < 0.5 && shot.ligne === 9) shake = Math.sin(ti * 60) * 0.03 * (1 - ti / 0.5);
    const yaw = shot.yaw * Math.PI / 180, ty = trio ? Q.tyTrio : Q.ty, cy = (trio ? Q.cyTrio : Q.cy) + shake, tz = trio ? 0.03 : 0;
    if (ov.cam) { camera.position.set(ov.cam[0], ov.cam[1], ov.cam[2]); camera.lookAt(ov.cam[3], ov.cam[4], ov.cam[5]); camera.fov = ov.cam[6] || Q.fov; camera.updateProjectionMatrix(); }
    else { camera.fov = Q.fov; camera.updateProjectionMatrix(); camera.position.set(Math.sin(yaw) * dist, cy, tz + Math.cos(yaw) * dist); camera.lookAt(0, ty + shake * 0.5, tz); }
    camera.updateMatrixWorld(true);
    // décor animé
    SK.rip[0].uniforms.uOff.value.x = (T8 * 0.01) % 1; SK.rip[1].uniforms.uOff.value.x = (-T8 * 0.016 + 0.3) % 1; SK.foam.position.z = -10.1 + Math.sin(T4 * 2.1) * 0.12;
    SK.palms.forEach((p, i) => { p.crown.rotation.z = Math.sin(T * 1.3 + i * 1.7) * 0.03; p.crown.rotation.y = Math.sin(T * 0.7 + i) * 0.06; });
    SK.bulbs.forEach(b => { const on = ((Math.floor(T * 3 + b.ph * 5) + (b.ph > 0.7 ? 1 : 0)) % 4) !== 3; b.b.scale.setScalar(on ? 1 : 0.78); });
    sparkles.forEach(q => { q.visible = false; });
    if (trio && !ov.who) { const ks = ['M', 'O', 'L']; sparkles.forEach((q, i) => { const k = ks[i % 3], A = CH[k], t = T - (PLAN.trio + [0.9, 1.15, 1.4][i % 3] + (i >= 3 ? 1.0 : 0)); if (t > 0 && t < 0.5) { const s = [0.3, 0.8, 1, 0.8, 0.4][Math.min(4, Math.floor(t / 0.1))]; q.visible = true; q.scale.setScalar(s * 1.1); q.position.set(TRIO[k].x + (i % 2 ? 0.07 : -0.07), 0.56, TRIO[k].z + 0.2); q.quaternion.copy(camera.quaternion); } }); }
    postMat.uniforms.uSeed.value = (FRAMEI % 97) * 0.37; postMat.uniforms.uAura.value = trio ? clamp((T - PLAN.trio - 0.6) / 1.4, 0, 1) : 0;
    renderer.setRenderTarget(rt); renderer.setClearColor(0x201030, 1); renderer.clear(); renderer.render(scene, camera); renderer.setRenderTarget(null); renderer.render(postScene, postCam);
    return 0;
  }
  Object.assign(Q, { dk: 0.77, dkTrio: 1.02, ty: 0.335, cy: 0.58, tyTrio: 0.66, cyTrio: 0.55 }, window.OPTS);
  window.init = init; window.frame = frame; window.capture = () => renderer.domElement.toDataURL('image/png'); window.CH = CH;
})();
