# El Danubio azul · Orbit — classical, on real samples.
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
# usage (from anywhere): sh tracks/danubio-azul/samples/fetch.sh && python3 tracks/danubio-azul/render_vsco.py  → out/danubio-azul/{wav,mp3,mid,json}
# Johann Strauss II, Op. 314 (1867), public domain; edition: Spina 1867 via Noctave. arr. Yæl Méndez · #opensourceware.
# Accompaniment = danubio.orbit (orbit 0.2-draft: 6/8 intro, 3/4 waltz, swing viennese) via orbit.events();
# melody + harmony = the real Strauss bars (danube/measures.json). Sound = scorae/sampler.py playing
# VS Chamber Orchestra 2: Community Edition (Versilian Studios, CC0 1.0), pinned commit in samples/CREDITS.md.
# Voice map: kick→timpani · hat→violin tremolo · guitar→harp · bell→glockenspiel · stab→string chords (pizz when soft)
#            bass→contrabass + cello pizz · anvil→crash cymbal · snare unused. No synths, no sidechain.
import sys, os, json, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/danubio-azul/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'danubio-azul'; OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ROOT / 'orbit'), str(ROOT / 'scorae')]
import orbit, orbit_midi
from sampler import Instrument, Bus, parse_sfz
from pedalboard import Pedalboard, Reverb, Compressor, HighpassFilter, LowShelfFilter, Gain, Limiter

SR = 44100; V = os.environ.get('VSCO_DIR', str(HERE / 'samples'))   # fetched by samples/fetch.sh, never committed
S = orbit.parse(open(HERE / 'danubio.orbit', encoding='utf-8').read())
PLAN = json.load(open(HERE / 'plan.json')); NB = len(S['bars']); assert NB == len(PLAN)
M = {o['n']: o for o in json.load(open(ROOT / 'danube' / 'measures.json'))}
ev, _ = orbit.events(S)
START = [b['start'] for b in S['bars']]; Qb = [60 / b['tempo'] for b in S['bars']]; BARLEN = [len(b['cells']) * b['step'] for b in S['bars']]
SEC = [p['section'] for p in PLAN]; ORDER = list(dict.fromkeys(SEC))
END = S['length']; LENGTH = END + 3.0
def bar_of(t): return max(0, min(NB - 1, int(np.searchsorted(START, t + 1e-9, 'right') - 1)))
def sw(q, b):                                     # beat position → seconds, same swing rule as the .orbit
    return START[b] + (q + orbit.SWING[S['bars'][b]['swing']][min(int(q), 2)]) * Qb[b]

I = {k: Instrument(f'{V}/{f}.sfz', SR, seed=i) for i, (k, f) in enumerate([
    ('vln', 'ViolinEnsSusVib'), ('vln2', 'ViolinEnsSusVib'), ('trem', 'ViolinEnsTrem'), ('vpizz', 'ViolinEnsPizz'),
    ('vc', 'CelloEnsSusVib'), ('vcpizz', 'CelloEnsPizz'), ('cb', 'ContrabassPizz'), ('harp', 'Harp'),
    ('glock', 'Glockenspiel'), ('horn', 'FHornSus'), ('timp', 'Timpani')])}
cym = [dict(sample=f'cymbal-crash1_{d}_rr{k}.wav', lovel=lo, hivel=hi, seq_length=2, seq_position=k) for d, lo, hi in [('mf', 0, 95), ('ff', 96, 127)] for k in (1, 2)]
I['cym'] = Instrument(regions=parse_sfz(''.join('<group>\nseq_length=2\n' + ''.join(
    f"<region>\nsample={r['sample']}\nlovel={r['lovel']}\nhivel={r['hivel']}\nseq_position={r['seq_position']}\npitch_keycenter=60\nampeg_release=4\n"
    for r in cym if r['lovel'] == lo) for lo in (0, 96)), f'{V}/Percussion'), sr=SR, name='crash')
