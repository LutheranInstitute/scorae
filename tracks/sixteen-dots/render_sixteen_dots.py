# SIXTEEN DOTS · Yæl Méndez · #opensourceware — original pop/dance track.
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
# usage (from anywhere): python3 tracks/sixteen-dots/render_sixteen_dots.py  → out/sixteen-dots/{wav,mp3,json}
# Rhythm + harmony layer = sixteen-dots.orbit rendered via orbit.events() on the osw_score Rack;
# supersaw pads, lead hook, sub and reese layered on top (alloy_v2 template quality).
import json, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/sixteen-dots/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'sixteen-dots'; OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ROOT), str(ROOT / 'orbit')]
from scorae.rack import Rack, mtof
import orbit
from pedalboard import Pedalboard, Limiter, Gain

score = orbit.parse(open(HERE / 'sixteen-dots.orbit', encoding='utf-8').read())
ev, step = orbit.events(score)
BPM = score['tempo']; BAR = 16 * step; NB = len(score['bars'])
SEC = ['INTRO'] * 4 + ['VERSO'] * 8 + ['PRE'] * 4 + ['CORO'] * 8 + ['DROP'] * 8 + ['OUTRO'] * 4
assert len(SEC) == NB
LENGTH = NB * BAR + 2.5
R = Rack(LENGTH, BPM, sr=44100, seed=128)
sec_of = lambda t: SEC[min(NB - 1, int(t / BAR))]

# ---- 1. the .orbit layer (drums, guitar, bell, stab, bass, anvil) ----
for t, v, notes in ev:
    s = sec_of(t)
    if v == 'kick': R.kick(t)
    elif v == 'snare': R.put('clap', t, R.CLAP * (0.35 + 0.5 * ((t % BAR) / BAR) if s == 'CORO' else 0.8))
    elif v == 'hat': R.put('hat', t, R.CHAT * (0.22 if s == 'DROP' else 0.15), -0.2)
    elif v == 'guitar': R.pluck(notes[0] + 12, t, 0.13, 0.4 if int(t / step) % 4 else -0.4)
    elif v == 'bell': R.bell(notes[0], t, 0.07)
    elif v == 'stab': R.stab([m - 12 for m in notes], t, 0.17)
    elif v == 'bass':
        if s == 'DROP': R.reese(notes[0] + 12, t, step * 0.95, 0.30)
        else:
            R.sub(notes[0] + 12, t, step * (3.6 if s in ('VERSO', 'CORO') else 1.8), 0.24 if s == 'CORO' else 0.34)
            if s == 'PRE': R.reese(notes[0] + 12, t, step * 0.9, 0.08)
    elif v == 'anvil': orbit.anvil(R, t)

# ---- 2. layers on top: pads, sub, lead hook, fx ----
VOX = {'C': [60, 64, 67], 'Em': [59, 64, 67], 'Am': [57, 60, 64], 'F': [57, 60, 65], 'Dm': [57, 62, 65], 'G': [59, 62, 67]}
ROOT = {'C': 36, 'Em': 40, 'Am': 45, 'F': 41, 'Dm': 38, 'G': 43}
PADV = {'INTRO': 0.085, 'VERSO': 0.06, 'PRE': 0.065, 'CORO': 0.07, 'DROP': 0.05, 'OUTRO': 0.06}
# hook: 2-bar motif A (Am→F), answer A' (Dm→Em), repeat, last bar varied. (bar, 16th, midi, length in 16ths)
HOOK = [(0,0,69,2),(0,2,72,2),(0,4,76,3),(0,7,74,1),(0,8,72,2),(0,10,74,2),(0,12,76,4),
        (1,0,77,3),(1,3,76,1),(1,4,72,4),(1,10,69,2),(1,12,72,4),
        (2,0,69,2),(2,2,72,2),(2,4,74,3),(2,7,76,1),(2,8,77,2),(2,10,76,2),(2,12,74,4),
        (3,0,76,3),(3,3,74,1),(3,4,71,4),(3,10,67,2),(3,12,71,4)]
