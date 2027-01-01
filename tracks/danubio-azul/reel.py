# El Danubio azul · Orbit · braille reel (9:16). frame(t) is a pure function of the audio clock:
# same danubio.orbit (0.2-draft, 12-cell 3/4 bars, swing viennese) + danubio.json as the track.
# usage: python3 tracks/danubio-azul/reel.py START_FRAME END_FRAME out.mkv   |   reel.py --png t out.png
# Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
import sys, json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
HERE = Path(__file__).resolve().parent          # tracks/danubio-azul/
ROOT = HERE.parents[1]                          # repo root (holds scorae/ and orbit/)
OUT = ROOT / 'out' / 'danubio-azul'; OUT.mkdir(parents=True, exist_ok=True)
FONTS = ROOT / 'tracks' / 'sixteen-dots' / 'fonts'   # JetBrains Mono + EB Garamond Italic, OFL-1.1
sys.path.insert(0, str(ROOT / 'orbit'))
import orbit
W, H, FPS = 1080, 1920, 30
S = orbit.parse(open(HERE / 'danubio.orbit', encoding='utf-8').read())
J = json.load(open(OUT / 'danubio.json' if (OUT / 'danubio.json').exists() else HERE / 'danubio.json'))
NB, LEN, END = J['bars'], J['length'], J['end']; SEC = J['sections']; PLAN = J['plan']
STARTS, BARS, STEPS, METERS = np.array(J['starts']), J['barlen'], J['steps'], J['meters']
DOWN, HATS, TIMP, CYMB, HARP = (np.array(J[k]) for k in ('downbeats', 'hats', 'timpani', 'cymbal', 'harp'))
EV, _ = orbit.events(S)
BG, CREAM, GOLD, GREEN, CYAN, DIM = (22, 22, 22), (242, 232, 213), (212, 168, 75), (91, 211, 138), (79, 214, 224), (52, 52, 52)
def jb(size, w=400):
    f = ImageFont.truetype(str(FONTS / 'JetBrainsMono.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
F_SEC, F_CH, F_SM, F_XS, F_LINE = jb(58, 800), jb(120, 700), jb(34, 500), jb(27, 400), jb(46, 700)
F_AE = ImageFont.truetype(str(FONTS / 'EBGaramond-Italic.ttf'), 190); F_TITLE = ImageFont.truetype(str(FONTS / 'EBGaramond-Italic.ttf'), 128); F_SUB = ImageFont.truetype(str(FONTS / 'EBGaramond-Italic.ttf'), 60)
CX, CY = 540, 900; R_IN, R_MID, R_OUT = 160, 305, 430
DOTPOS = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3)]
ORDER = list(dict.fromkeys(SEC)); FIRST = {s: SEC.index(s) for s in ORDER}
def bar_at(t): return max(0, min(NB - 1, int(np.searchsorted(STARTS, t + 1e-9, 'right') - 1)))
KEYS = {'DELTA': 'A major', 'W1': 'D major', 'PUERTAS DE HIERRO': 'Bb major', 'BELGRADO–BUDAPEST': 'G major',
        'BRATISLAVA': 'F major', 'VIENA': 'D major', 'MANANTIAL': 'D major'}
def mix(c, k, bg=BG): return tuple(int(bg[i] + (c[i] - bg[i]) * max(0, min(1, k))) for i in range(3))
def env(times, t, rate):
    i = np.searchsorted(times, t + 1e-6, 'right') - 1      # 1 µs guard: a downbeat at exactly n/30 s lights frame n
    return 0.0 if i < 0 else math.exp(-max(0.0, t - times[i]) * rate)
def cell(d, x, y, ch, sp, r, on, off):
    bits = ord(ch) - 0x2800
    for i, (cx, cy) in enumerate(DOTPOS):
        px, py = x + (cx - 0.5) * sp, y + (cy - 1.5) * sp
        if bits >> i & 1: d.ellipse([px - r, py - r, px + r, py + r], fill=on)
        else: d.ellipse([px - r * 0.55, py - r * 0.55, px + r * 0.55, py + r * 0.55], outline=off, width=2)