B = {k: Bus(LENGTH, SR) for k in ['vln1', 'vln2', 'vc', 'trem', 'pizz', 'bass', 'harp', 'glock', 'horn', 'timp', 'cym']}
PAN = dict(vln1=-0.45, vln2=-0.15, vc=0.35, trem=-0.3, pizz=0.1, bass=0.5, harp=0.6, glock=0.3, horn=0.15, timp=0.0, cym=-0.2)
DYN = {'DELTA': 34, 'W1': 78, 'PUERTAS DE HIERRO': 62, 'BELGRADO–BUDAPEST': 82, 'BRATISLAVA': 52, 'VIENA': 112, 'MANANTIAL': 46}
SG = {'DELTA': 1.5, 'W1': 5.5, 'PUERTAS DE HIERRO': 5.5, 'BELGRADO–BUDAPEST': 3.5, 'BRATISLAVA': 5.0, 'VIENA': -2.0, 'MANANTIAL': 11.0}  # dB, evens out the sample layers
def put(bus, inst, t, note, vel, dur, gain=1.0, **kw):
    gain *= 10 ** (SG[SEC[bar_of(t)]] / 20)
    B[bus].put(I[inst], t, int(note), int(max(1, min(127, vel))), dur, pan=PAN[bus], gain=gain, **kw)
TIMP, CYM = [], []

# ---- 1. the .orbit layer ----
hat_runs = {}
for t, v, notes in ev:
    b = bar_of(t); s = SEC[b]; d = DYN[s]; step = S['bars'][b]['step']
    if v == 'bass':
        put('bass', 'cb', t, notes[0], d * 0.95, 0.35, max_len=2.5)
        put('bass', 'vcpizz', t, notes[0] + 12, d * 0.8, 0.3, max_len=2.0, gain=0.6)
    elif v == 'stab':
        soft = s in ('PUERTAS DE HIERRO', 'BRATISLAVA', 'DELTA', 'MANANTIAL')
        for m in notes:
            m2 = m + 12 if m < 55 else m
            if soft: put('pizz', 'vpizz', t, m2, d * 0.9, 0.25, max_len=1.5)
            else: put('vln2', 'vln2', t, m2, d * 0.8, Qb[b] * 0.55, release=0.18, trim=True)
        if s == 'VIENA':
            for m in notes: put('horn', 'horn', t, m, d * 0.7, Qb[b] * 0.55, release=0.2, trim=True, gain=0.5)
    elif v == 'guitar': put('harp', 'harp', t, notes[0] + 12, d * 0.75, 0.4, max_len=2.5)
    elif v == 'bell': put('glock', 'glock', t, notes[0], d * 0.6, 0.5, max_len=2.5)
    elif v == 'kick':
        put('timp', 'timp', t, 38 + (orbit.chord_tones(S['bars'][b]['chord'])[0] - 2) % 12, 64 if s == 'MANANTIAL' else d * 0.85, 0.6, max_len=3.5); TIMP.append(t)
    elif v == 'anvil': put('cym', 'cym', t, 60, 110, 0.5, max_len=4.5); CYM.append(t)
    elif v == 'hat': hat_runs.setdefault(b, []).append(t)

def voiced(ms, lo=52, hi=76):
    out = set()
    for m in ms:
        while m < lo: m += 12
        while m > hi: m -= 12
        out.add(m)
    return sorted(out)

