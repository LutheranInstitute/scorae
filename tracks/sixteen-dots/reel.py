# Sixteen Dots · braille reel. frame(t) is a pure function of the audio clock (same .orbit + json as the track).
# usage: python3 reel.py                      full reel → out/sixteen-dots/sixteen-dots-reel.mp4 (needs render_sixteen_dots.py first)
#        python3 reel.py START END part.mp4   silent frames START..END   |   python3 reel.py --png t out.png
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
import json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/sixteen-dots/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'sixteen-dots'; OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ROOT), str(ROOT / 'orbit')]
import orbit
W, H, FPS = 1080, 1920, 30
S = orbit.parse(open(HERE / 'sixteen-dots.orbit', encoding='utf-8').read())
J = json.load(open(OUT / 'sixteen-dots.json' if (OUT / 'sixteen-dots.json').exists() else HERE / 'sixteen-dots.json'))
BAR, NB, LEN = J['bar'], J['bars'], J['length']; STEP = BAR / 16; SEC = J['sections']
KICKS, HATS, ANV = np.array(J['kicks']), np.array(J['hats']), np.array(J['anvils'])
BG, CREAM, GOLD, GREEN, CYAN, CRIM, DIM = (22,22,22), (242,232,213), (212,168,75), (91,211,138), (79,214,224), (200,40,60), (52,52,52)
def jb(size, w=400):
    f = ImageFont.truetype(str(HERE / 'fonts' / 'JetBrainsMono.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
F_SEC, F_CH, F_SM, F_XS, F_LINE = jb(64, 800), jb(120, 700), jb(34, 500), jb(28, 400), jb(46, 700)
F_AE = ImageFont.truetype(str(HERE / 'fonts' / 'EBGaramond-Italic.ttf'), 190); F_TITLE = ImageFont.truetype(str(HERE / 'fonts' / 'EBGaramond-Italic.ttf'), 150); F_SUB = ImageFont.truetype(str(HERE / 'fonts' / 'EBGaramond-Italic.ttf'), 64)
CX, CY = 540, 900; R_IN, R_MID, R_OUT = 160, 305, 430
DOTPOS = [(0,0),(0,1),(0,2),(1,0),(1,1),(1,2),(0,3),(1,3)]
def mix(c, k, bg=BG): return tuple(int(bg[i] + (c[i] - bg[i]) * max(0, min(1, k))) for i in range(3))
def env(times, t, rate):
    i = np.searchsorted(times, t, 'right') - 1
    return 0.0 if i < 0 else math.exp(-(t - times[i]) * rate)
def cell(d, x, y, ch, sp, r, on, off):
    bits = ord(ch) - 0x2800
    for i, (cx, cy) in enumerate(DOTPOS):
        px, py = x + (cx - 0.5) * sp, y + (cy - 1.5) * sp
        if bits >> i & 1: d.ellipse([px - r, py - r, px + r, py + r], fill=on)
        else: d.ellipse([px - r * 0.55, py - r * 0.55, px + r * 0.55, py + r * 0.55], outline=off, width=2)
def ctext(d, y, s, f, fill, x=W // 2): d.text((x, y), s, font=f, fill=fill, anchor='mm')

# static base layer
BASE = Image.new('RGB', (W, H), BG); bd = ImageDraw.Draw(BASE)
for r, c in [(R_OUT, (30, 46, 48)), (R_MID, (40, 36, 28)), (R_IN, (28, 44, 34))]:
    bd.ellipse([CX - r, CY - r, CX + r, CY + r], outline=c, width=2)
bd.text((60, 1800), 'SIXTEEN DOTS', font=F_SM, fill=GOLD, anchor='lm')
bd.text((W - 60, 1800), 'orbit 0.1 · 128 BPM', font=F_XS, fill=(140, 134, 122), anchor='rm')
bd.text((60, 1850), 'Yæl Méndez · #opensourceware', font=F_XS, fill=(170, 162, 148), anchor='lm')
bd.text((60, 118), 'scoræ', font=F_SM, fill=(140, 134, 122), anchor='lm')

def frame(t):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    b = min(NB - 1, int(t / BAR)); playing = t < NB * BAR
    s_i = int((t - b * BAR) / STEP) if playing else -1
    bar = S['bars'][b]; sec = SEC[b]; drop = sec == 'DROP' and playing
    kick = env(KICKS, t, 9.0); hat = env(HATS, t, 16.0); anv = env(ANV, t, 6.0)
    # header: section + chord + bar counter
    d.text((60, 210), sec, font=F_SEC, fill=CRIM if drop else CREAM, anchor='lm')
    d.text((W - 60, 215), bar['chord'], font=F_CH, fill=GOLD, anchor='rm')
    d.text((60, 280), f'bar {b + 1:02d}/{NB}  ·  step {max(s_i, 0) + 1:02d}/16', font=F_XS, fill=(150, 144, 130), anchor='lm')
    d.text((W - 60, 300), 'A minor · C major', font=F_XS, fill=(150, 144, 130), anchor='rm')
    # kick halo behind the still æ (crimson in the drop)
    if kick > 0.02:
        hc = mix(CRIM if drop else CREAM, kick * (0.9 if drop else 0.55))
        d.ellipse([CX - 118, CY - 118, CX + 118, CY + 118], fill=hc)
        d.ellipse([CX - 96, CY - 96, CX + 96, CY + 96], fill=BG)
    # cyan outer ring: one sweep per bar
    ph = ((t % BAR) / BAR) if playing else 1.0
    d.arc([CX - R_OUT, CY - R_OUT, CX + R_OUT, CY + R_OUT], -90, -90 + 360 * ph, fill=CYAN, width=5)
    a = math.radians(-90 + 360 * ph); hx, hy = CX + R_OUT * math.cos(a), CY + R_OUT * math.sin(a)
    d.ellipse([hx - 11, hy - 11, hx + 11, hy + 11], fill=CYAN)
    if anv > 0.05:  # anvil: crimson flash on the outer ring
        d.ellipse([CX - R_OUT - 14, CY - R_OUT - 14, CX + R_OUT + 14, CY + R_OUT + 14], outline=mix(CRIM, anv), width=4)
    # green inner ring: 16 ticks flicker on hat steps
    for k in range(16):
        a = math.radians(-90 + 22.5 * k); has_hat = 'hat' in orbit.voices(bar['cells'][k])
        lvl = (0.25 if has_hat else 0.08) + (hat * 0.75 if k == s_i and has_hat else 0)
        c = mix(GREEN, lvl); r0, r1 = R_IN - 14, R_IN + 14 + (10 * hat if k == s_i and has_hat else 0)
        d.line([CX + r0 * math.cos(a), CY + r0 * math.sin(a), CX + r1 * math.cos(a), CY + r1 * math.sin(a)], fill=c, width=7)
    # gold middle ring: the bar's 16 braille cells, playing step lit
    for k, ch in enumerate(bar['cells']):
        a = math.radians(-90 + 22.5 * k); x, y = CX + R_MID * math.cos(a), CY + R_MID * math.sin(a)
        if k == s_i:
            d.rounded_rectangle([x - 30, y - 44, x + 30, y + 44], 10, fill=(58, 48, 24), outline=GOLD, width=3)
            cell(d, x, y, ch, 20, 7.5, CREAM, (110, 96, 60))
        else:
            cell(d, x, y, ch, 20, 6, mix(GOLD, 0.8), (54, 50, 42))
    # still centre æ
    ctext(d, CY - 12, 'æ', F_AE, CREAM)
    # current bar as a line of text: chord + 16 cells, moving highlight; next bar dimmer
    y0 = 1510; x0 = 200; cw = 52
    d.text((60, y0), bar['chord'], font=F_LINE, fill=GOLD, anchor='lm')
    if s_i >= 0: d.rounded_rectangle([x0 + s_i * cw - 4, y0 - 44, x0 + s_i * cw + cw - 8, y0 + 44], 8, fill=(44, 64, 68))
    for k, ch in enumerate(bar['cells']):
        cell(d, x0 + k * cw + cw / 2 - 6, y0, ch, 16, 5.5, CREAM if k == s_i else mix(CREAM, 0.75), (60, 58, 52))
    if b + 1 < NB and playing:
        nb = S['bars'][b + 1]; y1 = 1630
        d.text((60, y1), nb['chord'], font=F_LINE, fill=mix(GOLD, 0.35), anchor='lm')
        for k, ch in enumerate(nb['cells']): cell(d, x0 + k * cw + cw / 2 - 6, y1, ch, 16, 5.5, mix(CREAM, 0.3), (40, 40, 38))
    d.text((60, 1420), 'kick snare hat guitar bell stab bass anvil  ·  1 cell = 1/16', font=F_XS, fill=(120, 116, 106), anchor='lm')
    # title card 0–2 s
    if t < 2.0:
        k = 1.0 if t < 1.5 else (2.0 - t) / 0.5
        ov = Image.new('RGB', (W, H), BG); od = ImageDraw.Draw(ov)
        ctext(od, 800, 'Sixteen', F_TITLE, GOLD); ctext(od, 960, 'Dots', F_TITLE, GOLD)
        ctext(od, 1110, 'Yæl Méndez', F_SUB, CREAM)
        ctext(od, 1190, '#opensourceware', F_SM, CYAN)
        for i, ch in enumerate('⠎⠊⠭⠞⠑⠑⠝'): cell(od, 540 + (i - 3) * 56, 1320, ch, 18, 6, GREEN, (50, 60, 54))
        img = Image.blend(img, ov, k)
    # end card after the music's last bar
    if t >= NB * BAR:
        k = min(1.0, (t - NB * BAR) / 0.6)
        ov = Image.new('RGB', (W, H), BG); od = ImageDraw.Draw(ov)
        ctext(od, 860, 'æ', F_AE, CREAM)
        ctext(od, 1040, 'Yæl Méndez', F_SUB, CREAM)
        ctext(od, 1120, '#opensourceware', F_SM, CYAN)
        ctext(od, 1190, 'scoræ', F_SM, GOLD)
        ctext(od, 1290, 'Sixteen Dots · original · Orbit Score 0.1', F_XS, (150, 144, 130))
        img = Image.blend(img, ov, k)
    return img

if __name__ == '__main__':
    if sys.argv[1:2] == ['--png']:
        frame(float(sys.argv[2])).save(sys.argv[3]); sys.exit()
    full = len(sys.argv) == 1
    a, b, out = (0, int(round(LEN * FPS)), str(OUT / 'reel-silent.mp4')) if full else (int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '620k', '-maxrate', '1400k', '-bufsize', '2800k',
                          '-g', '60', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-threads', '2', out], stdin=subprocess.PIPE)
    for n in range(a, b): p.stdin.write(frame(n / FPS).tobytes())
    p.stdin.close(); p.wait(); print('ok', a, b)
    if full:   # mux the track (same clock: frame n = n/30 s of the WAV)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out, '-i', str(OUT / 'sixteen-dots.wav'), '-map', '0:v', '-map', '1:a',
                        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart',
                        str(OUT / 'sixteen-dots-reel.mp4')], check=True)
        print(OUT / 'sixteen-dots-reel.mp4')
