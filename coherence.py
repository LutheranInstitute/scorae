"""scoræ · coherence.py · the coherence field for dyads, chords and .orbit tension curves (numpy only).

Mathematics from: Nathaniel A. Martin, «The Coherence Field: Harmony as the Geometry of Arithmetic»,
Zenodo preprint v1, 24 October 2026, DOI 10.5281/zenodo.23626366, CC BY 4.0. A PREPRINT, NOT PEER-REVIEWED.
This file is our own implementation written from the paper's definitions; it contains none of the paper's
scripts. What goes beyond the paper (12-TET chords, ratios above the octave, tension curves) is ours and is
marked "EXTENSION" below: the paper itself leaves tempered ratios and chords to a later note (Section 9).

    python3 coherence.py --test                       paper checks + unit tests (exit 1 on failure)
    python3 coherence.py tension song.orbit [--png out.png] [--svg out.svg] [--json out.json]
    python3 coherence.py chord C E G                  pitch classes (names or 0-11), close position
    python3 coherence.py chord 48 52 55 60            MIDI notes: a voicing
    python3 coherence.py dyads                        the twelve 12-TET intervals, ranked

Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
"""
import sys, os, re, json, math, zlib, struct
from math import gcd, log, sqrt
from functools import lru_cache
from itertools import product, combinations
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
CENT = log(2) / 1200                        # one cent in natural-log frequency
CITATION = ('Nathaniel A. Martin, "The Coherence Field: Harmony as the Geometry of Arithmetic", '
            'Zenodo preprint v1 (2026-10-24), doi:10.5281/zenodo.23626366, CC BY 4.0 (not peer-reviewed)')

# Defaults for 12-TET work (EXTENSION). 12-TET thirds sit ~14 cents from 5/4 and 6/5, so the spikes must be
# wide enough to reach them; at the paper's sub-cent widths every tempered third falls between spikes.
# Dyads: K = 6 and delta = 10 cents were picked from a small scan against the same twelve listener ratings
# the test uses (see docs/coherence.md), so that agreement is a calibration, not independent evidence.
TET_DELTA_CENTS = 10.0
DYAD_K = 6                                  # window: coprime p/q with q <= K
# Triads: exactly the window and width of the paper's Figure 6: |k0| <= 20, |k1|, |k2| <= 5, delta = 0.004.
TRIAD_B = 5
TRIAD_DELTA = 0.004

# ─────────────────────────────── two tones (paper §3, Definition 1; §7 weight) ───────────────────────────────

@lru_cache(maxsize=None)
def window(K, pmax_factor=2):
    """Coprime (p, q) with 1 <= q <= K and 1 <= p <= pmax_factor*K (paper: factor 2, the octave [1, 2])."""
    pq = [(p, q) for q in range(1, K + 1) for p in range(1, pmax_factor * K + 1) if gcd(p, q) == 1]
    a = np.array(pq, float)
    return a[:, 0], a[:, 1]

def terms(rho, K=DYAD_K, delta=None, scheme='p', weight=True):
    """The individual terms 1/(|q rho - p| + eps) of the field at ratio rho (>= 1).
    scheme 'p': eps = p*delta (spike width delta in log frequency) · 'q': eps = q*delta (width delta in ratio)
    · 'const': eps = delta. weight=True multiplies by sqrt(rho) (paper §7: the unique power that makes each
    term symmetric under swapping the two tones). delta is in natural-log units (use cents * CENT)."""
    if delta is None: delta = TET_DELTA_CENTS * CENT
    f = max(2, int(math.ceil(rho)) + 1)     # EXTENSION: widen p's range for ratios above the octave
    P, Q = window(K, f)
    eps = {'p': P, 'q': Q, 'const': np.ones_like(P)}[scheme] * delta
    t = 1.0 / (np.abs(Q * rho - P) + eps)
    return (sqrt(rho) * t if weight else t), P, Q

