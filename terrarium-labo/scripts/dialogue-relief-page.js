// Page « photo 3D » (three.js, THREE global) : l'image du personnage est plaquée sur un relief (carte de profondeur peinte), caméra qui se déplace.
(function () {
  const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const W = 1080, H = 1920, L = window.SPEC, P = {}; let pret = 0; const total = Object.keys(window.IMGS).length;
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); renderer.setSize(W, H); renderer.setPixelRatio(1); renderer.outputEncoding = THREE.sRGBEncoding;
  document.getElementById('gl').appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0);
  const cam = new THREE.PerspectiveCamera(2 * Math.atan(960 / 2400) * 180 / Math.PI, W / H, 10, 6000);
  function profondeur(rel) { // formes en dégradé radial combinées par « max », puis floutées
    const c = document.createElement('canvas'); c.width = 270; c.height = 480; const x = c.getContext('2d'); x.scale(0.25, 0.25); x.fillStyle = '#000'; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'lighten';
    for (const f of rel) { const v = Math.round(f.d * 255), b = Math.round(v * (f.bord == null ? 0.55 : f.bord));
      x.save(); x.translate(f.x, f.y); x.scale(f.rx, f.ry); const g = x.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, `rgb(${v},${v},${v})`); g.addColorStop(0.55, `rgb(${v},${v},${v})`); g.addColorStop(1, `rgb(${b},${b},${b})`);
      x.fillStyle = g; x.beginPath(); x.arc(0, 0, 1, 0, 7); x.fill(); x.restore(); }
    const o = document.createElement('canvas'); o.width = 270; o.height = 480; const ox = o.getContext('2d'); ox.filter = 'blur(3px)'; ox.drawImage(c, 0, 0); ox.filter = 'none';
    return ox.getImageData(0, 0, 270, 480).data;
  }
  for (const [k, u] of Object.entries(window.IMGS)) {
    const im = new Image(); im.onload = () => {
      const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const tex = new THREE.CanvasTexture(cv); tex.encoding = THREE.sRGBEncoding; tex.anisotropy = 8;
      const pr = profondeur(window.PERSOS[k].relief || [{ x: 540, y: 960, rx: 700, ry: 1000, d: 0.5 }]), relief = window.PERSOS[k].profondeur || 420;
      const geo = new THREE.PlaneGeometry(W, H, 269, 479), pos = geo.attributes.position;
      for (let j = 0; j <= 479; j++) for (let i = 0; i <= 269; i++) pos.setZ(j * 270 + i, pr[(j * 270 + i) * 4] / 255 * relief);
      const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tex })); mesh.visible = false; scene.add(mesh);
      const N = 270 * 480, bx = new Float32Array(N), by = new Float32Array(N), bz = new Float32Array(N), wh = new Float32Array(N), wj = new Float32Array(N), wb = new Float32Array(N), cf = window.PERSOS[k];
      const T = cf.tete || { cx: 543, cy: 800, rx: 215, ry: 310, pivot: [543, 1010] }, J = cf.machoire || { x: 543, y: (cf.bouche ? cf.bouche.y : 880), rx: 135, bas: 1015 };
      for (let q = 0; q < N; q++) { const ix = pos.getX(q) + 540, iy = 960 - pos.getY(q); bx[q] = ix; by[q] = iy; bz[q] = pos.getZ(q);
        const r = Math.hypot((ix - T.cx) / T.rx, (iy - T.cy) / T.ry); wh[q] = (1 - sm(0.85, 1.2, r)) * (1 - sm(930, 1010, iy));
        wj[q] = sm(J.y - 2, J.y + 22, iy) * (1 - sm(J.bas - 40, J.bas + 10, iy)) * Math.exp(-Math.pow((ix - J.x) / J.rx, 2));
        wb[q] = sm(1000, 1200, iy) * (1 - sm(1400, 1560, iy)); }
      // couleur de la peau sous les yeux (pour les paupières)
      const tc = document.createElement('canvas'); tc.width = W; tc.height = H; const tx = tc.getContext('2d'); tx.drawImage(im, 0, 0, W, H); const peau = (cf.yeux || []).map(([ex, ey]) => { const d = tx.getImageData(ex - 4, ey + 28, 8, 4).data; let r = 0, g = 0, b = 0, n = d.length / 4; for (let m = 0; m < d.length; m += 4) { r += d[m]; g += d[m + 1]; b += d[m + 2]; } return `rgb(${r / n | 0},${g / n | 0},${b / n | 0})`; });
      P[k] = { im, cx: cv.getContext('2d'), tex, mesh, geo, pos, bx, by, bz, wh, wj, wb, T, J, peau }; pret++; };
    im.src = u; }
  window.pret = () => pret === total;
  function bouche(x, b, ouv) { if (ouv < 0.08) return; const hh = 3 + ouv * b.h, cx = b.x, cy = b.y - 1 + hh / 2, rx = b.w / 2;
    const g = x.createRadialGradient(cx, cy, 0, cx, cy, rx); g.addColorStop(0, '#3a1210'); g.addColorStop(.6, '#3a1210'); g.addColorStop(1, '#6a3430');
    x.save(); x.beginPath(); x.ellipse(cx, cy, rx, hh / 2, 0, 0, 7); x.fillStyle = g; x.fill(); x.lineWidth = 2; x.strokeStyle = '#8a4a40'; x.stroke(); x.clip();
    x.fillStyle = '#e9e2d6'; x.beginPath(); x.ellipse(cx, b.y - 1 + hh * 0.13, rx * 0.72, Math.max(1, hh * 0.17), 0, 0, 7); x.fill(); x.restore(); }
  window.maj = function (t) {
    let i = 0; for (let k = 0; k < L.length; k++) if (t >= L[k].t0) i = k;
    const l = L[i], tl = t - l.t0, parle = tl >= 0 && tl <= l.d, p = Math.max(0, Math.min(1, tl / l.d)), q0 = P[l.qui];
    const mots = l.texte.split(' '), tot = l.texte.length; let acc = 0, ouv = 0;
    if (parle) for (const m of mots) { const a = acc / tot, b = (acc + m.length) / tot; acc += m.length + 1; if (p >= a && p < b) { const q = (p - a) / (b - a); ouv = Math.pow(Math.abs(Math.sin(q * Math.PI * Math.max(1, Math.round(m.length / 2.6)))), 0.8) * Math.min(1, q * 8) * Math.min(1, (1 - q) * 8 + 0.3); break; } }
    for (const k in P) P[k].mesh.visible = (k === l.qui);
    const cf = window.PERSOS[l.qui]; q0.cx.drawImage(q0.im, 0, 0, W, H);
    const ph = (t + (l.qui.charCodeAt(0) % 7) * 0.37) % 3.6, fermeture = ph < 0.16 ? 1 - Math.abs(ph / 0.16 * 2 - 1) : 0;   // clignement toutes les 3,6 s
    if (fermeture > 0.05) (cf.yeux || []).forEach(([ex, ey], n) => { const x = q0.cx; x.save(); x.fillStyle = q0.peau[n]; x.beginPath(); x.ellipse(ex, ey - 2, 33, 4 + 11 * fermeture, 0, 0, 7); x.fill();
      if (fermeture > 0.5) { x.strokeStyle = 'rgba(35,22,16,.85)'; x.lineWidth = 3; x.beginPath(); x.moveTo(ex - 30, ey + 1); x.quadraticCurveTo(ex, ey + 7, ex + 30, ey + 1); x.stroke(); } x.restore(); });
    if (cf.bouche) bouche(q0.cx, cf.bouche, ouv); q0.tex.needsUpdate = true;
    // animation du maillage : tête (roulis, hochement, quart de tour), mâchoire qui s'abaisse, respiration des épaules
    const respire = Math.sin(t * 1.9), lente = Math.sin(t * 0.55 + l.qui.charCodeAt(0)), roulis = 0.022 * lente + (parle ? 0.012 * Math.sin(t * 2.4) : 0), tourne = 0.035 * Math.sin(t * 0.43 + 1), hoche = (parle ? 5 * ouv : 0) + 2.5 * Math.sin(t * 0.8), piv = q0.T.pivot, co = Math.cos(roulis), si = Math.sin(roulis), mach = 18 * ouv;
    for (let q = 0; q < q0.bx.length; q++) { const wh = q0.wh[q], wj = q0.wj[q], wb = q0.wb[q]; let x = q0.bx[q], y = q0.by[q];
      if (wh > 0) { const dx = x - piv[0], dy = y - piv[1]; x = piv[0] + (dx * co - dy * si) * wh + dx * (1 - wh) + tourne * q0.bz[q] * wh; y = piv[1] + (dx * si + dy * co) * wh + dy * (1 - wh) + hoche * wh; }
      y += mach * wj - 3 * respire * wb; q0.pos.setXY(q, x - 540, 960 - y); }
    q0.pos.needsUpdate = true;
    const pr = Math.max(0, Math.min(1, tl / (l.d + 0.3))), sens = (i % 2 ? -1 : 1);
    cam.position.set(sens * (-90 + 180 * pr) + Math.sin(t * 0.7) * 25, 35 * Math.sin(t * 0.5) - 20, 2400 - 190 * pr); cam.lookAt(0, 0, 150);
    renderer.render(scene, cam);
    document.getElementById('sub').textContent = (tl >= -0.05 && tl <= l.d + 0.25) ? l.texte : '';
  };
})();
