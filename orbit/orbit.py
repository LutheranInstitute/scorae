"""Orbit Score 0.1 · strict parser + $🎵 renderer (Python).
One braille cell = one 16th note; each bit = one voice. Spec: Orbit Score 0.1 (⚜️ draft, 2027-01-01).
Also reads the PROPOSAL "orbit 0.2-draft" (docs/orbit-score-0.2-draft.md: meter 3/4 = 12-cell bars,
swing viennese). 0.2-draft features are only accepted behind that header; 0.1 files parse exactly as before.
    python3 orbit/orbit.py score.orbit out.mp3      render (writes out.wav next to it too)
    python3 orbit/orbit.py --test                   conformance tests (0.1 + 0.2-draft)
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
ARP3 = [0, 1, 2, 3, 2, 1]                     # 0.2-draft, meter 3/4
SWING = {'straight': (0.0, 0.0, 0.0), 'viennese': (0.0, 0.06, -0.03)}   # 0.2-draft: shift per beat, in beats

class OrbitError(ValueError): pass

def voices(cell):
    bits = ord(cell) - 0x2800
    if not 0 <= bits <= 0xFF: raise OrbitError(f'not a braille cell: {cell!r}')
    return [v for i, v in enumerate(VOICES) if bits >> i & 1]

def parse(text):
    lines = text.split('\n')
    head = lines[0].strip().lstrip('\ufeff')
    if head == 'orbit 0.2-draft': return _parse_draft(lines)
    score = {'tempo': None, 'offset': 0.0, 'bars': []}; grooves = {}
    if head != 'orbit 0.1': raise OrbitError('line 1: header must be "orbit 0.1"')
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

METERS = {'4/4': 16, '3/4': 12, '6/8': 12}   # 0.2-draft: cells per bar (6/8 = 6 eighths × 2 sixteenths)

def _parse_draft(lines):
    """orbit 0.2-draft (proposal). `tempo`, `meter 4/4|3/4|6/8` and `swing viennese|straight` are stateful:
    each applies to the bar lines after it. Bars hold 16 (4/4) or 12 (3/4, 6/8) cells; grooves are checked
    against the meter in force where they are defined and where they are used. Everything else as in 0.1."""
    score = {'version': '0.2-draft', 'tempo': None, 'offset': 0.0, 'bars': []}
    grooves = {}; cur = {'tempo': None, 'meter': '4/4', 'swing': 'straight'}; at = 0.0
    for n, raw in enumerate(lines[1:], start=2):
        line = raw.rstrip('\r').strip()
        if not line or line.startswith('//'): continue
        def fail(why): raise OrbitError(f'line {n}: {why}')
        N = METERS[cur['meter']]; cells_re = re.compile('^[\u2800-\u28FF]{%d}$' % N)
        if m := re.fullmatch(r'(tempo|offset) +(\d+(?:\.\d+)?)', line):
            v = float(m[2])
            if m[1] == 'offset':
                if score['bars']: fail('offset must come before any bar')
                score['offset'] = v
            else:
                if not 40 <= v <= 240: fail('tempo must be 40 to 240')
                cur['tempo'] = v
                if score['tempo'] is None: score['tempo'] = v
        elif m := re.fullmatch(r'meter +(\d+/\d+)', line):
            if m[1] not in METERS: fail('meter must be 4/4, 3/4 or 6/8')
            cur['meter'] = m[1]
        elif m := re.fullmatch(r'swing +(\w+)', line):
            if m[1] not in SWING: fail('swing must be viennese or straight')
            cur['swing'] = m[1]
        elif m := re.fullmatch(r'groove +(\w+) *= *(\S+)', line):
            if not cells_re.match(m[2]): fail(f'groove needs exactly {N} braille cells ({cur["meter"]})')
            grooves[m[1]] = m[2]
        elif line.startswith('groove'):
            fail('bad groove line (a space inside the cells?)')
        elif m := re.fullmatch(r'(\S+) +(\S+)', line):
            if not re.fullmatch(r'[A-G][b#]?m?', m[1]): fail(f'bad chord {m[1]!r}')
            g = grooves.get(m[2], m[2])
            if not cells_re.match(g):
                fail(f'unknown groove {m[2]!r}' if not any('\u2800' <= c <= '\u28ff' for c in m[2]) else f'bar needs exactly {N} braille cells ({cur["meter"]})')
            if cur['tempo'] is None: fail('tempo must be set before the first bar')
            if cur['swing'] == 'viennese' and cur['meter'] != '3/4': fail('swing viennese only applies to 3/4 bars')
            step = 60 / cur['tempo'] / 4
            score['bars'].append({'chord': m[1], 'cells': g, 'swing': cur['swing'], 'meter': cur['meter'],
                                  'tempo': cur['tempo'], 'step': step, 'start': at})
            at += N * step
        else:
            fail('unknown line')
    if score['tempo'] is None: raise OrbitError('tempo must be set, 40 to 240')
    score['cells'] = METERS[score['bars'][0]['meter']] if score['bars'] else 16
    score['length'] = at
    return score

def chord_tones(name):
    pc = (PC[name[0]] + (name[1:2] == '#') - (name[1:2] == 'b')) % 12   # Cb → B, E# → F, B# → C
    third = 3 if name.endswith('m') else 4; R = 48 + pc
    return pc, [R, R + 7, R + 12, R + 12 + third, R + 19]

def events(score):
    """(time, voice, midi notes) for every dot: the one place sound and animation share."""
    step = 60 / score['tempo'] / 4; out = []
    draft = score.get('version') == '0.2-draft'
    for b, bar in enumerate(score['bars']):
        pc, T = chord_tones(bar['chord'])
        N = len(bar['cells']); arp = ARP3 if N == 12 else ARP
        st = bar['step'] if draft else step
        t0 = score['offset'] + (bar['start'] if draft else 16 * b * step)
        sh = SWING[bar.get('swing', 'straight')]
        for s, cell in enumerate(bar['cells']):
            t = (t0 + s * st + sh[min(s // 4, 2)] * 4 * st) if draft else score['offset'] + (16 * b + s) * step
            for v in voices(cell):
                notes = {'guitar': [T[arp[s // 2]]], 'bass': [36 + pc], 'bell': [(T[3] if s == 0 else T[4]) + 12],
                         'stab': [T[2], T[3], T[4]]}.get(v, [])
                out.append((t, v, notes))
    return out, step

def render(score, path):
    sys.path.insert(0, str(ROOT))
    from scorae.rack import Rack
    ev, step = events(score)
    length = score['offset'] + (score['length'] if score.get('version') else 16 * len(score['bars']) * step) + 2.5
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
    ] + test_draft()
    for name, res in cases: print(('PASS ' if res else 'FAIL ') + name)
    return all(r for _, r in cases)

def test_draft():
    """0.2-draft (proposal): 12-cell 3/4 and 6/8 bars, stateful tempo/meter/swing; 0.1 must keep rejecting them."""
    d = 'orbit 0.2-draft\ntempo 168\nmeter 3/4\n'; w = '⡁⠀⠀⠀⠠⠀⠀⠀⠠⠀⠀⠀'         # bass+kick on 1, stab on 2 and 3
    def rej(t):
        try: parse(t); return False
        except OrbitError: return True
    sc = parse(d + f'groove w = {w}\nD w\nA {w}\n'); ev, step = events(sc)
    sw = parse(d + 'swing viennese\n' + f'D {w}\n'); evs, _ = events(sw); beat = 4 * step
    g = parse(d + 'D ' + '⠈' * 12 + '\n'); eg, _ = events(g)
    mix = parse('orbit 0.2-draft\nmeter 6/8\ntempo 84\nA ' + '⠄' * 12 + '\nmeter 3/4\ntempo 168\nswing viennese\nD ' + w + '\n')
    stabs = sorted(t for t, v, _ in events(sw)[0] if v == 'stab')
    return [
        ('0.2-draft: 12-cell 3/4 bar parses', len(sc['bars']) == 2 and sc['cells'] == 12),
        ('0.2-draft: bar 2 starts at 12 steps', abs(sorted(t for t, v, _ in ev if v == 'bass')[1] - 12 * step) < 1e-9),
        ('0.2-draft: 16-cell bar rejected under meter 3/4', rej(d + 'D ' + '⠀' * 16)),
        ('0.1: 12-cell bar rejected', rej('orbit 0.1\ntempo 168\nD ' + '⠀' * 12)),
        ('0.1: meter directive rejected', rej('orbit 0.1\ntempo 168\nmeter 3/4\n')),
        ('0.2-draft: 6/8 bar = 12 cells', mix['bars'][0]['meter'] == '6/8' and len(mix['bars'][0]['cells']) == 12),
        ('0.2-draft: meter + tempo change mid-piece (6/8 ♩=84 then 3/4 ♩=168)', abs(mix['bars'][1]['start'] - 12 * 60 / 84 / 4) < 1e-9),
        ('0.2-draft: meter 5/4 rejected', rej('orbit 0.2-draft\ntempo 168\nmeter 5/4\n')),
        ('0.2-draft: swing viennese on a 6/8 bar rejected', rej('orbit 0.2-draft\ntempo 84\nmeter 6/8\nswing viennese\nA ' + '⠀' * 12)),
        ('0.2-draft: viennese beat 2 +6 %, beat 3 -3 %', abs(stabs[0] - 1.06 * beat) < 1e-9 and abs(stabs[-1] - 1.97 * beat) < 1e-9),
        ('0.2-draft: 3/4 guitar arp [0,1,2,3,2,1]', [n[0] - 50 for _, _, n in eg][::2] == [0, 7, 12, 16, 12, 7]),
        ('0.2-draft: no meter line = 16-cell 4/4', parse('orbit 0.2-draft\ntempo 120\nF ' + '⠀' * 16)['cells'] == 16),
        ('0.2-draft: bar before tempo rejected', rej('orbit 0.2-draft\nmeter 3/4\nD ' + '⠀' * 12)),
    ]

def _raises(f):
    try: f(); return False
    except OrbitError: return True
def _msg(f):
    try: f(); return ''
    except OrbitError as e: return str(e)

if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        ok = test(); print('ALL PASS' if ok else 'FAILED'); sys.exit(0 if ok else 1)
    if len(sys.argv) != 3: print(__doc__); sys.exit(2)
    sc = parse(open(sys.argv[1], encoding='utf-8').read())
    print('bars', len(sc['bars']), 'tempo', sc['tempo'], 'seconds', round(render(sc, sys.argv[2]), 2))