def field(rho, K=DYAD_K, delta=None, scheme='p', weight=True):
    """Coherence field C_K(rho) of two tones with frequency ratio rho = f2/f1. Ratios below 1 are swapped
    (with the sqrt(rho) weight this is the paper's mirror identity)."""
    rho = float(rho)
    if rho <= 0: raise ValueError('ratio must be positive')
    if rho < 1: rho = 1 / rho
    return float(np.sum(terms(rho, K, delta, scheme, weight)[0]))

def largest_term(rho, K, delta=0.0, scheme='const', weight=False):
    """The relation p/q whose term is largest at rho (paper §6: it names the nearest relation in the beat sense)."""
    t, P, Q = terms(rho, K, delta if delta else 1e-300, scheme, weight)
    i = int(np.argmax(t))
    return int(P[i]), int(Q[i])

def dyad_cents(cents, **kw):
    return field(2 ** (cents / 1200), **kw)

# ─────────────────────────────── n tones (paper §8) ───────────────────────────────

@lru_cache(maxsize=None)
def relations(n, B, K0):
    """Primitive integer vectors k = (k0, k1..k_{n-1}) up to sign, with (k1..) != 0, |k0| <= K0, |ki| <= B.
    Sign convention: the first nonzero of k1..k_{n-1} is positive."""
    rows = []
    for tail in product(range(-B, B + 1), repeat=n - 1):
        nz = [x for x in tail if x]
        if not nz or nz[0] < 0: continue
        g0 = 0
        for x in tail: g0 = gcd(g0, abs(x))
        for k0 in range(-K0, K0 + 1):
            if gcd(g0, abs(k0)) == 1: rows.append((k0,) + tail)
    k = np.array(rows, float)
    return k, np.sqrt(np.sum(k[:, 1:] ** 2, axis=1))

def field_n(ratios, B=TRIAD_B, K0=None, delta=None):
    """Coherence field of n tones: ratios = (rho_1..rho_{n-1}) = f_{i+1}/f_1. Sum over the window of
    1/(|k . (1, rho)| + |(k1..)| delta), the paper's Figure 6 regulariser (every resonance hyperplane gets the
    same width delta, in ratio units). K0 defaults to B*ceil(max rho)*(n-1), which is the paper's 20 for
    three tones in an octave with B = 5 (EXTENSION for wider voicings)."""
    r = np.asarray(ratios, float).ravel()
    n = len(r) + 1
    if delta is None: delta = TRIAD_DELTA
    if K0 is None: K0 = int(B * math.ceil(max(r.max(), 1.0)) * (n - 1))
    k, norm = relations(n, B, K0)
    beat = np.abs(k @ np.concatenate([[1.0], r]))
    return float(np.sum(1.0 / (beat + norm * delta)))

# ─────────────────────────────── 12-TET chords (EXTENSION) ───────────────────────────────

PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']

def pc_of(x):
    if isinstance(x, (int, np.integer)): return int(x) % 12
    s = str(x).strip()
    if re.fullmatch(r'-?\d+', s): return int(s) % 12
    m = re.fullmatch(r'([A-Ga-g])([#b]*)', s)
    if not m: raise ValueError(f'not a pitch class: {x!r}')
    return (PC[m[1].upper()] + m[2].count('#') - m[2].count('b')) % 12

def close_position(pcs):
    """Pitch classes → MIDI notes stacked upward from the first (the root) within one octave, from C4."""
    root = pc_of(pcs[0]); out = [60 + root]
    for x in pcs[1:]:
        m = 60 + pc_of(x)
        while m <= out[0]: m += 12
        out.append(m)
    return sorted(set(out))

