# $🎵 cue · «æ.store · agency://intention» (ae-store-es), 60.5 s.
# Grid: 120.6 BPM, bar 1.990 s, so the release lands on «Dos tiendas.» at 43.79 s (bar 22)
# and line 5 (the phone inspector) starts on bar 8. Harmony: Alloy family (F major / D minor loop),
# ends on a plagal «amen» cadence B♭ → F under the æ dude and the L:// card.
#
# Usage:  python3 cues/ae_store_es.py FILM_DIR [--out OUT_DIR] [--lang es]
# FILM_DIR is the film's working folder (not in this repo). The cue expects:
#   FILM_DIR/vo/<lang>/timing.json   {"starts": [seconds…], …}  start of each voice-over line
#   FILM_DIR/vo/<lang>/vo_track.wav  the whole voice-over on the film clock (t = 0 is the first frame)
#   FILM_DIR/out/<lang>/final.mp4    the picture; the cue muxes its mix onto it (video copied, never overwritten)
# It writes ae-store-es-score.wav/.mp3, premix.wav, final16.wav and ae-store-es-score.mp4 into OUT_DIR (default: out/).
# SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
import sys, json, subprocess, re, argparse, numpy as np, soundfile as sf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scorae.rack import Rack

ap = argparse.ArgumentParser(description='scoræ cue for the film «æ.store · agency://intention»')
ap.add_argument('film', help='film folder with vo/<lang>/timing.json, vo/<lang>/vo_track.wav, out/<lang>/final.mp4')
ap.add_argument('--out', default=str(ROOT / 'out'), help='output folder (default: out/ in the repo)')
ap.add_argument('--lang', default='es')
A = ap.parse_args()
FILM, OUT, LANG = A.film, A.out, A.lang
for need in (f'{FILM}/vo/{LANG}/timing.json', f'{FILM}/vo/{LANG}/vo_track.wav', f'{FILM}/out/{LANG}/final.mp4'):
    if not Path(need).is_file(): sys.exit(f'missing {need} (see the header of this script for what the film folder needs)')
T = 60.5; R = Rack(T, 240 * 22 / 43.79); BAR, BEAT, S16 = R.bar, R.beat, R.s16
tb = lambda b: b * BAR
VERSE = dict(ch=[[57,60,65],[55,60,64],[57,62,65],[58,62,65]], bass=[41,40,38,34])
LOOP  = dict(ch=[[55,58,62],[58,62,65],[57,60,65],[57,62,65]], bass=[43,46,41,38])
timing = json.load(open(f'{FILM}/vo/{LANG}/timing.json')); VO = timing['starts']

