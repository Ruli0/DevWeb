// RigAnimator : fait jouer un avatar Microsoft Rocketbox (GLB, squelette Bip01, morph targets AA_VI_* / AK_*) à partir de
//   - anim.json (canaux de visage, tête, regard : un échantillon par image à 30 i/s, générés par scripts/anim-voix.py)
//   - gestes.json (bibliothèque de gestes + planning des gestes par réplique)
// Script classique (global THREE + THREE.GLTFLoader, voir vendor/GLTFLoader.classic.js). Expose window.RigAnimator.
//
//   const rig = await RigAnimator.charger(url, { graine: 1 });   // rig.groupe : THREE.Group à placer dans la scène
//   rig.regler(animPerso);                                         // anim.personnages.M
//   rig.planifier([{ t: 3.4, geste: 'explique', k: 1 }, ...]);     // gestes (t en secondes de la timeline globale)
//   rig.poser(t);                                                  // évalue la pose à l'instant t (déterministe)
//
// Repère du personnage (groupe) : y haut, il regarde vers +z ; « G » = gauche du PERSONNAGE = +x = droite de l'écran vu de face.
// Rotations FK en degrés, Euler « ZYX » (x appliqué d'abord) dans le repère du personnage : +x = pencher vers l'avant (nez en bas),
// +y = tourner vers +x (sa gauche), +z = rouler vers sa gauche (oreille gauche vers l'épaule gauche), pour toutes les parties.
(function (g) {
  'use strict';
  const T = THREE, D2R = Math.PI / 180;
  const norm = (n) => n.replace(/[ _]/g, '');
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const sstep = (u) => u * u * (3 - 2 * u);

  // ---------------------------------------------------------------- canaux anim.json -> morph targets
  // Clés « PREFIXE_Nom » (sans numéro) : AK = ARKit, AA = visèmes Oculus. [clé, gain]
  const MAP_MORPHS = {
    jawOpen: [['AK_JawOpen', 1.0], ['AA_aa', 0.22]],
    mouthClose: [['AK_MouthClose', 1.0], ['AK_MouthPressLeft', 0.3], ['AK_MouthPressRight', 0.3]],
    mouthFunnel: [['AK_MouthFunnel', 1.0], ['AA_O', 0.2]],
    mouthPucker: [['AK_MouthPucker', 1.0], ['AA_U', 0.25]],
    mouthSmile: [['AK_MouthSmileLeft', 1.0], ['AK_MouthSmileRight', 1.0], ['AK_CheekSquintLeft', 0.35], ['AK_CheekSquintRight', 0.35]],
    mouthStretch: [['AK_MouthStretchLeft', 1.0], ['AK_MouthStretchRight', 1.0], ['AA_I', 0.15]],
    lowerLipDown: [['AK_MouthLowerDownLeft', 1.0], ['AK_MouthLowerDownRight', 1.0]],
    upperLipUp: [['AK_MouthUpperUpLeft', 1.0], ['AK_MouthUpperUpRight', 1.0]],
    mouthRollLower: [['AK_MouthRollLower', 1.0]],
    tongueOut: [['AK_TongueOut', 0.5]],
    mouthFrown: [['AK_MouthFrownLeft', 1.0], ['AK_MouthFrownRight', 1.0]],
    browInnerUp: [['AK_BrowInnerUp', 1.0]],
    browOuterUp: [['AK_BrowOuterUpLeft', 1.0], ['AK_BrowOuterUpRight', 1.0]],
    browDown: [['AK_BrowDownLeft', 1.0], ['AK_BrowDownRight', 1.0]],
    eyeBlink: [['AK_EyeBlinkLeft', 1.0], ['AK_EyeBlinkRight', 1.0]],
    eyeSquint: [['AK_EyeSquintLeft', 1.0], ['AK_EyeSquintRight', 1.0]],
    eyeWide: [['AK_EyeWideLeft', 1.0], ['AK_EyeWideRight', 1.0]],
  };

  // ---------------------------------------------------------------- os (noms normalisés : sans espace ni souligné)
  const OS = {
    bassin: 'Bip01Pelvis', dos: 'Bip01Spine', buste: 'Bip01Spine1', torse: 'Bip01Spine2', cou: 'Bip01Neck', tete: 'Bip01Head',
    epauleG: 'Bip01LClavicle', epauleD: 'Bip01RClavicle',
    brasG: 'Bip01LUpperArm', brasD: 'Bip01RUpperArm', avbrasG: 'Bip01LForearm', avbrasD: 'Bip01RForearm', mainG: 'Bip01LHand', mainD: 'Bip01RHand',
    cuisseG: 'Bip01LThigh', cuisseD: 'Bip01RThigh', molletG: 'Bip01LCalf', molletD: 'Bip01RCalf', piedG: 'Bip01LFoot', piedD: 'Bip01RFoot',
    oeilG: 'Bip01LEye', oeilD: 'Bip01REye',
  };
  // canaux FK (3 composantes, degrés) -> os ; et raideur du ressort (rad/s)
  const FK = { dos: ['dos', 12], buste: ['buste', 12], torse: ['torse', 12], cou: ['cou', 16], tete: ['tete', 18], epauleG: ['epauleG', 14], epauleD: ['epauleD', 14] };
  // autres canaux de geste : dimension, raideur
  const CANAUX = {
    mainG: [3, 11], mainD: [3, 11],          // décalage (m) du poignet par rapport à la position « mains jointes »
    coudeG: [3, 9], coudeD: [3, 9],          // décalage (m) du pôle du coude
    poignetG: [3, 14], poignetD: [3, 14],    // rotation (deg) de la main
    doigtsG: [1, 16], doigtsD: [1, 16],      // fermeture des doigts (0..1) ajoutée
    pouceG: [1, 16], pouceD: [1, 16],
    sourire: [1, 8], sourcilsH: [1, 10], sourcilsB: [1, 10], regard: [2, 30],
  };
  Object.keys(FK).forEach((k) => { CANAUX[k] = [3, FK[k][1]]; });

  const DEFAUTS = {
    graine: 1,
    bassinY: 0.50,                 // hauteur du bassin assis (m) : le modèle est descendu de (0,895 - bassinY)
    tableY: 0.75,                  // plan du bureau (pour ne pas y enfoncer coudes et mains)
    mains: { G: [0.030, 0.800, 0.30], D: [-0.030, 0.790, 0.31] },   // poignets, mains jointes, repère du groupe
    poleBase: { G: [0.9, -0.35, -0.55], D: [-0.9, -0.35, -0.55] },  // vers où part le coude
    poignetBase: { G: [-80, 0, 50], D: [-80, 0, -50] },             // rotation de base de la main (deg, repère personnage, par rapport au repos)
    doigtsBase: 0.3, pouceBase: 0.2,
    respirationAmpl: 1.0, balancement: 1.0, microAmpl: 1.0,
    regardOs: 1.0, regardMorph: 0.0,   // le regard passe par les os des yeux (1) et/ou les morphs eyeLook* (0 = non)
    ampliTete: 1.0,
  };

  const V3 = (a) => new T.Vector3(a[0], a[1], a[2]);
  const eulerQ = (e, out) => out.setFromEuler(new T.Euler(e[0] * D2R, e[1] * D2R, e[2] * D2R, 'ZYX'));

  // bruit lisse déterministe dans [-1,1]
  function bruit(t, s) { return Math.sin(t * 1.13 + s * 12.9) * 0.5 + Math.sin(t * 2.31 + s * 78.2 + 1.7) * 0.3 + Math.sin(t * 4.77 + s * 37.7 + 0.4) * 0.2; }

  class RigAnimator {
    static charger(url, opts) {
      return new Promise((ok, ko) => new T.GLTFLoader().load(url, (gl) => { try { ok(new RigAnimator(gl.scene, opts)); } catch (e) { ko(e); } }, null, ko));
    }
    static decoder(texte) { return typeof texte === 'string' ? JSON.parse(texte) : texte; }

    constructor(scene, opts) {
      this.o = Object.assign({}, DEFAUTS, opts || {});
      this.groupe = new T.Group(); this.groupe.name = 'RigAnimator';
      this.modele = scene; this.groupe.add(scene);
      scene.position.y = -(0.895 - this.o.bassinY);
      this.groupe.updateMatrixWorld(true);
      // os et morphs
      this.os = {}; this.osNom = {}; const parNom = {};
      scene.traverse((n) => { if (n.isBone) parNom[norm(n.name)] = n; if (n.isMesh) { n.frustumCulled = false; n.castShadow = true; n.receiveShadow = true; } });
      for (const k in OS) { if (!parNom[OS[k]]) throw new Error('os manquant : ' + OS[k]); this.os[k] = parNom[OS[k]]; }
      this.parNom = parNom;
      this.meshes = []; this.morphIdx = {}; this.morphNoms = [];
      scene.traverse((n) => {
        if (n.isMesh && n.morphTargetDictionary) {
          this.meshes.push(n);
          for (const nom in n.morphTargetDictionary) { const m = nom.match(/^([A-Z]{2})_\d+_(.+)$/); if (m) { const cle = m[1] + '_' + m[2]; (this.morphIdx[cle] = this.morphIdx[cle] || []).push([n, n.morphTargetDictionary[nom]]); } if (this.meshes.length === 1) this.morphNoms.push(nom); }
        }
      });
      // repos : quaternions locaux, monde (par rapport au groupe)
      const gq = this.groupe.getWorldQuaternion(new T.Quaternion()).invert();
      this.repos = new Map();
      scene.traverse((n) => { if (n.isBone) { const wq = n.getWorldQuaternion(new T.Quaternion()); const pq = n.parent && n.parent.isBone ? n.parent.getWorldQuaternion(new T.Quaternion()) : new T.Quaternion(); this.repos.set(n, { q: n.quaternion.clone(), p: n.position.clone(), wq: gq.clone().multiply(wq), pwq: gq.clone().multiply(pq) }); } });
      // doigts
      this.doigts = { G: [], D: [] }; this.pouces = { G: [], D: [] };
      for (const c of ['G', 'D']) {
        const L = c === 'G' ? 'L' : 'R';
        for (const f of [1, 2, 3, 4]) for (const j of ['', '1', '2']) { const b = parNom['Bip01' + L + 'Finger' + f + j]; if (b) this.doigts[c].push([b, j === '' ? 0 : j === '1' ? 1 : 2]); }
        for (const j of ['', '1', '2']) { const b = parNom['Bip01' + L + 'Finger0' + j]; if (b) this.pouces[c].push([b, j === '' ? 0 : j === '1' ? 1 : 2]); }
      }
      this.bras = { G: { up: this.os.brasG, fore: this.os.avbrasG, hand: this.os.mainG }, D: { up: this.os.brasD, fore: this.os.avbrasD, hand: this.os.mainD } };
      // état
      this.ress = {}; this.tl = -1e9; this.anim = null; this.evts = []; this.gestes = {};
      this.dernier = { ik: 0, morph: 0 };
      this._q = new T.Quaternion(); this._q2 = new T.Quaternion(); this._v = new T.Vector3();
    }

    // ------------------------------------------------------------ données
    regler(animPerso, fps) { this.anim = animPerso; this.fps = fps || 30; this.tl = -1e9; return this; }
    definirGestes(lib) { this.gestes = lib.gestes || lib; this.tl = -1e9; return this; }
    // evts : [{ t, geste, k (intensité, 1), dur, miroir }], t = secondes sur la timeline de anim.json
    planifier(evts) {
      this.evts = [];
      for (const e of evts || []) {
        const d = this.gestes[e.geste]; if (!d) { console.warn('geste inconnu : ' + e.geste); continue; }
        this.evts.push({ t0: e.t, dur: e.dur || d.dur, d, k: e.k == null ? 1 : e.k, mir: !!e.miroir });
      }
      this.tl = -1e9; return this;
    }

    // ------------------------------------------------------------ échantillonnage
    _a(canal, f) { const a = this.anim && this.anim.canaux[canal]; if (!a) return 0; return this._ech(a, f); }
    _ech(a, f) { const i = clamp(Math.floor(f), 0, a.length - 1), j = Math.min(i + 1, a.length - 1), u = clamp(f - i, 0, 1); return a[i] + (a[j] - a[i]) * u; }
    _ech2(o, k, f) { return o && o[k] ? this._ech(o[k], f) : 0; }

    static _piste(piste, s, dur, dim, out, k) {
      // piste : [[t, v...], ...] ; t < 0 = depuis la fin ; hors plage : valeur tenue
      const n = piste.length; const tt = (i) => (piste[i][0] < 0 ? dur + piste[i][0] : piste[i][0]);
      let i = 0; while (i < n - 1 && s >= tt(i + 1)) i++;
      const a = piste[i], b = piste[Math.min(i + 1, n - 1)], ta = tt(i), tb = tt(Math.min(i + 1, n - 1));
      const u = s <= ta || tb <= ta ? 0 : s >= tb ? 1 : sstep((s - ta) / (tb - ta));
      for (let c = 0; c < dim; c++) out[c] += k * (a[1 + c] + (b[1 + c] - a[1 + c]) * u);
    }

    // ------------------------------------------------------------ cible à l'instant ts : somme de tout ce qui pilote le corps
    _cible(ts) {
      const o = this.o, acc = {}; for (const k in CANAUX) acc[k] = new Array(CANAUX[k][0]).fill(0);
      const f = ts * (this.fps || 30), seed = o.graine * 7.31;
      // respiration + balancement + micro-mouvements
      const resp = this._a('respiration', f), ph = Math.sin(2 * Math.PI * ts / 4.4 + seed), amp = o.respirationAmpl * (1 + 0.8 * clamp(resp, 0, 1.5));
      acc.torse[0] += -0.9 * ph * amp; acc.buste[0] += -0.5 * ph * amp; acc.epauleG[2] += 0.9 * ph * amp; acc.epauleD[2] -= 0.9 * ph * amp;
      const b = o.balancement, m = o.microAmpl;
      acc.dos[2] += 1.1 * b * bruit(ts * 0.35, seed); acc.dos[1] += 0.9 * b * bruit(ts * 0.3, seed + 2); acc.buste[2] += 0.8 * b * bruit(ts * 0.4, seed + 5); acc.dos[0] += 0.6 * b * bruit(ts * 0.27, seed + 8);
      acc.cou[2] += -0.7 * b * bruit(ts * 0.38, seed) ; acc.tete[2] += 0.5 * m * bruit(ts * 0.9, seed + 11); acc.tete[1] += 0.6 * m * bruit(ts * 0.7, seed + 13); acc.tete[0] += 0.4 * m * bruit(ts * 0.8, seed + 17);
      acc.mainG[0] += 0.004 * m * bruit(ts * 0.6, seed + 21); acc.mainG[2] += 0.004 * m * bruit(ts * 0.5, seed + 22); acc.mainD[0] += 0.004 * m * bruit(ts * 0.55, seed + 23); acc.mainD[2] += 0.004 * m * bruit(ts * 0.65, seed + 24);
      // tête / regard (anim.json)
      if (this.anim && this.anim.tete) {
        const rx = this._ech2(this.anim.tete, 'rx', f) * o.ampliTete, ry = this._ech2(this.anim.tete, 'ry', f) * o.ampliTete, rz = this._ech2(this.anim.tete, 'rz', f) * o.ampliTete;
        acc.tete[0] += rx * 0.65; acc.tete[1] += ry * 0.65; acc.tete[2] += -rz * 0.65; acc.cou[0] += rx * 0.35; acc.cou[1] += ry * 0.35; acc.cou[2] += -rz * 0.35;
      }
      // gestes
      for (const e of this.evts) {
        const s = ts - e.t0; if (s < 0 || s > e.dur + 1e-6) continue;
        for (const nom in e.d.pistes) {
          let dst = nom, dim = CANAUX[nom] ? CANAUX[nom][0] : 0; if (!dim) continue;
          const v = new Array(dim).fill(0); RigAnimator._piste(e.d.pistes[nom], s, e.dur, dim, v, e.k);
          let w = v;
          if (e.mir) {
            const cote = /[GD]$/.test(nom); if (cote) dst = nom.slice(0, -1) + (nom.slice(-1) === 'G' ? 'D' : 'G');
            if (/^(main|coude)[GD]$/.test(nom)) w = [-v[0], v[1], v[2]]; else if (dim === 3) w = [v[0], -v[1], -v[2]]; else if (nom === 'regard') w = [-v[0], v[1]];
          }
          for (let c = 0; c < dim; c++) acc[dst][c] += w[c];
        }
      }
      return acc;
    }

    // ------------------------------------------------------------ ressorts (pas fixe 1/120 s ; ré-échauffement si on saute dans le temps)
    _avancer(ts) {
      const DT = 1 / 120;
      if (ts < this.tl - 1e-9 || ts - this.tl > 0.25) { // saut : on repart 1,3 s avant
        const t0 = Math.max(0, ts - 1.3); const c = this._cible(t0); this.ress = {};
        for (const k in c) this.ress[k] = { x: c[k].slice(), v: c[k].map(() => 0) };
        this.tl = t0;
      }
      while (this.tl < ts - 1e-9) {
        const dt = Math.min(DT, ts - this.tl), tn = this.tl + dt, c = this._cible(tn);
        for (const k in c) { const w = CANAUX[k][1], r = this.ress[k]; for (let i = 0; i < c[k].length; i++) { const B = r.v[i] + w * (r.x[i] - c[k][i]), e = Math.exp(-w * dt); const d = r.x[i] - c[k][i]; r.x[i] = c[k][i] + (d + B * dt) * e; r.v[i] = (r.v[i] - w * B * dt) * e; } }
        this.tl = tn;
      }
    }

    // ------------------------------------------------------------ pose
    _fk(nomOs, e) { // e = Euler (deg) dans le repère personnage -> quaternion local de l'os
      const b = this.os[nomOs] || nomOs, r = this.repos.get(b);
      const dq = eulerQ(e, this._q), p = r.pwq;
      b.quaternion.copy(p).invert().multiply(dq).multiply(p).multiply(r.q);
    }
    _wq(bone) { return bone.getWorldQuaternion(new T.Quaternion()); }
    _setWQ(bone, wq) { const pq = bone.parent.getWorldQuaternion(new T.Quaternion()); bone.quaternion.copy(pq.invert().multiply(wq)); }

    poser(t) {
      this._avancer(t);
      const o = this.o, R = this.ress, f = t * (this.fps || 30), x = (k) => R[k].x;
      // 1. tout au repos, puis FK
      for (const [b, r] of this.repos) { b.quaternion.copy(r.q); b.position.copy(r.p); }
      // assise : cuisses horizontales, mollets verticaux, pieds à plat
      this._fk('cuisseG', [-90, 0, -4]); this._fk('cuisseD', [-90, 0, 4]); this._fk('molletG', [95, 0, 0]); this._fk('molletD', [95, 0, 0]); this._fk('piedG', [-5, 0, 0]); this._fk('piedD', [-5, 0, 0]);
      for (const k in FK) { const v = x(k).slice(); this._fk(FK[k][0], v); }
      // regard : yeux (os) ; x>0 = droite de l'écran = +x monde = rotation +y
      const rx = this._ech2(this.anim && this.anim.regard, 'x', f) + x('regard')[0], ry = this._ech2(this.anim && this.anim.regard, 'y', f) + x('regard')[1];
      if (o.regardOs > 0) { const e = [-ry * 14 * o.regardOs, rx * 24 * o.regardOs, 0]; this._fk('oeilG', e); this._fk('oeilD', e); }
      // doigts (rotation autour de l'axe local z des phalanges)
      for (const c of ['G', 'D']) {
        const cu = clamp(o.doigtsBase + x('doigts' + c)[0], 0, 1.2), po = clamp(o.pouceBase + x('pouce' + c)[0], 0, 1.2);
        const ang = [38, 52, 32];
        for (const [b, j] of this.doigts[c]) { const r = this.repos.get(b); b.quaternion.copy(r.q).multiply(this._q2.setFromAxisAngle(new T.Vector3(0, 0, 1), cu * ang[j] * D2R)); }
        for (const [b, j] of this.pouces[c]) { const r = this.repos.get(b); b.quaternion.copy(r.q).multiply(this._q2.setFromAxisAngle(new T.Vector3(0, 0, 1), po * [15, 25, 25][j] * D2R)); }
      }
      this.groupe.updateMatrixWorld(true);
      // 2. bras : IK à deux os vers les poignets cibles
      for (const c of ['G', 'D']) this._ik(c, x);
      this.groupe.updateMatrixWorld(true);
      // 3. visage
      this._visage(f, x);
      return this;
    }

    _ik(c, x) {
      const o = this.o, B = this.bras[c], up = B.up, fore = B.fore, hand = B.hand;
      for (const b of [up, fore, hand]) { const r = this.repos.get(b); b.quaternion.copy(r.q); }
      up.parent.updateMatrixWorld(true); up.updateMatrixWorld(true);
      const P = (b) => new T.Vector3().setFromMatrixPosition(b.matrixWorld);
      const sh = P(up), el = P(fore), ha = P(hand), L1 = sh.distanceTo(el), L2 = el.distanceTo(ha);
      const dm = x('main' + c), tl = V3(o.mains[c]).add(new T.Vector3(dm[0], dm[1], dm[2]));
      const tgt = this.groupe.localToWorld(tl);
      let d = sh.distanceTo(tgt); const dmax = (L1 + L2) * 0.995, dmin = Math.abs(L1 - L2) + 0.02; const dir = tgt.clone().sub(sh).normalize(); d = clamp(d, dmin, dmax);
      const tgtC = sh.clone().addScaledVector(dir, d);
      const dp = x('coude' + c), pole0 = V3(o.poleBase[c]).add(new T.Vector3(dp[0], dp[1], dp[2]) .multiplyScalar(4));
      const a = (L1 * L1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(L1 * L1 - a * a, 0));
      const yMin = this.groupe.localToWorld(new T.Vector3(0, o.tableY + 0.035, 0)).y;
      let elN, pole = pole0.clone();
      for (let it = 0; it < 6; it++) {
        const pw = pole.clone().applyQuaternion(this.groupe.getWorldQuaternion(new T.Quaternion()));
        const perp = pw.addScaledVector(dir, -pw.dot(dir)).normalize();
        elN = sh.clone().addScaledVector(dir, a).addScaledVector(perp, h);
        if (elN.y >= yMin || h < 1e-4) break; pole.y += 0.6;
      }
      // épaule -> coude
      const qa = new T.Quaternion().setFromUnitVectors(el.clone().sub(sh).normalize(), elN.clone().sub(sh).normalize());
      this._setWQ(up, qa.multiply(this._wq(up)));
      up.updateMatrixWorld(true);
      // coude -> main
      const el2 = P(fore), ha2 = P(hand);
      const qb = new T.Quaternion().setFromUnitVectors(ha2.clone().sub(el2).normalize(), tgtC.clone().sub(el2).normalize());
      this._setWQ(fore, qb.multiply(this._wq(fore)));
      fore.updateMatrixWorld(true);
      // orientation de la main (repère personnage, par rapport au repos)
      const e = o.poignetBase[c].slice(), pg = x('poignet' + c); for (let i = 0; i < 3; i++) e[i] += pg[i];
      const gq = this.groupe.getWorldQuaternion(new T.Quaternion());
      const wq = gq.clone().multiply(eulerQ(e, new T.Quaternion())).multiply(this.repos.get(hand).wq);
      this._setWQ(hand, wq); hand.updateMatrixWorld(true);
    }

    _visage(f, x) {
      const set = (cle, v) => { const L = this.morphIdx[cle]; if (!L) return; v = clamp(v, 0, 1); for (const [m, i] of L) m.morphTargetInfluences[i] = v; };
      for (const m of this.meshes) m.morphTargetInfluences.fill(0);
      const A = {}; for (const k in MAP_MORPHS) A[k] = this._a(k, f);
      A.mouthSmile += x('sourire')[0] ; A.browInnerUp += x('sourcilsH')[0] * 0.8; A.browOuterUp += x('sourcilsH')[0]; A.browDown += x('sourcilsB')[0];
      // une bouche qui se ferme ne doit pas rester ouverte : jaw masqué par mouthClose
      A.jawOpen *= 1 - 0.6 * clamp(A.mouthClose, 0, 1);
      for (const k in MAP_MORPHS) for (const [cle, gain] of MAP_MORPHS[k]) { const L = this.morphIdx[cle]; if (!L) continue; for (const [m, i] of L) m.morphTargetInfluences[i] = clamp(m.morphTargetInfluences[i] + A[k] * gain, 0, 1); }
      if (this.o.regardMorph > 0) {
        const rx = this._ech2(this.anim && this.anim.regard, 'x', f) + x('regard')[0], ry = this._ech2(this.anim && this.anim.regard, 'y', f) + x('regard')[1], w = this.o.regardMorph;
        set('AK_EyeLookOutLeft', Math.max(rx, 0) * w); set('AK_EyeLookInRight', Math.max(rx, 0) * w); set('AK_EyeLookInLeft', Math.max(-rx, 0) * w); set('AK_EyeLookOutRight', Math.max(-rx, 0) * w);
        set('AK_EyeLookUpLeft', Math.max(ry, 0) * w); set('AK_EyeLookUpRight', Math.max(ry, 0) * w); set('AK_EyeLookDownLeft', Math.max(-ry, 0) * w); set('AK_EyeLookDownRight', Math.max(-ry, 0) * w);
      }
    }
  }
  RigAnimator.MAP_MORPHS = MAP_MORPHS; RigAnimator.CANAUX = CANAUX; RigAnimator.DEFAUTS = DEFAUTS;
  g.RigAnimator = RigAnimator;
})(typeof window !== 'undefined' ? window : globalThis);