HOOK8 = HOOK + [(b + 4, p, m, d) for b, p, m, d in HOOK if b < 3] + [(7,0,79,3),(7,3,76,1),(7,4,74,2),(7,6,71,2),(7,8,76,8)]
first = {s: SEC.index(s) for s in dict.fromkeys(SEC)}
for b, bar in enumerate(score['bars']):
    t0, s, ch = b * BAR, SEC[b], bar['chord']; last = b + 1 == NB or SEC[b + 1] != s
    R.pad(VOX[ch], t0, BAR * 1.02, PADV[s] * (0.6 + 0.4 * (b - first['PRE']) / 3 if s == 'PRE' else 1), a=0.25, r=0.4)
    if s == 'DROP': R.pad([m + 12 for m in VOX[ch]], t0, BAR * 1.02, 0.035, a=0.02, r=0.3)
    if s in ('CORO', 'DROP'): R.sub(ROOT[ch], t0, BAR, 0.09 if s == 'CORO' else 0.42)
    if s == 'OUTRO' and b < NB - 1: R.sub(ROOT[ch], t0, BAR, 0.14)
    if s == 'PRE' and b == first['PRE']: R.riser(t0, 4 * BAR, 1.1)
    if s == 'CORO' and last: R.riser(t0, BAR, 1.2)
    if s == 'DROP' and b == first['DROP']: R.boom(t0, 0.7)
    if s == 'CORO' and b == first['CORO']: R.boom(t0, 0.35)
for sname, up, vol in [('CORO', 0, 0.16), ('DROP', 12, 0.13), ('DROP', 0, 0.12)]:
    for bb, p, m, d in HOOK8:
        R.lead(m + up, (first[sname] + bb) * BAR + p * step, d * step * 0.95, vol)
# outro: hook motif once more, soft, fading
for bb, p, m, d in HOOK[:12]:
    R.lead(m, (first['OUTRO'] + bb) * BAR + p * step, d * step * 0.95, 0.10)

# ---- 3. mix + master to ~ -14 LUFS, TP <= -1 ----
mix = R.mixdown(reverb=0.32, gains=dict(lead=1.0, pad=0.85))
fade = int(2.0 * R.sr); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
meter = pyln.Meter(R.sr)
def master(g):
    y = Pedalboard([Gain(g), Limiter(-2.3, 60)])(mix.T.astype(np.float32), R.sr).T
    return y
g = 0.0
for _ in range(6):
    y = master(g); L = meter.integrated_loudness(y); g += (-14.0 - L)
    if abs(-14.0 - L) < 0.15: break
print('gain', round(g, 2), 'LUFS', round(L, 2), 'peak dBFS', round(20 * np.log10(np.abs(y).max()), 2))
sf.write(OUT / 'sixteen-dots.wav', y, R.sr, subtype='PCM_24')

# ---- 4. report data: section RMS, band energy, kick times ----
sr = R.sr; mono = y.mean(1)
rms = {}
for s in dict.fromkeys(SEC):
    i0, i1 = first[s], first[s] + SEC.count(s)
    seg = mono[int(i0 * BAR * sr):int(i1 * BAR * sr)]
    rms[s] = round(float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12)), 2)
F = np.abs(np.fft.rfft(mono)) ** 2; f = np.fft.rfftfreq(len(mono), 1 / sr); tot = F.sum()
bands = {k: round(float(100 * F[(f >= a) & (f < b)].sum() / tot), 1) for k, (a, b) in
         dict(sub_20_60=(20, 60), low_60_120=(60, 120), phone_60_250=(60, 250), mid_250_2k=(250, 2000), high_2k_plus=(2000, 20000)).items()}
json.dump(dict(bpm=BPM, bar=BAR, bars=NB, length=LENGTH, sections=SEC, rms=rms, bands_pct=bands,
               kicks=sorted(t for t, _ in R.kicks), hats=sorted(t for t, v, _ in ev if v == 'hat'),
               anvils=sorted(t for t, v, _ in ev if v == 'anvil')), open(OUT / 'sixteen-dots.json', 'w'), indent=1)
print('RMS', rms); print('bands %', bands)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(OUT / 'sixteen-dots.wav'), '-codec:a', 'libmp3lame', '-b:a', '320k',
                '-metadata', 'title=Sixteen Dots', '-metadata', 'artist=Yæl Méndez · #opensourceware',
                '-metadata', 'comment=original · scoræ · Orbit Score 0.1', str(OUT / 'sixteen-dots.mp3')], check=True)
