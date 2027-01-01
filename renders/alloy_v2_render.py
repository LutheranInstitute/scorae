# ALLOY v2 · "Sub Mix" — same song as Alloy, rebuilt with open-source instrumentation and strong bass.
# Stack: numpy/scipy synthesis (additive plucks, supersaws, Reese + sub bass, layered drums)
#        + Spotify Pedalboard (GPLv3) for ladder filters, saturation, chorus, reverb, bus compression, limiter
#        + ffmpeg/LAME for the MP3.
# Usage:  python3 renders/alloy_v2_render.py [OUT_DIR]    → OUT_DIR/alloy_v2.wav + alloy_v2.mp3 (default: out/ in the repo)
# SPDX-License-Identifier: GPL-3.0-only · audio it renders: CC BY 4.0 · Yæl Méndez · #opensourceware · Lutheran Institute
import numpy as np, subprocess, wave
from scipy.signal import lfilter
from pedalboard import (Pedalboard, Compressor, Reverb, Chorus, LadderFilter, Distortion, Limiter,
                        HighpassFilter, LowpassFilter, Gain, Delay, LowShelfFilter, PeakFilter)
import sys, os
from pathlib import Path
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'out'
os.makedirs(OUT, exist_ok=True)

SR = 44100; BPM = 124; BEAT = 60/BPM; BAR = BEAT*4; S16 = BEAT/4
rng = np.random.default_rng(2027)
mtof = lambda m: 440*2**((m-69)/12)

VERSE  = dict(ch=[[57,60,65],[55,60,64],[57,62,65],[58,62,65]], bass=[41,40,38,34])
CHORUS = dict(ch=[[55,58,62],[58,62,65],[57,60,65],[57,62,65]], bass=[43,46,41,38])
FORM = [('intro',4),('verse',8),('chorus',8),('drop',8),('verse',8),('chorus',8),('drop',16),('outro',4)]
NBARS = sum(n for _, n in FORM); N = int((NBARS*BAR + 4)*SR)
B = {k: np.zeros((N, 2)) for k in ['kick','clap','hat','sub','reese','pad','stab','pluck','lead','fx']}

def put(bus, t, x, pan=0.0):
    if x.ndim == 1:
        l, r = np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4); x = np.stack([x*l*1.414, x*r*1.414], 1)
    i = int(t*SR); j = min(N, i+len(x)); B[bus][i:j] += x[:j-i]

def adsr(n, a=0.005, r=0.05):
    e = np.ones(n); ai, ri = max(1, int(a*SR)), max(1, int(r*SR))
    e[:min(ai, n)] = np.linspace(0, 1, ai)[:min(ai, n)]
    if ri < n: e[-ri:] *= np.linspace(1, 0, ri)
    return e

def saw(f, n, phase=0.0):
    return 2*((f*np.arange(n)/SR + phase) % 1) - 1

def additive(m, dur, bright=1.0, decay=4.0, tilt=0.35, vib=0.0):
    """band-limited pluck: each harmonic k decays faster -> natural filter sweep, no aliasing"""
    n = int(dur*SR); t = np.arange(n)/SR; f = mtof(m)
    fm = f*(1 + vib*0.004*np.sin(2*np.pi*5.5*t))
    ph = 2*np.pi*np.cumsum(fm)/SR; x = np.zeros(n)
    for k in range(1, int(min(40, 18000/f)) + 1):
        x += np.sin(k*ph)/k * np.exp(-t*(decay + k*tilt/bright))
    return x*adsr(n, 0.002, 0.03)

def supersaw(m, n, voices=7, spread=0.018):
    f = mtof(m); out = np.zeros((n, 2))
    for i, d in enumerate(np.linspace(-spread, spread, voices)):
        pan = np.linspace(-0.9, 0.9, voices)[i]
        v = saw(f*(1+d), n, rng.random())
        out[:, 0] += v*np.cos((pan+1)*np.pi/4); out[:, 1] += v*np.sin((pan+1)*np.pi/4)
    return out/voices

# ---------- drum samples (built once) ----------
def make_kick():
    n = int(0.55*SR); t = np.arange(n)/SR
    f = 48 + 140*np.exp(-t*32)
    body = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7.0)
    click = rng.uniform(-1, 1, n)*np.exp(-t*450)
    click = click - lfilter([1-np.exp(-2*np.pi*2500/SR)], [1, -np.exp(-2*np.pi*2500/SR)], click)
    return np.tanh(2.2*(body + 0.35*click))*0.95
def make_clap():
    n = int(0.35*SR); t = np.arange(n)/SR; x = np.zeros(n)
    for k, d in enumerate([0, 0.011, 0.022]):
        i = int(d*SR); m = n-i; x[i:] += rng.uniform(-1, 1, m)*np.exp(-np.arange(m)/SR*(120 if k < 2 else 16))
    x += 0.25*np.sin(2*np.pi*190*t)*np.exp(-t*30)
    return Pedalboard([HighpassFilter(700), LowpassFilter(7000)])(x.astype(np.float32)[None], SR)[0]*0.6
