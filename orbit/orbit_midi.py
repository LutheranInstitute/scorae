#!/usr/bin/env python3
"""Orbit Score 0.1 -> General MIDI.
Strict parser matching the JS reference in docs/orbit-score-0.1.md (same line split and numbers,
ASCII names, spaces only, finite numbers, float tempo) + the spec's pitch rules (section 4).
Usage:  python3 orbit_midi.py score.orbit out.mid    |    python3 orbit_midi.py --test
Yæl Méndez · #opensourceware · GPL-3.0-or-later (this repo). Needs midiutil (MIT)."""
import math, re, sys

CELLS = re.compile(r'^[\u2800-\u28FF]{16}\Z')
NUM = re.compile(r'^(tempo|offset) +(\d+(?:\.\d+)?|\.\d+)\Z', re.ASCII)
GROOVE = re.compile(r'^groove +(\w+) *= *(\S+)\Z', re.ASCII)
BAR = re.compile(r'^([A-G][b#]?m?) +(\S+)\Z', re.ASCII)
WS = ' \t\n\r\f\v\u00a0\ufeff\u2028\u2029'  # roughly what JS trim() strips
NOTE_PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
VOICES = ['kick', 'snare', 'hat', 'guitar', 'bell', 'stab', 'bass', 'anvil']

def parse_orbit(text):
    score = {'tempo': 0.0, 'offset': 0.0, 'bars': []}
    grooves = {}
    lines = re.split(r'\r?\n', text)
    if lines[0].strip(WS) != 'orbit 0.1':
        raise ValueError('line 1: header must be "orbit 0.1"')
    for n, raw in enumerate(lines):
        line = raw.strip(WS)
        if n == 0 or not line or line.startswith('//'):
            continue
        def fail(why):
            raise ValueError(f'line {n + 1}: {why}')
        if m := NUM.match(line):
            v = float(m.group(2))
            if not math.isfinite(v):
                fail('not a number')
            score[m.group(1)] = v
        elif m := GROOVE.match(line):
            if not CELLS.match(m.group(2)):
                fail('need exactly 16 braille cells')
            grooves[m.group(1)] = m.group(2)
        elif m := BAR.match(line):
            cells = grooves.get(m.group(2), m.group(2))
            if not CELLS.match(cells):
                fail('unknown groove or invalid cells')
            score['bars'].append({'chord': m.group(1), 'cells': cells})
        else:
            fail('unknown line')
    if not (40 <= score['tempo'] <= 240):
        raise ValueError('tempo must be between 40 and 240')
    return score

def parse_chord(chord):
    root, acc, minor = re.match(r'^([A-G])([b#]?)(m?)\Z', chord).groups()
    pc = (NOTE_PC[root] + {'b': -1, '#': 1, '': 0}[acc]) % 12
    R = 48 + pc
    return pc, [R, R + 7, R + 12, R + 12 + (3 if minor else 4), R + 19]

def voices(cell):
    bits = ord(cell) - 0x2800
    return [v for i, v in enumerate(VOICES) if bits >> i & 1]

