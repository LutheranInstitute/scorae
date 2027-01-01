# builds danubio.orbit (orbit 0.2-draft: 6/8 Andantino intro, then 3/4 Tempo di Valse) + plan.json.
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
# usage (from anywhere): python3 tracks/danubio-azul/make_orbit.py  → rewrites danubio.orbit + plan.json next to it
# Voice bits stay data; the classical player maps them: kick→timpani (cadences/climaxes only), hat→string tremolo,
# guitar→harp, bell→celesta, stab→string chords on 2 and 3, bass→pizz bass, anvil→cymbal (climax only). No snare.
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/danubio-azul/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'danubio-azul'; OUT.mkdir(parents=True, exist_ok=True)
V = dict(kick=1, snare=2, hat=4, guitar=8, bell=16, stab=32, bass=64, anvil=128)
def groove(**steps):
    c = [0] * 12
    for v, ss in steps.items():
        for s in ss: c[s] |= V[v]
    return ''.join(chr(0x2800 + b) for b in c)
E8 = [0, 2, 4, 6, 8, 10]; ALL = range(12)
G68 = {                                                       # 6/8: two groups of three eighths
 'dawn':   groove(hat=ALL, bass=[0]),                         # pp string tremolo, pizz on the dotted-quarter 1
 'dawnh':  groove(hat=ALL, bass=[0], guitar=E8),              # + harp ripple in eighths
}
G34 = {
 'waltz':  groove(bass=[0], stab=[4, 8]),                     # pizz on 1, string chords on 2 and 3
 'waltzt': groove(kick=[0], bass=[0], stab=[4, 8]),           # + timpani: cadence bar
 'gate':   groove(bass=[0], stab=[4, 8], guitar=E8),
 'lively': groove(bass=[0], stab=[4, 8], bell=[0]),
 'night':  groove(bass=[0], stab=[4, 8]),
 'nightt': groove(kick=[0], bass=[0], stab=[4, 8]),
 'viena':  groove(bass=[0], stab=[4, 8], guitar=E8),
 'vienat': groove(kick=[0], bass=[0], stab=[4, 8], guitar=E8),
 'climax': groove(kick=[0], bass=[0], stab=[4, 8], hat=ALL, guitar=E8),
 'crash':  groove(kick=[0], bass=[0], stab=[4, 8], hat=ALL, guitar=E8, anvil=[0]),
 'rest':   groove(),
 'spring': groove(guitar=E8, bell=[0]),
 'fin':    groove(kick=[0], bass=[0], bell=[0]),
}
P = [('DELTA', m, '6/8', 'A', 'dawn' if m < 3 else 'dawnh') for m in (1, 2, 3, 4)]
P += [('DELTA', m, '3/4', 'A', 'waltz') for m in (42, 43, 44)]
P += [('W1', m, '3/4', c, g) for m, c, g in zip(range(45, 53), 'D D D D D A A A'.split(), ['waltz'] * 7 + ['waltzt'])]
P += [('PUERTAS DE HIERRO', m, '3/4', c, 'gate') for m, c in zip(range(116, 124), 'Bb Bb Eb Eb F F Bb F'.split())]
P += [('BELGRADO–BUDAPEST', m, '3/4', c, 'lively') for m, c in zip(range(149, 157), 'G G G G G G D D'.split())]
P += [('BRATISLAVA', m, '3/4', c, g) for m, c, g in zip(range(187, 195), 'F F C C C C F F'.split(), ['night'] * 7 + ['nightt'])]
VC = 'D D D D D Em Em Em Em A A D D Em A A'.split()
VG = ['viena', 'vienat'] + ['viena'] * 7 + ['climax', 'climax', 'crash', 'climax', 'climax', 'climax', 'rest']
P += [('VIENA', m, '3/4', c, g) for m, c, g in zip(range(381, 397), VC, VG)]
P += [('MANANTIAL', m, '3/4', 'D', 'fin' if m == 436 else 'spring') for m in range(430, 437)]
L = ['orbit 0.2-draft',
     '// El Danubio azul · Orbit — Johann Strauss II, Op. 314 (1867), public domain · edition: Spina 1867 via Noctave',
     '// arr. Yæl Méndez · #opensourceware · accompaniment layer; the melody is the real Strauss bars on top',
     '// PROPOSAL syntax (docs/orbit-score-0.2-draft.md): tempo/meter/swing apply to the bars after them',
     '// player map: kick=timpani hat=string tremolo guitar=harp bell=celesta stab=string chords bass=pizz anvil=cymbal',
     'offset 0', '', '// DELTA · Andantino, 6/8 A major · Strauss mm. 1–4', 'meter 6/8', 'tempo 84']
L += [f'groove {k:<6} = {v}' for k, v in G68.items()]
L += [f'{c:<2} {g}' for s, m, me, c, g in P if me == '6/8']
L += ['', '// Tempo di Valse, 3/4', 'meter 3/4', 'tempo 168'] + [f'groove {k:<6} = {v}' for k, v in G34.items()]
last = 'DELTA'
L.append('// DELTA · vamp, Strauss mm. 42–44')
for s, m, me, c, g in P:
    if me == '6/8': continue
    if s != last:
        ms = [q[1] for q in P if q[0] == s]
        L += ['', f'// {s} · Strauss mm. {ms[0]}–{ms[-1]}'] + (['swing viennese'] if s == 'W1' else [])
        last = s
    L.append(f'{c:<2} {g}')
open(HERE / 'danubio.orbit', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
json.dump([dict(section=s, measure=m, meter=me, chord=c, groove=g) for s, m, me, c, g in P], open(HERE / 'plan.json', 'w'), indent=0)
print(len(P), 'bars')
