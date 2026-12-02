/*
 * Le jeu de mots fléchés de la chaîne « avis » : quelques mots qui se croisent sur une petite grille, révélés un par un, avec une barre
 * de progression à trois paliers (singe → homme classique → Molière). Voir le plan `grille` dans plans.js.
 *   construire(mots)   place les mots, vérifie les croisements → { lignes, colonnes, cases: [{ l, c, lettre, mots, num }], erreurs }
 *   figure(nom)        le dessin (SVG, 120 × 120) d'un palier : singe, classique, moliere, academicien, hugo, voltaire
 *   dims(g)            la taille des cases et la position de la grille (toute la largeur utile)
 *   horaires, nouvelles, papier, COULEURS   l'horaire des lettres (image et son), les cases neuves d'un mot, la forme papier, les couleurs
 *   css(c, P)          le style de la grille, des cartes d'indice et de la barre
 * Un mot : { texte, sens: 'h' | 'v', ligne, colonne } (la première lettre est en [ligne, colonne]). Fonction pure, sans hasard.
 */
(function (racine, fabrique) {
  const api = fabrique();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else { racine.Avis = racine.Avis || {}; racine.Avis.grille = api; }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  function construire(mots) {
    const erreurs = [], carte = new Map();
    (mots || []).forEach((m, k) => {
      const lettres = [...String(m.texte || '').toUpperCase().replace(/[^A-ZÀ-ÖØ-Ý]/g, '')];
      if (lettres.length < 3) { erreurs.push(`mot ${k + 1} : au moins trois lettres`); return; }
      if (m.sens !== 'h' && m.sens !== 'v') { erreurs.push(`mot ${k + 1} : "sens" : "h" (horizontal) ou "v" (vertical)`); return; }
      if (!(Number.isInteger(m.ligne) && Number.isInteger(m.colonne) && m.ligne >= 0 && m.colonne >= 0)) { erreurs.push(`mot ${k + 1} : "ligne" et "colonne" : des entiers à partir de 0`); return; }
      lettres.forEach((lettre, i) => {
        const l = m.ligne + (m.sens === 'v' ? i : 0), c = m.colonne + (m.sens === 'h' ? i : 0), cle = `${l},${c}`, ex = carte.get(cle);
        if (ex && ex.lettre !== lettre) erreurs.push(`mot ${k + 1} (${m.texte}) : la lettre ${i + 1} (${lettre}) tombe sur un « ${ex.lettre} » en ligne ${l + 1}, colonne ${c + 1}`);
        else if (ex) ex.mots.push(k);
        else carte.set(cle, { l, c, lettre, mots: [k], nums: i === 0 ? [k + 1] : [] });
        if (ex && i === 0) ex.nums.push(k + 1);
      });
    });
    // Deux mots dans le même sens ne peuvent pas partager une case (un mot ne s'écrit pas dans un autre).
    (mots || []).forEach((m, k) => (mots || []).forEach((n, j) => {
      if (j <= k || m.sens !== n.sens || !['h', 'v'].includes(m.sens)) return;
      const commun = [...carte.values()].some((x) => x.mots.includes(k) && x.mots.includes(j));
      if (commun) erreurs.push(`mots ${k + 1} et ${j + 1} : deux mots dans le même sens se chevauchent`);
    }));
    const cases = [...carte.values()].sort((a, b) => a.l - b.l || a.c - b.c);
    // Deux cases voisines qui n'appartiennent pas au même mot : des mots collés, illisibles dans une grille.
    cases.forEach((a) => cases.forEach((b) => {
      if (a === b || Math.abs(a.l - b.l) + Math.abs(a.c - b.c) !== 1) return;
      if (!a.mots.some((k) => b.mots.includes(k))) { const msg = `mots collés en ligne ${a.l + 1}, colonne ${a.c + 1}`; if (!erreurs.includes(msg)) erreurs.push(msg); }
    }));
    (mots || []).forEach((m, k) => { if (mots.length > 1 && !cases.some((x) => x.mots.length > 1 && x.mots.includes(k))) erreurs.push(`mot ${k + 1} (${m.texte}) : il ne croise aucun autre mot`); });
    return { lignes: cases.length ? Math.max(...cases.map((x) => x.l)) + 1 : 0, colonnes: cases.length ? Math.max(...cases.map((x) => x.c)) + 1 : 0, cases, erreurs };
  }

  // Les trois figures de la barre, en papier découpé : un singe, un homme à perruque claire, Molière (perruque sombre, plume, collerette).
  const PEAU = '#f3c6a0', ENCRE = '#2a1a14';
  const FIGURES = {
    singe: `<circle cx="22" cy="52" r="15" fill="#7b4f33"/><circle cx="98" cy="52" r="15" fill="#7b4f33"/><circle cx="22" cy="52" r="8" fill="${PEAU}"/><circle cx="98" cy="52" r="8" fill="${PEAU}"/>
      <circle cx="60" cy="58" r="40" fill="#8a5a3c"/><ellipse cx="60" cy="68" rx="28" ry="24" fill="${PEAU}"/><circle cx="46" cy="54" r="5" fill="${ENCRE}"/><circle cx="74" cy="54" r="5" fill="${ENCRE}"/>
      <ellipse cx="60" cy="72" rx="13" ry="9" fill="#e9ab82"/><circle cx="55" cy="71" r="2" fill="${ENCRE}"/><circle cx="65" cy="71" r="2" fill="${ENCRE}"/><path d="M50 84 Q60 92 70 84" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/>`,
    classique: `<path d="M20 70 C6 36 22 8 60 8 C98 8 114 36 100 70 C94 52 84 40 60 40 C36 40 26 52 20 70Z" fill="#ece6d8"/><circle cx="20" cy="76" r="10" fill="#ece6d8"/><circle cx="100" cy="76" r="10" fill="#ece6d8"/>
      <ellipse cx="60" cy="62" rx="26" ry="32" fill="${PEAU}"/><circle cx="50" cy="60" r="3.5" fill="${ENCRE}"/><circle cx="70" cy="60" r="3.5" fill="${ENCRE}"/><path d="M52 76 Q60 82 68 76" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/>
      <path d="M42 94 L60 112 L78 94 L70 90 L60 100 L50 90Z" fill="#fff"/>`,
    moliere: `<path d="M12 78 C0 30 26 6 60 6 C94 6 120 30 108 78 C100 56 88 42 60 42 C32 42 20 56 12 78Z" fill="#4a2f22"/><circle cx="14" cy="84" r="11" fill="#4a2f22"/><circle cx="106" cy="84" r="11" fill="#4a2f22"/>
      <ellipse cx="60" cy="64" rx="26" ry="31" fill="${PEAU}"/><circle cx="50" cy="62" r="3.5" fill="${ENCRE}"/><circle cx="70" cy="62" r="3.5" fill="${ENCRE}"/><path d="M40 52 Q50 47 58 52 M62 52 Q70 47 80 52" fill="none" stroke="${ENCRE}" stroke-width="2.5" stroke-linecap="round"/>
      <path d="M52 78 Q60 84 68 78" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/><path d="M62 10 C84 -4 108 4 112 26 C96 14 82 16 70 26Z" fill="#ff5d7a"/>
      <path d="M36 96 Q60 114 84 96 L90 106 Q60 124 30 106Z" fill="#fff" stroke="#d9d0c0" stroke-width="2"/>`,
  };
  FIGURES.academicien = `<path d="M10 40 C24 4 96 4 110 40 C96 30 24 30 10 40Z" fill="#1f2a44"/><path d="M10 40 C24 30 96 30 110 40" fill="none" stroke="#e8b84a" stroke-width="4"/>
      <ellipse cx="60" cy="68" rx="27" ry="31" fill="${PEAU}"/><circle cx="50" cy="66" r="3.5" fill="${ENCRE}"/><circle cx="70" cy="66" r="3.5" fill="${ENCRE}"/><path d="M52 82 Q60 88 68 82" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/>
      <path d="M20 118 C22 96 40 92 60 100 C80 92 98 96 100 118Z" fill="#2f7f5a"/><path d="M42 96 L60 108 L78 96" fill="none" stroke="#e8b84a" stroke-width="4" stroke-linecap="round"/><circle cx="60" cy="112" r="3" fill="#e8b84a"/>`;
  FIGURES.hugo = `<path d="M18 62 C8 24 36 6 60 6 C84 6 112 24 102 62 C96 44 84 34 60 34 C36 34 24 44 18 62Z" fill="#f1eee6"/>
      <ellipse cx="60" cy="62" rx="27" ry="30" fill="${PEAU}"/><path d="M36 70 C34 98 50 114 60 114 C70 114 86 98 84 70 C78 82 70 84 60 84 C50 84 42 82 36 70Z" fill="#f1eee6"/>
      <circle cx="50" cy="58" r="3.5" fill="${ENCRE}"/><circle cx="70" cy="58" r="3.5" fill="${ENCRE}"/><path d="M40 48 Q50 43 58 48 M62 48 Q70 43 80 48" fill="none" stroke="#d9d5ca" stroke-width="3" stroke-linecap="round"/>`;

  // Voltaire : perruque poudrée à boucles, visage fin.
  FIGURES.voltaire = `<path d="M16 76 C2 32 30 6 60 6 C90 6 118 32 104 76 C98 52 86 38 60 38 C34 38 22 52 16 76Z" fill="#f4f0e8"/><circle cx="16" cy="84" r="11" fill="#f4f0e8"/><circle cx="104" cy="84" r="11" fill="#f4f0e8"/>
      <ellipse cx="60" cy="64" rx="23" ry="30" fill="${PEAU}"/><circle cx="51" cy="62" r="3" fill="${ENCRE}"/><circle cx="69" cy="62" r="3" fill="${ENCRE}"/><path d="M44 52 Q51 48 57 52 M63 52 Q69 48 76 52" fill="none" stroke="#9a8f80" stroke-width="2.5" stroke-linecap="round"/>
      <path d="M50 78 Q60 86 72 76" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/><path d="M40 98 L60 112 L80 98 L72 94 L60 102 L48 94Z" fill="#fff"/>`;
  FIGURES.touriste = `<ellipse cx="60" cy="40" rx="54" ry="14" fill="#f2c14e"/><path d="M30 40 C30 14 90 14 90 40Z" fill="#f2c14e"/><rect x="30" y="32" width="60" height="9" fill="#e0564a"/>
      <ellipse cx="60" cy="72" rx="26" ry="30" fill="${PEAU}"/><rect x="38" y="62" width="19" height="12" rx="4" fill="#1d1b19"/><rect x="63" y="62" width="19" height="12" rx="4" fill="#1d1b19"/><rect x="56" y="65" width="8" height="3" fill="#1d1b19"/>
      <path d="M50 88 Q60 96 70 88" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/><path d="M30 118 C34 102 48 100 60 104 C72 100 86 102 90 118Z" fill="#ff7a5c"/>`;
  FIGURES.marin = `<path d="M26 52 C26 14 94 14 94 52Z" fill="#1f3a6e"/><rect x="22" y="48" width="76" height="12" rx="5" fill="#fff6e8"/><circle cx="60" cy="30" r="5" fill="#e8b84a"/>
      <ellipse cx="60" cy="76" rx="25" ry="28" fill="${PEAU}"/><circle cx="50" cy="72" r="3.5" fill="${ENCRE}"/><circle cx="70" cy="72" r="3.5" fill="${ENCRE}"/><path d="M50 88 Q60 96 70 88" fill="none" stroke="${ENCRE}" stroke-width="3" stroke-linecap="round"/>
      <path d="M26 118 C30 102 46 100 60 106 C74 100 90 102 94 118Z" fill="#fff6e8"/><path d="M34 110 h52 M30 116 h60" stroke="#1f3a6e" stroke-width="4"/>`;
  FIGURES.robinson = `<path d="M60 4 L70 34 L100 20 L84 46 L110 52 L80 62 L40 62 L10 52 L36 46 L20 20 L50 34Z" fill="#3fbf6e"/><path d="M60 8 V50" stroke="#2e9e5b" stroke-width="4"/>
      <ellipse cx="60" cy="70" rx="26" ry="28" fill="${PEAU}"/><path d="M34 74 C32 104 48 116 60 116 C72 116 88 104 86 74 C80 88 72 92 60 92 C48 92 40 88 34 74Z" fill="#6b4a32"/>
      <circle cx="50" cy="66" r="3.5" fill="${ENCRE}"/><circle cx="70" cy="66" r="3.5" fill="${ENCRE}"/><path d="M52 80 Q60 85 68 80" fill="none" stroke="#e9ab82" stroke-width="3" stroke-linecap="round"/>`;
  const figure = (nom) => `<svg viewBox="0 0 120 120" width="120" height="120">${FIGURES[nom] || ''}</svg>`;

  // La taille des cases s'adapte à la grille : toute la largeur utile (960 px) et la hauteur d'une zone de 770 px (y 490 à 1260), au plus 130 px de pas.
  const ZONE = { largeur: 960, haut: 490, hauteur: 770, vide: 8 };
  const ZONE_PROG = { largeur: 960, haut: 640, hauteur: 740, vide: 8 };
  // Zone sûre TikTok (barre de recherche en haut, icônes à droite, et recadrage latéral d'environ 50 px sur les téléphones étroits, vu sur une capture du 26 nov.) : largeur 820, centrée sur x = 490 (de 80 à 900).
  const SUR = { largeur: 820, cx: 490 };
  function dims(g, prog, sur) {
    // Une seule ligne (jeu d'un seul mot horizontal) : presque toute la largeur, cases plus serrées, pour les mots longs.
    const Z = prog ? (g.lignes === 1 ? Object.assign({}, ZONE_PROG, { largeur: sur ? SUR.largeur : 1040, vide: 6 }) : (sur ? Object.assign({}, ZONE_PROG, { largeur: SUR.largeur }) : ZONE_PROG)) : ZONE;
    const pas = Math.max(40, Math.floor(Math.min(Z.largeur / Math.max(1, g.colonnes), Z.hauteur / Math.max(1, g.lignes), 130)));
    const w = g.colonnes * pas - Z.vide, h = g.lignes * pas - Z.vide;
    return { pas, caseTaille: pas - Z.vide, gx: Math.round(((sur ? 2 * SUR.cx : 1080) - w) / 2), gy: Math.round(Z.haut + (Z.hauteur - h) / 2), w, h };
  }
  // Un nom en deux mots (ex. MICHAEL KLAXON, écrit d'un seul tenant dans l'épisode) : les cases à partir de la n-ième passent
  // sur une deuxième ligne, centrée sous la première. L'ordre des cases (et donc des indices) ne change pas.
  function couper(g, n) {
    if (!n || g.lignes !== 1 || n >= g.cases.length) return g;
    const L1 = n, L2 = g.cases.length - n, col = Math.max(L1, L2);
    g.cases.forEach((x, i) => { if (i < n) x.c = i + (col - L1) / 2; else { x.l = 1; x.c = i - n + (col - L2) / 2; } });
    return Object.assign(g, { lignes: 2, colonnes: col });
  }
  // Les couleurs de papier des mots, dans l'ordre de révélation (palette « coucher »).
  const COULEURS = ['#ff9a5c', '#ffd45c', '#4fd1c5', '#c46bff', '#ff5d7a', '#7fb2ff'];
  // L'horaire d'un mot révélé : une lettre nouvelle toutes les 0,22 s, posée 0,5 s après le départ de son étincelle, la première après la voix.
  // Le même calcul sert à l'image et au son. nouvelles : le nombre de cases du mot pas encore révélées par un mot précédent.
  const LETTRE = { ecart: 0.22, vol: 0.5, apresVoix: 0.5 };
  // La première lettre ne se pose jamais avant que la voix ait fini de dire la réponse (fMot : fin de la phrase de réponse, + 0,5 s : même un son en retard de 0,3 s sur l'image arrive avant).
  // `rythme` (facultatif, { q, t0 }) : les lettres tombent sur la grille de la musique (q = double croche, t0 = début de l'étage dans la vidéo),
  // espacées d'une croche : l'image et le son restent synchrones et chaque lettre peut jouer une note.
  function horaires(tr, nouvelles, fMot, rythme) {
    let premiere = Math.max(tr + LETTRE.vol, (fMot || 0) + LETTRE.apresVoix), ecart = LETTRE.ecart;
    if (rythme) { premiere = Math.ceil((premiere + rythme.t0) / rythme.q - 1e-6) * rythme.q - rythme.t0; ecart = 2 * rythme.q; }
    const pose = Array.from({ length: nouvelles }, (_, j) => premiere + j * ecart);
    return { pose, depart: premiere - LETTRE.vol, fin: nouvelles ? pose[nouvelles - 1] : premiere };
  }
  // Les cases nouvelles de chaque mot, dans l'ordre de lecture.
  function nouvelles(g, n) {
    const vus = new Set();
    return Array.from({ length: n }, (_, k) => {
      const cells = g.cases.filter((x) => x.mots.includes(k) && !x.mots.some((j) => j < k));
      cells.forEach((x) => vus.add(x)); return cells;
    });
  }
  // Un morceau de papier découpé à la main : des sommets légèrement décalés (± 2,5 px), toujours les mêmes pour un numéro donné.
  const hachage = (k, s) => { const x = Math.sin(k * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); };
  function papier(k, w, h) {
    const d = (s) => ((hachage(k, s) - 0.5) * 5).toFixed(1);
    const pts = [[0, 0], [w / 2, 0], [w, 0], [w, h / 2], [w, h], [w / 2, h], [0, h], [0, h / 2]].map(([x, y], i) => `${(x + (x === 0 ? Math.abs(d(i)) * 1 : x === w ? -Math.abs(d(i)) : +d(i))).toFixed(1)}px ${(y + (y === 0 ? Math.abs(d(i + 9)) : y === h ? -Math.abs(d(i + 9)) : +d(i + 9))).toFixed(1)}px`);
    return `polygon(${pts.join(',')})`;
  }

  function css(c, P) {
    return `
.jeu .fond-papier { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }
.jeu .fond-papier path { filter: drop-shadow(0 -9px 0 #0000004d); }
.jeu .jeu-titre { position: absolute; left: 250px; top: 305px; width: 780px; margin: 0; font: 800 58px/1.04 '${P.titre}'; letter-spacing: -.025em; color: var(--titre, ${c.texte}); text-shadow: 3px 4px 0 #00000055; }
.jeu .jeu-titre em { font-style: italic; font-family: '${P.fort}'; font-weight: 400; color: #ffd45c; }
.jeu .jeu-titre.fixe { left: 60px; top: 226px; width: 960px; font-size: 54px; white-space: nowrap; }
.jeu .grille { position: absolute; }
.jeu .case { position: absolute; width: var(--case); height: var(--case); filter: drop-shadow(5px 6px 0 #00000066); }
.jeu .pap { position: absolute; inset: 0; background: #fff6e8; overflow: hidden; }
.jeu .case i { position: absolute; inset: 0; opacity: 0; }
.jeu .case u { position: absolute; left: 50%; top: 50%; width: calc(var(--case) * .85); height: calc(var(--case) * .85); margin: calc(var(--case) * -.425) 0 0 calc(var(--case) * -.425); border-radius: 50%; border: 4px solid #ffd45c; box-sizing: border-box; opacity: 0; }
.jeu .case s { position: absolute; inset: 0; box-shadow: inset 0 0 20px 6px var(--wc); background: radial-gradient(circle, #ffffff00 40%, #ffffff66 100%); opacity: 0; }
.jeu .case b { position: absolute; left: 6px; top: 2px; font: 800 calc(var(--case) * .27) '${P.titre}'; color: #2a1a14; opacity: .8; transform-origin: 0 0; }
.jeu .mel { position: absolute; left: 0; top: 0; }
.jeu .mel-l { position: absolute; width: var(--case); height: var(--case); display: grid; place-items: center; font: 800 calc(var(--case) * .68) '${P.titre}'; color: #2a1a14; z-index: 5; pointer-events: none; }
.jeu .case em { position: absolute; inset: 0; display: grid; place-items: center; font: 800 calc(var(--case) * .68) '${P.titre}'; font-style: normal; color: #2a1a14; }
.jeu .halo { position: absolute; width: var(--case); height: var(--case); box-shadow: 0 0 28px 12px var(--wc); border-radius: 12px; opacity: 0; }
.jeu .bandeau { position: absolute; left: 250px; top: 300px; width: 770px; height: 172px; filter: drop-shadow(7px 8px 0 #00000066); }
.jeu .bandeau .pap { background: #fff6e8; }
.jeu .scotch { position: absolute; width: 130px; height: 38px; background: repeating-linear-gradient(45deg, #ffd45ce6 0 11px, #ff9a5ce6 11px 22px); opacity: .92; }
.jeu .scotch.s1 { left: 214px; top: 300px; transform: rotate(-6deg); }
.jeu .scotch.s2 { left: 910px; top: 440px; transform: rotate(5deg); }
.jeu .indices p small { position: absolute; left: 150px; top: 12px; font: 800 21px '${P.titre}'; letter-spacing: .08em; text-transform: uppercase; color: #d1603d; }
.jeu .indices p.i-intro, .jeu .indices p.i-fin { font-size: 38px; }
.jeu .indices p { position: absolute; inset: 0; margin: 0; display: flex; align-items: center; padding: 0 135px 0 40px; font: 800 46px/1.06 '${P.titre}'; letter-spacing: -.02em; color: #2a1a14; }
.jeu .minuteur { position: absolute; left: 920px; top: 344px; width: 84px; height: 84px; }
.jeu .minuteur svg { position: absolute; inset: 0; transform: rotate(-90deg); }
.jeu .minuteur circle { fill: none; stroke-width: 7; }
.jeu .m-fond { stroke: #2a1a1422; }
.jeu .m-doux { stroke: #2a1a1488; stroke-linecap: round; }
.jeu .m-vif { stroke: #ff5d7a; stroke-linecap: round; }
.jeu .m-nb { position: absolute; inset: 0; display: grid; place-items: center; }
.jeu .m-nb span { grid-area: 1 / 1; font: 800 36px '${P.titre}'; color: #2a1a14; font-variant-numeric: tabular-nums; }
.jeu .bandeau.prog { left: 60px; top: 270px; width: 960px; height: 330px; filter: none; }
.jeu .bandeau.prog .indices p { padding: 34px 135px 0 34px; color: #fff; text-shadow: 0 4px 18px #0008; }
.jeu .bandeau.prog .indices p.i-intro, .jeu .bandeau.prog .indices p.i-fin { font-size: 46px; padding-top: 0; }
.jeu .bandeau.prog .indices p small { left: 6px; top: 0; color: #d9b8ff; }
.jeu .barre.prog { display: none; }
.jeu .hype { position: absolute; inset: -80px; pointer-events: none; z-index: 60; }
.jeu .hype .h-fond { position: absolute; inset: 0; background: radial-gradient(circle at 50% 45%, #1a0b2ecc 0%, #05030aee 100%); }
.jeu .hype .hw { position: absolute; left: 80px; width: 1080px; text-align: center; font-family: '${P.titre}'; font-weight: 900; line-height: 1; letter-spacing: -.02em; color: #fff; text-shadow: 0 6px 24px #000a; display: flex; align-items: center; justify-content: center; gap: 24px; }
.jeu .hype .hw.like { text-shadow: 0 0 46px #ff4fa3, 0 9px 0 #c21866; }
.jeu .hype .hw.sub { font-weight: 800; color: #ffe9f4; }
.jeu .hype .hw.feu { background: linear-gradient(#ffe27a 0%, #ff7a2e 55%, #e8281c 100%); -webkit-background-clip: text; background-clip: text; color: transparent; filter: drop-shadow(0 0 28px #ff7a2e); }
.jeu .hype .hw.stamp { color: #ffd45c; text-shadow: 0 8px 0 #8a5a00, 0 0 40px #ffb43c; }
.jeu .accroche { position: absolute; left: 60px; top: 260px; width: 960px; height: 380px; pointer-events: none; }
.jeu .accroche p { position: absolute; inset: 0; margin: 0; display: flex; align-items: center; justify-content: center; text-align: center; font: 800 128px/1.0 '${P.titre}'; letter-spacing: -.03em; color: #fff; text-shadow: 0 6px 28px #000b; }
.jeu .rar { position: absolute; inset: 0; background: radial-gradient(circle at 50% 42%, var(--rc) 0%, #0000 72%); opacity: 0; pointer-events: none; }
.jeu .rayons { position: absolute; left: -300px; top: 100px; width: 1680px; height: 1680px; border-radius: 50%; background: repeating-conic-gradient(from 0deg, #ffd45c00 0deg 10deg, #ffd45caa 10deg 20deg); -webkit-mask-image: radial-gradient(circle, #000 0%, #0000 62%); mask-image: radial-gradient(circle, #000 0%, #0000 62%); opacity: 0; pointer-events: none; }
.jeu .teaser { position: absolute; left: 60px; top: 270px; width: 960px; height: 330px; }
.jeu .teaser p { position: absolute; inset: 0; margin: 0; display: flex; align-items: center; padding: 34px 135px 0 6px; font: 800 72px/1.06 '${P.titre}'; letter-spacing: -.02em; color: #fff; text-shadow: 0 4px 18px #0008; }
.jeu .teaser .t-cases { position: absolute; left: 0; top: 400px; width: 960px; display: flex; justify-content: center; gap: 14px; }
.jeu .teaser i b { font: 800 90px '${P.titre}'; color: #2a1a14; opacity: 0; }
.jeu .teaser i { display: flex; align-items: center; justify-content: center; flex: 0 1 170px; aspect-ratio: 1; background: #fff6e8; border-radius: 12px; box-shadow: 6px 8px 0 #00000066, 0 0 36px #ffd45c88; }
.jeu .danse { position: absolute; left: 0; top: 1500px; width: 1080px; height: 420px; overflow: visible; z-index: 1; }
.jeu .grille, .jeu .bandeau, .jeu .minuteur, .jeu .teaser, .jeu .compte, .jeu .accroche { z-index: 2; }
.jeu .regle { position: absolute; left: 0; top: 178px; width: 1080px; display: flex; align-items: center; justify-content: center; gap: 16px; z-index: 2; color: #ffd45c; font: 900 68px/1 '${P.titre}'; letter-spacing: .06em; text-shadow: 0 4px 16px #0009; }
.jeu .regle svg { filter: drop-shadow(0 4px 10px #0009); }
.jeu .minuteur.cache { display: none; }
.jeu .presente { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 3; pointer-events: none; }
.jeu .presente svg { position: absolute; left: 0; top: 0; overflow: visible; }
.jeu.f3d .presente > svg:not(.eclats) { filter: drop-shadow(0 10px 18px #2a0a1fcc) drop-shadow(0 0 3px #2a0a1f99); }
.jeu .presente .verdict { position: absolute; left: 130px; top: 300px; width: 820px; box-sizing: border-box; padding: 30px 36px 34px; border-radius: 40px; background: linear-gradient(180deg, #6a38c8, #2b1470); border: 6px solid #ffd45c; text-align: center; color: #fff; font: 900 52px/1.25 '${P.titre}'; opacity: 0; transform-origin: 50% 0; text-shadow: 0 4px 10px #0008; }
.jeu .presente .verdict b { display: block; color: #ffd45c; font-size: 72px; line-height: 1.15; margin-bottom: 10px; }
.jeu .presente .verdict small { display: block; font-size: 46px; font-weight: 800; opacity: .95; }
.jeu .prefere { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 2; pointer-events: none; }
.jeu .pf-titre { position: absolute; left: 80px; width: 820px; top: 294px; margin: 0; text-align: center; font: 900 84px/1 '${P.titre}'; color: #fff; text-shadow: 0 0 30px #ff3b9a, 0 6px 0 #5a1160; }
.jeu .pf-carte { position: absolute; left: 80px; width: 820px; height: 470px; border-radius: 40px; overflow: hidden; border: 6px solid #fff; box-shadow: 0 14px 40px #0009; transform-origin: 50% 50%; background: #222; }
.jeu .pf-carte svg { position: absolute; left: 0; top: 0; }
.jeu .pf-lettre { position: absolute; left: 16px; top: 14px; width: 92px; height: 92px; border-radius: 50%; background: #ffd45c; color: #3a1060; font: 900 68px/92px '${P.titre}'; text-align: center; box-shadow: 0 6px 0 #b8860b; z-index: 3; }
.jeu .pf-legende { position: absolute; left: 0; right: 0; top: 0; margin: 0; padding: 14px 20px 22px 126px; background: linear-gradient(180deg, #1a0a40ee 70%, #1a0a4000); color: #fff; font: 900 40px/1.12 '${P.titre}'; text-align: left; }
.jeu .pf-legende .h { color: #ffd45c; }
.jeu .pf-fin { position: absolute; left: 500px; width: 380px; top: 858px; height: 96px; border-radius: 48px; background: #ffd45c; color: #3a1060; font: 900 64px/96px '${P.titre}'; text-align: center; box-shadow: 0 8px 0 #b8860b, 0 0 30px #ffd45c88; opacity: 0; }
.jeu .presente .cta { position: absolute; left: 420px; top: 1352px; font: 900 50px/1 '${P.titre}'; color: #ffd45c; text-shadow: 0 4px 14px #000b; white-space: nowrap; transform-origin: 0% 50%; }
.jeu .presente .cta.haut { left: auto; right: 190px; top: 1078px; font-size: 46px; transform-origin: 100% 50%; }
.jeu .qm { display: inline-block; transform-origin: 50% 70%; margin-right: .12em; }
.jeu.qcmode .grille, .jeu.qcmode .bandeau, .jeu.qcmode .chronog, .jeu.qcmode .minuteur, .jeu.qcmode .regle { display: none !important; }
.jeu .qcm { position: absolute; inset: 0; z-index: 2; pointer-events: none; }
.jeu .qcm .qq { position: absolute; inset: 0; }
.jeu .qcm .q-tete { position: absolute; left: 80px; top: 300px; width: 820px; text-align: center; color: #ffd45c; font: 900 44px/1 '${P.titre}'; letter-spacing: .03em; text-shadow: 0 4px 14px #000b; }
.jeu .qcm .q-tete.fort { top: 290px; font-size: 52px; white-space: nowrap; color: #ffffff; text-shadow: 0 0 22px #7fd8ff, 0 4px 0 #0a3a5a; }
.jeu .qcm .glacon { position: absolute; overflow: hidden; transform-origin: 50% 60%;
  background: linear-gradient(165deg, #f6fdfff7 0%, #d4f1fdf2 38%, #a7daf4f0 72%, #84c7ecf4 100%);
  border: 3px solid #ffffffe6; box-shadow: inset 0 7px 0 #ffffffcc, inset 0 -12px 20px #3d8fc066, inset 10px 0 18px #ffffff55, 0 14px 0 #0b3a5a59, 0 18px 30px #00141f66, 0 0 34px #b8ecff66; }
.jeu .qcm .glacon .reflet { position: absolute; left: -10%; top: -60%; width: 34%; height: 220%; transform: rotate(24deg); background: linear-gradient(90deg, #ffffff00, #ffffff8c, #ffffff00); }
.jeu .qcm .glacon::before { content: ''; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='860' height='240' viewBox='0 0 860 240'%3E%3Cg fill='none' stroke='%23ffffff' stroke-opacity='.55' stroke-width='2'%3E%3Cpath d='M640 0 L610 60 L650 95 L620 150'/%3E%3Cpath d='M610 60 L560 70'/%3E%3Cpath d='M40 240 L80 190 L60 160'/%3E%3Cpath d='M80 190 L130 200'/%3E%3C/g%3E%3C/svg%3E") no-repeat 0 0 / 100% 100%; }
.jeu .qcm .glacon::after { content: ''; position: absolute; inset: 7px; border-radius: inherit; border: 2px solid #ffffff55; border-bottom-color: #ffffff22; pointer-events: none; }
.jeu .qcm .q-carte { left: 80px; top: 372px; width: 820px; height: 240px; display: flex; align-items: center; justify-content: center; border-radius: 38px 46px 40px 50px; }
.jeu .qcm .q-carte p { position: relative; margin: 0; padding: 0 40px; text-align: center; font: 800 58px/1.1 '${P.titre}'; color: #0c2b45; letter-spacing: -.01em; text-shadow: 0 2px 0 #ffffff99; }
.jeu .qcm .q-rep { left: 80px; width: 820px; height: 104px; display: flex; align-items: center; gap: 26px; border-radius: 28px 34px 30px 36px; --vert: 0; }
.jeu .qcm .q-rep::before { content: ''; position: absolute; inset: 0; border-radius: inherit; background: linear-gradient(165deg, #b9ffd2, #3ddc84 60%, #1fae5e); opacity: var(--vert); }
.jeu .qcm .q-rep b { position: relative; margin-left: 18px; width: 72px; height: 72px; border-radius: 50%; display: grid; place-items: center; background: radial-gradient(circle at 35% 30%, #7fd0ff, #1c6fd1 70%); color: #fff; font: 900 44px/1 '${P.titre}'; box-shadow: inset 0 -5px 0 #0003, 0 0 0 3px #ffffffaa; }
.jeu .qcm .q-rep span { position: relative; font: 800 52px/1 '${P.titre}'; color: #0c2b45; }
.jeu .qcm .q-mystere { position: absolute; left: 640px; top: 660px; width: 240px; height: 300px; display: grid; place-items: center; font: 900 300px/1 '${P.titre}'; color: #ffd45c; text-shadow: 0 0 40px #ffb43c, 0 10px 0 #8a5a00; }
.jeu .qcm .q-prof { left: 430px; top: 1350px; width: 440px; height: 104px; border-radius: 30px; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.jeu .qcm .q-prof small { position: relative; font: 900 22px/1 '${P.titre}'; letter-spacing: .14em; color: #2d6f99; }
.jeu .qcm .q-prof b { position: relative; margin-top: 6px; font: 900 54px/1 '${P.titre}'; color: #0c2b45; font-variant-numeric: tabular-nums; }
.jeu .qcm .q-partage { position: absolute; z-index: 4; left: 400px; top: 1345px; width: 500px; text-align: center; font: 900 40px/1.12 '${P.titre}'; color: #ffffff; text-shadow: 0 0 18px #7fd8ff, 0 4px 0 #0a3a5a; }
.jeu .qcm .q-barre { position: absolute; left: 80px; top: 1018px; width: 820px; height: 22px; border-radius: 11px; background: #ffffff40; overflow: hidden; box-shadow: 0 0 0 2px #ffffff55; }
.jeu .qcm .q-barre i { display: block; width: 100%; height: 100%; background: #bff3ff; border-radius: 11px; }
/* QCM simple (décompte de 5 s, question suivante visible en petit) */
.jeu .qcm.simple .q-carte { height: 200px; }
.jeu .qcm.simple .q-carte p { font-size: 54px; }
.jeu .qcm.simple .q-rep { height: 88px; border-radius: 26px 30px 28px 32px; gap: 22px; }
.jeu .qcm.simple .q-rep b { width: 62px; height: 62px; font-size: 38px; }
.jeu .qcm.simple .q-rep span { font-size: 46px; }
.jeu .qcm.simple .q-mystere { top: 585px; }
.jeu .qcm.simple .q-prof { left: 170px; top: 1392px; width: 600px; height: 74px; flex-direction: row; gap: 20px; }
.jeu .qcm.simple .q-prof b { margin-top: 0; font-size: 46px; }
.jeu .qcm.simple .q-partage { left: 80px; top: 930px; width: 820px; font-size: 58px; }
.jeu .qcm .q-compte { position: absolute; left: 435px; top: 905px; width: 110px; height: 110px; display: grid; place-items: center; }
.jeu .qcm .q-compte svg { position: absolute; inset: 0; transform: rotate(-90deg); }
.jeu .qcm .q-compte .qc-fond { fill: #0a2a4488; stroke: #ffffff55; stroke-width: 9; }
.jeu .qcm .q-compte .qc-arc { fill: none; stroke-width: 9; stroke-linecap: round; }
.jeu .qcm .q-compte span { position: relative; font: 900 64px/1 '${P.titre}'; color: #fff; text-shadow: 0 3px 0 #0a3a5a; }
.jeu .qcm .q-suite { position: absolute; left: 80px; top: 1030px; width: 820px; text-align: center; font: 900 28px/1 '${P.titre}'; letter-spacing: .18em; color: #ffffffd9; text-shadow: 0 3px 10px #00141f99; }
.jeu .voile-ui { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 0; pointer-events: none; background: linear-gradient(180deg, rgba(28,10,66,.62) 0%, rgba(28,10,66,.34) 20%, rgba(28,10,66,.08) 42%, rgba(0,0,0,0) 56%, rgba(20,6,50,.22) 78%, rgba(20,6,50,.5) 100%); }
.jeu .fond-3d { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 0; }
.jeu.f3d .fond-papier, .jeu.f3d .danse { display: none; }
.jeu .fond-anime { position: absolute; left: 0; top: 0; z-index: 0; pointer-events: none; }
.jeu .presente .voile { position: absolute; inset: 0; background: radial-gradient(circle at 50% 52%, #1a0806d9 0%, #0a0302f5 100%); opacity: 0; }
.jeu .presente .accroche-h { position: absolute; left: 80px; top: 310px; width: 820px; text-align: center; opacity: 0; transform-origin: 50% 50%; }
.jeu .presente .accroche-h p { margin: 0; font: 900 230px/0.95 '${P.titre}'; color: #fff; letter-spacing: -.02em; text-shadow: 0 0 40px #ff3b3b, 0 12px 0 #8a1010; }
.jeu .presente .accroche-h small { display: block; margin-top: 18px; font: 900 92px/1 '${P.titre}'; color: #ffd45c; text-shadow: 0 6px 0 #0009; }
.jeu .presente .eclats { position: absolute; left: 0; top: 0; overflow: visible; }
.jeu .presente .flash { position: absolute; inset: 0; background: #fff; opacity: 0; }
.jeu .presente .bulle { position: absolute; left: 400px; top: 1150px; width: 490px; min-height: 170px; display: flex; align-items: center; padding: 22px 28px; box-sizing: border-box; background: #fff6e8; border-radius: 34px; box-shadow: 6px 8px 0 #00000066; transform-origin: 0% 70%; }
.jeu .presente .bulle::before { content: ''; position: absolute; left: -30px; top: 92px; border: 22px solid transparent; border-right: 34px solid #fff6e8; border-left: 0; }
.jeu .presente .bulle p { margin: 0; font: 800 54px/1.05 '${P.titre}'; color: #2a1a14; letter-spacing: -.02em; }
.jeu .intro-jeu { position: absolute; left: 0; top: 0; width: 1080px; height: 1440px; overflow: hidden; z-index: 5; pointer-events: none; }
.jeu .intro-jeu svg { position: absolute; left: 0; top: 0; }
.jeu .intro-jeu p { position: absolute; inset: 0; margin: 0; display: flex; align-items: center; justify-content: center; text-align: center; padding: 0 60px; font: 900 170px/0.98 '${P.titre}'; letter-spacing: -.02em; color: #fff; text-shadow: 0 0 50px #ffd45c, 0 10px 0 #0007; }
.jeu .chronog { position: absolute; left: 430px; top: 660px; width: 220px; height: 220px; z-index: 2; pointer-events: none; transform-origin: 50% 50%; }
.jeu .chronog svg { position: absolute; inset: 0; transform: rotate(-90deg); }
.jeu .chronog circle { fill: none; stroke-width: 16; }
.jeu .chronog .cg-fond { stroke: #ffffff2e; fill: #00000040; }
.jeu .chronog .cg-arc { stroke: #ffd45c; stroke-linecap: round; filter: drop-shadow(0 0 10px #ffd45c); }
.jeu .chronog span { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font: 900 110px/1 '${P.titre}'; color: #fff; text-shadow: 0 6px 0 #0007; opacity: 0; font-variant-numeric: tabular-nums; }
.jeu .chronog span.fin { color: #ff5a3c; }
.jeu.sur .regle { top: 300px; left: 80px; width: 820px; font-size: 44px !important; letter-spacing: .02em; gap: 10px; white-space: nowrap; }
.jeu.sur .bandeau.prog { left: 80px; top: 370px; width: 820px; }
.jeu.sur .bandeau.prog .indices p { padding-right: 20px; }
/* Verre dépoli derrière l'indice (zone sûre) : le texte reste lisible sur les décors chargés (neige, 3D) */
.jeu.sur .bandeau.prog::before { content: ''; position: absolute; left: 0; top: -2px; width: 820px; height: var(--ind-h, 330px); border-radius: 34px; background: linear-gradient(180deg, rgba(34,16,92,.52), rgba(34,16,92,.34)); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); box-shadow: inset 0 0 0 2px rgba(255,255,255,.18), 0 10px 28px rgba(8,4,40,.28); }
.jeu.sur .chronog { left: 360px; top: 700px; }
.jeu.sur .intro-jeu p { padding: 0 180px 0 60px; font-size: 150px; }
.jeu .compte { position: absolute; left: 0; top: 620px; width: 1080px; height: 220px; pointer-events: none; }
.jeu .compte span { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font: 900 190px/1 '${P.titre}'; color: #fff; text-shadow: 0 0 46px #ffd45c, 0 10px 0 #0007; opacity: 0; }
.jeu .compte span.fin { color: #ff5a3c; text-shadow: 0 0 50px #ff5a3c, 0 10px 0 #0007; }
.jeu .minuteur.prog { top: 300px; }
.jeu .minuteur.prog .m-fond { stroke: #ffffff33; }
.jeu .tampon.prog { left: 720px; top: 580px; background: #1a0b2e; }
.jeu .tampon { position: absolute; left: 740px; top: 436px; padding: 6px 20px 8px; border: 5px solid #d62e4f; border-radius: 12px; color: #d62e4f; font: 800 34px '${P.titre}'; letter-spacing: .08em; background: #fff6e8; opacity: 0; transform-origin: 50% 50%; }
.jeu .barre { position: absolute; left: 60px; top: 1448px; width: 960px; height: 150px; }
.jeu .strip { position: absolute; left: -22px; top: -16px; width: 1004px; height: 156px; filter: drop-shadow(6px 7px 0 #00000066); }
.jeu .strip .pap { background: #fff6e8; }
.jeu .rail { position: absolute; left: 60px; right: 60px; top: 40px; height: 14px; border-radius: 7px; background: #2a1a1426; overflow: hidden; }
.jeu .rail i { display: block; width: 100%; height: 100%; background: linear-gradient(90deg, #ff9a5c, #ffd45c, #ff5d7a); transform-origin: 0 50%; transform: scaleX(0); }
.jeu .palier { position: absolute; top: 0; width: 160px; margin-left: -80px; text-align: center; }
.jeu .palier svg { display: block; margin: 0 auto; width: 84px; height: 84px; filter: drop-shadow(4px 5px 0 #00000066); }
.jeu .palier p { margin: 2px 0 0; font: 800 26px '${P.titre}'; color: #2a1a14; }
.jeu .etincelle { position: absolute; width: 18px; height: 18px; border-radius: 50%; background: radial-gradient(circle, #fff 0 25%, #ffd45c 55%, #ff9a5c00 100%); box-shadow: 0 0 20px 7px #ffb03b99; pointer-events: none; z-index: 5; }`;
  }

  return { construire, couper, figure, css, dims, horaires, nouvelles, papier, COULEURS, LETTRE, FIGURES };
});
