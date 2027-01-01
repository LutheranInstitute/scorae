# usage: python3 checks.py [sync]   reads out/sixteen-dots/sixteen-dots-reel.mp4 → audio-not-silent, kick↔pulse sync, contact sheet
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
import subprocess, numpy as np, json
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/sixteen-dots/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'sixteen-dots'; OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ROOT), str(ROOT / 'orbit')]
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt
V = str(OUT / 'sixteen-dots-reel.mp4'); W, H = 1080, 1920
def frames(n0, n1):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', V, '-vf', f'select=between(n\\,{n0}\\,{n1})', '-vsync', '0',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
# audio from the MP4 itself
a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', V, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'],
                                 capture_output=True).stdout, np.float32)
print('audio RMS dBFS', round(20 * np.log10(np.sqrt(np.mean(a ** 2))), 2), 'silent' if np.abs(a).max() < 1e-3 else 'not silent')
low = np.abs(sosfilt(butter(4, 150, 'low', fs=48000, output='sos'), a))
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - 540, yy - 900); ann = (rr > 100) & (rr < 116)
res = []
for tk in [15.46875, 45.9375, 60.46875]:
    i0 = int((tk - 0.06) * 48000); seg = low[i0:i0 + int(0.12 * 48000)]
    e = np.convolve(seg ** 2, np.ones(96) / 96, 'same'); de = np.diff(e); on = i0 + int(np.argmax(de))   # steepest low-band energy rise
    ta = on / 48000
    n0 = int(tk * 30) - 3; F = frames(n0, n0 + 6); br = F[:, ann].mean(axis=(1, 2))
    nv = n0 + int(np.argmax(br > br[0] + 20)); tv = nv / 30
    res.append(dict(kick_s=tk, audio_onset_s=round(float(ta), 4), video_pulse_frame=nv, video_pulse_s=round(tv, 4),
                    lag_frames=round(float((tv - ta) * 30), 2), brightness=[round(float(b), 1) for b in br]))
for r in res: print(r)
print('SYNC', 'PASS' if all(abs(r['lag_frames']) <= 1 for r in res) else 'FAIL')
import sys
if 'sync' in sys.argv: raise SystemExit
# contact sheet: 12 frames
ts = [0.5, 1.8, 5, 12, 17, 24, 30, 38, 46, 52, 62, 69]
f = ImageFont.truetype(str(HERE / 'fonts' / 'JetBrainsMono.ttf'), 22); sheet = Image.new('RGB', (6 * 270, 2 * 520), (10, 10, 10)); d = ImageDraw.Draw(sheet)
for i, t in enumerate(ts):
    im = Image.fromarray(frames(int(t * 30), int(t * 30))[0]).resize((270, 480))
    x, y = 270 * (i % 6), 520 * (i // 6); sheet.paste(im, (x, y)); d.text((x + 6, y + 486), f'{t:.1f}s', font=f, fill=(200, 200, 200))
sheet.save(OUT / 'sixteen-dots-contact.png'); json.dump(res, open(OUT / 'sync.json', 'w'), indent=1)