def ctext(d, y, s, f, fill, x=W // 2): d.text((x, y), s, font=f, fill=fill, anchor='mm')
def step_of(t, b):                              # playing step inside bar b, on the swung clock (same as events())
    sh = orbit.SWING[S['bars'][b]['swing']]; tt = t - STARTS[b]; s = -1; STEP = STEPS[b]
    for k in range(12):
        if tt >= k * STEP + sh[min(k // 4, 2)] * 4 * STEP: s = k
    return max(s, 0)

# river: a single cream line from the delta (right) upstream to the spring (left), Picasso style
RY = 1722
def river_pt(u):                                # u: 0 (delta) … 1 (spring)
    x = 1010 - 950 * u
    return x, RY + 14 * math.sin(u * 11.0) + 6 * math.sin(u * 29.0 + 1.3)
RIVER = [river_pt(i / 400) for i in range(401)]
BASE = Image.new('RGB', (W, H), BG); bd = ImageDraw.Draw(BASE)
for r, c in [(R_OUT, (30, 46, 48)), (R_MID, (40, 36, 28)), (R_IN, (28, 44, 34))]:
    bd.ellipse([CX - r, CY - r, CX + r, CY + r], outline=c, width=2)
bd.line(RIVER, fill=(44, 42, 38), width=2)
for s in ORDER:
    x, y = river_pt(STARTS[FIRST[s]] / END); bd.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(70, 66, 58))
bd.text((60, 1800), 'EL DANUBIO AZUL · ORBIT', font=F_SM, fill=GOLD, anchor='lm')
bd.text((W - 60, 1800), 'orbit 0.2-draft · 6/8 → 3/4', font=F_XS, fill=(140, 134, 122), anchor='rm')
bd.text((60, 1850), 'Johann Strauss II · arr. Yæl Méndez · #opensourceware', font=F_XS, fill=(170, 162, 148), anchor='lm')
bd.text((60, 118), 'scoræ', font=F_SM, fill=(140, 134, 122), anchor='lm')
bd.text((W - 60, 118), 'Op. 314 · 1867', font=F_XS, fill=(140, 134, 122), anchor='rm')
bd.text((60, 1420), 'timp · – · trem · harp · glock · strings · pizz · crash · 1 cell = 1/16', font=jb(22, 400), fill=(120, 116, 106), anchor='lm')

def frame(t):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    playing = t < END; b = bar_at(t); s_i = step_of(t, b) if playing else -1
    BAR, STEP, six = BARS[b], STEPS[b], METERS[b] == '6/8'
    bar = S['bars'][b]; sec = SEC[b]; p = PLAN[b]; rest = p['groove'] == 'rest'
    down = env(DOWN, t, 8.0); timp = env(TIMP, t, 7.0); hat = env(HATS, t, 14.0); crash = env(CYMB, t, 3.0)
    d.text((60, 210), sec, font=F_SEC, fill=CREAM, anchor='lm')
    d.text((W - 60, 215), bar['chord'], font=F_CH, fill=GOLD, anchor='rm')
    src = f"m. {p['measure']}"
    d.text((60, 282), f'bar {b + 1:02d}/{NB} · step {max(s_i, 0) + 1:02d}/12 · {src}', font=F_XS, fill=(150, 144, 130), anchor='lm')
    d.text((W - 60, 322), KEYS[sec] + (' · 6/8 Andantino' if six else ' · 3/4') + (' · viennese' if bar['swing'] == 'viennese' else ''), font=F_XS, fill=(150, 144, 130), anchor='rm')
    # downbeat halo behind the still æ (gold when the timpani speaks)
    k = max(down * 0.5, timp * 0.9)
    if k > 0.02 and playing:
        hc = mix(GOLD if timp > down * 0.6 else CREAM, k)
        d.ellipse([CX - 118, CY - 118, CX + 118, CY + 118], fill=hc)
        d.ellipse([CX - 96, CY - 96, CX + 96, CY + 96], fill=BG)
    # cyan outer ring: one sweep per bar (still during the general pause)
    ph = ((t - STARTS[b]) / BAR) if playing and not rest else (1.0 if not playing else 0.0)
    if ph > 0:
        d.arc([CX - R_OUT, CY - R_OUT, CX + R_OUT, CY + R_OUT], -90, -90 + 360 * ph, fill=CYAN, width=5)
        a = math.radians(-90 + 360 * ph); hx, hy = CX + R_OUT * math.cos(a), CY + R_OUT * math.sin(a)
        d.ellipse([hx - 11, hy - 11, hx + 11, hy + 11], fill=CYAN)
    if crash > 0.05 and playing:                 # crash cymbal: a cream flash around the outer ring
        d.ellipse([CX - R_OUT - 16, CY - R_OUT - 16, CX + R_OUT + 16, CY + R_OUT + 16], outline=mix(CREAM, crash), width=4)
    for g in ((0, 6) if six else (0, 4, 8)):     # beat groups on the ring: 2 × 3 eighths in 6/8, 3 beats in 3/4
        a = math.radians(-90 + 30 * g - 15); r0, r1 = R_MID - 58, R_MID + 58
        d.line([CX + r0 * math.cos(a), CY + r0 * math.sin(a), CX + r1 * math.cos(a), CY + r1 * math.sin(a)], fill=(70, 60, 36), width=2)
    # green inner ring: 12 ticks flicker on the subdivisions that sound (hat, or harp when there is no hat)
    vs = [orbit.voices(c) for c in bar['cells']]; key = 'hat' if any('hat' in v for v in vs) else 'guitar'
    for kk in range(12):
        a = math.radians(-90 + 30 * kk); on = key in vs[kk]; lit = kk == s_i and on
        fl = hat if key == 'hat' else max(0.0, 1 - ((t - STARTS[b]) - kk * STEP) / (2 * STEP)) if lit else 0
        lvl = (0.25 if on else 0.08) + (0.75 * fl if lit else 0)
        r0, r1 = R_IN - 14, R_IN + 14 + (10 * fl if lit else 0)
        d.line([CX + r0 * math.cos(a), CY + r0 * math.sin(a), CX + r1 * math.cos(a), CY + r1 * math.sin(a)], fill=mix(GREEN, lvl), width=7)
    # gold middle ring: the bar's 12 braille cells, playing step lit
    for kk, ch in enumerate(bar['cells']):
        a = math.radians(-90 + 30 * kk); x, y = CX + R_MID * math.cos(a), CY + R_MID * math.sin(a)
        if kk == s_i and not rest:
            d.rounded_rectangle([x - 30, y - 44, x + 30, y + 44], 10, fill=(58, 48, 24), outline=GOLD, width=3)
            cell(d, x, y, ch, 20, 7.5, CREAM, (110, 96, 60))
        else:
            cell(d, x, y, ch, 20, 6, mix(GOLD, 0.8), (54, 50, 42))
    ctext(d, CY - 12, 'æ', F_AE, CREAM)
    if rest and playing: ctext(d, CY + 150, 'pausa general', F_XS, (150, 144, 130))
    # current bar as a text line: chord + 12 cells, moving highlight; next bar dimmer
    y0, x0, cw = 1510, 200, 62
    gx = lambda kk, bb=b: x0 + kk * cw + (kk // 6) * 24 if METERS[bb] == '6/8' else x0 + kk * cw + (kk // 4) * 12
    d.text((60, y0), bar['chord'], font=F_LINE, fill=GOLD, anchor='lm')
    if s_i >= 0 and not rest: d.rounded_rectangle([gx(s_i) - 4, y0 - 44, gx(s_i) + cw - 10, y0 + 44], 8, fill=(44, 64, 68))
    for kk, ch in enumerate(bar['cells']):
        cell(d, gx(kk) + cw / 2 - 7, y0, ch, 17, 6, CREAM if kk == s_i else mix(CREAM, 0.75), (60, 58, 52))
    if b + 1 < NB and playing:
        nb = S['bars'][b + 1]; y1 = 1630
        d.text((60, y1), nb['chord'], font=F_LINE, fill=mix(GOLD, 0.35), anchor='lm')
        for kk, ch in enumerate(nb['cells']): cell(d, gx(kk, b + 1) + cw / 2 - 7, y1, ch, 17, 6, mix(CREAM, 0.3), (40, 40, 38))
    # river drawn upstream as the music travels
    u = min(1.0, t / END); n = max(2, int(u * 400) + 1)
    d.line(RIVER[:n], fill=CREAM, width=3)
    x, y = RIVER[n - 1]; d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=CREAM)
    if t < 2.4:                                  # title card
        k = 1.0 if t < 1.8 else (2.4 - t) / 0.6
        ov = Image.new('RGB', (W, H), BG); od = ImageDraw.Draw(ov)
        ctext(od, 760, 'El Danubio', F_TITLE, GOLD); ctext(od, 900, 'azul', F_TITLE, GOLD)
        ctext(od, 1030, '· Orbit ·', F_SUB, CREAM)
        ctext(od, 1120, 'Johann Strauss II · Op. 314', F_SM, CREAM)
        ctext(od, 1175, 'arr. Yæl Méndez · #opensourceware', F_XS, CYAN)
        for i, ch in enumerate('⠙⠁⠝⠥⠃⠊⠕'): cell(od, 540 + (i - 3) * 56, 1300, ch, 18, 6, GREEN, (50, 60, 54))
        img = Image.blend(img, ov, k)
    if t >= END:                                 # end card
        k = min(1.0, (t - END) / 0.6)
        ov = Image.new('RGB', (W, H), BG); od = ImageDraw.Draw(ov)
        ctext(od, 800, 'æ', F_AE, CREAM)
        ctext(od, 980, 'El Danubio azul · Orbit', F_SUB, GOLD)
        ctext(od, 1070, 'Johann Strauss II, Op. 314 (1867), public domain', F_XS, CREAM)
        ctext(od, 1110, 'edition: Spina 1867 via Noctave', F_XS, (170, 162, 148))
        ctext(od, 1180, 'arr. Yæl Méndez · #opensourceware', F_SM, CYAN)
        ctext(od, 1240, 'scoræ', F_SM, GOLD)
        ctext(od, 1310, 'Samples: VS Chamber Orchestra 2: Community Edition', F_XS, (170, 162, 148))
        ctext(od, 1348, 'Versilian Studios (Sam Gossner, Simon Dalzell), CC0 1.0', F_XS, (170, 162, 148))
        ctext(od, 1410, 'Orbit Score 0.2-draft (proposal) · 6/8 → 3/4 · swing viennese', F_XS, (130, 124, 112))
        img = Image.blend(img, ov, k)
    return img

if __name__ == '__main__':
    if sys.argv[1] == '--png':
        frame(float(sys.argv[2])).save(sys.argv[3]); sys.exit()
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-g', '60', '-pix_fmt', 'yuv420p', out],
                         stdin=subprocess.PIPE)
    for n in range(a, b): p.stdin.write(frame(n / FPS).tobytes())
    p.stdin.close(); p.wait(); print('ok', a, b)