for b in range(28):
    t0 = tb(b); c = b % 4
    src = VERSE if b < 8 else LOOP
    ch, bs = src['ch'][c], src['bass'][c]
    if b == 27: ch, bs = [58, 62, 65], 46                        # B♭: the «amen» setup
    # PAD
    vol = 0.06 if b < 8 else 0.07 if b < 18 else 0.08 + (b - 18) * 0.012 if b < 22 else 0.06
    R.pad(ch, t0, BAR * 1.02, vol, a=0.8 if b < 8 else 0.3)
    # PLUCK
    if 2 <= b < 8:
        for k in range(4): R.pluck(ch[[0, 1, 2, 1][k]] + 12, t0 + k * BEAT, 0.1, -0.3 if k % 2 else 0.3)
    elif 8 <= b < 27:
        step = 1 if b in (20, 21) else 2
        for k in range(0, 16, step): R.pluck(ch[(k // step) % 3] + 12, t0 + k * S16, 0.11 if b < 22 else 0.08, -0.45 if (k // step) % 2 else 0.45)
    # SUB
    if 4 <= b < 8: R.sub(bs, t0, BAR, 0.18, a=0.3)
    elif 8 <= b < 18:                                            # heartbeat under the inspector
        R.sub(bs, t0, BEAT * 1.4, 0.34); R.sub(bs, t0 + BEAT * 2.5, BEAT * 1.2, 0.26)
    elif 18 <= b < 22: R.sub(bs, t0, BAR, 0.3)
    elif 22 <= b < 27:
        R.sub(bs, t0, BAR, 0.5)
        R.reese(bs, t0, BAR, 0.16, [0,0,1,1, 0,1,1,0, 0,0,1,1, 0,1,1,1])
    elif b == 27: R.sub(bs, t0, BAR, 0.3, a=0.2)
    # DRUMS
    if 12 <= b < 18:
        for k in range(4): R.put('hat', t0 + k * BEAT + 2 * S16, R.CHAT * 0.06, -0.2)
    if 18 <= b < 22:
        for k in range(16): R.put('hat', t0 + k * S16, R.CHAT * (0.05 if k % 2 else 0.03), -0.2)
    if b == 21:
        for k in range(16): R.put('clap', t0 + k * S16, R.CLAP * (0.05 + 0.025 * k))
    if 22 <= b < 27:
        for k in range(4): R.kick(t0 + k * BEAT, 0.8); R.put('hat', t0 + k * BEAT + 2 * S16, R.OHAT * 0.18, 0.15)
        R.put('clap', t0 + BEAT, R.CLAP * 0.5); R.put('clap', t0 + 3 * BEAT, R.CLAP * 0.5)
        for k in [2, 6, 10, 14]: R.stab(ch, t0 + k * S16, 0.13)

R.riser(tb(20), BAR * 2, 0.9); R.boom(tb(22), 0.55)
# finale: F major add9 under the æ dude neon + L:// card, neon hum, one bell on the card
F = [53, 57, 60, 65, 67]
R.pad(F, tb(28), T - tb(28), 0.07, a=0.6, r=2.2); R.sub(41, tb(28), T - tb(28), 0.32, a=0.3, r=2.0)
R.hum(56.2, 1.8, 0.05); R.bell(77, 58.0, 0.1)

# chapter bells (scene starts = VO start − 0.15), tuned to the chord under them
def chord_at(t):
    b = int(t // BAR); src = VERSE if b < 8 else LOOP
    return [58, 62, 65] if b == 27 else src['ch'][b % 4]
for k in range(1, 12):
    s = VO[k] - 0.15 + 0.3; R.bell(chord_at(s)[k % 3] + 24, s, 0.05)
for s in [VO[6] - 0.15 + 2.2, VO[7] - 0.15 + 1.1, VO[11] - 0.15 + 0.6]:   # same SHA-256 · tests OK · the seal
    R.bell(chord_at(s)[2] + 24, s, 0.06)

# dialogue ducking: −4.5 dB while a voice speaks (50 ms attack, 350 ms release)
vo, vsr = sf.read(f'{FILM}/vo/{LANG}/vo_track.wav', dtype='float32')
h = int(0.01 * vsr); env = np.array([np.sqrt((vo[i:i + h] ** 2).mean()) for i in range(0, len(vo), h)]) > 0.01
sm = np.zeros(len(env)); a_up, a_dn = 1 - np.exp(-1 / 5), 1 - np.exp(-1 / 35)
for i in range(1, len(env)): sm[i] = sm[i - 1] + (env[i] - sm[i - 1]) * (a_up if env[i] > sm[i - 1] else a_dn)
duck = 1 - (1 - 10 ** (-4.5 / 20)) * np.interp(np.arange(R.N) / R.sr, np.arange(len(sm)) * 0.01, sm)

score = R.mixdown(duck=duck, reverb=0.4)
fade = int(1.2 * R.sr); score[-fade:] *= np.linspace(1, 0, fade)[:, None]
import os; os.makedirs(OUT, exist_ok=True)
sf.write(f'{OUT}/ae-store-es-score.wav', score.astype(np.float32), R.sr, subtype='FLOAT')
print('bpm', round(R.bpm, 2), 'bar', round(BAR, 3), 'score peak', round(float(np.abs(score).max()), 3))

# film mix: score under the VO, then −16 LUFS via gain search + alimiter 0.84 (same as the sala pipeline)
sc = score * (0.045 / np.sqrt((score ** 2).mean()))                   # score RMS a touch above the old cue (0.030)
vo48 = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{FILM}/vo/{LANG}/vo_track.wav', '-ar', '48000', '-ac', '1',
                                     '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
n = min(len(vo48), len(sc)); mix = sc[:n].copy(); mix[:, 0] += vo48[:n]; mix[:, 1] += vo48[:n]
sf.write(f'{OUT}/premix.wav', mix.astype(np.float32), 48000, subtype='FLOAT')
def lufs(g):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/premix.wav', '-af', f'volume={g}dB,alimiter=limit=0.84:level=false',
                    '-ar', '48000', f'{OUT}/final16.wav'], check=True)
    e = subprocess.run(['ffmpeg', '-nostats', '-i', f'{OUT}/final16.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
g = 4.0
for _ in range(5):
    L = lufs(g); print(' gain', g, '→', L)
    if abs(L + 16) <= 0.1: break
    g = round(g + (-16 - L), 2)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{FILM}/out/{LANG}/final.mp4', '-i', f'{OUT}/final16.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '96k', '-shortest', '-movflags', '+faststart', f'{OUT}/ae-store-es-score.mp4'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/ae-store-es-score.wav', '-codec:a', 'libmp3lame', '-b:a', '320k',
                '-metadata', 'title=æ.store · agency://intention (score)', '-metadata', 'artist=Yæl Méndez · #opensourceware',
                f'{OUT}/ae-store-es-score.mp3'], check=True)
print('done')
