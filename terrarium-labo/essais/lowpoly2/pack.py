#!/usr/bin/env python3
"""Emballe textures de tête + maillages dans tex/assets.js (data URI : évite le canvas « tainted » en file://)."""
import json, base64
out = {}
for n, k in (('michael', 'M'), ('onyx', 'O'), ('lewis', 'L')):
    h = json.load(open(f'tex/head_{k}.json'))
    t = {v: 'data:image/png;base64,' + base64.b64encode(open(f'tex/{n}_{v}.png', 'rb').read()).decode() for v in ('head', 'nolips', 'noeyes', 'both')}
    out[k] = dict(head=h, tex=t)
open('tex/assets.js', 'w').write('window.ASSETS=' + json.dumps(out, separators=(',', ':')) + ';')
print('assets.js', round(len(open('tex/assets.js').read()) / 1e6, 1), 'Mo')