def chord_score(notes=None, pcs=None):
    """Score a 12-TET chord. Give MIDI notes (a voicing) or pitch classes (close position from the first).
      field_n   the paper's n-tone field over the voicing (ratios to the lowest note); for three notes it uses
                the Figure 6 window, for more notes a smaller window (B = 4, then 3) to stay cheap
      triads    mean three-tone field over every 3-note subset (equals field_n for a triad). EXTENSION: it
                keeps chords of different sizes on one scale, so it is what the tension curve uses
      pairwise  mean sqrt(rho)-weighted dyad field over every pair (note: cannot tell major from minor,
                since both hold the same three intervals)"""
    if notes is None: notes = close_position(pcs)
    notes = sorted(set(int(m) for m in notes))
    if len(notes) < 2: return {'notes': notes, 'field_n': None, 'triads': None, 'pairwise': None}
    rat = lambda ns: [2 ** ((m - ns[0]) / 12) for m in ns[1:]]
    B = TRIAD_B if len(notes) <= 3 else (4 if len(notes) == 4 else 3)
    pair = [dyad_cents(100 * (b - a)) for i, a in enumerate(notes) for b in notes[i + 1:]]
    tri = [field_n(rat(list(t))) for t in combinations(notes, 3)] if len(notes) >= 3 else [None]
    return {'notes': notes, 'field_n': field_n(rat(notes), B=B) if len(notes) <= 6 else None,
            'triads': float(np.mean(tri)) if tri[0] is not None else None, 'pairwise': float(np.mean(pair))}

def chord_pcs(name):
    """Orbit chord symbol (C, F#, Bb, Am …) → pitch classes root, third, fifth (same rule as orbit.chord_tones)."""
    root = pc_of(name.rstrip('m')); third = 3 if name.endswith('m') and len(name) > 1 else 4
    return [root, (root + third) % 12, (root + 7) % 12]

# ─────────────────────────────── .orbit tension (EXTENSION) ───────────────────────────────

def _orbit():
    sys.path.insert(0, str(ROOT / 'orbit'))
    import orbit
    return orbit

def _sections(text, nbars):
    """Section label (last '// WORD' comment before the bar) and groove name for every bar line."""
    sec, out = '', []
    for raw in text.split('\n')[1:]:
        line = raw.strip()
        if line.startswith('//'):
            m = re.match(r'//\s*([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9–\- ]+?)(?:\s*[·(]|$)', line)
            if m and len(m[1].strip()) >= 2: sec = m[1].strip()
            continue
        if re.fullmatch(r'[A-G][b#]?m? +\S+', line):
            out.append((sec, line.split()[1]))
    if len(out) != nbars: return [('', '')] * nbars
    if not any(sec for sec, _ in out):          # no section comments: name sections by groove (alloy.orbit)
        out = [(g.rstrip('x').upper(), g) for _, g in out]
    return out

def tension(path_or_text):
    """Per bar: the chord (through orbit.parse, spelled as orbit.chord_tones spells it), its coherence and a
    tension index. All values are the three-tone field of the paper's Figure 6 on 12-TET pitches (EXTENSION).
      chord    = the bar's triad in close position
      motion   = mean three-tone field over the union of this bar's and the previous bar's pitch classes
                 (shared tones keep it high; a move to a far chord brings clashing triples and lowers it)
      tension  = (major - x) / (major - cluster), x = the mean of chord and motion, scaled between a held
                 major triad (0) and the chromatic cluster C-C#-D (1)."""
    orbit = _orbit()
    text = Path(path_or_text).read_text(encoding='utf-8') if os.path.exists(str(path_or_text)) else str(path_or_text)
    score = orbit.parse(text)
    bars = score['bars']; labels = _sections(text, len(bars))
    ref = chord_score(pcs=[0, 4, 7])['triads']; floor = chord_score(pcs=[0, 1, 2])['triads']
    cache, rows, prev = {}, [], None
    def pcs_of(name):
        root = orbit.chord_tones(name)[0]; third = 3 if name.endswith('m') else 4
        return [root, (root + third) % 12, (root + 7) % 12]
    def score_pcs(ps):
        key = tuple(sorted(ps))
        if key not in cache: cache[key] = chord_score(pcs=ps)
        return cache[key]
    for i, bar in enumerate(bars):
        name = bar['chord']; ps = pcs_of(name); c = score_pcs(ps)
        cur = set(ps)
        if prev is None or prev == cur: mo = c['triads']
        else: mo = score_pcs(sorted(prev | cur, key=lambda x: (x - ps[0]) % 12))['triads']
        t = (ref - 0.5 * (c['triads'] + mo)) / (ref - floor)
        rows.append({'bar': i + 1, 'chord': name, 'section': labels[i][0], 'groove': labels[i][1],
                     'chord_coherence': round(c['triads'], 1), 'motion_coherence': round(mo, 1),
                     'shared': len(cur & prev) if prev else 3, 'tension': round(t, 4)})
        prev = cur
    sections = []
    for r in rows:
        if not sections or sections[-1]['section'] != r['section']:
            sections.append({'section': r['section'], 'first_bar': r['bar'], 'tensions': []})
        sections[-1]['tensions'].append(r['tension'])
    for s_ in sections:
        s_['bars'] = len(s_['tensions']); s_['mean_tension'] = round(float(np.mean(s_.pop('tensions'))), 4)
    return {'tempo': score['tempo'], 'reference_major': round(ref, 1), 'floor_cluster': round(floor, 1),
            'mean_tension': round(float(np.mean([r['tension'] for r in rows])), 4), 'sections': sections, 'bars': rows}

