# usage: python3 tracks/danubio-azul/checks.py [out/danubio-azul/reel.mp4] [sync]  → audio not silent, sync, contact sheet
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
import subprocess, numpy as np, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/danubio-azul/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'danubio-azul'; OUT.mkdir(parents=True, exist_ok=True)
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt
V = next((x for x in sys.argv[1:] if x.endswith('.mp4')), str(OUT / 'danubio-orbit-reel.mp4')); W, H = 1080, 1920
J = json.load(open(OUT / 'danubio.json' if (OUT / 'danubio.json').exists() else HERE / 'danubio.json')); ST = J['starts']; SEC = J['sections']; END = J['end']; PL = J['plan']
def frames(n0, n1):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', V, '-vf', f'select=between(n\\,{n0}\\,{n1})', '-vsync', '0',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', V, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'],
                                 capture_output=True).stdout, np.float32)
print('audio RMS dBFS', round(20 * np.log10(np.sqrt(np.mean(a ** 2))), 2), 'silent' if np.abs(a).max() < 1e-3 else 'not silent')
rms = {}
for s in dict.fromkeys(SEC):
    i0 = SEC.index(s); i1 = i0 + SEC.count(s); seg = a[int(ST[i0] * 48000):int((ST[i1] if i1 < len(ST) else END) * 48000)]
    rms[s] = round(float(20 * np.log10(np.sqrt(np.mean(seg ** 2)))), 2)
print('section RMS (from MP4)', rms, '| loudest:', max(rms, key=rms.get))
low = np.abs(sosfilt(butter(4, 150, 'low', fs=48000, output='sos'), a))
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - 540, yy - 900); ann = (rr > 100) & (rr < 116)
res = []
pick = [SEC.index('W1'), SEC.index('BRATISLAVA'), [i for i, p in enumerate(PL) if p['measure'] == 390][0]]
for b in pick:                            # downbeats: W1 bar 1, BRATISLAVA bar 1, VIENA climax (m. 390, timpani)
    tk = ST[b]                            # audio onset = peak spectral flux (5 ms frames, 2.5 ms hop) within −30…+80 ms
    i0 = int((tk - 0.05) * 48000); seg = a[i0:i0 + int(0.15 * 48000)]; fr, hop = 240, 120
    X = np.array([np.abs(np.fft.rfft(seg[k:k + fr] * np.hanning(fr))) for k in range(0, len(seg) - fr, hop)])
    flux = np.r_[0, np.maximum(0, np.diff(X, axis=0)).sum(1)]; tc = (np.arange(len(flux)) * hop + fr / 2) / 48000 + (tk - 0.05)
    win = (tc > tk - 0.03) & (tc < tk + 0.08); fw, tw = flux[win], tc[win]
    ta = float(tw[np.argmax(fw >= 0.3 * fw.max())]); tpk = float(tw[np.argmax(fw)])   # attack start (30 % of peak flux) + flux peak
    n0 = int(tk * 30) - 3; F = frames(n0, n0 + 6); br = F[:, ann].mean(axis=(1, 2))
    nv = n0 + int(np.argmax(br > br[0] + 20)); tv = nv / 30
    res.append(dict(bar=b + 1, section=SEC[b], downbeat_s=round(tk, 4), audio_onset_s=round(float(ta), 4), flux_peak_s=round(tpk, 4), video_pulse_frame=nv,
                    video_pulse_s=round(tv, 4), lag_frames=round(float((tv - ta) * 30), 2), brightness=[round(float(x), 1) for x in br]))
for r in res: print(r)
print('SYNC (audio attack detector, informative)', 'PASS' if all(abs(r['lag_frames']) <= 1 for r in res) else 'FAIL')
# timeline sync: the MP4's audio against the rendered WAV (where every note sits at round(t·sr)), and the video pulse vs the score
import soundfile as sf
w, wsr = sf.read(str(OUT / 'danubio-vsco.wav')); w = w.mean(1)
m44 = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', V, '-ac', '1', '-ar', str(wsr), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
for r in res:
    t = r['downbeat_s']; i, j = int((t - 0.5) * wsr), int((t + 0.5) * wsr)
    r['mp4_vs_wav_samples'] = int(np.argmax(np.correlate(m44[i:j], w[i - 1000:j + 1000], 'valid')) - 1000)
    r['video_minus_score_frames'] = round((r['video_pulse_s'] - t) * 30, 2)
    print(r['section'], 'mp4-vs-wav offset', r['mp4_vs_wav_samples'], 'samples · video pulse − score', r['video_minus_score_frames'], 'frames')
print('SYNC (timeline)', 'PASS' if all(r['mp4_vs_wav_samples'] == 0 and 0 <= r['video_minus_score_frames'] <= 1 for r in res) else 'FAIL')
if 'sync' in sys.argv: raise SystemExit
ts = [1.0, 4.5, 9.0, 13, 20, 27, 33, 39, 46, 52, 58.2, 63.8, 68, 73.0]
f = ImageFont.truetype(str(ROOT / 'tracks' / 'sixteen-dots' / 'fonts' / 'JetBrainsMono.ttf'), 22); sheet = Image.new('RGB', (7 * 270, 2 * 520), (10, 10, 10)); d = ImageDraw.Draw(sheet)
for i, t in enumerate(ts):
    im = Image.fromarray(frames(int(t * 30), int(t * 30))[0]).resize((270, 480))
    x, y = 270 * (i % 7), 520 * (i // 7); sheet.paste(im, (x, y)); d.text((x + 6, y + 486), f'{t:.1f}s', font=f, fill=(200, 200, 200))
sheet.save(str(OUT / 'danubio-orbit-contact.png')); json.dump(dict(sync=res, rms_mp4=rms), open(OUT / 'checks.json', 'w'), indent=1, ensure_ascii=False)
