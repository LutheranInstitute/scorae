# $🎵 cue · «scoræ · partitura hecha de código» (scorae-es), 60.5 s. Scored with scoræ itself (osw_score.Rack + Orbit Score).
# Grid: 240·22/42.507 ≈ 124.22 BPM (Alloy's 124 ±0.2), bar 1.932 s, so the key line 9 («el mismo texto mueve el sonido
# y la animación», VO start 42.507 s) lands on bar 22, where the drop releases (the kick's first entry: beat 9 of the story).
# Material: Alloy's own, never Titanium's (Titanium's structure is only shown on screen, silent):
#   bars 0–7  Alloy verse F–C/E–Dm–B♭ (F major), pad + plucks, no kick, no bass under the opening dialogue
#   bars 8–17 the relative-minor orbit Gm–B♭–F–Dm (+3 −5 −3 +5 = 0), sub heartbeat, hats from bar 11 (the spring line), reese from 16
#   bars 18–25 rendered FROM TEXT: scorae.orbit (grooves copied from alloy.orbit; the build has its kick dots removed) → orbit.events()
#   bar 26 Dm breakdown, bar 27 B♭, bar 28→ F add9: a plagal B♭ → F «amen» under the æ dude neon (hum) and the L:// card
# Dialogue ducking −4.5 dB; voice ≥ 5 dB RMS over the score in every voiced line (checked and printed); film mix −16 LUFS.
#
# Usage:  python3 cues/scorae_es.py FILM_DIR [--out OUT_DIR] [--score-rms 0.038]
# FILM_DIR is the film's working folder (not in this repo). The cue expects:
#   FILM_DIR/vo/es/timing.json   {"starts": [seconds…], "durs": [seconds…]}  one entry per voice-over line (11+ lines)
#   FILM_DIR/vo/es/vo_track.wav  the whole voice-over on the film clock (t = 0 is the first frame)
# (out/es/final.mp4 is not needed: this cue writes the score and the −16 LUFS film mix, the film pipeline muxes it.)
# It writes into OUT_DIR (default: out/): scorae.orbit (the text part of the score, same as orbit/scorae.orbit),
# scorae-es-score.wav/.mp3, scorae-es-score-level.wav, scorae-premix.wav, scorae-final16.wav, scorae-gain.txt.
# SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
import sys, json, subprocess, re, os, argparse, numpy as np, soundfile as sf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'orbit'))
from scorae.rack import Rack
import orbit as O

ap = argparse.ArgumentParser(description='scoræ cue for the film «scoræ · partitura hecha de código»')
ap.add_argument('film', help='film folder with vo/es/timing.json and vo/es/vo_track.wav')
ap.add_argument('--out', default=str(ROOT / 'out'), help='output folder (default: out/ in the repo)')
ap.add_argument('--score-rms', type=float, default=0.038, help='score RMS under the voice (default 0.038)')
ARGS = ap.parse_args()
FILM, OUT = ARGS.film, ARGS.out; os.makedirs(OUT, exist_ok=True)
for need in (f'{FILM}/vo/es/timing.json', f'{FILM}/vo/es/vo_track.wav'):
    if not Path(need).is_file(): sys.exit(f'missing {need} (see the header of this script for what the film folder needs)')
T = 60.5
timing = json.load(open(f'{FILM}/vo/es/timing.json')); VO, DU = timing['starts'], timing['durs']
KEY = 8                                               # line 9 (0-based 8) is the key line
BPM = round(240 * 22 / VO[KEY], 4)
R = Rack(T, BPM); BAR, BEAT, S16 = R.bar, R.beat, R.s16
tb = lambda b: b * BAR

