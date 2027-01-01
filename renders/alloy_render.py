# ALLOY — an original track built on the Titanium recipe, with one variable inverted.
# Verse F major (F – C/E – Dm – B♭), chorus/drop D minor: Gm – B♭ – F – Dm (iv–VI–III–i)
# Roots 7→10→5→2: +3 −5 −3 +5 = 0 (closed path). Voice-leading 2-1-2-1 (no jolt: the inverted variable).
# 124 BPM, kick cut in chorus, released in drop. All material generated here.
# Usage:  python3 renders/alloy_render.py [OUT_DIR]    → OUT_DIR/alloy.wav + alloy.mp3 (default: out/ in the repo)
# SPDX-License-Identifier: GPL-3.0-only · audio it renders: CC BY 4.0 · Yæl Méndez · #opensourceware · Lutheran Institute
import numpy as np
from scipy.signal import lfilter, fftconvolve
import wave, subprocess
import sys, os
from pathlib import Path
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'out'
os.makedirs(OUT, exist_ok=True)

SR = 44100; BPM = 124; BEAT = 60 / BPM; BAR = BEAT * 4; S16 = BEAT / 4
rng = np.random.default_rng(2027)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)

VERSE = dict(ch=[[57,60,65],[55,60,64],[57,62,65],[58,62,65]], bass=[41,40,38,34])
CHORUS = dict(ch=[[55,58,62],[58,62,65],[57,60,65],[57,62,65]], bass=[43,46,41,38])
FORM = [('intro',4),('verse',8),('chorus',8),('drop',8),('verse',8),('chorus',8),('drop',16),('outro',4)]
NBARS = sum(n for _, n in FORM)
N = int((NBARS * BAR + 4) * SR)
bus = {k: np.zeros(N) for k in ['pad','pluck','bass','kick','hat','lead','stab','fx']}

def env(n, a, r):
    e = np.ones(n); ai = max(1, int(a*SR)); ri = max(1, int(r*SR))
    e[:ai] = np.linspace(0, 1, ai)[:n] if ai <= n else np.linspace(0,1,n)
    if ri < n: e[-ri:] *= np.linspace(1, 0, ri)
    return e

def osc(kind, f, n, det=0.0):
    t = np.arange(n) / SR
    ph = (f * (1 + det) * t) % 1
    if kind == 'sine': return np.sin(2*np.pi*ph)
    if kind == 'saw': return 2*ph - 1
    if kind == 'sq': return np.sign(np.sin(2*np.pi*ph))
    if kind == 'tri': return 2*np.abs(2*ph-1) - 1

def lp(x, fc):
    a = np.exp(-2*np.pi*fc/SR); return lfilter([1-a], [1, -a], x)

def add(b, t, x):
    i = int(t*SR); j = min(N, i+len(x)); bus[b][i:j] += x[:j-i]

def note(b, m, t, dur, kind, vol, fc=4000, a=0.005, r=0.05, unison=False):
    n = int((dur + r) * SR)
    x = osc(kind, mtof(m), n)
    if unison: x = (x + osc(kind, mtof(m), n, 0.006) + osc(kind, mtof(m), n, -0.006)) / 3
    add(b, t, lp(x, fc) * env(n, a, r) * vol)

def kick(t):
    n = int(0.4*SR); tt = np.arange(n)/SR
    f = 45 + 110*np.exp(-tt*28); ph = 2*np.pi*np.cumsum(f)/SR
    add('kick', t, np.sin(ph) * np.exp(-tt*7) * 0.9)

def hat(t, vol=0.12, d=0.05):
    n = int(d*SR); x = rng.uniform(-1,1,n); x = x - lp(x, 7000)
    add('hat', t, x * np.exp(-np.arange(n)/SR*60) * vol)

# original lead motif (scale degrees in D minor / F major set), generated once, varied per pass
SCALE = [62,64,65,67,69,70,72,74,76,77]
def motif(chord_tones, seed):
    r = np.random.default_rng(seed); out = []
    for pos in [0,3,6,8,10,12,14]:
        if r.random() < 0.82:
            pool = [s for s in SCALE if s % 12 in {c % 12 for c in chord_tones}] if pos in (0,8) else SCALE
            out.append((pos, int(r.choice(pool)), 2 if pos < 14 else 3))
    return out