def events(score):
    """(beat, channel, note, dur_beats, velocity) for every note, in the spec's timing."""
    out, t = [], score['offset'] * score['tempo'] / 60.0
    DRUM = {'kick': (36, .20, 105), 'snare': (38, .15, 100), 'hat': (42, .10, 75), 'anvil': (49, .25, 115)}
    for bar in score['bars']:
        pc, T = parse_chord(bar['chord'])
        for s, cell in enumerate(bar['cells']):
            now = t + s * 0.25
            for v in voices(cell):
                if v in DRUM: n, d, vel = DRUM[v]; out.append((now, 9, n, d, vel))
                elif v == 'guitar': out.append((now, 2, T[[0, 1, 2, 3, 4, 3, 2, 1][s // 2]], .22, 88))
                elif v == 'bass': out.append((now, 1, 36 + pc, .30, 95))
                elif v == 'bell': out.append((now, 3, (T[3] if s == 0 else T[4]) + 12, .40, 80))
                elif v == 'stab': out += [(now, 3, n, .12, 100) for n in (T[2], T[3], T[4])]
        t += 4.0
    return out

def orbit_to_midi(score, filename='orbit.mid'):
    from midiutil import MIDIFile
    midi = MIDIFile(numTracks=4)
    for tr in range(4):
        midi.addTempo(tr, 0, score['tempo'])
    midi.addProgramChange(1, 1, 0, 33)  # bass
    midi.addProgramChange(2, 2, 0, 25)  # nylon guitar
    midi.addProgramChange(3, 3, 0, 11)  # vibraphone: bell + stab
    track = {9: 0, 1: 1, 2: 2, 3: 3}
    for beat, ch, note, dur, vel in events(score):
        midi.addNote(track[ch], ch, note, beat, dur, vel)
    with open(filename, 'wb') as f:
        midi.writeFile(f)
    return filename

EXAMPLE = """orbit 0.1
tempo 124
offset 0.28
groove verse = ⡍⠀⠌⡀⠏⠀⠌⠀⡍⠀⠌⡀⠏⠀⡌⠀
groove drop  = ⡕⠀⠤⡀⠇⠀⠤⠀⡅⠀⠴⡀⠇⠀⡤⠀

F  verse
Em verse
Dm verse
Bb drop
"""

def test():
    g = '⡍⠀⠌⡀⠏⠀⠌⠀⡍⠀⠌⡀⠏⠀⡌⠀'
    ok, bad = 0, 0
    def expect(name, cond):
        nonlocal ok, bad
        print(('PASS ' if cond else 'FAIL ') + name); ok += cond; bad += not cond
    def rejects(text, line=None):
        try: parse_orbit(text)
        except ValueError as e: return line is None or str(e).startswith(f'line {line}:')
        return False
    expect('rest ⠀ = no voices', voices('⠀') == [])
    expect('⡍ = kick hat guitar bass', voices('⡍') == ['kick', 'hat', 'guitar', 'bass'])
    expect('⠏ = kick snare hat guitar', voices('⠏') == ['kick', 'snare', 'hat', 'guitar'])
    expect('⣿ = all eight', voices('⣿') == VOICES)
    expect('15-cell groove rejected', rejects(f'orbit 0.1\ntempo 120\ngroove a = {g[:15]}\n', 3))
    expect('space inside groove rejected', rejects(f'orbit 0.1\ntempo 120\ngroove a = {g[:3]} {g[3:]}\n', 3))
    expect('tempo 124.5 kept', parse_orbit(f'orbit 0.1\ntempo 124.5\nF {g}\n')['tempo'] == 124.5)
    expect('tempo 1..2 rejected with line', rejects('orbit 0.1\ntempo 1..2\n', 2))
    expect('non-ASCII groove name rejected', rejects(f'orbit 0.1\ntempo 120\ngroove café = {g}\n', 3))
    expect('tab separator rejected', rejects('orbit 0.1\ntempo\t120\n', 2))
    expect('U+2028 is not a line break', rejects(f'orbit 0.1\ntempo 120\u2028F {g}\n', 2))
    expect('leading blank line = bad header', rejects('\norbit 0.1\ntempo 120\n', 1))
    expect('unknown groove rejected', rejects('orbit 0.1\ntempo 120\nF nope\n', 3))
    expect('tempo out of range rejected', rejects(f'orbit 0.1\ntempo 300\nF {g}\n'))
    ev = events(parse_orbit(EXAMPLE))
    expect('example = 114 notes', len(ev) == 114)
    expect('first note at offset 0.28 s', abs(min(e[0] for e in ev) * 60 / 124 - 0.28) < 1e-9)
    expect('F bass = MIDI 41', (0.28 * 124 / 60, 1, 41, .30, 95) in ev)
    try:
        import io, tempfile, os
        p = os.path.join(tempfile.mkdtemp(), 'x.mid'); orbit_to_midi(parse_orbit(EXAMPLE), p)
        expect('MIDI file written', open(p, 'rb').read(4) == b'MThd')
    except ImportError:
        print('SKIP MIDI write (pip install midiutil)')
    print(f'{ok} passed, {bad} failed'); return bad == 0

if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        sys.exit(0 if test() else 1)
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(orbit_to_midi(parse_orbit(open(sys.argv[1], encoding='utf-8').read()), sys.argv[2]))
