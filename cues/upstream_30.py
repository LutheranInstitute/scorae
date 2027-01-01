# $🎵 cue · «Upstream. Many agents, one pilot.» · 30.0 s, 7 chapters × 4 bars of 3/4 at ♩ = 168.
# Strauss II, An der schönen blauen Donau Op. 314 (public domain). Notes read from the 1867 Spina piano
# edition as transcribed by Noctave (noctavepiano.com, CC0 1.0, proofread against Spina 1867, plate C.S. 19,216);
# the arrangement, sound and structure are ours (scoræ).
# Viennese pulse: short–long–medium beat spacing (after Jian Yang's study of 34 recordings).
# Notes come from danube/measures.json (in this repo, made by danube/mx.py); no film folder needed.
# Usage:  python3 cues/upstream_30.py [--out OUT_DIR]      → OUT_DIR/upstream-30.wav + .mp3 (default out/)
# Code: SPDX-License-Identifier: GPL-3.0-only · audio it renders: CC BY 4.0 · Yæl Méndez · #opensourceware · Lutheran Institute
import sys, os, json, subprocess, argparse, numpy as np, soundfile as sf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scorae.rack import Rack

ap = argparse.ArgumentParser(description='scoræ · Upstream (after Strauss, Op. 314), 30 s')
ap.add_argument('--out', default=str(ROOT / 'out'), help='output folder (default: out/ in the repo)')
D = ROOT / 'danube'; OUT = ap.parse_args().out; os.makedirs(OUT, exist_ok=True)
M = {int(o['n']): o for o in json.load(open(f'{D}/measures.json')) if o['n'].isdigit()}
T = 30.0; R = Rack(T + 0.01, 168); Q = R.beat; BAR = 3 * Q           # bar = 1.0714 s, chapter = 4.286 s

def vienna(q):                                                       # short – long – medium
    return q * 0.90 if q < 1 else 0.90 + (q - 1) * 1.12 if q < 2 else 2.02 + (q - 2) * 0.98

CH = [  # (name, km, measures, colour)
    ('Intro · delta, km 0',             0,    [1, 2, 3, 4],         'mist'),
    ('Waltz 1 · full cybersteam',       0,    [45, 46, 47, 48],     'steam'),
    ('Waltz 2 · Iron Gates, into B♭',   943,  [116, 117, 118, 119], 'gorge'),
    ('Waltz 3 · Belgrade → Budapest',   1170, [148, 149, 150, 151], 'saucers'),
    ('Waltz 4 · Bratislava by night',   1869, [187, 188, 189, 190], 'night'),
    ('Waltz 5 · Vienna, all lights on', 1929, [234, 235, 236, 237], 'lights'),
    ('Coda · Kelheim → skiff → spring', 2411, [413, 415, None, 'final'], 'skiff'),
]
cue = []
for c, (name, km, bars, col) in enumerate(CH):
    c0 = c * 4 * BAR; cue.append((round(c0, 3), name))
    if c: R.bell(86 if c < 6 else 74, c0, 0.045)                     # chapter bell, like the films
    if 0 < c < 6: R.riser(c0 - BAR * 0.5, BAR * 0.5, 0.35)             # a breath of steam into each chapter
    for k, mn in enumerate(bars):
        b0 = c0 + k * BAR
        if mn is None: continue                                        # Strauss's general pause
        if mn == 'final':
            chord = [50, 54, 57, 62, 66, 69, 74]
            R.pad(chord, b0, T - b0, 0.09, a=0.05, r=0.9); R.sub(50, b0, T - b0, 0.5, a=0.02, r=0.9)
            R.boom(b0, 0.35); R.bell(86, b0, 0.08); R.bell(74, b0 + 0.02, 0.06)
            continue
        notes = M[mn]['notes']
        rh, lh = {}, {}
        for st, dur, mi, staff in notes: (rh if staff == 1 else lh).setdefault(st, []).append((mi, dur))
        if col == 'mist':                                              # tremolo strings + horn call
            top = max(m for v in rh.values() for m, _ in v); n = int(BAR * R.sr * 1.05)
            tr = (0.6 + 0.4 * np.sin(2 * np.pi * 13 * np.arange(n) / R.sr))[:, None]
            R.put('pad', b0, R.supersaw(top - 12, n) * tr * R.adsr(n, 0.2, 0.3)[:, None] * 0.09)
            R.put('pad', b0, R.supersaw(57, n) * R.adsr(n, 0.4, 0.3)[:, None] * 0.05)
            for st, v in lh.items():
                for m, dur in v: R.lead(m + 12 if m < 57 else m, b0 + st * Q, max(dur, 0.5) * Q, 0.13)
            if k == 0: R.boom(b0 + 0.05, 0.3)                          # boilers light at km 0
            continue
        bright = {'night': 0.55, 'gorge': 0.7, 'lights': 1.2}.get(col, 1.0)
        for st, v in rh.items():                                       # melody = top note, chord under it
            t = b0 + vienna(st) * Q; top = max(v)
            R.lead(top[0], t, max(top[1], 0.6) * Q, 0.17 * bright)
            n = int(max(top[1], 0.9) * Q * R.sr)
            R.put('pad', t, R.supersaw(top[0], n, 7, 0.012) * R.adsr(n, 0.03, 0.2)[:, None] * 0.05 * bright)
        for st, v in lh.items():                                       # oom-pah-pah: the wake in threes
            t = b0 + vienna(st) * Q
            for m, dur in v:
                if st < 0.5:
                    R.sub(m, t, Q * 0.95, 0.42 * bright); R.pluck(m + 12, t, 0.12 * bright, -0.2)
                else:
                    R.pluck(m + 12, t, 0.09 * bright, 0.35)
            if col == 'steam' and st >= 0.5: R.put('hat', t, R.CHAT * 0.06, 0.1)   # steam chuff on 2 and 3
        if col == 'gorge' and k == 0: R.sub(46, b0, 4 * BAR, 0.07, a=0.6, r=0.6)    # the canyon hum in B♭
        if col == 'saucers':
            for j in range(3): R.bell(95 + (j % 2) * 4, b0 + (j + 0.5) * Q, 0.02)   # escort glints
        if col == 'lights' and k == 0: R.boom(b0, 0.3)
        if col == 'skiff':                                             # lone voice on the water
            R.put('fx', b0, R.rng.uniform(-1, 1, int(BAR * R.sr)) * 0.006)

mix = R.mixdown(reverb=0.55, gains=dict(pad=0.9, lead=1.0, pluck=0.9, sub=0.9, fx=0.7), peak_db=-1.5)
fade = int(0.8 * R.sr); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix = mix[:int(T * R.sr)]
sf.write(f'{OUT}/upstream-30.wav', mix.astype(np.float32), R.sr, subtype='FLOAT')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/upstream-30.wav', '-codec:a', 'libmp3lame', '-b:a', '320k',
                '-metadata', 'title=Upstream · Many agents, one pilot (after Strauss, Op. 314)',
                '-metadata', 'artist=scoræ · Yæl Méndez · #opensourceware', f'{OUT}/upstream-30.mp3'], check=True)
for t, n in cue: print(f'{t:6.2f} s  {n}')
