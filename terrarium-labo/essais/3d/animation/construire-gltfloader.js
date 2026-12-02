#!/usr/bin/env node
// Fabrique vendor/GLTFLoader.classic.js : le GLTFLoader (jsm) de three r149 converti en script classique (THREE global),
// pour cohabiter avec build/three.min.js et les modules de ../rendu/ (qui utilisent le global THREE).
const fs = require('fs'), path = require('path');
const R = path.resolve(__dirname, '../../../node_modules/three/examples/jsm');
let g = fs.readFileSync(R + '/loaders/GLTFLoader.js', 'utf8');
const u = fs.readFileSync(R + '/utils/BufferGeometryUtils.js', 'utf8');
const m = g.match(/^import \{([\s\S]*?)\} from 'three';/m);
g = g.replace(m[0], `const {${m[1]}} = THREE;`).replace(/^import \{ toTrianglesDrawMode \}.*$/m, '').replace('export { GLTFLoader };', 'THREE.GLTFLoader = GLTFLoader;');
const i0 = u.indexOf('export function toTrianglesDrawMode'), i1 = u.indexOf('\n}\n', i0) + 3;
fs.mkdirSync(path.join(__dirname, 'vendor'), { recursive: true });
fs.writeFileSync(path.join(__dirname, 'vendor/GLTFLoader.classic.js'), '(function(){\n' + g + '\n' + u.slice(i0, i1).replace('export ', '') + '\n})();\n');
console.log('ok');