# ---- 2. the real Strauss bars ----
for b, p in enumerate(PLAN):
    t0 = START[b]; s = p['section']; d = DYN[s]; q = Qb[b]; L = BARLEN[b]
    notes = M[str(p['measure'])]['notes']; rh, lh = {}, {}
    for st, dur, mi, staff in notes: (rh if staff == 1 else lh).setdefault(st, []).append((mi, dur))
    if p['groove'] == 'rest': continue
    if b in hat_runs:                                   # hat dots → a held violin tremolo across them
        ts = hat_runs[b]; a, z = min(ts), max(ts) + S['bars'][b]['step']
        if p['meter'] == '6/8': tr = sorted({m for v in rh.values() for m, _ in v} | {57})
        else:
            tr = [m for m in voiced([x for v in lh.values() for x, _ in v if True], 60, 79)][-3:] or [69]
        for m in tr: put('trem', 'trem', a, m, d * (0.95 if s == 'DELTA' else 0.75), z - a + 0.05, release=0.5 if s == 'DELTA' else 0.25)
    if p['meter'] == '6/8':                             # the dawn: horn call + low strings, pp
        for st, v in lh.items():
            for m, dur in v:
                if m >= 81: continue
                mm = m + 12 if m < 45 else m
                put('horn', 'horn', t0 + st * q, mm, 40 + 6 * (p['measure'] - 1), max(dur, 0.5) * q + 0.2, align=True, release=0.6)
        put('vc', 'vc', t0, 45, 30, L + 0.1, align=True, release=0.9); put('vc', 'vc', t0, 52, 26, L + 0.1, align=True, release=0.9)
        continue
    ch = [m for st, v in lh.items() for m, _ in v if st >= 0.5] or [m for v in lh.values() for m, _ in v]
    if not ch: _, T = orbit.chord_tones(p['chord']); ch = T[1:4]
    pad = voiced(ch)
    for m in pad:                                       # sustained harmony: violas/2nd violins high, cellos low
        put('vc' if m < 57 else 'vln2', 'vc' if m < 57 else 'vln2', t0, m, d * 0.55, L + 0.05, align=True, release=0.5,
            gain=0.5 if m >= 57 else 0.7)
    if s == 'DELTA':                                    # the A–G–E vamp, cellos
        for st, v in lh.items():
            for m, dur in v: put('vc', 'vc', t0 + st * q, m, 48 + 8 * (p['measure'] - 42), L * 0.95, align=True)
        continue
    for st, v in rh.items():                            # melody: 1st violins (+ horns and glock by section)
        t = sw(st, b); top = max(v); dd = max(top[1], 0.5) * q
        put('vln1', 'vln', t, top[0], d, dd + 0.12, align=True, release=0.35)
        if s == 'VIENA': put('horn', 'horn', t, top[0] - 12, d * 0.85, dd + 0.1, align=True, release=0.3, gain=0.8)
        if s in ('W1', 'MANANTIAL', 'BELGRADO–BUDAPEST') and (st == 0 or s == 'MANANTIAL'):
            put('glock', 'glock', t, top[0] + (12 if top[0] < 67 else 0), d * 0.5, 0.4, max_len=2.0, gain=0.6)
    if s == 'MANANTIAL' and p['measure'] == 436:        # the spring: D major held into the tail
        for m in (50, 57, 62, 66, 69, 74):
            put('vc' if m < 57 else 'vln2', 'vc' if m < 57 else 'vln2', t0, m, 44, LENGTH - t0 - 1.2, align=True, release=1.2)
        put('horn', 'horn', t0, 62, 34, LENGTH - t0 - 1.4, align=True, release=1.2, gain=0.6)

# ---- 3. mix: section gains → gentle bus compression → concert hall (~25 % wet) → −16 LUFS ----
G = dict(vln1=1.0, vln2=0.55, vc=0.6, trem=0.55, pizz=0.6, bass=0.85, harp=0.5, glock=0.32, horn=0.35, timp=0.6, cym=0.25)
dry = sum(B[k].y * g for k, g in G.items())
dry = Pedalboard([HighpassFilter(28), LowShelfFilter(120, -1.0), Compressor(-20, 1.6, 40, 300)])(dry.T.astype(np.float32), SR)
hall = Pedalboard([Reverb(room_size=0.88, damping=0.45, wet_level=0.25, dry_level=0.75, width=1.0)])(dry, SR).T
fade = int(1.5 * SR); hall[-fade:] *= np.linspace(1, 0, fade)[:, None]
hall = hall[:int(LENGTH * SR)]
meter = pyln.Meter(SR); g = -16.0 - meter.integrated_loudness(hall)
y = hall * 10 ** (g / 20)
def tp(x):                                           # 4× oversampled true peak, dBTP
    from scipy.signal import resample_poly
    return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max())
pk = tp(y); lim = False; print('pre-limit true peak', round(pk, 2))
if os.environ.get('PEAKDBG'):
    i = int(np.abs(y).max(1).argmax()); print('peak at', i / SR, 's bar', bar_of(i / SR) + 1)
    for k in B: w = B[k].y[max(0, i - 2000):i + 2000] * G[k] * 10 ** (g / 20); print(k, round(float(np.abs(w).max()), 3))
if pk > -1.0:                                        # only a safety ceiling, long release: no pumping
    y = Pedalboard([Limiter(-1.6, 400)])(y.T.astype(np.float32), SR).T; lim = True
    y *= 10 ** ((-16.0 - meter.integrated_loudness(y)) / 20); pk = tp(y)