def make_hat(d):
    n = int(d*SR); x = rng.uniform(-1, 1, n)
    x = Pedalboard([HighpassFilter(8000)])(x.astype(np.float32)[None], SR)[0]
    return x*np.exp(-np.arange(n)/SR*(6/d))
KICK, CLAP, CHAT, OHAT = make_kick(), make_clap(), make_hat(0.045), make_hat(0.28)

# ---------- score ----------
bar = 0; kicks = []
for sec, nb in FORM:
    for b in range(nb):
        t0 = bar*BAR; c = b % 4
        src = VERSE if sec in ('intro', 'verse') else CHORUS
        ch, bs = src['ch'][c], src['bass'][c]
        last = b == nb-1
        kick_on = (sec == 'verse' and b >= 4) or sec == 'drop' or (sec == 'outro' and b < 2)
        n_bar = int(BAR*SR)

        # DRUMS
        if kick_on:
            for k in range(4): put('kick', t0+k*BEAT, KICK); kicks.append(t0+k*BEAT)
            for k in range(4): put('hat', t0+k*BEAT+2*S16, OHAT*(0.35 if sec == 'drop' else 0.2), 0.15)
        if sec == 'drop':
            put('clap', t0+BEAT, CLAP); put('clap', t0+3*BEAT, CLAP)
            for k in range(16): put('hat', t0+k*S16, CHAT*(0.22 if k % 2 else 0.1), -0.25)
        if sec == 'verse' and b >= 4:
            for k in range(16):
                if k % 4 == 2: continue
                put('hat', t0+k*S16, CHAT*0.08, -0.2)
        if sec == 'chorus' and last:                       # snare roll build
            for k in range(16): put('clap', t0+k*S16, CLAP*(0.08+0.03*k))

        # SUB (mono, pure sine + gentle 2nd harmonic so phones hear it)
        sub_m = bs-12 if mtof(bs-12) >= 40 else bs
        if sec not in ('intro',):
            t = np.arange(n_bar)/SR; f = mtof(sub_m)
            s = np.sin(2*np.pi*f*t) + 0.4*np.sin(4*np.pi*f*t) + 0.12*np.sin(6*np.pi*f*t)
            vol = {'verse': 0.22, 'chorus': 0.15, 'drop': 0.5, 'outro': 0.18}[sec]
            put('sub', t0, s*adsr(n_bar, 0.01, 0.05)*vol)

        # REESE mid-bass (drop): detuned saws, rolling 16th gate
        if sec == 'drop':
            f = mtof(bs); x = saw(f*1.006, n_bar) + saw(f*0.994, n_bar, 0.3) + 0.5*saw(f*2.003, n_bar, 0.6)
            gate = np.zeros(n_bar); patt = [0,0,1,1, 0,1,1,0, 0,0,1,1, 0,1,1,1]
            for k, on in enumerate(patt):
                if on:
                    i = int(k*S16*SR); m = int(S16*SR*0.92); gate[i:i+m] = adsr(m, 0.003, 0.02)
            put('reese', t0, x*gate*0.33)

        # PADS (supersaw, verse/chorus/intro), STABS (drop)
        if sec in ('intro', 'verse', 'chorus', 'outro'):
            n = int(BAR*1.02*SR)
            for m in ch: put('pad', t0, supersaw(m, n)*adsr(n, 0.3, 0.4)[:, None]*(0.14 if sec == 'chorus' else 0.07))
        if sec == 'drop':
            for k in [2, 6, 10, 14]:
                n = int(S16*1.8*SR)
                for m in ch: put('stab', t0+k*S16, supersaw(m+12, n, 9, 0.022)*adsr(n, 0.004, 0.06)[:, None]*0.22)

        # PLUCK arpeggio (additive, band-limited), ping-pong panned
        if not (sec == 'outro' and b >= 3):
            for k in range(8):
                m = ch[[0, 1, 2, 1][k % 4]] + 12
                put('pluck', t0+k*2*S16, additive(m, 0.32, 1.0, 5.0)*0.16, -0.45 if k % 2 else 0.45)

        # LEAD motif (same seeded generator as v1), additive with vibrato
        if sec in ('chorus', 'drop'):
            r = np.random.default_rng(100+c); SCALE = [62,64,65,67,69,70,72,74,76,77]
            for pos in [0, 3, 6, 8, 10, 12, 14]:
                if r.random() < 0.82:
                    pool = [s for s in SCALE if s % 12 in {q % 12 for q in ch}] if pos in (0, 8) else SCALE
                    m = int(r.choice(pool)) + (12 if sec == 'drop' else 0); d = (2 if pos < 14 else 3)*S16
                    put('lead', t0+pos*S16, additive(m, d+0.25, 2.2, 2.0, 0.12, vib=1.0)*0.2)

        # FX: riser into drop, impact + sub boom on drop bar 1
        if sec == 'chorus' and last:
            t = np.arange(n_bar)/SR; ramp = t/BAR
            sweep = np.sin(2*np.pi*np.cumsum(200*2**(ramp*4))/SR)*0.08*ramp
            noise = rng.uniform(-1, 1, n_bar)*0.12*ramp**2
            put('fx', t0, sweep + noise)
        if sec == 'drop' and b == 0:
            n = int(1.4*SR); t = np.arange(n)/SR
            boom = np.sin(2*np.pi*np.cumsum(70*np.exp(-t*1.6)+28)/SR)*np.exp(-t*2.2)*0.6
            put('fx', t0, boom)
        bar += 1