bar = 0; kick_times = []
for sec, nb in FORM:
    for b in range(nb):
        t0 = bar * BAR; c = b % 4
        src = VERSE if sec in ('intro','verse') else CHORUS
        ch, bs = src['ch'][c], src['bass'][c]
        kick_on = (sec == 'verse' and b >= 4) or sec == 'drop' or (sec == 'outro' and b < 2)
        # pad
        if sec != 'drop':
            for m in ch: note('pad', m, t0, BAR*0.98, 'saw', 0.05, 1400, a=0.25, r=0.4, unison=True)
        # muted pluck arpeggio 8ths
        if sec != 'outro' or b < 3:
            for k in range(8):
                note('pluck', ch[[0,1,2,1][k % 4]] + 12, t0 + k*2*S16, 0.09, 'sq', 0.05, 1500, r=0.04)
        # bass
        if sec == 'drop':
            for k in range(4): note('bass', bs, t0 + (k*4+2)*S16, S16*1.6, 'saw', 0.32, 500, r=0.03)
        elif sec != 'intro':
            note('bass', bs, t0, BAR*0.9, 'sine', 0.18 if sec=='verse' else 0.14, r=0.1)
        # drums
        if kick_on:
            for k in range(4):
                kick(t0 + k*BEAT); kick_times.append(t0 + k*BEAT); hat(t0 + k*BEAT + 2*S16)
        if sec == 'drop':
            for k in range(16):
                if k % 2: hat(t0 + k*S16, 0.04, 0.03)
            for k in range(4):
                for m in ch: note('stab', m + 12, t0 + (k*4+2)*S16, S16*1.8, 'saw', 0.08, 3200, r=0.05, unison=True)
        # lead: chorus and drop sing the motif
        if sec in ('chorus','drop'):
            for pos, m, d in motif(ch, 100 + c):
                note('lead', m + (12 if sec == 'drop' else 0), t0 + pos*S16, d*S16, 'tri', 0.11, 3000, a=0.01, r=0.08)
        # riser: last bar of chorus
        if sec == 'chorus' and b == nb - 1:
            n = int(BAR*SR); x = rng.uniform(-1,1,n); x = x - lp(x, 1500)
            add('fx', t0, x * np.linspace(0, 0.18, n))
        bar += 1

# sidechain pump: duck pad/stab/bass under each kick
sc = np.ones(N); d = int(0.22*SR); curve = 1 - 0.65*np.exp(-np.arange(d)/SR*14)
for t in kick_times:
    i = int(t*SR); j = min(N, i+d); sc[i:j] = np.minimum(sc[i:j], curve[:j-i])

mix = (bus['pad']*sc + bus['stab']*sc + bus['bass']*(0.5+0.5*sc) + bus['pluck'] + bus['lead']
       + bus['kick'] + bus['hat'] + bus['fx'])
# reverb send (exponential-noise impulse)
ir_n = int(1.8*SR); ir = rng.uniform(-1,1,ir_n) * np.exp(-np.arange(ir_n)/SR*3.2); ir /= np.abs(ir).sum()**0.5 * 6
wet = fftconvolve(bus['pad'] + bus['lead'] + bus['pluck']*0.6 + bus['fx'], ir)[:N]
mix = mix + wet * 0.35
# stereo: tiny delay on right for width
L = mix; R = np.concatenate([np.zeros(int(0.012*SR)), mix[:-int(0.012*SR)]])*0.9 + mix*0.1
st = np.stack([L, R], 1)
st /= np.max(np.abs(st)) / 0.95
st = np.tanh(st * 1.3) / np.tanh(1.3)
fade = int(2*SR); st[-fade:] *= np.linspace(1, 0, fade)[:, None]

with wave.open(str(OUT / 'alloy.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(OUT / 'alloy.wav'),'-codec:a','libmp3lame','-b:a','192k',
                '-metadata','title=Alloy','-metadata','artist=Yæl Méndez · #opensourceware',str(OUT / 'alloy.mp3')], check=True)
print('done', round(N/SR, 1), 's')