# ---- the text part of the score: scorae.orbit (bars 18–25), same file the film page animates ----
A = open(ROOT / 'orbit' / 'alloy.orbit', encoding='utf-8').read()
G = dict(re.findall(r'^groove +(\w+) *= *(\S+)$', A, re.M))
nokick = ''.join(chr(0x2800 + ((ord(c) - 0x2800) & ~0x01)) for c in G['build'])
ORBIT = f"""orbit 0.1
// scoræ · film cue for «scoræ · partitura hecha de código» (scorae-es) · Yæl Méndez · #opensourceware
// grooves copied from alloy.orbit (Alloy, Orbit Score demo); «build» here has its kick dots removed (the spring holds)
tempo {BPM}
offset {round(tb(18), 4)}
groove build = {nokick}
groove drop  = {G['drop']}
groove dropx = {G['dropx']}

Gm build
Bb build
F  build
Dm build
Gm drop
Bb drop
F  drop
Dm dropx
"""
open(f'{OUT}/scorae.orbit', 'w', encoding='utf-8').write(ORBIT)   # never writes into the film folder
sc = O.parse(ORBIT); ev, step = O.events(sc)
for t, v, notes in ev:
    drop = t >= tb(22) - 1e-6
    if v == 'kick': R.kick(t, 0.7)
    elif v == 'snare': R.put('clap', t, R.CLAP * (0.45 if drop else 0.12 + 0.3 * (t - tb(18)) / (4 * BAR)))
    elif v == 'hat': R.put('hat', t, R.CHAT * (0.14 if drop else 0.07), -0.2)
    elif v == 'guitar': R.pluck(notes[0] + 12, t, 0.1 if drop else 0.07, 0.35)
    elif v == 'bell': R.bell(notes[0], t, 0.05)
    elif v == 'stab': R.stab([m - 12 for m in notes], t, 0.1)
    elif v == 'bass':
        R.sub(notes[0] + 12, t, step * 1.8, 0.38 if drop else 0.2)
        R.reese(notes[0] + 12, t, step * 1.8, 0.11 if drop else 0.05)
    elif v == 'anvil': O.anvil(R, t)

# ---- the hand-written part (bars 0–17, pads throughout, the close) ----
VERSE = dict(ch=[[57, 60, 65], [55, 60, 64], [57, 62, 65], [58, 62, 65]], bass=[41, 40, 38, 34])   # F  C/E  Dm  B♭
LOOP = dict(ch=[[55, 58, 62], [58, 62, 65], [57, 60, 65], [57, 62, 65]], bass=[43, 46, 41, 38])    # Gm B♭  F   Dm
def chord_at(b):
    if b >= 28: return [57, 60, 65]
    if b == 27: return [58, 62, 65]
    if b == 26: return [57, 62, 65]
    return (VERSE if b < 8 else LOOP)['ch'][b % 4]
