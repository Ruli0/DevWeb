#!/usr/bin/env node
// Scènes de dialogue (champ / contre-champ) : deux personnages 2D qui discutent, sous-titres jaunes, vidéo 1080×1920.
//   node scripts/dialogue.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
// Voix (facultatif) : videos/dialogues/<id>/l1.wav … lN.wav (une par réplique) ; sinon durées estimées et vidéo muette.
// Rendu déterministe : l'image à l'instant t ne dépend que de t. Zone sûre TikTok : rien au-dessus de y 290 ni sous y 1480, x 80 → 900.
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), ID = spec.id;
const APERCU = process.argv.includes('--apercu'), FPS = 30;
const DIR = path.join(path.dirname(process.argv[2]), ID); fs.mkdirSync(DIR, { recursive: true });

// --- minutage ---
const lignes = spec.lignes; let t = 0.25;
lignes.forEach((l, i) => {
  const w = path.join(DIR, `l${i + 1}.wav`); l.wav = fs.existsSync(w) ? w : null;
  l.d = l.wav ? parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', w]).toString())
                : Math.max(1.1, l.texte.length * 0.062 + 0.3);
  l.t0 = +t.toFixed(3); t += l.d + (l.pause != null ? l.pause : spec.pause != null ? spec.pause : 0.28);
});
const TOTAL = +(t + 0.6).toFixed(2);

// --- personnages (SVG, repère 1080×1920, tête centrée en x 540) ---
const E = { // émotion → sourcils (y, angle intérieur), coin de bouche (−1 triste … +1 sourire), yeux (ouverture)
  neutre: { by: 0, ba: 0, bouche: 0.1, yeux: 1 }, sourire: { by: -6, ba: -4, bouche: 1, yeux: 0.9 },
  doute: { by: -14, ba: 12, bouche: -0.3, yeux: 0.8 }, gene: { by: -16, ba: -14, bouche: -0.6, yeux: 1 },
  surpris: { by: -26, ba: -6, bouche: 0.3, yeux: 1.25 } };

const TYPES = {
  recruteur: { id: 'r', peau: ['#f0c7a0', '#d9a47c', '#a9724f'], ch: '#17151a', chl: '#4a4852', barbe: false, iris: '#4f6f8f',
    tissu: ['#4a4c5a', '#2b2c36', '#14151b'], doublure: '#3d3f4c', rayures: true },
  candidat: { id: 'c', peau: ['#f6d2b0', '#e2ab82', '#b47a55'], ch: '#5a3219', chl: '#9a6b3c', barbe: true, iris: '#5a7a3a',
    tissu: ['#8a5a36', '#5d3a20', '#2f1c0f'], doublure: '#6d4527', rayures: false } };