# ---------- sidechain ----------
sc = np.ones(N); d = int(0.24*SR); t = np.arange(d)/SR
curve = 1 - 0.85*np.exp(-t*13)
for k in kicks:
    i = int(k*SR); j = min(N, i+d); sc[i:j] = np.minimum(sc[i:j], curve[:j-i])
for name, depth in [('sub', 1.0), ('reese', 0.8), ('pad', 0.7), ('stab', 0.6), ('lead', 0.25), ('pluck', 0.3)]:
    B[name] *= (1 - depth*(1 - sc))[:, None]

# ---------- per-bus processing (Pedalboard) ----------
def pb(x, chain): return chain(x.T.astype(np.float32), SR).T.astype(np.float64)
B['kick']  = pb(B['kick'],  Pedalboard([LowShelfFilter(55, 1.5), PeakFilter(110, 2.0, 1.0), Compressor(-12, 3, 3, 80)]))
B['sub']   = pb(B['sub'],   Pedalboard([LowpassFilter(160), Distortion(4), LowpassFilter(220)]))
B['sub']   = np.repeat(B['sub'].mean(1, keepdims=True), 2, 1)                       # mono below 200 Hz
B['reese'] = pb(B['reese'], Pedalboard([LadderFilter(LadderFilter.Mode.LPF24, 900, 0.35, 2.0),
                                        Distortion(14), HighpassFilter(110), LowpassFilter(3200), Chorus(0.6, 0.25, 7, 0, 0.35)]))
B['pad']   = pb(B['pad'],   Pedalboard([LadderFilter(LadderFilter.Mode.LPF12, 2200, 0.15, 1.0), HighpassFilter(180), Chorus(0.4, 0.3, 8, 0, 0.5)]))
B['stab']  = pb(B['stab'],  Pedalboard([LadderFilter(LadderFilter.Mode.LPF12, 4500, 0.2, 1.5), HighpassFilter(220), Distortion(4)]))
B['pluck'] = pb(B['pluck'], Pedalboard([HighpassFilter(250), Delay(BEAT*0.75, 0.3, 0.22)]))
B['lead']  = pb(B['lead'],  Pedalboard([HighpassFilter(300), Chorus(1.0, 0.2, 7, 0, 0.3), Delay(BEAT*0.5, 0.35, 0.25)]))
B['hat']   = pb(B['hat'],   Pedalboard([HighpassFilter(6000)]))

send = B['pad']*0.5 + B['pluck']*0.6 + B['lead']*0.7 + B['clap']*0.5 + B['stab']*0.3 + B['fx']*0.5
wet = pb(send, Pedalboard([HighpassFilter(300), Reverb(0.82, 0.6, 1.0, 0.0, 1.0)]))

gains = dict(kick=1.0, clap=0.55, hat=0.5, sub=1.0, reese=1.1, pad=0.8, stab=0.75, pluck=0.8, lead=0.9, fx=0.8)
mix = sum(B[k]*g for k, g in gains.items()) + wet*0.35

# ---------- master ----------
mix = pb(mix, Pedalboard([HighpassFilter(24), PeakFilter(300, -1.5, 0.8), Compressor(-12, 1.8, 20, 150), Gain(0.0),
                          Limiter(-1.5, 90)]))
fade = int(2.5*SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix *= 10**(-2.2/20) / np.max(np.abs(mix))   # true peak headroom for MP3

with wave.open(str(OUT / 'alloy_v2.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix*32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(OUT / 'alloy_v2.wav'), '-codec:a', 'libmp3lame', '-b:a', '320k',
                '-metadata', 'title=Alloy (Sub Mix)', '-metadata', 'artist=Yæl Méndez · #opensourceware', str(OUT / 'alloy_v2.mp3')], check=True)
print('done', round(N/SR, 1), 's')
