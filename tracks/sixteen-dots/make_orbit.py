# Sixteen Dots · writes sixteen-dots.orbit (next to this file) from readable step lists.
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
from pathlib import Path
# builds sixteen-dots.orbit from readable step lists (bits: kick1 snare2 hat4 guitar8 bell16 stab32 bass64 anvil128)
V = dict(kick=1, snare=2, hat=4, guitar=8, bell=16, stab=32, bass=64, anvil=128)
def groove(**steps):
    c = [0]*16
    for v, ss in steps.items():
        for s in ss: c[s] |= V[v]
    return ''.join(chr(0x2800+b) for b in c)
E8 = range(0,16,2); OFF8 = [2,6,10,14]; ALL = range(16); FOUR = [0,4,8,12]
G = {
 'intro':  groove(guitar=E8, bell=[0]),
 'verse':  groove(guitar=E8, hat=OFF8, bass=[0,10]),
 'versek': groove(kick=FOUR, snare=[12], guitar=E8, hat=[2,3,6,10,11,14], bass=[0,3,10]),
 'pre':    groove(kick=FOUR, snare=[4,12], guitar=E8, hat=range(1,16,2), bass=E8),
 'prer':   groove(kick=FOUR, snare=range(8,16), guitar=E8, hat=range(1,16,2), bass=E8),
 'chorus': groove(guitar=E8, hat=OFF8, bell=[0,8], bass=[0,8]),
 'roll':   groove(guitar=E8, snare=ALL, bass=[0]),
 'drop':   groove(kick=FOUR, snare=[4,12], hat=ALL, stab=OFF8, bass=[2,3,5,6,10,11,13,14,15], anvil=[0]),
 'dropx':  groove(kick=FOUR, snare=[4,12], hat=ALL, stab=[2,6,10,14,15], bass=[2,3,5,6,10,11,13,14,15], anvil=[0,10], guitar=[8,12]),
 'outrok': groove(kick=FOUR, guitar=E8, hat=OFF8, bass=[0]),
 'outro':  groove(bell=[0], guitar=[0,4,8]),
}
VERSE = ['C','Em','Am','F']; PRE = ['Dm','Em','F','G']; LOOP = ['Am','F','Dm','Em']
bars = [(c,'intro') for c in VERSE] + [(c,'verse') for c in VERSE] + [(c,'versek') for c in VERSE] \
     + [(c,'pre') for c in PRE[:3]] + [('G','prer')] \
     + [(c,'chorus') for c in LOOP] + [(c,'chorus') for c in LOOP[:3]] + [('Em','roll')] \
     + [(c,'drop') for c in LOOP] + [(c,'dropx') for c in LOOP] \
     + [('Am','outrok'),('F','outrok'),('Dm','outro'),('Am','outro')]
L = ['orbit 0.1', '// Sixteen Dots · Yæl Méndez · #opensourceware · original, A minor / C major, 128 BPM',
     '// chorus loop Am F Dm Em: root steps -4 -3 +2 +5 = 0 · shared tones 2-2-0-1', 'tempo 128', 'offset 0']
L += [f'groove {k:<6} = {v}' for k, v in G.items()] + ['']
sec = ['INTRO']*4+['VERSO']*8+['PRE']*4+['CORO']*8+['DROP']*8+['OUTRO']*4
for i,(c,g) in enumerate(bars):
    if i in (0,4,12,16,24,32): L.append(f'// {sec[i]}')
    L.append(f'{c:<2} {g}')
open(Path(__file__).resolve().parent / 'sixteen-dots.orbit','w',encoding='utf-8').write('\n'.join(L)+'\n')
print(len(bars))