function perso(type) {
  const P = TYPES[type], k = P.id, rec = type === 'recruteur';
  const [pl, pm, pd] = P.peau, [tl, tm, td] = P.tissu;
  const defs = `<defs>
   <radialGradient id="pe${k}" cx=".42" cy=".38" r=".75"><stop offset="0" stop-color="${pl}"/><stop offset=".55" stop-color="${pm}"/><stop offset="1" stop-color="${pd}"/></radialGradient>
   <linearGradient id="ti${k}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="${tl}"/><stop offset=".5" stop-color="${tm}"/><stop offset="1" stop-color="${td}"/></linearGradient>
   <linearGradient id="ro${k}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${tl}" stop-opacity=".8"/><stop offset="1" stop-color="${td}" stop-opacity=".0"/></linearGradient>
   <radialGradient id="ir${k}" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".4" stop-color="${P.iris}"/><stop offset="1" stop-color="#101820"/></radialGradient>
   <pattern id="ra${k}" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M10 0 V30" stroke="#ffffff" stroke-opacity=".13" stroke-width="2"/></pattern>
   <pattern id="po${k}" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r="2.6" fill="#e8b0a0" fill-opacity=".55"/><circle cx="18" cy="18" r="2.6" fill="#e8b0a0" fill-opacity=".55"/></pattern>
   <pattern id="ba${k}" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#2a1a10" fill-opacity=".65"/><circle cx="6.5" cy="6" r="1.1" fill="#2a1a10" fill-opacity=".65"/></pattern>
   <filter id="fl${k}"><feGaussianBlur stdDeviation="9"/></filter><filter id="fl2${k}"><feGaussianBlur stdDeviation="4"/></filter>
  </defs>`;
  const peau = (x) => `fill="url(#pe${k})"`;
  // bras : gros traits arrondis (manches) qui convergent vers les mains jointes
  const bras = (sx) => { const m = sx < 0 ? -1 : 1, X = (x) => 540 + m * (x - 540);
    return `<path d="M${X(130)} 1080 C${X(90)} 1290 ${X(250)} 1405 ${X(470)} 1400" fill="none" stroke="${td}" stroke-width="215" stroke-linecap="round"/>
    <path d="M${X(130)} 1080 C${X(90)} 1290 ${X(250)} 1405 ${X(470)} 1400" fill="none" stroke="url(#ti${k})" stroke-width="205" stroke-linecap="round"/>
    <path d="M${X(95)} 1100 C${X(70)} 1270 ${X(230)} 1360 ${X(440)} 1352" fill="none" stroke="#fff" stroke-opacity=".10" stroke-width="40" stroke-linecap="round"/>
    <path d="M${X(250)} 1260 q${m * 40} 70 ${m * 140} 100" fill="none" stroke="#000" stroke-opacity=".28" stroke-width="6" stroke-linecap="round"/>`; };
  const veste = `<path d="M-70 1500 C-60 1150 70 1010 250 972 C340 952 395 935 440 900 L640 900 C685 935 740 952 830 972 C1010 1010 1140 1150 1150 1500 Z" fill="url(#ti${k})"/>
    ${P.rayures ? `<path d="M-70 1500 C-60 1150 70 1010 250 972 C340 952 395 935 440 900 L640 900 C685 935 740 952 830 972 C1010 1010 1140 1150 1150 1500 Z" fill="url(#ra${k})"/>` : ''}
    <path d="M60 1040 C150 990 230 975 330 965" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="14" stroke-linecap="round"/>
    <path d="M1020 1040 C930 990 850 975 750 965" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="14" stroke-linecap="round"/>`;
  const cou = `<path d="M452 740 L628 740 L668 905 C610 945 470 945 412 905 Z" fill="url(#pe${k})"/>
    <path d="M470 790 C480 850 500 890 520 925 M610 790 C600 850 580 890 560 925" stroke="${pd}" stroke-opacity=".45" stroke-width="9" fill="none" stroke-linecap="round"/>
    <path d="M425 905 C470 945 610 945 655 905 L655 935 C600 972 480 972 425 935 Z" fill="#000" fill-opacity=".22"/>`;
  const haut = rec ? `
    <path d="M440 895 L540 1140 L395 1280 L318 1010 Z" fill="#f2f4f8"/><path d="M640 895 L540 1140 L685 1280 L762 1010 Z" fill="#f2f4f8" opacity="0"/>
    <path d="M442 895 L540 1140 L640 895 L612 880 L540 940 L468 880 Z" fill="#9fb4d6"/>
    <path d="M442 893 L474 880 L548 962 L520 990 Z" fill="#dfe7f3"/><path d="M638 893 L606 880 L532 962 L560 990 Z" fill="#c8d4e8"/>
    <path d="M442 893 L548 1145 L400 1285 L322 1015 C350 985 400 940 442 893 Z" fill="${P.doublure}"/>
    <path d="M638 893 L532 1145 L680 1285 L758 1015 C730 985 680 940 638 893 Z" fill="${P.doublure}"/>
    <path d="M442 893 L548 1145 L400 1285 M638 893 L532 1145 L680 1285" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="3" stroke-dasharray="9 7"/>
    <path d="M442 893 L548 1145 L400 1285 L322 1015 C350 985 400 940 442 893 Z" fill="url(#ra${k})"/><path d="M638 893 L532 1145 L680 1285 L758 1015 C730 985 680 940 638 893 Z" fill="url(#ra${k})"/>
    <path d="M498 930 L582 930 L574 980 L540 992 L506 980 Z" fill="#7a1418"/><path d="M515 980 L565 980 L596 1235 L540 1275 L484 1235 Z" fill="#9a1c22"/>
    <path d="M515 980 L565 980 L596 1235 L540 1275 L484 1235 Z" fill="url(#po${k})"/>
    <path d="M515 980 L540 1275 L484 1235 Z" fill="#000" fill-opacity=".25"/><path d="M498 930 L540 992 L506 980 Z" fill="#fff" fill-opacity=".12"/>
    <circle cx="540" cy="1160" r="0" /><rect x="402" y="1120" width="44" height="12" rx="3" fill="#d9dde6" opacity=".9" transform="rotate(8 424 1126)"/>`
  : `
    <path d="M430 895 C455 975 625 975 650 895 L700 1010 C650 1100 430 1100 380 1010 Z" fill="#17171c"/>
    <path d="M430 895 C455 975 625 975 650 895 C640 960 440 960 430 895 Z" fill="#000" fill-opacity=".4"/>
    <path d="M330 1030 C400 1120 500 1160 540 1150 C580 1160 680 1120 750 1030 L740 1290 C650 1330 430 1330 340 1290 Z" fill="#1d1d24"/>
    <path d="M360 1080 C420 1160 510 1170 538 1130 M720 1080 C660 1160 570 1170 542 1130 M540 1130 V1290" stroke="#000" stroke-opacity=".55" stroke-width="7" fill="none"/>
    <path d="M385 1060 C440 1115 500 1120 535 1100 M695 1060 C640 1115 580 1120 545 1100" stroke="#fff" stroke-opacity=".1" stroke-width="9" fill="none"/>
    <path d="M436 960 C470 1090 610 1090 644 960" fill="none" stroke="#e6c35a" stroke-width="5"/><path d="M500 1075 l40 28 l40 -28" fill="none" stroke="#e6c35a" stroke-width="5"/><circle cx="540" cy="1112" r="13" fill="#e6c35a"/><circle cx="540" cy="1112" r="6" fill="#8a6a1a"/>
    <path d="M442 893 L330 1030 L318 1180 L400 1290 L470 1100 Z" fill="${P.doublure}"/><path d="M638 893 L750 1030 L762 1180 L680 1290 L610 1100 Z" fill="${P.doublure}"/>
    <path d="M442 893 L330 1030 L318 1180 M638 893 L750 1030 L762 1180" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="5"/>`;
  const mains = `<path d="M420 1400 C420 1340 650 1340 660 1400 C660 1455 420 1455 420 1400 Z" fill="url(#pe${k})"/>
    <path d="M450 1378 C500 1362 585 1362 632 1378" stroke="${pd}" stroke-width="5" fill="none" stroke-linecap="round"/>
    <path d="M436 1400 h24 M470 1392 h24 M504 1388 h24 M538 1388 h24 M572 1392 h24 M606 1398 h24" stroke="${pd}" stroke-width="5" stroke-linecap="round" opacity=".9"/>
    <rect x="394" y="1362" width="46" height="62" rx="14" fill="${rec ? '#f2f4f8' : '#1d1d24'}" transform="rotate(-8 417 1393)"/><rect x="640" y="1362" width="46" height="62" rx="14" fill="${rec ? '#f2f4f8' : '#1d1d24'}" transform="rotate(8 663 1393)"/>
    <circle cx="417" cy="1398" r="29" fill="#bcc3cf"/><circle cx="417" cy="1398" r="23" fill="#e9eef5"/><circle cx="417" cy="1398" r="19" fill="${rec ? '#1d2a44' : '#222'}"/><path d="M417 1398 V1384 M417 1398 L427 1402" stroke="#e9eef5" stroke-width="3" stroke-linecap="round"/><circle cx="417" cy="1398" r="29" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="3"/>`;
  const oreille = (x, m) => `<path d="M${x} 590 C${x + m * 38} 585 ${x + m * 42} 690 ${x + m * 5} 705 C${x - m * 4} 690 ${x - m * 4} 600 ${x} 590 Z" fill="url(#pe${k})"/><path d="M${x + m * 10} 615 C${x + m * 26} 620 ${x + m * 26} 670 ${x + m * 8} 682" fill="none" stroke="${pd}" stroke-width="5" stroke-linecap="round"/>`;
  const visage = `
    ${oreille(398, -1)}${oreille(682, 1)}
    <path d="M392 585 C392 505 450 458 540 456 C630 458 688 505 688 585 C692 650 688 715 672 765 L628 826 C602 846 574 858 540 860 C506 858 478 846 452 826 L408 765 C392 715 388 650 392 585 Z" fill="url(#pe${k})"/>
    <path d="M392 640 C395 720 410 765 430 800 C410 770 400 730 392 700 Z" fill="${pd}" opacity=".5"/>
    <g filter="url(#fl${k})" opacity=".55"><ellipse cx="432" cy="738" rx="30" ry="58" fill="${pd}"/><ellipse cx="648" cy="738" rx="30" ry="58" fill="${pd}"/><ellipse cx="540" cy="842" rx="75" ry="14" fill="${pd}"/></g>
    <g filter="url(#fl${k})" opacity=".4"><ellipse cx="500" cy="520" rx="70" ry="22" fill="#fff"/><ellipse cx="450" cy="690" rx="26" ry="12" fill="#fff"/><ellipse cx="632" cy="690" rx="22" ry="12" fill="#fff"/></g>
    ${P.barbe ? `<path d="M394 690 C396 750 410 772 432 800 L452 828 C478 848 506 858 540 860 C574 858 602 848 628 828 L648 800 C670 772 684 750 686 690 C670 735 640 770 612 782 C590 770 560 768 540 770 C520 768 490 770 468 782 C440 770 410 735 394 690 Z" fill="#2e1c10" fill-opacity=".55"/>
      <path d="M394 690 C396 750 410 772 432 800 L452 828 C478 848 506 858 540 860 C574 858 602 848 628 828 L648 800 C670 772 684 750 686 690 C670 735 640 770 612 782 C590 770 560 768 540 770 C520 768 490 770 468 782 C440 770 410 735 394 690 Z" fill="url(#ba${k})"/>` : ''}
    <path d="M540 836 v16" stroke="${pd}" stroke-width="5" stroke-linecap="round" opacity=".7"/>
    <path d="M444 560 C470 548 500 548 520 556 M560 556 C580 548 610 548 636 560" stroke="${pd}" stroke-width="3" fill="none" opacity=".45"/>
    <path d="M440 668 C456 682 482 684 500 670 M580 670 C598 684 624 682 640 668" stroke="${pd}" stroke-opacity=".5" stroke-width="5" fill="none" stroke-linecap="round"/>
    <path d="M430 730 C440 750 452 765 470 778 M650 730 C640 750 628 765 610 778" stroke="${pd}" stroke-opacity=".55" stroke-width="5" fill="none" stroke-linecap="round"/>
    <path d="M540 610 C530 670 524 700 508 725 C522 742 558 742 572 725 C558 705 552 670 548 612" fill="none" stroke="${pd}" stroke-opacity=".6" stroke-width="6" stroke-linecap="round"/>
    <path d="M510 732 c-8 0 -14 -4 -16 -9 M570 732 c8 0 14 -4 16 -9" stroke="#3a2016" stroke-opacity=".7" stroke-width="6" fill="none" stroke-linecap="round"/>
    <path d="M560 640 C562 690 566 712 576 726" stroke="#fff" stroke-opacity=".25" stroke-width="7" fill="none" stroke-linecap="round"/>
    ${[478, 602].map((x, i) => `<g class="oeil" data-cx="${x}" data-cy="632"><path d="M${x - 36} 634 Q${x} 604 ${x + 36} 634 Q${x} 656 ${x - 36} 634 Z" fill="#f5f2ee"/><circle cx="${x + 1}" cy="634" r="17" fill="url(#ir${k})"/><circle cx="${x + 1}" cy="634" r="7.5" fill="#050608"/><circle cx="${x - 5}" cy="627" r="4.5" fill="#fff" fill-opacity=".95"/>
      <path d="M${x - 38} 634 Q${x} 600 ${x + 38} 634" fill="none" stroke="#1a1010" stroke-width="7" stroke-linecap="round"/><path d="M${x - 34} 640 Q${x} 660 ${x + 34} 640" fill="none" stroke="${pd}" stroke-opacity=".6" stroke-width="3"/></g>`).join('')}
    <g class="brs"><path class="bg" d="M440 600 L520 590" stroke="${P.ch}" stroke-width="19" stroke-linecap="round" fill="none"/><path class="bd" d="M560 590 L640 600" stroke="${P.ch}" stroke-width="19" stroke-linecap="round" fill="none"/></g>
    <g class="bouche"></g>
    ${type === 'candidat' ? `<path class="sueur" d="M690 540 C702 568 716 586 704 604 C690 588 684 568 690 540 Z" fill="#8ed1f0" fill-opacity=".9"/>` : ''}`;
  const cheveux = rec ? `
    <path d="M380 590 C366 420 450 352 548 350 C660 350 724 430 700 590 C690 520 666 480 640 468 C615 520 560 470 530 478 C490 486 440 478 404 560 Z" fill="${P.ch}"/>
    <path d="M404 560 C440 478 490 486 530 478 C560 470 615 520 640 468 C610 440 560 430 500 440 C446 450 418 500 404 560 Z" fill="${P.ch}"/>
    <path d="M520 404 C470 408 424 440 408 520 M570 396 C520 396 466 420 440 470 M620 410 C580 396 540 396 500 408 M650 436 C600 410 560 410 520 424" stroke="${P.chl}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".7"/>
    <path d="M540 478 C548 520 560 560 590 580 C568 540 566 500 580 470 Z" fill="${P.ch}"/>`
  : `
    <path d="M376 620 C336 450 400 335 540 326 C680 330 744 450 704 620 C690 520 620 468 540 468 C460 468 390 520 376 620 Z" fill="${P.ch}"/>
    <path d="M372 640 C340 470 400 340 530 322 C640 310 742 380 710 640 C706 560 690 506 664 470 C640 440 600 430 540 438 C470 446 420 480 396 540 C384 570 378 600 372 640 Z" fill="${P.ch}"/>
    <path d="M440 372 C470 330 540 316 620 336 C690 356 708 420 700 480 C660 400 580 372 500 390 C464 398 430 430 418 470 C418 430 424 396 440 372 Z" fill="${P.ch}"/>
    <path d="M430 410 C480 360 560 346 640 380 M420 450 C470 395 560 378 665 420 M410 500 C450 440 540 410 650 450 M470 360 C520 340 600 346 654 372" stroke="${P.chl}" stroke-width="6" fill="none" stroke-linecap="round" opacity=".8"/>
    <path d="M372 640 C376 600 386 560 400 530 C400 570 396 610 396 660 Z" fill="${P.ch}"/><path d="M708 640 C704 600 694 560 680 530 C680 570 684 610 684 660 Z" fill="${P.ch}"/>`;
  return `<g class="corps">${defs}
    ${bras(-1)}${bras(1)}${veste}${cou}${haut}${mains}
    <g class="tete">${visage}${cheveux}</g>
  </g>`;
}
const decor = `
<defs><linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fb0e0"/><stop offset=".7" stop-color="#cfe3f5"/><stop offset="1" stop-color="#f0f6fb"/></linearGradient>
<linearGradient id="mur" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5d6674"/><stop offset="1" stop-color="#3b414c"/></linearGradient>
<filter id="flou"><feGaussianBlur stdDeviation="3.5"/></filter>
<radialGradient id="vig" cx=".5" cy=".45" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient></defs>
<rect width="1080" height="1920" fill="url(#mur)"/>
<rect x="0" y="300" width="1080" height="1110" fill="url(#ciel)"/>
<g filter="url(#flou)"><g fill="#8da2bd" opacity=".95">${[[10,640,130],[160,520,110],[290,700,150],[470,560,120],[610,660,160],[790,500,120],[930,620,150]].map(([x,y,w]) => `<rect x="${x}" y="${y}" width="${w}" height="${1400-y}"/>${[0,1,2,3,4,5,6].map(q=>`<rect x="${x+14}" y="${y+24+q*46}" width="${w-28}" height="20" fill="#c7d6e8"/>`).join('')}`).join('')}</g>
<path d="M0 300 L420 300 L0 760 Z M560 300 L1080 300 L1080 420 L760 780 Z" fill="#fff" opacity=".13"/></g>
<rect x="0" y="300" width="70" height="1110" fill="#262a33"/><rect x="505" y="300" width="70" height="1110" fill="#262a33"/><rect x="1010" y="300" width="70" height="1110" fill="#262a33"/>
<rect x="0" y="1340" width="1080" height="90" fill="#9aa1ad"/>
<g filter="url(#flou)"><ellipse cx="70" cy="1240" rx="85" ry="130" fill="#2f6b3d"/><ellipse cx="30" cy="1200" rx="50" ry="90" fill="#3e8a4f"/><rect x="55" y="1330" width="30" height="80" fill="#5a3d26"/></g>`;
const bureau = `<rect x="0" y="1420" width="1080" height="500" fill="#ece8e1"/><rect x="0" y="1420" width="1080" height="12" fill="#c9c3b8"/><rect x="0" y="1432" width="1080" height="80" fill="#fff" opacity=".35"/><rect x="0" y="0" width="1080" height="1920" fill="url(#vig)"/>`;