# ─────────────────────────────── curve files (SVG + PNG, numpy + zlib only) ───────────────────────────────

def _esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def write_svg(res, path, title=''):
    rows = res['bars']; n = len(rows); W, H, L, R, T, Bm = max(640, 18 * n + 90), 300, 50, 20, 40, 60
    ts = [r['tension'] for r in rows]; hi = max(max(ts), 0.05) * 1.15
    X = lambda i: L + (i + 0.5) * (W - L - R) / n
    Y = lambda t: T + (1 - t / hi) * (H - T - Bm)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="monospace" font-size="10"><rect width="100%" height="100%" fill="#101114"/>',
         f'<text x="{L}" y="18" fill="#e8e4da" font-size="13">{_esc(title)} · tension per bar (coherence field)</text>',
         f'<text x="{L}" y="32" fill="#8a8f99">Martin 2026, doi:10.5281/zenodo.23626366 · preprint · 12-TET extension</text>']
    sec = None
    for i, r in enumerate(rows):
        if r['section'] != sec:
            sec = r['section']; x = L + i * (W - L - R) / n
            o.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H - Bm}" stroke="#3a3f4a"/>')
            o.append(f'<text x="{x + 3:.1f}" y="{T + 10}" fill="#8a8f99">{_esc(sec)}</text>')
        o.append(f'<text x="{X(i):.1f}" y="{H - Bm + 14}" fill="#e8e4da" text-anchor="middle" font-size="9">{_esc(r["chord"])}</text>')
    for x in res.get('sections', []):
        a, b = x['first_bar'] - 1, x['first_bar'] - 1 + x['bars']; ym = Y(x['mean_tension'])
        o.append(f'<line x1="{L + a * (W - L - R) / n + 3:.1f}" y1="{ym:.1f}" x2="{L + b * (W - L - R) / n - 3:.1f}" y2="{ym:.1f}" '
                 f'stroke="#7fb3d5" stroke-width="3" opacity="0.8"><title>{_esc(x["section"])} mean {x["mean_tension"]:.3f}</title></line>')
    pts = ' '.join(f'{X(i):.1f},{Y(t):.1f}' for i, t in enumerate(ts))
    o.append(f'<polyline points="{pts}" fill="none" stroke="#e06c5e" stroke-width="2"/>')
    o += [f'<circle cx="{X(i):.1f}" cy="{Y(t):.1f}" r="2.5" fill="#e0a458"/>' for i, t in enumerate(ts)]
    o.append(f'<line x1="{L}" y1="{Y(0):.1f}" x2="{W - R}" y2="{Y(0):.1f}" stroke="#6a6f7a" stroke-dasharray="3,3"/>')
    o.append(f'<text x="4" y="{Y(0) + 3:.1f}" fill="#8a8f99">0</text><text x="4" y="{Y(hi / 1.15) + 3:.1f}" fill="#8a8f99">{hi / 1.15:.2f}</text>')
    o.append(f'<text x="{L}" y="{H - 14}" fill="#8a8f99">bar 1 → {n} · 0 = major triad held · 1 = chromatic cluster · blue = section mean</text></svg>')
    Path(path).write_text('\n'.join(o), encoding='utf-8')

