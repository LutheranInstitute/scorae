"""Orbit Score 0.1 · strict parser + $🎵 renderer (Python).
One braille cell = one 16th note; each bit = one voice. Spec: Orbit Score 0.1 (⚜️ draft, 2027-01-01).
    python3 orbit/orbit.py score.orbit out.mp3      render (writes out.wav next to it too)
    python3 orbit/orbit.py --test                   conformance tests
Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
"""
import re, sys, subprocess, os
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]          # the repo root (holds the scorae/ package)

VOICES = ['kick', 'snare', 'hat', 'guitar', 'bell', 'stab', 'bass', 'anvil']   # bit 0x01 … 0x80
CELLS = re.compile(r'^[\u2800-\u28FF]{16}$')
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
ARP = [0, 1, 2, 3, 4, 3, 2, 1]

class OrbitError(ValueError): pass

def voices(cell):
    bits = ord(cell) - 0x2800
    if not 0 <= bits <= 0xFF: raise OrbitError(f'not a braille cell: {cell!r}')
    return [v for i, v in enumerate(VOICES) if bits >> i & 1]

def parse(text):
    score = {'tempo': None, 'offset': 0.0, 'bars': []}; grooves = {}
    lines = text.split('\n')
    if lines[0].strip().lstrip('\ufeff') != 'orbit 0.1': raise OrbitError('line 1: header must be "orbit 0.1"')
    for n, raw in enumerate(lines[1:], start=2):
        line = raw.rstrip('\r').strip()
        if not line or line.startswith('//'): continue
        def fail(why): raise OrbitError(f'line {n}: {why}')
        if m := re.fullmatch(r'(tempo|offset) +(\d+(?:\.\d+)?)', line):
            score[m[1]] = float(m[2])
        elif m := re.fullmatch(r'groove +(\w+) *= *(\S+)', line):
            if not CELLS.match(m[2]): fail('groove needs exactly 16 braille cells')
            grooves[m[1]] = m[2]
        elif line.startswith('groove'):
            fail('bad groove line (a space inside the cells?)')
        elif m := re.fullmatch(r'(\S+) +(\S+)', line):
            if not re.fullmatch(r'[A-G][b#]?m?', m[1]): fail(f'bad chord {m[1]!r}')
            g = grooves.get(m[2], m[2])
            if not CELLS.match(g):
                fail(f'unknown groove {m[2]!r}' if not any('\u2800' <= c <= '\u28ff' for c in m[2]) else 'bar needs exactly 16 braille cells')
            score['bars'].append({'chord': m[1], 'cells': g})
        else:
            fail('unknown line')
    if score['tempo'] is None or not 40 <= score['tempo'] <= 240: raise OrbitError('tempo must be set, 40 to 240')
    return score

def chord_tones(name):
    pc = (PC[name[0]] + (name[1:2] == '#') - (name[1:2] == 'b')) % 12   # Cb → B, E# → F, B# → C
    third = 3 if name.endswith('m') else 4; R = 48 + pc
    return pc, [R, R + 7, R + 12, R + 12 + third, R + 19]

def events(score):
    """(time, voice, midi notes) for every dot: the one place sound and animation share."""
    step = 60 / score['tempo'] / 4; out = []
    for b, bar in enumerate(score['bars']):
        pc, T = chord_tones(bar['chord'])
        for s, cell in enumerate(bar['cells']):
            t = score['offset'] + (16 * b + s) * step
            for v in voices(cell):
                notes = {'guitar': [T[ARP[s // 2]]], 'bass': [36 + pc], 'bell': [(T[3] if s == 0 else T[4]) + 12],
                         'stab': [T[2], T[3], T[4]]}.get(v, [])
                out.append((t, v, notes))
    return out, step

def render(score, path):
    sys.path.insert(0, str(ROOT))
    from scorae.rack import Rack
    ev, step = events(score)
    length = score['offset'] + 16 * len(score['bars']) * step + 2.5
    R = Rack(length, score['tempo'])
    for t, v, notes in ev:
        if v == 'kick': R.kick(t)
        elif v == 'snare': R.put('clap', t, R.CLAP * 0.8)
        elif v == 'hat': R.put('hat', t, R.CHAT * 0.18, -0.2)
        elif v == 'guitar': R.pluck(notes[0] + 12, t, 0.15, 0.35)
        elif v == 'bell': R.bell(notes[0], t, 0.08)
        elif v == 'stab': R.stab([m - 12 for m in notes], t, 0.16)
        elif v == 'bass':
            R.sub(notes[0] + 12, t, step * 1.8, 0.5)          # sub an octave under bass note + 12 → mono sub
            R.reese(notes[0] + 12, t, step * 1.8, 0.2)
        elif v == 'anvil': anvil(R, t)
    mix = R.mixdown(reverb=0.3)
    fade = int(1.5 * R.sr); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    wav = os.path.splitext(path)[0] + '.wav'
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    import soundfile as sf; sf.write(wav, mix.astype(np.float32), R.sr, subtype='PCM_16')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-codec:a', 'libmp3lame', '-b:a', '320k',
                    '-metadata', 'artist=Yæl Méndez · #opensourceware', path], check=True)
    return length

def anvil(R, t):
    n = int(0.6 * R.sr); tt = np.arange(n) / R.sr
    x = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, a, d in
            [(812, 1.0, 9), (1383, 0.7, 12), (2217, 0.5, 16), (3104, 0.35, 22), (4560, 0.2, 30)])
    R.put('stab', t, x * 0.12, 0.25)

def test():
    ok = lambda c, want: sorted(voices(c)) == sorted(want)
    head = 'orbit 0.1\ntempo 124\n'
    def rejects(body):
        try: parse(head + body); return False
        except OrbitError: return True
    cases = [
        ('⠀ → no voices', ok('⠀', [])),
        ('⡍ → kick, hat, guitar, bass', ok('⡍', ['kick', 'hat', 'guitar', 'bass'])),
        ('⠏ → kick, snare, hat, guitar', ok('⠏', ['kick', 'snare', 'hat', 'guitar'])),
        ('⣿ → all eight voices', ok('⣿', VOICES)),
        ('15-cell groove rejected', rejects('groove a = ' + '⠀' * 15 + '\nF a')),
        ('space inside a groove rejected', rejects('groove a = ' + '⠀' * 8 + ' ' + '⠀' * 8 + '\nF a')),
        ('unknown groove rejected', rejects('F nope')),
        ('bad chord rejected', rejects('H ' + '⠀' * 16)),
        ('unknown directive rejected', rejects('swing 0.5')),
        ('missing tempo rejected', _raises(lambda: parse('orbit 0.1\nF ' + '⠀' * 16))),
        ('bad offset "1.2.3" rejected', rejects('offset 1.2.3')),
        ('Cb wraps to B (pc 11)', chord_tones('Cb')[0] == 11),
        ('line number reported', 'line 3' in _msg(lambda: parse(head + 'groove a = ⠀\n'))),
    ]
    for name, res in cases: print(('PASS ' if res else 'FAIL ') + name)
    return all(r for _, r in cases)

def _raises(f):
    try: f(); return False
    except OrbitError: return True
def _msg(f):
    try: f(); return ''
    except OrbitError as e: return str(e)

if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        ok = test(); print('13/13 PASS' if ok else 'FAILED'); sys.exit(0 if ok else 1)
    if len(sys.argv) != 3: print(__doc__); sys.exit(2)
    sc = parse(open(sys.argv[1], encoding='utf-8').read())
    print('bars', len(sc['bars']), 'tempo', sc['tempo'], 'seconds', round(render(sc, sys.argv[2]), 2))