// --- page ---
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:#000}
#cam{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:540px 900px}
svg{position:absolute;left:0;top:0}
#sub{position:absolute;left:80px;top:1290px;width:820px;text-align:center;font:900 56px/1.12 'DejaVu Sans','Arial Black',sans-serif;color:#ffe94a;
 -webkit-text-stroke:11px #000;paint-order:stroke fill;text-shadow:0 5px 0 #000}
#ia{position:absolute;left:80px;top:300px;width:820px;text-align:center;font:700 26px sans-serif;color:#fff;opacity:.85;text-shadow:0 2px 6px #000}
</style></head><body><div id="s"><div id="cam"><svg id="R" width="1080" height="1920">${decor}${perso('recruteur')}${bureau}</svg>
<svg id="C" width="1080" height="1920">${decor}${perso('candidat')}${bureau}</svg></div>
<div id="sub"></div>${spec.voixIA ? '<div id="ia">Contenu généré par IA</div>' : ''}</div>
<script>
const E=${JSON.stringify(E)}, L=${JSON.stringify(lignes.map(l => ({ qui: l.qui, texte: l.texte, emotion: l.emotion || 'neutre', t0: l.t0, d: l.d })))};
const lisse=(a,b,k)=>a+(b-a)*k;
function bouche(g,ouv,sou){ // ouv 0..1, sou −1..1
  const w=46+ouv*8, h=3+ouv*30, y=776, c=sou*14, L='#b5524f', LD='#8a3a38';
  const haut='M'+(540-w)+' '+y+' Q'+(540-w*0.45)+' '+(y-12+c*0.4)+' 540 '+(y-6)+' Q'+(540+w*0.45)+' '+(y-12+c*0.4)+' '+(540+w)+' '+y;
  g.innerHTML = ouv<0.06
   ? '<path d="'+haut+' Q540 '+(y+7+c*1.2)+' '+(540-w)+' '+y+' Z" fill="'+L+'"/><path d="M'+(540-w)+' '+y+' Q540 '+(y+6+c*1.4)+' '+(540+w)+' '+y+'" fill="none" stroke="#5a1f1f" stroke-width="5" stroke-linecap="round"/><path d="M'+(540-w*0.6)+' '+(y+12)+' Q540 '+(y+30+c*0.8)+' '+(540+w*0.6)+' '+(y+12)+'" fill="'+LD+'" opacity=".55"/><path d="M'+(540-w)+' '+y+' q-6 '+(-4-c*0.3)+' -10 '+(-8-c*0.4)+' M'+(540+w)+' '+y+' q6 '+(-4-c*0.3)+' 10 '+(-8-c*0.4)+'" stroke="#a9694f" stroke-width="4" fill="none" stroke-linecap="round" opacity=".6"/>'
   : '<path d="'+haut+' Q540 '+(y+h*2)+' '+(540-w)+' '+y+' Z" fill="#3a0e10"/><path d="M'+(540-w*0.78)+' '+(y+1)+' Q540 '+(y-4)+' '+(540+w*0.78)+' '+(y+1)+' v'+Math.min(11,h*0.55)+' Q540 '+(y+Math.min(11,h*0.55)-3)+' '+(540-w*0.78)+' '+(y+1+Math.min(11,h*0.55))+' Z" fill="#f5f0e8"/><ellipse cx="540" cy="'+(y+h*1.5)+'" rx="'+(w*0.5)+'" ry="'+(h*0.4)+'" fill="#b24a50"/><path d="'+haut+'" fill="'+L+'" stroke="#6b2b2b" stroke-width="3"/><path d="M'+(540-w*0.8)+' '+(y+h*0.9)+' Q540 '+(y+h*2.3)+' '+(540+w*0.8)+' '+(y+h*0.9)+'" fill="none" stroke="'+L+'" stroke-width="9" stroke-linecap="round"/>';
}
function maj(t){
  let i=-1; for(let k=0;k<L.length;k++) if(t>=L[k].t0) i=k; if(i<0) i=0;
  const l=L[i], tl=t-l.t0, parle=tl>=0&&tl<=l.d, p=Math.max(0,Math.min(1,tl/l.d));
  document.getElementById('R').style.visibility=l.qui==='R'?'visible':'hidden'; document.getElementById('C').style.visibility=l.qui==='C'?'visible':'hidden';
  const svg=document.getElementById(l.qui), e=E[l.emotion]||E.neutre;
  // bouche : syllabes ~7/s, silences entre les mots
  const mots=l.texte.split(' '), tot=l.texte.length; let acc=0, ouv=0;
  if(parle){ for(const m of mots){ const a=acc/tot, b=(acc+m.length)/tot; acc+=m.length+1;
    if(p>=a&&p<b){ const q=(p-a)/(b-a); ouv=Math.pow(Math.abs(Math.sin(q*Math.PI*Math.max(1,Math.round(m.length/2.6)))),0.8)*(0.55+0.45*Math.sin(t*9)**2)*Math.min(1,q*8)*Math.min(1,(1-q)*8+0.3); break; } } }
  bouche(svg.querySelector('.bouche'),ouv,e.bouche);
  // sourcils, clignement, respiration
  const bg=svg.querySelector('.bg'), bd=svg.querySelector('.bd'), by=588+e.by+(parle?-3*Math.sin(t*5):0);
  bg.setAttribute('d','M440 '+(by+6+e.ba*0.6)+' L520 '+(by-6-e.ba)); bd.setAttribute('d','M560 '+(by-6-e.ba)+' L640 '+(by+6+e.ba*0.6));
  const cl=(t%3.1)<0.12?0.1:e.yeux; svg.querySelectorAll('.oeil').forEach(x=>{const cx=+x.dataset.cx,cy=+x.dataset.cy;x.setAttribute('transform','translate('+cx+' '+cy+') scale(1 '+Math.max(0.08,cl)+') translate('+(-cx)+' '+(-cy)+')');});
  const s=svg.querySelector('.sueur'); if(s) s.setAttribute('transform','translate(0,'+(l.emotion==='gene'?(tl*30)%50:0)+')');
  const dy=Math.sin(t*2.1)*5+(parle?Math.sin(t*7)*2:0); svg.querySelector('.corps').setAttribute('transform','translate(0,'+dy+')');
  // caméra : léger zoom qui avance sur la réplique, coupe franche à chaque changement
  const z=1+0.045*Math.max(0,Math.min(1,tl/(l.d+0.3))); document.getElementById('cam').style.transform='scale('+z+')';
  const sub=document.getElementById('sub'); sub.textContent=(tl>=-0.05&&tl<=l.d+0.25)?l.texte:'';
}
</script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene.html'), html);

(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.resolve(DIR, 'scene.html'));
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}.mp4`), N = Math.round(TOTAL * FPS);
  const voix = lignes.filter(l => l.wav);
  const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-'];
  voix.forEach(l => args.push('-i', l.wav));
  if (voix.length) args.push('-filter_complex', voix.map((l, i) => `[${i + 1}:a]adelay=${Math.round(l.t0 * 1000)}|${Math.round(l.t0 * 1000)}[a${i}]`).join(';') + ';' + voix.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${voix.length}:normalize=0[a]`, '-map', '0:v', '-map', '[a]');
  args.push('-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-t', String(TOTAL), sortie);
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < N; n++) { await pg.evaluate(t => maj(t), n / FPS); const png = await pg.screenshot({ type: 'png' }); if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  console.log('Vidéo :', sortie, TOTAL + ' s', voix.length ? 'avec voix' : '(muette : pas de voix)');
})();