# 3x5 bitmap glyphs for the PNG labels
_G = {'0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001111001111',
      '4': '101101111001001', '5': '111100111001111', '6': '111100111101111', '7': '111001001001001',
      '8': '111101111101111', '9': '111101111001111', 'A': '010101111101101', 'B': '110101110101110',
      'C': '111100100100111', 'D': '110101101101110', 'E': '111100110100111', 'F': '111100110100100',
      'G': '111100101101111', 'm': '000000111111101', 'b': '100100110101110', '#': '101111101111101',
      '.': '000000000000010', ' ': '000000000000000'}

def _text(img, x, y, s, col, scale=2):
    for ch in s:
        g = _G.get(ch, _G[' '])
        for j in range(5):
            for i in range(3):
                if g[j * 3 + i] == '1':
                    img[y + j * scale:y + (j + 1) * scale, x + i * scale:x + (i + 1) * scale] = col
        x += 4 * scale

def _line(img, x0, y0, x1, y1, col, w=2):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for s in np.linspace(0, 1, n):
        x = int(round(x0 + s * (x1 - x0))); y = int(round(y0 + s * (y1 - y0)))
        img[max(0, y - w // 2):y + w - w // 2, max(0, x - w // 2):x + w - w // 2] = col

def write_png(res, path):
    rows = res['bars']; n = len(rows); W, H, L, R, T, Bm = max(640, 22 * n + 80), 300, 40, 16, 20, 50
    img = np.zeros((H, W, 3), np.uint8); img[:] = (16, 17, 20)
    ts = [r['tension'] for r in rows]; hi = max(max(ts), 0.05) * 1.15
    X = lambda i: L + (i + 0.5) * (W - L - R) / n
    Y = lambda t: T + (1 - t / hi) * (H - T - Bm)
    sec = None
    for i, r in enumerate(rows):
        if r['section'] != sec:
            sec = r['section']; x = int(L + i * (W - L - R) / n); img[T:H - Bm, x] = (58, 63, 74)
        _text(img, int(X(i)) - 4 * len(r['chord']) + 1, H - Bm + 8, r['chord'], (232, 228, 218))
    for x in res.get('sections', []):        # section mean as a blue bar
        a, b = x['first_bar'] - 1, x['first_bar'] - 1 + x['bars']
        ym = int(Y(x['mean_tension'])); img[ym - 1:ym + 2, int(L + a * (W - L - R) / n) + 3:int(L + b * (W - L - R) / n) - 3] = (127, 179, 213)
    y0 = int(Y(0)); img[y0, L:W - R:2] = (106, 111, 122)
    _text(img, 4, y0 - 4, '0', (138, 143, 153)); _text(img, 4, int(Y(hi / 1.15)) - 4, f'{hi / 1.15:.2f}', (138, 143, 153))
    for i in range(n - 1): _line(img, X(i), Y(ts[i]), X(i + 1), Y(ts[i + 1]), (224, 108, 94), 2)
    for i, t in enumerate(ts): _line(img, X(i), Y(t), X(i), Y(t), (224, 164, 88), 5)
    raw = b''.join(b'\x00' + img[y].tobytes() for y in range(H))
    chunk = lambda tag, data: struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

# ─────────────────────────────── listener data + tests ───────────────────────────────

# The twelve just dyads within an octave and two published listener sets, as the paper cites them (§9):
# Bowling, Purves & Gill (2018, PNAS 115:216) mean ratings 1-4, higher = more consonant; Schwartz, Howe &
# Purves (2003, J Neurosci 23:7160, Fig. 6) ordinal ranks, lower = more consonant. Both via the inconData R
# package of Harrison & Pearce (2020), CC0 (datasets bowl18, sch03). Numbers are data, restated here.
DYADS = [  # name, semitones, just ratio, bowl18 rating, sch03 rank
    ('m2', 1, (16, 15), 1.317, 12), ('M2', 2, (9, 8), 1.837, 9), ('m3', 3, (6, 5), 2.693, 7),
    ('M3', 4, (5, 4), 3.173, 5), ('P4', 5, (4, 3), 2.950, 4), ('TT', 6, (7, 5), 1.953, 8),
    ('P5', 7, (3, 2), 3.447, 3), ('m6', 8, (8, 5), 2.477, 6), ('M6', 9, (5, 3), 2.713, 5),
    ('m7', 10, (9, 5), 1.753, 9), ('M7', 11, (15, 8), 1.753, 11), ('P8', 12, (2, 1), 3.893, 2)]

def rank(a):
    a = np.asarray(a, float); r = np.empty(len(a)); r[np.argsort(a, kind='stable')] = np.arange(len(a))
    for v in np.unique(a): r[a == v] = r[a == v].mean()
    return r

def spearman(x, y): return float(np.corrcoef(rank(x), rank(y))[0, 1])

LAWS = {'thomae': ('1/q', 'q', False, lambda p, q: 1 / q),                 # eps = q delta, no weight
        'deriushkin': ('1/max(p,q)', 'p', False, lambda p, q: 1 / max(p, q)),  # eps = p delta, no weight
        'tenney': ('1/sqrt(pq)', 'p', True, lambda p, q: 1 / sqrt(p * q))}     # eps = p delta, sqrt(rho)

def listener_table(delta_cents=1e-4, K=64):
    """For each just dyad: the strength read off the field numerically (peak height at p/q times delta, for the
    paper's three regularisations), the exact strength law, and our 12-TET reading (field at 100*n cents)."""
    d = delta_cents * CENT; out = []
    for name, st, (p, q), b, s in DYADS:
        row = {'name': name, 'ratio': f'{p}/{q}', 'tet': dyad_cents(100 * st), 'bowl18': b, 'sch03': s}
        for key, (_, scheme, w, law) in LAWS.items():
            row[key] = field(p / q, K=K, delta=d, scheme=scheme, weight=w) * d
            row[key + '_law'] = law(p, q)
        out.append(row)
    return out

def run_tests(verbose=True):
    results = []
    def check(name, ok, info=''):
        results.append((name, bool(ok))); print(f"  {'PASS' if ok else 'FAIL'}  {name}{('  · ' + info) if info else ''}")

    print('Paper §9 · the twelve dyads within an octave vs two listener sets (paper: rank correlations 0.93 to 0.98)')
    tab = listener_table(); corr = []
    bowl = [r['bowl18'] for r in tab]; sch = [-r['sch03'] for r in tab]
    for key, (label, *_rest) in LAWS.items():
        err = max(abs(r[key] - r[key + '_law']) / r[key + '_law'] for r in tab)
        check(f'{label:11s} field peak × δ → strength law', err < 0.01, f'max error {100 * err:.3f}% (K=64, δ=1e-4 cent)')
        law = [r[key + '_law'] for r in tab]
        rb, rs = spearman(law, bowl), spearman(law, sch); corr += [rb, rs]
        check(f'{label:11s} ranks like listeners', rb > 0.9 and rs > 0.9, f'Bowling 2018 ρs={rb:.3f} · Schwartz 2003 ρs={rs:.3f}')
    check('the six correlations span 0.93–0.98, as the paper reports', round(min(corr), 2) == 0.93 and round(max(corr), 2) == 0.98,
          f'{min(corr):.3f} … {max(corr):.3f}')
    print('   dyads by Tenney strength 1/sqrt(pq):', ' > '.join(r['name'] for r in sorted(tab, key=lambda r: -r['tenney_law'])))
    print('   listeners (Bowling 2018)          :', ' > '.join(r['name'] for r in sorted(tab, key=lambda r: -r['bowl18'])))
    tet = [r['tet'] for r in tab]
    tb, tsch = spearman(tet, bowl), spearman(tet, sch)
    print(f"   12-TET field (EXTENSION, K={DYAD_K}, δ={TET_DELTA_CENTS:g}¢, calibrated on these same ratings):"
          f" Bowling ρs={tb:.3f} · Schwartz ρs={tsch:.3f}")
    print('   12-TET ranking                    :', ' > '.join(r['name'] for r in sorted(tab, key=lambda r: -r['tet'])))
    check('12-TET field still ranks positively with listeners (ρs > 0.7)', tb > 0.7 and tsch > 0.7)

    print('Theorems and identities')
    for p, q in [(3, 2), (5, 4), (7, 5)]:   # Theorem 1: C_K(rho) ~ (1/q)/|rho - p/q| as rho → p/q, eps = 0
        s = 1e-7; r = p / q + s
        t, _, _ = terms(r, K=12, delta=1e-300, scheme='const', weight=False)
        check(f'Theorem 1 strength 1/q at {p}/{q}', abs(np.sum(t) * s * q - 1) < 1e-3, f'C·|ρ−p/q|·q = {np.sum(t) * s * q:.6f}')
    g = np.linspace(1.3334, 1.6666, 2001)   # Theorem 2 at K = 4: 3/2 wins exactly between the mediants 7/5, 8/5
    win = np.array([largest_term(r, 4) == (3, 2) for r in g])
    inside = (g > 7 / 5) & (g < 8 / 5)
    check('Theorem 2 cell of 3/2 is (7/5, 8/5) at K=4', np.array_equal(win, inside))
    d = 1e-3 * CENT                         # §7 mirror, term by term: sqrt(1/r)/|q/r - p| == sqrt(r)/|q - p r|
    r = 1.37; P, Q = window(8)
    a = np.sqrt(1 / r) / np.abs(Q / r - P); b = np.sqrt(r) / np.abs(Q - P * r)
    check('§7 mirror identity with the sqrt(rho) weight', np.allclose(a, b, rtol=1e-12))
    a0 = 1 / np.abs(Q / r - P); b0 = 1 / np.abs(Q - P * r)
    check('§7 … and it fails without the weight', not np.allclose(a0, b0, rtol=1e-3))
    check('Theorem 3 Tenney peak 1/(sqrt(pq) δ) at 5/3', abs(field(5 / 3, K=24, delta=d) * d * sqrt(15) - 1) < 0.05,
          f'{field(5 / 3, K=24, delta=d) * d * sqrt(15):.4f}')

    print('n tones (§8)')
    k, _ = relations(3, 5, 20)
    thru = [tuple(int(v) for v in row) for row in k if row[0] * 4 + row[1] * 5 + row[2] * 6 == 0]
    check('ten resonance lines of the window meet at 4:5:6', len(thru) == 10, f'{len(thru)} lines, incl. (1,-2,1): {(1, -2, 1) in [(-a, -b, -c) for a, b, c in thru] + thru}')
    two = field_n([1.5], B=8, K0=16, delta=1e-3)
    k2, nrm = relations(2, 8, 16)
    ref = np.sum(1 / (np.abs(k2[:, 0] + k2[:, 1] * 1.5) + nrm * 1e-3))
    check('n=2 reduces to the two-tone sum (eps = q δ)', abs(two - ref) < 1e-9 and (k2[:, 1] > 0).all())
    check('just 4:5:6 outscores 12-TET C-E-G (narrow δ)', field_n([5 / 4, 3 / 2], delta=1e-4) > field_n([2 ** (4 / 12), 2 ** (7 / 12)], delta=1e-4))

    print('12-TET chords (EXTENSION · the paper leaves tempered chords to a later note)')
    S = lambda *p: chord_score(pcs=list(p))['field_n']
    v = {k: S(*p) for k, p in {'major': 'CEG', 'minor': 'ACE', 'sus4': 'CFG', 'dim': 'BDF', 'aug': ['C', 'E', 'G#'],
                                'cluster': ['C', 'C#', 'D']}.items()}
    print('   triads by field_n:', ' > '.join(f'{k} {v[k]:.0f}' for k in sorted(v, key=lambda k: -v[k])))
    check('major > minor, augmented and cluster; cluster lowest', v['major'] > v['minor'] > v['aug'] > v['cluster'] and min(v, key=v.get) == 'cluster')
    check('transposition invariant', abs(S('D', 'F#', 'A') - v['major']) < 1e-6)
    check('MIDI voicing = pitch classes in close position', abs(chord_score(notes=[60, 64, 67])['field_n'] - v['major']) < 1e-9)
    c4 = chord_score(pcs=['C', 'E', 'G', 'A'])
    check('4-note chord: triads = mean of its four triads', abs(c4['triads'] - np.mean([S(*t) for t in ('CEG', 'CEA', 'CGA', 'EGA')])) < 1e-6)
    check('P5 > TT and P8 > m2 in 12-TET', dyad_cents(700) > dyad_cents(600) and dyad_cents(1200) > dyad_cents(100))

    print('orbit tension')
    res = tension('orbit 0.1\ntempo 120\nC ⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀\nAm ⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀\nF# ⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀\n')
    t = [r['tension'] for r in res['bars']]; mo = [r['motion_coherence'] for r in res['bars']]
    check('held major = 0 · minor bar > 0 · the tritone-away move has the lowest motion coherence',
          abs(t[0]) < 1e-9 and t[1] > 0 and mo[2] < mo[1] < mo[0], f"tension {t} · motion {mo}")
    al = ROOT / 'orbit' / 'alloy.orbit'
    if al.exists():
        ra = tension(al); check('alloy.orbit parses and scores every bar', len(ra['bars']) == len(_orbit().parse(al.read_text(encoding='utf-8'))['bars']))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        write_png(res, f'{tmp}/c.png'); write_svg(res, f'{tmp}/c.svg')
        png = Path(f'{tmp}/c.png').read_bytes()
        check('PNG and SVG curves write', png[:8] == b'\x89PNG\r\n\x1a\n' and '<polyline' in Path(f'{tmp}/c.svg').read_text())

    bad = [r[0] for r in results if not r[1]]
    print(f"\n{len(results) - len(bad)}/{len(results)} passed" + (f" · FAILED: {bad}" if bad else ''))
    return not bad

# ─────────────────────────────── CLI ───────────────────────────────

def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__); return 0
    if argv[0] == '--test':
        return 0 if run_tests() else 1
    if argv[0] == 'dyads':
        for st in range(13):
            print(f'{st:2d} st  {NAMES[st % 12]:2s}  {dyad_cents(100 * st):9.2f}')
        return 0
    if argv[0] == 'chord':
        args = argv[1:]
        r = chord_score(notes=[int(a) for a in args]) if all(re.fullmatch(r'\d+', a) and int(a) > 11 for a in args) else chord_score(pcs=args)
        print(json.dumps(r)); return 0
    if argv[0] == 'tension':
        src = argv[1]; opts = dict(zip(argv[2::2], argv[3::2]))
        res = tension(src)
        print(f"# {src} · {res['tempo']:g} BPM · reference (major triad) = {res['reference_major']}")
        print(f"# {CITATION}")
        print(f"{'bar':>4} {'section':<22} {'chord':<5} {'coh':>7} {'motion':>7} {'shared':>6} {'tension':>8}")
        for r in res['bars']:
            print(f"{r['bar']:>4} {r['section'][:22]:<22} {r['chord']:<5} {r['chord_coherence']:>7.1f} {r['motion_coherence']:>7.1f} "
                  f"{r['shared']:>6} {r['tension']:>8.4f}  {'█' * int(round(r['tension'] * 100))}")
        print('# sections: ' + ' · '.join(f"{x['section'] or '—'} (bar {x['first_bar']}, {x['bars']}) {x['mean_tension']:.3f}" for x in res['sections']))
        print(f"# mean tension {res['mean_tension']:.3f}")
        title = Path(src).stem
        if '--png' in opts: write_png(res, opts['--png']); print('wrote', opts['--png'])
        if '--svg' in opts: write_svg(res, opts['--svg'], title); print('wrote', opts['--svg'])
        if '--json' in opts: Path(opts['--json']).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8'); print('wrote', opts['--json'])
        return 0
    print(__doc__); return 2

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
