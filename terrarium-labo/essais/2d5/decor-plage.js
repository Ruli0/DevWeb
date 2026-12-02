// decor-plage.js : RENDU2D5.plage = comptoir de bar de plage en bois au coucher du soleil (three.js r149, textures PEINTES en canvas, pas de PBR).
// Repère identique à decor.js : cartons sur z = 0 (x = -0,8 / 0 / +0,8), caméra côté z > 0 qui regarde vers -z, plateau du comptoir à y = 0,75.
// Éléments : ciel dégradé orange/rose/violet + soleil bas + nuages, mer animée (vagues, scintillement du soleil, écume), sable, palmiers (balancement),
// parasols, guirlande lumineuse (bokeh), torches tiki, silhouettes lointaines, voilier. Tout est fonction de t (déterministe).
(function (g) {
  const T = THREE, R = g.RENDU; const { cv, rng } = R;
  const D = g.RENDU2D5 = g.RENDU2D5 || {};
  const TAU = Math.PI * 2;
  const at = (m, x, y, z) => { m.position.set(x, y, z); return m; };

  // ---- textures peintes ----
  const SOLEIL = { x: 9, h: 5.0 };
  function cielTex() {       // 160 m x 100 m, h = 0 en bas (horizon) ; 12,8 px / m
    return cv(2048, 1280, (c, w, h) => {
      const y = (m) => 1 - m / 100;
      const gr = c.createLinearGradient(0, 0, 0, h);
      [[0, '#1b1a4c'], [y(70), '#33307a'], [y(42), '#6a3a8c'], [y(24), '#b04a8a'], [y(13), '#ee5f78'], [y(7), '#ff8a48'], [y(3), '#ffb35a'], [y(0.8), '#ffd88a'], [1, '#ffeab0']].forEach(([p, col]) => gr.addColorStop(p, col));
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      const px = (m) => m * 12.8, sx = w / 2 + px(SOLEIL.x), sy = h - px(SOLEIL.h);
      // nuages étirés éclairés par dessous
      const r = rng(77);
      for (let i = 0; i < 26; i++) { const cx = r() * w, hh = 6 + r() * 28, cy = h - px(hh), rx = 60 + r() * 260, ry = 5 + r() * 14, warm = Math.max(0, 1 - hh / 34);
        c.save(); c.translate(cx, cy); c.scale(rx / ry, 1); const cg = c.createRadialGradient(0, 0, 0, 0, 0, ry * 2.4);
        cg.addColorStop(0, `rgba(${255},${Math.round(150 + 60 * warm)},${Math.round(100 + 40 * warm)},${0.30 + 0.25 * warm})`); cg.addColorStop(0.5, `rgba(${Math.round(200 - 60 * (1 - warm))},${Math.round(90 + 40 * warm)},${Math.round(130 + 30 * (1 - warm))},0.16)`); cg.addColorStop(1, 'rgba(120,60,130,0)');
        c.fillStyle = cg; c.beginPath(); c.arc(0, 0, ry * 2.4, 0, TAU); c.fill(); c.restore();
        c.save(); c.translate(cx, cy + ry * 1.2); c.scale(rx / ry * 0.8, 0.35); const cg2 = c.createRadialGradient(0, 0, 0, 0, 0, ry * 1.8); cg2.addColorStop(0, `rgba(255,${Math.round(190 + 40 * warm)},${Math.round(120 + 40 * warm)},${0.35 * warm + 0.05})`); cg2.addColorStop(1, 'rgba(255,170,110,0)'); c.fillStyle = cg2; c.beginPath(); c.arc(0, 0, ry * 1.8, 0, TAU); c.fill(); c.restore(); }
      // halo + disque solaire
      c.globalCompositeOperation = 'lighter';
      let hg = c.createRadialGradient(sx, sy, 0, sx, sy, px(60)); hg.addColorStop(0, 'rgba(255,200,110,0.75)'); hg.addColorStop(0.25, 'rgba(255,140,70,0.35)'); hg.addColorStop(1, 'rgba(255,100,60,0)'); c.fillStyle = hg; c.fillRect(0, 0, w, h);
      hg = c.createRadialGradient(sx, sy, 0, sx, sy, px(10)); hg.addColorStop(0, 'rgba(255,250,225,1)'); hg.addColorStop(0.7, 'rgba(255,225,150,0.95)'); hg.addColorStop(1, 'rgba(255,190,100,0)'); c.fillStyle = hg; c.fillRect(0, 0, w, h);
      c.globalCompositeOperation = 'source-over';
    });
  }
  const nuagesTex = () => cv(1024, 128, (c, w, h) => { const r = rng(5); c.clearRect(0, 0, w, h);
    for (let i = 0; i < 18; i++) { const cx = r() * w, cy = 20 + r() * 90, rx = 40 + r() * 140, ry = 4 + r() * 8; for (const dx of [-w, 0, w]) { c.save(); c.translate(cx + dx, cy); c.scale(rx / ry, 1); const gg = c.createRadialGradient(0, 0, 0, 0, 0, ry * 2); gg.addColorStop(0, 'rgba(255,170,130,0.22)'); gg.addColorStop(1, 'rgba(255,120,120,0)'); c.fillStyle = gg; c.beginPath(); c.arc(0, 0, ry * 2, 0, TAU); c.fill(); c.restore(); } } });
  const sableTex = () => cv(512, 512, (c, w, h) => { const r = rng(31); c.fillStyle = '#d9a46e'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 14000; i++) { const k = r(); c.fillStyle = k > 0.5 ? `rgba(255,225,180,${r() * 0.18})` : `rgba(120,70,40,${r() * 0.16})`; c.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
    for (let i = 0; i < 40; i++) { c.strokeStyle = `rgba(110,60,40,${0.05 + r() * 0.05})`; c.lineWidth = 2 + r() * 3; c.beginPath(); const y = r() * h; c.moveTo(0, y); c.bezierCurveTo(w * 0.3, y + 10 * (r() - 0.5), w * 0.6, y + 14 * (r() - 0.5), w, y + 8 * (r() - 0.5)); c.stroke(); } });
  const boisTex = (col, lines) => cv(512, 512, (c, w, h) => { const r = rng(21); c.fillStyle = col; c.fillRect(0, 0, w, h);
    const n = lines || 8, pw = w / n; for (let i = 0; i < n; i++) { c.fillStyle = `rgba(${r() > 0.5 ? '255,200,140' : '70,35,15'},${0.06 + r() * 0.1})`; c.fillRect(i * pw, 0, pw, h); c.fillStyle = 'rgba(40,18,8,0.55)'; c.fillRect(i * pw, 0, 2.5, h); }
    for (let i = 0; i < 2600; i++) { c.fillStyle = `rgba(${r() > 0.5 ? '255,215,160' : '60,30,12'},${r() * 0.1})`; c.fillRect(r() * w, r() * h, 1 + r() * 1.5, 6 + r() * 40); }
    for (let i = 0; i < 14; i++) { const x = r() * w, y = r() * h; c.strokeStyle = 'rgba(50,25,10,0.3)'; c.lineWidth = 1.5; c.beginPath(); c.ellipse(x, y, 4 + r() * 5, 10 + r() * 14, 0, 0, TAU); c.stroke(); } });
  const feuilleTex = () => cv(256, 64, (c, w, h) => { c.clearRect(0, 0, w, h); c.fillStyle = '#10302c'; c.fillRect(0, h / 2 - 1.5, w, 3);
    for (let i = 0; i < 34; i++) { const x = 8 + i * (w - 24) / 34, len = (h / 2 - 3) * (1 - 0.45 * i / 34); c.fillStyle = i % 2 ? '#123a34' : '#0e2a2a'; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(x, h / 2); c.lineTo(x + 7, h / 2 + s * len); c.lineTo(x + 2, h / 2 + s * 1); c.fill(); } } }, true);
  const parasolTex = () => cv(256, 32, (c, w, h) => { for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? '#f7e4c8' : '#e0583a'; c.fillRect(i * 32, 0, 32, h); } });
  const lueurTex = () => cv(64, 64, (c, w, h) => { const gr = c.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.3, 'rgba(255,255,255,0.8)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = gr; c.fillRect(0, 0, 64, 64); }, false);

  // ---- mer animée ----
  const MER_V = 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
  const MER_F = `
    uniform float time, sunX; varying vec3 vW;
    float hs(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    void main(){
      float dist = -vW.z, f = clamp((dist - 9.0) / 140.0, 0.0, 1.0);
      vec2 p = vW.xz;
      float wv = sin(p.x * 1.3 + time * 0.55 + sin(p.y * 0.6) * 1.5) * sin(p.y * 0.85 - time * 0.75 + p.x * 0.2) * 0.5 + 0.5;
      float wv2 = sin(p.x * 3.1 - time * 0.9 + p.y * 0.3) * 0.5 + 0.5;
      vec3 nearC = vec3(0.03, 0.17, 0.24), midC = vec3(0.30, 0.20, 0.34), farC = vec3(1.05, 0.46, 0.20);
      vec3 col = mix(nearC, midC, smoothstep(0.0, 0.25, f)); col = mix(col, farC, smoothstep(0.15, 1.0, pow(f, 0.7)));
      col *= 0.82 + 0.28 * wv + 0.08 * wv2;
      // chemin du soleil : colonne sous le soleil, élargie avec la distance, paillettes qui scintillent
      float pathX = sunX * dist / 150.0, wd = 0.9 + 0.11 * dist;
      float gl = exp(-pow((vW.x - pathX) / wd, 2.0));
      vec2 q = vec2(p.x / (0.07 + 0.005 * dist), dist / (0.22 + 0.012 * dist)) + vec2(0.0, floor(time * 3.0) * 0.37);
      vec2 cell = floor(q), fr = fract(q) - 0.5; float hh = hs(cell);
      float sp = step(0.55, hh) * smoothstep(0.5, 0.05, length(fr * vec2(1.0, 1.6))) * (0.5 + 0.5 * hs(cell + 3.3));
      col += vec3(1.5, 0.95, 0.5) * gl * (0.30 + 2.6 * sp * (0.35 + 0.65 * wv));
      col += vec3(1.0, 0.55, 0.3) * gl * 0.25;
      // écume près du rivage : bandes qui avancent / reculent
      float fo = smoothstep(0.82, 1.0, sin(dist * 1.5 - time * 0.9 + sin(p.x * 0.7 + time * 0.3) * 1.6)) * (1.0 - smoothstep(9.5, 24.0, dist));
      float edge = 1.0 - smoothstep(0.0, 0.8, dist - 9.0 - 0.6 * sin(time * 0.7 + p.x * 0.5));
      col = mix(col, vec3(1.05, 0.82, 0.70), clamp(fo * 0.55 + edge * 0.75, 0.0, 1.0));
      gl_FragColor = vec4(col, 1.0);
    }`;

  D.plage = function (renderer, o) {
    o = Object.assign({ cartonX: [-0.8, 0, 0.8] }, o || {});
    const TABLE_Y = D.TABLE_Y || 0.75;
    const scene = new T.Scene(); scene.background = new T.Color(0xf0a060);
    const add = (m) => { scene.add(m); return m; };
    const mbas = (col, x) => new T.MeshBasicMaterial(Object.assign({ color: col, fog: false }, x || {}));
    const anim = [];
    // ciel + nuages (couche qui défile)
    const ciel = new T.Mesh(new T.PlaneGeometry(160, 100), mbas(new T.Color(1.12, 1.05, 1.0), { map: cielTex() })); ciel.material.toneMapped = false; ciel.position.set(0, 50, -150); add(ciel);
    const nt = nuagesTex(); nt.wrapS = T.RepeatWrapping; const nuages = new T.Mesh(new T.PlaneGeometry(160, 20), mbas(new T.Color(1.1, 1.0, 0.95), { map: nt, transparent: true, depthWrite: false })); nuages.position.set(0, 17, -148); add(nuages);
    anim.push((t) => { nt.offset.x = (t * 0.004) % 1; });
    // mer
    const merU = { time: { value: 0 }, sunX: { value: SOLEIL.x } };
    const mer = new T.Mesh(new T.PlaneGeometry(260, 140), new T.ShaderMaterial({ vertexShader: MER_V, fragmentShader: MER_F, uniforms: merU })); mer.rotation.x = -Math.PI / 2; mer.position.set(0, 0, -79); add(mer);
    anim.push((t) => { merU.time.value = t; });
    // sable (sec devant, humide près de l'eau)
    const st = sableTex(); st.wrapS = st.wrapT = T.RepeatWrapping; st.repeat.set(14, 6);
    const sable = new T.Mesh(new T.PlaneGeometry(120, 24), new T.MeshLambertMaterial({ color: 0xffffff, map: st })); sable.rotation.x = -Math.PI / 2; sable.position.set(0, 0, 2.6); add(sable);
    const hum = cv(8, 128, (c, w, h) => { const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(255,170,90,0.9)'); gr.addColorStop(0.5, 'rgba(120,70,70,0.7)'); gr.addColorStop(1, 'rgba(90,60,70,0)'); c.fillStyle = gr; c.fillRect(0, 0, w, h); });
    const sh = new T.Mesh(new T.PlaneGeometry(120, 3.2), mbas(0xffffff, { map: hum, transparent: true, depthWrite: false })); sh.rotation.x = -Math.PI / 2; sh.position.set(0, 0.01, -7.4); add(sh);
    // comptoir en bois (plateau peint, face avant à planches, cordage), mêmes cotes que le bureau
    const bt = boisTex('#a8703f', 6); bt.wrapS = bt.wrapT = T.RepeatWrapping; bt.repeat.set(2.5, 1);
    const bt2 = boisTex('#7c4a28', 14); bt2.wrapS = bt2.wrapT = T.RepeatWrapping; bt2.repeat.set(2.5, 1);
    const lam = (map, col) => new T.MeshLambertMaterial({ map, color: col || 0xffffff });
    const box = (w, h, d, mat, x, y, z) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); return add(m); };
    const L = 4.6;
    box(L, 0.05, 0.95, lam(bt, 0x9a7a62), 0, TABLE_Y - 0.025, 0.28);
    box(L + 0.06, 0.05, 0.05, lam(bt2, 0xc89a70), 0, TABLE_Y - 0.03, 0.78);
    box(L - 0.1, 0.72, 0.05, lam(bt2), 0, TABLE_Y / 2 - 0.035, 0.66);
    for (const x of [-2.2, 2.2]) box(0.1, 0.72, 1.0, lam(bt2, 0xa07850), x, TABLE_Y / 2 - 0.035, 0.28);
    const corde = new T.Mesh(new T.TorusGeometry(0.02, 0.012, 6, 8), mbas(0xd9c39a)); void corde;
    box(L - 0.4, 0.014, 0.02, mbas(new T.Color(1, 0.7, 0.4).multiplyScalar(2.2)), 0, 0.2, 0.69);       // liseré lumineux sous le comptoir
    box(L - 0.2, 0.03, 0.05, mbas(0x7a5a38), 0, 0.5, 0.695);                                           // lisse de corde
    // poteaux du bar + guirlandes lumineuses
    const pot = lam(bt2, 0x8a6038);
    for (const x of [-2.35, 2.35]) box(0.14, 3.0, 0.14, pot, x, 1.5, -0.9);
    const bulbs = [], glow = lueurTex();
    function guirlande(x0, x1, y, z, sag, phase) {
      const pts = []; for (let i = 0; i <= 24; i++) { const u = i / 24; pts.push(new T.Vector3(x0 + (x1 - x0) * u, y - sag * 4 * u * (1 - u), z)); }
      const tube = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 24, 0.006, 4, false), mbas(0x1a0f0a)); add(tube);
      for (let i = 1; i < 24; i += 1) { const p = pts[i]; const b = new T.Mesh(new T.SphereGeometry(0.04, 8, 6), mbas(new T.Color(1, 0.78, 0.45).multiplyScalar(3.6))); b.position.copy(p).add(new T.Vector3(0, -0.04, 0)); add(b); bulbs.push([b, phase + i * 0.9]); }
    }
    guirlande(-2.35, 2.35, 2.75, -0.9, 0.5, 0); guirlande(-2.35, 2.35, 2.95, -2.4, 0.55, 2.1); guirlande(-4.5, 4.5, 3.25, -4.2, 0.7, 4.0);
    for (const x of [-4.5, 4.5]) box(0.12, 3.3, 0.12, pot, x, 1.65, -4.2);
    anim.push((t) => { for (const [b, ph] of bulbs) { const s = 1 + 0.12 * Math.sin(t * 3.1 + ph); b.scale.setScalar(s); } });
    // torches tiki aux extrémités du comptoir
    for (const x of [-2.0, 2.0]) { box(0.035, 0.7, 0.035, pot, x, TABLE_Y + 0.35, -0.12);
      const fl = new T.Mesh(new T.ConeGeometry(0.06, 0.2, 8), mbas(new T.Color(1, 0.6, 0.2).multiplyScalar(3.0))); fl.position.set(x, TABLE_Y + 0.8, -0.12); add(fl); anim.push((t) => { fl.scale.set(1 + 0.12 * Math.sin(t * 9 + x), 1 + 0.2 * Math.sin(t * 7.3 + x * 2), 1); }); }
    // verres à paille (reflètent la lumière chaude) et noix de coco
    for (const [x, z, col] of [[-1.5, 0.35, 0xff7a3a], [1.5, 0.42, 0xe84a7a], [1.72, 0.2, 0xffcf5a]]) { const v = new T.Mesh(new T.CylinderGeometry(0.045, 0.035, 0.13, 12), mbas(new T.Color(col).multiplyScalar(1.4), { transparent: true, opacity: 0.85 })); v.position.set(x, TABLE_Y + 0.065, z); add(v);
      const pa = new T.Mesh(new T.CylinderGeometry(0.004, 0.004, 0.2, 4), mbas(0xffffff)); pa.position.set(x + 0.02, TABLE_Y + 0.17, z); pa.rotation.z = -0.25; add(pa); }
    // palmiers : fronds peintes, balancement lent
    const ft = feuilleTex(), fmat = new T.MeshBasicMaterial({ map: ft, transparent: false, alphaTest: 0.35, side: T.DoubleSide, color: new T.Color(0.55, 0.5, 0.55), fog: false });
    const tmat = mbas(new T.Color(0.12, 0.07, 0.07));
    function palmier(x, z, h, pench, graine, ech) {
      const g1 = new T.Group(); g1.position.set(x, 0, z);
      const curve = new T.CatmullRomCurve3([new T.Vector3(0, 0, 0), new T.Vector3(pench * 0.15, h * 0.4, 0), new T.Vector3(pench * 0.55, h * 0.75, 0), new T.Vector3(pench, h, 0)]);
      g1.add(new T.Mesh(new T.TubeGeometry(curve, 12, 0.12 * ech, 6, false), tmat));
      const top = curve.getPoint(1), r = rng(graine), fronds = [];
      for (let i = 0; i < 9; i++) { const geo = new T.PlaneGeometry(2.6 * ech, 0.8 * ech, 10, 1); geo.rotateX(-Math.PI / 2); geo.translate(1.3 * ech, 0, 0); const pos = geo.attributes.position;
        for (let k = 0; k < pos.count; k++) { const u = pos.getX(k) / (2.6 * ech); pos.setY(k, pos.getY(k) + (0.45 * u - 1.25 * u * u) * ech); } pos.needsUpdate = true;
        const piv = new T.Group(); piv.position.copy(top); piv.rotation.y = i / 9 * TAU + r(); piv.rotation.z = 0.10 + r() * 0.25;
        const fm = new T.Mesh(geo, fmat); fm.rotation.x = (r() - 0.5) * 0.5; piv.add(fm); g1.add(piv); fronds.push([piv, r() * TAU]); }
      scene.add(g1); anim.push((t) => { for (const [p, ph] of fronds) p.rotation.z = 0.2 + 0.035 * Math.sin(t * 0.9 + ph); g1.rotation.z = 0.006 * Math.sin(t * 0.5 + graine); });
    }
    palmier(-1.75, -2.3, 2.9, 0.45, 11, 1.0); palmier(1.8, -2.6, 2.7, -0.4, 23, 1.0);
    palmier(-5.5, -6.5, 3.6, 0.7, 31, 1.3); palmier(6.2, -7.5, 3.2, -0.6, 41, 1.2); palmier(-10, -8, 3.0, -0.4, 51, 1.1); palmier(10.5, -9, 3.4, 0.5, 61, 1.2);
    // parasols
    const pt = parasolTex(); pt.wrapS = T.RepeatWrapping;
    for (const [x, z, ry, tilt] of [[-2.9, -3.4, 0.4, 0.12], [3.0, -4.4, 1.2, -0.1], [-7, -6, 2.0, 0.08], [8, -6.5, 0.3, -0.12]]) {
      const gp = new T.Group(); gp.position.set(x, 0, z); gp.rotation.z = tilt;
      gp.add(at(new T.Mesh(new T.CylinderGeometry(0.02, 0.02, 2.2, 6), mbas(0x2b1a14)), 0, 1.1, 0));
      const cone = new T.Mesh(new T.ConeGeometry(1.05, 0.4, 16, 1, true), mbas(new T.Color(1.0, 0.72, 0.55), { map: pt, side: T.DoubleSide })); cone.position.y = 2.2; cone.rotation.y = ry; gp.add(cone); scene.add(gp); }
    // silhouettes lointaines (promeneurs), voiliers sur l'horizon
    const sil = mbas(new T.Color(0.08, 0.05, 0.09)), rr = rng(9);
    for (let i = 0; i < 10; i++) { const gp = new T.Group(); const hh = 1.55 + rr() * 0.3; gp.add(at(new T.Mesh(new T.CylinderGeometry(0.17, 0.2, hh * 0.72, 7), sil), 0, hh * 0.38, 0)); gp.add(at(new T.Mesh(new T.SphereGeometry(0.12, 8, 6), sil), 0, hh * 0.82, 0));
      gp.scale.setScalar(0.3); gp.position.set(-14 + i * 3.1 + rr() * 1.5, 0, -8.6 - rr() * 0.4); scene.add(gp); }
    for (const [x, s] of [[-18, 1.0], [22, 0.7]]) { const sh2 = new T.Shape(); sh2.moveTo(0, 0); sh2.lineTo(0.6 * s * 6, 0); sh2.lineTo(0.2 * s * 6, 1.5 * s * 6); sh2.lineTo(0, 0); const m = new T.Mesh(new T.ShapeGeometry(sh2), sil); m.position.set(x, 0.1, -130); m.scale.setScalar(0.45); scene.add(m); const hl = new T.Mesh(new T.BoxGeometry(5, 0.5, 0.1), sil); hl.position.set(x + 1, 0.05, -130); hl.scale.set(0.5, 0.5, 1); scene.add(hl); }
    // lumières : couchant orange dans le dos des personnages, remplissage violet côté caméra
    scene.add(new T.HemisphereLight(0xffb48a, 0x6a4a5a, 0.85));
    const soleil = new T.DirectionalLight(0xff9a50, 1.5); soleil.position.set(8, 4, -20); soleil.target.position.set(0, 0.8, 0); scene.add(soleil, soleil.target);
    const fill = new T.DirectionalLight(0xc9a0e8, 0.55); fill.position.set(-2, 2.4, 6); scene.add(fill);
    const dec = { scene, tableY: TABLE_Y, nom: 'plage', ombres: D.ombresPieds(scene, o.cartonX, TABLE_Y, 0.8) };
    dec.update = function (t) { for (const f of anim) f(t); };
    // grade des cartons : contre-jour orange du soleil bas (derrière, côté droit), remplissage violet
    dec.carton = { key: [1.02, 0.88, 0.74], shade: [0.9, 0.84, 0.98], rimL: [1.0, 0.62, 0.34], rimR: [1.0, 0.56, 0.30], rimK: 0.30, rimW: 5, wrapL: [1.0, 0.62, 0.36], wrapR: [1.0, 0.7, 0.42], wrapK: 0.42, lift: [0.010, 0.006, 0.010], reflet: 0.42, reach: 0.4 };
    dec.post = { chaud: [1.05, 1.0, 0.9], ombres: [0.97, 0.99, 1.08], lumieres: [1.06, 1.0, 0.9], saturation: 1.08, contraste: 1.05, vignette: 0.36, bloom: 0.5, halation: 0.3, expo: 0.95 };
    return dec;
  };
})(window);