for b in range(28):
    t0 = tb(b); c = b % 4; src = VERSE if b < 8 else LOOP; ch = chord_at(b); bs = src['bass'][c]
    vol = 0.24 if b < 8 else 0.065 if b < 18 else 0.075 if b < 22 else 0.06 if b < 26 else 0.045
    R.pad(ch, t0, BAR * 1.02, vol, a=0.9 if b < 8 else 0.3)
    if 2 <= b < 8:                                                     # quarter-note plucks (verse)
        for k in range(4): R.pluck(ch[[0, 1, 2, 1][k]] + 12, t0 + k * BEAT, 0.17, -0.3 if k % 2 else 0.3)
    elif 8 <= b < 18:                                                  # eighth-note plucks around the orbit
        for k in range(0, 16, 2): R.pluck(ch[(k // 2) % 3] + 12, t0 + k * S16, 0.085, -0.45 if (k // 2) % 2 else 0.45)
    if 8 <= b < 18:                                                    # sub heartbeat (no kick: the spring is held)
        R.sub(bs, t0, BEAT * 1.4, 0.3); R.sub(bs, t0 + BEAT * 2.5, BEAT * 1.2, 0.22)
    if 11 <= b < 18:
        for k in range(4): R.put('hat', t0 + k * BEAT + 2 * S16, R.CHAT * 0.06, -0.2)
    if 16 <= b < 18: R.reese(bs, t0, BAR, 0.06, [0, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 1, 0])
    if b == 26: R.sub(38, t0, BAR, 0.18, a=0.2)
    if b == 27: R.sub(46, t0, BAR, 0.18, a=0.2)
R.riser(tb(20), BAR * 2, 0.8); R.boom(tb(22), 0.5)
F = [53, 57, 60, 65, 67]                                               # F add9 under the æ dude neon + the L:// card
R.pad(F, tb(28), T - tb(28), 0.05, a=0.5, r=2.2); R.sub(41, tb(28), T - tb(28), 0.17, a=0.3, r=2.0)
R.hum(55.6, 2.4, 0.05); R.bell(77, 58.1, 0.09)
for k in range(1, len(VO)):                                            # a soft chapter bell on each new line, tuned to its chord
    s = VO[k] - 0.05; R.bell(chord_at(int(s // BAR))[k % 3] + 24, s, 0.035)

# ---- dialogue ducking: −4.5 dB while a voice speaks (50 ms attack, 350 ms release) ----
vo, vsr = sf.read(f'{FILM}/vo/es/vo_track.wav', dtype='float32')
h = int(0.01 * vsr); env = np.array([np.sqrt((vo[i:i + h] ** 2).mean()) for i in range(0, len(vo), h)]) > 0.01
sm = np.zeros(len(env)); a_up, a_dn = 1 - np.exp(-1 / 5), 1 - np.exp(-1 / 35)
for i in range(1, len(env)): sm[i] = sm[i - 1] + (env[i] - sm[i - 1]) * (a_up if env[i] > sm[i - 1] else a_dn)
duck = 1 - (1 - 10 ** (-4.5 / 20)) * np.interp(np.arange(R.N) / R.sr, np.arange(len(sm)) * 0.01, sm)

score = R.mixdown(duck=duck, reverb=0.4)
fade = int(1.2 * R.sr); score[-fade:] *= np.linspace(1, 0, fade)[:, None]
sf.write(f'{OUT}/scorae-es-score.wav', score.astype(np.float32), R.sr, subtype='FLOAT')
print('bpm', BPM, 'bar', round(BAR, 4), 'key line', VO[KEY], '= bar', round(VO[KEY] / BAR, 3), 'score peak', round(float(np.abs(score).max()), 3))

# ---- film mix: score level, then check voice over score per line ----
vo48 = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{FILM}/vo/es/vo_track.wav', '-ar', '48000', '-ac', '1',
                                     '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
SC_RMS = ARGS.score_rms
scm = score * (SC_RMS / np.sqrt((score ** 2).mean()))
def db(x): return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)
worst = 99
for i, (s, d) in enumerate(zip(VO, DU)):
    a, b = int(s * 48000), int((s + d) * 48000); m = db(vo48[a:b]) - db(scm[a:b].mean(1))
    worst = min(worst, m); print(f' line {i + 1:2d}  voice over score {m:5.1f} dB')
print('worst voiced line', round(worst, 1), 'dB', 'OK' if worst >= 5 else 'TOO LOUD')
# the score as the film page plays it (same level relation as the MP4 mix: page plays voz.m4a and score.m4a at gain 1)
sf.write(f'{OUT}/scorae-es-score-level.wav', scm.astype(np.float32), 48000, subtype='FLOAT')
n = min(len(vo48), len(scm)); mix = scm[:n].copy(); mix[:, 0] += vo48[:n]; mix[:, 1] += vo48[:n]
sf.write(f'{OUT}/scorae-premix.wav', mix.astype(np.float32), 48000, subtype='FLOAT')
def lufs(g):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/scorae-premix.wav', '-af', f'volume={g}dB,alimiter=limit=0.84:level=false',
                    '-ar', '48000', f'{OUT}/scorae-final16.wav'], check=True)
    e = subprocess.run(['ffmpeg', '-nostats', '-i', f'{OUT}/scorae-final16.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
g = 4.0
for _ in range(5):
    L = lufs(g); print(' gain', g, '→', L)
    if abs(L + 16) <= 0.1: break
    g = round(g + (-16 - L), 2)
open(f'{OUT}/scorae-gain.txt', 'w').write(f'{g} {L} {SC_RMS}\n')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/scorae-es-score.wav', '-codec:a', 'libmp3lame', '-b:a', '320k',
                '-metadata', 'title=scoræ · partitura hecha de código (score)', '-metadata', 'artist=Yæl Méndez · #opensourceware',
                f'{OUT}/scorae-es-score.mp3'], check=True)
print('done')