print('LUFS', round(meter.integrated_loudness(y), 2), 'true peak dBTP', round(pk, 2), 'safety limiter', lim)
sf.write(str(OUT / 'danubio-vsco.wav'), y.astype(np.float32), SR, subtype='PCM_24')

# ---- 4. report data ----
mono = y.mean(1); rms = {}
for s in ORDER:
    i0 = SEC.index(s); i1 = i0 + SEC.count(s); e = START[i1] if i1 < NB else END
    seg = mono[int(START[i0] * SR):int(e * SR)]; rms[s] = round(float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12)), 2)
print('RMS', rms, '| loudest', max(rms, key=rms.get))
json.dump(dict(bars=NB, length=LENGTH, end=END, starts=START, barlen=BARLEN, steps=[b['step'] for b in S['bars']],
               meters=[b['meter'] for b in S['bars']], sections=SEC, rms=rms, timpani=TIMP, cymbal=CYM,
               downbeats=[START[b] for b in range(NB) if 'bass' in orbit.voices(S['bars'][b]['cells'][0])],
               hats=sorted(t for t, v, _ in ev if v == 'hat'), harp=sorted(t for t, v, _ in ev if v == 'guitar'), plan=PLAN),
          open(OUT / 'danubio.json', 'w'), indent=1, ensure_ascii=False)
TITLE = 'El Danubio azul · Orbit'; ART = 'Johann Strauss II · arr. Yæl Méndez · #opensourceware'
CMT = ('Johann Strauss II, Op. 314 (1867), public domain · edition: Spina 1867 via Noctave · Samples: VS Chamber Orchestra 2: '
       'Community Edition, Versilian Studios (Sam Gossner, Simon Dalzell), CC0 1.0 · Orbit Score 0.2-draft (proposal)')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(OUT / 'danubio-vsco.wav'), '-codec:a', 'libmp3lame', '-b:a', '320k',
                '-metadata', f'title={TITLE}', '-metadata', f'artist={ART}', '-metadata', 'composer=Johann Strauss II',
                '-metadata', f'comment={CMT}', str(OUT / 'danubio.mp3')], check=True)

# ---- 5. MIDI: the .orbit accompaniment (orbit_midi: 6/8 ♩=84 → 3/4 ♩=168) + the Strauss melody ----
from midiutil import MIDIFile
sm = orbit_midi.parse_orbit(open(HERE / 'danubio.orbit', encoding='utf-8').read())
mid = MIDIFile(numTracks=5); beat0 = [sum(len(x['cells']) / 4 for x in sm['bars'][:i]) for i in range(NB)]
orbit_midi_events = orbit_midi.events(sm)
import types; tmp = MIDIFile(numTracks=4)
for tr in range(5): mid.addTempo(tr, 0, sm['bars'][0]['tempo'])
last = None
for i, bar in enumerate(sm['bars']):
    if (bar['tempo'], bar['meter']) != last:
        for tr in range(5): mid.addTempo(tr, beat0[i], bar['tempo'])
        num, den = {'3/4': (3, 2), '6/8': (6, 3)}[bar['meter']]; mid.addTimeSignature(0, beat0[i], num, den, 24 if den == 2 else 36)
        last = (bar['tempo'], bar['meter'])
mid.addTrackName(4, 0, 'Strauss melody (Spina 1867)')
for ch, prog in [(1, 45), (2, 46), (3, 9), (4, 48)]: mid.addProgramChange(ch, ch, 0, prog)   # pizz, harp, glockenspiel, strings
for beat, ch, note, dur, vel in orbit_midi_events: mid.addNote({9: 0, 1: 1, 2: 2, 3: 3}[ch], ch, note, beat, dur, vel)
for b, p in enumerate(PLAN):
    rh = {}
    for st, dur, mi, staff in M[str(p['measure'])]['notes']:
        if staff == (2 if p['meter'] == '6/8' else 1): rh.setdefault(st, []).append((mi, dur))
    for st, v in rh.items():
        top = max(v) if p['meter'] != '6/8' else min(v)
        if top[0] >= 81: continue
        pos = st if p['meter'] == '6/8' else (sw(st, b) - START[b]) / Qb[b]
        mid.addNote(4, 4, top[0], beat0[b] + pos, max(top[1], 0.25), min(127, DYN[p['section']] + 10))
with open(OUT / 'danubio.mid', 'wb') as f: mid.writeFile(f)
print('ok')
