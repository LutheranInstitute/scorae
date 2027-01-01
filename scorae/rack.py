# scoræ · rack · the $🎵 instrument rack (from Alloy Sub Mix), importable for any cue.
# SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
# numpy/scipy synthesis + Spotify Pedalboard. Original sounds only.
import numpy as np
from scipy.signal import lfilter
from pedalboard import (Pedalboard, Compressor, Reverb, Chorus, LadderFilter, Distortion, Limiter,
                        HighpassFilter, LowpassFilter, Gain, Delay, LowShelfFilter, PeakFilter)

mtof = lambda m: 440 * 2 ** ((m - 69) / 12)

class Rack:
    BUSES = ['kick', 'clap', 'hat', 'sub', 'reese', 'pad', 'stab', 'pluck', 'lead', 'bell', 'fx']

    def __init__(self, seconds, bpm, sr=48000, seed=2027):
        self.sr, self.bpm = sr, bpm
        self.beat = 60 / bpm; self.bar = self.beat * 4; self.s16 = self.beat / 4
        self.N = int(seconds * sr); self.rng = np.random.default_rng(seed)
        self.B = {k: np.zeros((self.N, 2)) for k in self.BUSES}
        self.kicks = []
        self.KICK, self.CLAP = self._kick(), self._clap()
        self.CHAT, self.OHAT = self._hat(0.045), self._hat(0.28)

    # ---------- helpers ----------
    def put(self, bus, t, x, pan=0.0):
        if x.ndim == 1:
            l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            x = np.stack([x * l * 1.414, x * r * 1.414], 1)
        i = int(t * self.sr)
        if i >= self.N: return
        j = min(self.N, i + len(x)); self.B[bus][i:j] += x[:j - i]

    def adsr(self, n, a=0.005, r=0.05):
        e = np.ones(n); ai, ri = max(1, int(a * self.sr)), max(1, int(r * self.sr))
        e[:min(ai, n)] = np.linspace(0, 1, ai)[:min(ai, n)]
        if ri < n: e[-ri:] *= np.linspace(1, 0, ri)
        return e

    def saw(self, f, n, phase=0.0):
        return 2 * ((f * np.arange(n) / self.sr + phase) % 1) - 1

    def pb(self, x, chain):
        return chain(x.T.astype(np.float32), self.sr).T.astype(np.float64)

    # ---------- instruments ----------
    def additive(self, m, dur, bright=1.0, decay=4.0, tilt=0.35, vib=0.0):
        n = int(dur * self.sr); t = np.arange(n) / self.sr; f = mtof(m)
        fm = f * (1 + vib * 0.004 * np.sin(2 * np.pi * 5.5 * t))
        ph = 2 * np.pi * np.cumsum(fm) / self.sr; x = np.zeros(n)
        for k in range(1, int(min(40, 18000 / f)) + 1):
            x += np.sin(k * ph) / k * np.exp(-t * (decay + k * tilt / bright))
        return x * self.adsr(n, 0.002, 0.03)

    def supersaw(self, m, n, voices=7, spread=0.018):
        f = mtof(m); out = np.zeros((n, 2)); pans = np.linspace(-0.9, 0.9, voices)
        for i, d in enumerate(np.linspace(-spread, spread, voices)):
            v = self.saw(f * (1 + d), n, self.rng.random())
            out[:, 0] += v * np.cos((pans[i] + 1) * np.pi / 4); out[:, 1] += v * np.sin((pans[i] + 1) * np.pi / 4)
        return out / voices

    def pad(self, chord, t, dur, vol, a=0.3, r=0.5):
        n = int(dur * self.sr)
        for m in chord: self.put('pad', t, self.supersaw(m, n) * self.adsr(n, a, r)[:, None] * vol)

    def pluck(self, m, t, vol=0.16, pan=0.0, dur=0.32):
        self.put('pluck', t, self.additive(m, dur, 1.0, 5.0) * vol, pan)

    def lead(self, m, t, dur, vol=0.2):
        self.put('lead', t, self.additive(m, dur + 0.25, 2.2, 2.0, 0.12, vib=1.0) * vol)

    def bell(self, m, t, vol=0.12):
        n = int(2.4 * self.sr); tt = np.arange(n) / self.sr; f = mtof(m)
        x = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 2)
             + 0.2 * np.sin(2 * np.pi * f * 3.98 * tt) * np.exp(-tt * 4)) * np.exp(-tt * 1.6)
        self.put('bell', t, x * self.adsr(n, 0.004, 0.2) * vol)

    def sub(self, m, t, dur, vol, a=0.01, r=0.05):
        m = m - 12 if mtof(m - 12) >= 40 else m
        n = int(dur * self.sr); tt = np.arange(n) / self.sr; f = mtof(m)
        s = np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt) + 0.12 * np.sin(6 * np.pi * f * tt)
        self.put('sub', t, s * self.adsr(n, a, r) * vol)

    def reese(self, m, t, dur, vol, pattern=None):
        n = int(dur * self.sr); f = mtof(m)
        x = self.saw(f * 1.006, n) + self.saw(f * 0.994, n, 0.3) + 0.5 * self.saw(f * 2.003, n, 0.6)
        if pattern is None: g = self.adsr(n, 0.01, 0.05)
        else:
            g = np.zeros(n)
            for k, on in enumerate(pattern):
                if on:
                    i = int(k * self.s16 * self.sr); mm = min(n - i, int(self.s16 * self.sr * 0.92))
                    if mm > 0: g[i:i + mm] = self.adsr(mm, 0.003, 0.02)
        self.put('reese', t, x * g * vol)

    def stab(self, chord, t, vol=0.22):
        n = int(self.s16 * 1.8 * self.sr)
        for m in chord: self.put('stab', t, self.supersaw(m + 12, n, 9, 0.022) * self.adsr(n, 0.004, 0.06)[:, None] * vol)

    def kick(self, t, vol=1.0):
        self.put('kick', t, self.KICK * vol); self.kicks.append((t, vol))

    def riser(self, t, dur, vol=1.0):
        n = int(dur * self.sr); tt = np.arange(n) / self.sr; ramp = tt / dur
        sweep = np.sin(2 * np.pi * np.cumsum(200 * 2 ** (ramp * 4)) / self.sr) * 0.08 * ramp
        noise = self.rng.uniform(-1, 1, n) * 0.12 * ramp ** 2
        self.put('fx', t, (sweep + noise) * vol)

    def boom(self, t, vol=0.6):
        n = int(1.4 * self.sr); tt = np.arange(n) / self.sr
        self.put('fx', t, np.sin(2 * np.pi * np.cumsum(70 * np.exp(-tt * 1.6) + 28) / self.sr) * np.exp(-tt * 2.2) * vol)

    def hum(self, t, dur, vol=0.06, f=120):
        n = int(dur * self.sr); x = self.saw(f, n)
        x = lfilter([1 - np.exp(-2 * np.pi * 420 / self.sr)], [1, -np.exp(-2 * np.pi * 420 / self.sr)], x)
        self.put('fx', t, x * self.adsr(n, 0.6, 0.5) * vol)

    # ---------- drum samples ----------
    def _kick(self):
        n = int(0.55 * self.sr); t = np.arange(n) / self.sr
        f = 48 + 140 * np.exp(-t * 32); body = np.sin(2 * np.pi * np.cumsum(f) / self.sr) * np.exp(-t * 7.0)
        click = self.rng.uniform(-1, 1, n) * np.exp(-t * 450); a = np.exp(-2 * np.pi * 2500 / self.sr)
        click = click - lfilter([1 - a], [1, -a], click)
        return np.tanh(2.2 * (body + 0.35 * click)) * 0.95

    def _clap(self):
        n = int(0.35 * self.sr); t = np.arange(n) / self.sr; x = np.zeros(n)
        for k, d in enumerate([0, 0.011, 0.022]):
            i = int(d * self.sr); m = n - i
            x[i:] += self.rng.uniform(-1, 1, m) * np.exp(-np.arange(m) / self.sr * (120 if k < 2 else 16))
        x += 0.25 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
        return Pedalboard([HighpassFilter(700), LowpassFilter(7000)])(x.astype(np.float32)[None], self.sr)[0] * 0.6

    def _hat(self, d):
        n = int(d * self.sr); x = self.rng.uniform(-1, 1, n)
        x = Pedalboard([HighpassFilter(8000)])(x.astype(np.float32)[None], self.sr)[0]
        return x * np.exp(-np.arange(n) / self.sr * (6 / d))

    # ---------- mix ----------
    def mixdown(self, gains=None, duck=None, reverb=0.35, master_gain=0.0, peak_db=-2.2):
        sr, B = self.sr, self.B
        sc = np.ones(self.N); d = int(0.24 * sr); tt = np.arange(d) / sr; base = np.exp(-tt * 13)
        for t, v in self.kicks:
            i = int(t * sr); j = min(self.N, i + d); sc[i:j] = np.minimum(sc[i:j], 1 - 0.85 * v * base[:j - i])
        for name, depth in [('sub', 1.0), ('reese', 0.8), ('pad', 0.7), ('stab', 0.6), ('lead', 0.25), ('pluck', 0.3)]:
            B[name] *= (1 - depth * (1 - sc))[:, None]
        B['kick'] = self.pb(B['kick'], Pedalboard([LowShelfFilter(55, 1.5), PeakFilter(110, 2.0, 1.0), Compressor(-12, 3, 3, 80)]))
        B['sub'] = self.pb(B['sub'], Pedalboard([LowpassFilter(160), Distortion(4), LowpassFilter(220)]))
        B['sub'] = np.repeat(B['sub'].mean(1, keepdims=True), 2, 1)
        B['reese'] = self.pb(B['reese'], Pedalboard([LadderFilter(LadderFilter.Mode.LPF24, 900, 0.35, 2.0), Distortion(14),
                                                     HighpassFilter(110), LowpassFilter(3200), Chorus(0.6, 0.25, 7, 0, 0.35)]))
        B['pad'] = self.pb(B['pad'], Pedalboard([LadderFilter(LadderFilter.Mode.LPF12, 2200, 0.15, 1.0), HighpassFilter(180), Chorus(0.4, 0.3, 8, 0, 0.5)]))
        B['stab'] = self.pb(B['stab'], Pedalboard([LadderFilter(LadderFilter.Mode.LPF12, 4500, 0.2, 1.5), HighpassFilter(220), Distortion(4)]))
        B['pluck'] = self.pb(B['pluck'], Pedalboard([HighpassFilter(250), Delay(self.beat * 0.75, 0.3, 0.22)]))
        B['lead'] = self.pb(B['lead'], Pedalboard([HighpassFilter(300), Chorus(1.0, 0.2, 7, 0, 0.3), Delay(self.beat * 0.5, 0.35, 0.25)]))
        B['hat'] = self.pb(B['hat'], Pedalboard([HighpassFilter(6000)]))
        send = B['pad'] * 0.5 + B['pluck'] * 0.6 + B['lead'] * 0.7 + B['clap'] * 0.5 + B['stab'] * 0.3 + B['fx'] * 0.5 + B['bell'] * 0.8
        wet = self.pb(send, Pedalboard([HighpassFilter(300), Reverb(0.82, 0.6, 1.0, 0.0, 1.0)]))
        g = dict(kick=1.0, clap=0.55, hat=0.5, sub=1.0, reese=1.1, pad=0.8, stab=0.75, pluck=0.8, lead=0.9, bell=0.8, fx=0.8)
        g.update(gains or {})
        mix = sum(B[k] * v for k, v in g.items()) + wet * reverb
        if duck is not None: mix *= duck[:, None]          # e.g. dialogue ducking envelope
        mix = self.pb(mix, Pedalboard([HighpassFilter(24), PeakFilter(300, -1.5, 0.8), Compressor(-12, 1.8, 20, 150),
                                       Gain(master_gain), Limiter(-1.5, 90)]))
        return mix * (10 ** (peak_db / 20) / np.max(np.abs(mix)))
