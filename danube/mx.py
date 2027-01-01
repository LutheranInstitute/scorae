"""danube/mx.py · read Strauss's notes out of a MusicXML score into danube/measures.json.

Strauss II, An der schönen blauen Donau, Op. 314 (public domain), in his own piano version (Vienna: C. A. Spina, 1867,
plate C.S. 19,216). We read the Noctave edition (CC0 1.0), which is a MuseScore transcription proofread against Spina 1867:
    https://noctavepiano.com/en/sheet-music/strauss-beau-danube-bleu/
    https://noctavepiano.com/partitions/strauss-beau-danube-bleu/strauss-beau-danube-bleu.mxl
The .mxl itself is NOT in this repo: download it yourself, then

    python3 danube/mx.py path/to/strauss-beau-danube-bleu.mxl      (a .mxl zip or a plain .musicxml both work)

measures.json = one entry per measure: {"n", "key"?, "time"?, "tempo"?, "words", "notes": [[start_q, dur_q, midi, staff], …]}
(start and duration in quarter notes, staff 1 = right hand, 2 = left hand). Only the first part is read.
SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
"""
import xml.etree.ElementTree as ET, json, sys, zipfile
from pathlib import Path

S = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def load(path):
    if zipfile.is_zipfile(path):                                      # .mxl: find the root file via META-INF/container.xml
        with zipfile.ZipFile(path) as z:
            try:
                c = ET.fromstring(z.read('META-INF/container.xml'))
                name = next(e.get('full-path') for e in c.iter() if e.tag.endswith('rootfile'))
            except KeyError:
                name = next(n for n in z.namelist() if n.endswith(('.xml', '.musicxml')) and not n.startswith('META-INF'))
            return ET.fromstring(z.read(name))
    return ET.parse(path).getroot()


def measures(root):
    p = root.findall('part')[0]; div = 1; out = []
    for m in p.findall('measure'):
        a = m.find('attributes'); info = {}
        if a is not None:
            if a.find('divisions') is not None: div = int(a.find('divisions').text)
            k = a.find('key/fifths'); t = a.find('time')
            if k is not None: info['key'] = int(k.text)
            if t is not None: info['time'] = t.find('beats').text + '/' + t.find('beat-type').text
        snd = m.find('.//sound')
        if snd is not None and snd.get('tempo'): info['tempo'] = snd.get('tempo')
        words = [w.text for w in m.findall('.//words') if w.text]
        pos = 0; last = 0; notes = []
        for el in m:
            if el.tag == 'backup': pos -= int(el.find('duration').text)
            elif el.tag == 'forward': pos += int(el.find('duration').text)
            elif el.tag == 'note':
                d = int(el.find('duration').text) if el.find('duration') is not None else 0
                ch = el.find('chord') is not None
                st = int(el.find('staff').text) if el.find('staff') is not None else 1
                start = last if ch else pos
                if el.find('pitch') is not None:
                    pi = el.find('pitch'); alt = pi.find('alter')
                    midi = 12 * (int(pi.find('octave').text) + 1) + S[pi.find('step').text] + (int(float(alt.text)) if alt is not None else 0)
                    notes.append((start / div, d / div, midi, st))
                if not ch: last = pos; pos += d
        out.append({'n': m.get('number'), **info, 'words': words, 'notes': notes})
    return out


if __name__ == '__main__':
    if len(sys.argv) != 2: print(__doc__); sys.exit(2)
    root = load(sys.argv[1]); print('parts', len(root.findall('part')))
    out = measures(root)
    dest = Path(__file__).resolve().parent / 'measures.json'
    json.dump(out, open(dest, 'w'))
    for o in out:
        if 'key' in o or 'time' in o or o['words']: print(o['n'], o.get('key'), o.get('time'), o.get('tempo'), o['words'])
    print('total measures', len(out), '→', dest)
