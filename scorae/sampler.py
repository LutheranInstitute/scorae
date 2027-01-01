"""scoræ sampler · a minimal SFZ player in numpy + soundfile (no root, no FluidSynth).
Reads the opcodes VSCO 2 CE uses: <control> default_path, <global>/<group>/<region> headers, sample, lokey/hikey,
pitch_keycenter, lovel/hivel, tune, volume, seq_length/seq_position (round-robin), lorand/hirand,
loop_start/loop_end (+loop_mode), ampeg_attack/ampeg_release. Pitch by resampling; release is a raised-cosine fade to 0.
    python3 sampler.py --test
Yæl Méndez · #opensourceware · GPL-3.0-or-later. Samples are NOT part of this code (see CREDITS.md)."""
import os, re, sys
import numpy as np

OPC = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)=(.*?)(?=\s+[A-Za-z_][A-Za-z0-9_]*=|\s*$)')
NUMERIC = {'lokey', 'hikey', 'pitch_keycenter', 'key', 'lovel', 'hivel', 'tune', 'volume', 'seq_length', 'seq_position',
           'lorand', 'hirand', 'loop_start', 'loop_end', 'ampeg_attack', 'ampeg_release', 'ampeg_dynamic', 'pan', 'transpose'}

def parse_sfz(text, base='.'):
    """-> list of region dicts (control/global/group opcodes inherited). Only the subset above is interpreted."""
    text = re.sub(r'//[^\n]*', '', text)
    ctrl, glob, grp, cur, regions, level = {}, {}, {}, None, [], None
    for tok in re.split(r'(<[a-z]+>)', text):
        if tok in ('<control>', '<global>', '<group>', '<master>', '<region>'):
            if cur is not None and level == 'region': regions.append({**glob, **grp, **cur})
            level = tok[1:-1]
            if level == 'group': grp = {}
            if level == 'global': glob = {}
            cur = {} if level == 'region' else None
            continue
        for line in tok.splitlines():
            for k, v in OPC.findall(line.strip()):
                v = v.strip()
                val = float(v) if k in NUMERIC else v
                {'control': ctrl, 'global': glob, 'master': glob, 'group': grp}.get(level, cur if cur is not None else {})[k] = val
    if cur is not None and level == 'region': regions.append({**glob, **grp, **cur})
    out = []
    for r in regions:
        g = dict(r)
        if 'key' in g: g.setdefault('lokey', g['key']); g.setdefault('hikey', g['key']); g.setdefault('pitch_keycenter', g['key'])
        g.setdefault('lokey', 0); g.setdefault('hikey', 127); g.setdefault('lovel', 0); g.setdefault('hivel', 127)
        g.setdefault('pitch_keycenter', 60); g.setdefault('tune', 0); g.setdefault('volume', 0)
        g.setdefault('ampeg_attack', 0.0); g.setdefault('ampeg_release', 0.0)
        path = (ctrl.get('default_path', '') + g['sample']).replace('\\', '/')
        g['path'] = os.path.normpath(os.path.join(base, path))
        out.append(g)
    return out

def pitch_ratio(note, keycenter, tune=0.0, transpose=0.0):
    return 2.0 ** ((note + transpose - keycenter) / 12.0 + tune / 1200.0)

class Instrument:
    def __init__(self, sfz_path=None, sr=44100, regions=None, seed=7, name=None):
        self.sr = sr; self.rng = np.random.default_rng(seed); self.cache = {}; self.rr = {}
        if regions is None:
            regions = parse_sfz(open(sfz_path, encoding='utf-8', errors='replace').read(), os.path.dirname(sfz_path))
        self.regions = regions; self.name = name or (os.path.basename(sfz_path) if sfz_path else 'inst')

    def candidates(self, note, vel):
        c = [r for r in self.regions if r['lokey'] <= note <= r['hikey'] and r['lovel'] <= vel <= r['hivel']]
        if not c:                                           # a gap in the keymap: nearest keycenter in this velocity band
            band = [r for r in self.regions if r['lovel'] <= vel <= r['hivel']] or self.regions
            d = min(abs(r['pitch_keycenter'] - note) for r in band)
            c = [r for r in band if abs(r['pitch_keycenter'] - note) == d]
        return c

    def find(self, note, vel):
        c = self.candidates(note, vel)
        seq = [r for r in c if 'seq_length' in r]
        if seq:                                             # round-robin per key/velocity band
            k = (note, c[0]['lovel']); n = self.rr.get(k, 0); self.rr[k] = n + 1
            L = int(seq[0]['seq_length']); pos = n % L + 1
            c = [r for r in seq if int(r.get('seq_position', 1)) == pos] or c
        if any('lorand' in r for r in c):
            x = self.rng.random(); c = [r for r in c if r.get('lorand', 0) <= x < r.get('hirand', 1.0001)] or c
        return c[0]

    def load(self, path):
        if path not in self.cache:
            import soundfile as sf
            x, sr = sf.read(path, dtype='float32', always_2d=True)
            if x.shape[1] == 1: x = np.repeat(x, 2, 1)
            self.cache[path] = (x[:, :2], sr)
        return self.cache[path]

    def onset(self, path, thresh=0.05):
        """seconds of lead-in before the sample first reaches thresh × its peak (slow bow attacks)."""
        k = ('onset', path)
        if k not in self.cache:
            x, ssr = self.load(path); m = np.abs(x).max(1); self.cache[k] = float(np.argmax(m > thresh * m.max())) / ssr
        return self.cache[k]

    def render(self, note, vel, dur, release=None, attack=None, max_len=None, trim=False):
        """stereo float array: note held for dur seconds, then the region's release (raised-cosine to 0).
        trim=True starts playback 15 ms before the sample's onset (with a 5 ms fade-in) so short notes speak on time."""
        r = self.find(note, vel); x, ssr = self.load(r['path']); self.last_onset = 0.0 if trim else self.onset(r['path'])
        if trim:
            i0 = int(max(0.0, self.onset(r['path']) - 0.015) * ssr)
            if i0 > 0:
                x = x[i0:].copy(); fi = min(len(x), int(0.005 * ssr)); x[:fi] *= np.linspace(0, 1, fi)[:, None]
        ratio = pitch_ratio(note, r['pitch_keycenter'], r['tune'], r.get('transpose', 0)) * ssr / self.sr
        rel = r['ampeg_release'] if release is None else release; att = r['ampeg_attack'] if attack is None else attack
        total = dur + rel if max_len is None else min(dur + rel, max_len)
        n = max(2, int(total * self.sr)); pos = np.arange(n) * ratio
        ls, le = r.get('loop_start'), r.get('loop_end')
        if ls is not None and le is not None and le > ls and r.get('loop_mode', 'loop_continuous') != 'no_loop':
            over = pos > le; pos[over] = ls + np.mod(pos[over] - ls, le - ls)
        valid = pos < len(x) - 1; n = int(valid.sum()) if not valid.all() else n; pos = pos[:n]
        i = pos.astype(np.int64); f = (pos - i)[:, None]
        y = x[i] * (1 - f) + x[np.minimum(i + 1, len(x) - 1)] * f
        env = np.ones(n); a = int(att * self.sr)
        if a > 1: env[:min(a, n)] = np.linspace(0, 1, a)[:min(a, n)]
        off = int(dur * self.sr)
        if off < n:
            rn = n - off; env[off:] *= 0.5 * (1 + np.cos(np.pi * np.arange(rn) / max(1, rn - 1)))
        else:
            fn = min(n, int(0.01 * self.sr)); env[-fn:] *= 0.5 * (1 + np.cos(np.pi * np.arange(fn) / max(1, fn - 1)))
        gain = 10 ** (r['volume'] / 20) * (vel / 127.0) ** 2 if r.get('ampeg_dynamic', 1) else 10 ** (r['volume'] / 20)
        return y * (env * gain)[:, None]

class Bus:
    """a stereo section bus: put(inst, t, note, vel, dur, pan) mixes a rendered note with constant-power pan."""
    def __init__(self, seconds, sr=44100):
        self.sr = sr; self.y = np.zeros((int(seconds * sr), 2))
    def put(self, inst, t, note, vel, dur, pan=0.0, gain=1.0, align=False, **kw):
        """align=True pre-rolls the note so its onset (not the sample start) lands on t, keeping the natural attack."""
        x = inst.render(note, vel, dur, **kw) * gain
        if align: t = max(0.0, t - max(0.0, inst.last_onset - 0.03))
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        i = int(round(t * self.sr)); j = min(len(self.y), i + len(x))
        if i < len(self.y): self.y[i:j, 0] += x[:j - i, 0] * l * 1.4142; self.y[i:j, 1] += x[:j - i, 1] * r * 1.4142

def test():
    import tempfile, soundfile as sf
    ok = bad = 0
    def expect(name, c):
        nonlocal ok, bad; print(('PASS ' if c else 'FAIL ') + name); ok += bool(c); bad += not c
    d = tempfile.mkdtemp(); sr = 44100; tt = np.arange(sr) / sr
    os.makedirs(os.path.join(d, 'My Dir'))
    sf.write(os.path.join(d, 'My Dir', 'a4.wav'), 0.5 * np.sin(2 * np.pi * 440 * tt), sr)
    sf.write(os.path.join(d, 'My Dir', 'a4_rr2.wav'), 0.4 * np.sin(2 * np.pi * 440 * tt), sr)
    sf.write(os.path.join(d, 'My Dir', 'c5_loud.wav'), 0.9 * np.sin(2 * np.pi * 523.2511 * tt), sr)
    text = ('<control>\ndefault_path=My Dir\\\n<global>\nampeg_release=0.5\n<group> //g\nseq_length=2\n'
            '<region>\nsample=a4.wav\nlokey=66 hikey=71 pitch_keycenter=69\nlovel=0\nhivel=90\nseq_position=1\n'
            '<region>\nsample=a4_rr2.wav\nlokey=66\nhikey=71\npitch_keycenter=69\nlovel=0\nhivel=90\nseq_position=2\n'
            '<group>\n<region>\nsample=c5_loud.wav\nlokey=66\nhikey=74\npitch_keycenter=72\nlovel=91\nhivel=127\ntune=0\nvolume=-3\n')
    regs = parse_sfz(text, d); inst = Instrument(regions=regs, sr=sr)
    expect('parse: 3 regions, default_path with a space + backslash', len(regs) == 3 and os.path.exists(regs[0]['path']))
    expect('parse: several opcodes on one line', regs[0]['lokey'] == 66 and regs[0]['hikey'] == 71)
    expect('parse: <global> release inherited', regs[2]['ampeg_release'] == 0.5)
    expect('keymap: note 69 vel 60 -> a4 layer', inst.find(69, 60)['sample'].startswith('a4'))
    expect('keymap: note 72 vel 100 -> loud c5 layer', inst.find(72, 100)['sample'] == 'c5_loud.wav')
    expect('keymap: gap (note 80) -> nearest keycenter', inst.find(80, 60)['pitch_keycenter'] == 69)
    seq = [inst.find(70, 50)['sample'] for _ in range(4)]
    expect('round-robin alternates rr1/rr2', seq == ['a4.wav', 'a4_rr2.wav', 'a4.wav', 'a4_rr2.wav'])
    expect('pitch ratio: +1 semitone = 2^(1/12)', abs(pitch_ratio(70, 69) - 2 ** (1 / 12)) < 1e-12)
    expect('pitch ratio: tune -100 cents cancels +1 semitone', abs(pitch_ratio(70, 69, -100) - 1) < 1e-12)
    y = Instrument(regions=regs, sr=sr).render(71, 60, 0.5, release=0.2)[:, 0]
    seg = y[: int(0.4 * sr)]; F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))); f0 = np.argmax(F) * sr / len(seg)
    expect(f'render: A4 sample played at note 71 sounds ~493.9 Hz (got {f0:.1f})', abs(f0 - 493.88) < 3)
    tail = y[-int(0.02 * sr):]
    expect('release tail ends at 0, no click', abs(y[-1]) < 1e-4 and np.max(np.abs(np.diff(tail))) < 0.01)
    expect('render length = dur + release', abs(len(y) / sr - 0.7) < 0.01)
    quiet = np.abs(Instrument(regions=regs, sr=sr).render(69, 40, 0.3)).max(); loud = np.abs(Instrument(regions=regs, sr=sr).render(69, 90, 0.3)).max()
    expect('velocity: louder velocity -> louder note', loud > quiet * 2)
    late = np.concatenate([np.zeros(int(0.2 * sr)), 0.5 * np.sin(2 * np.pi * 440 * tt)])
    sf.write(os.path.join(d, 'My Dir', 'late.wav'), late, sr)
    li = Instrument(regions=parse_sfz('<region>\nsample=late.wav\npitch_keycenter=69\n', os.path.join(d, 'My Dir')), sr=sr)
    yt = li.render(69, 100, 0.5, release=0.1, trim=True)[:, 0]
    expect('trim: slow-attack sample speaks within 20 ms', np.argmax(np.abs(yt) > 0.05 * np.abs(yt).max()) / sr < 0.02)
    print(f'{ok} passed, {bad} failed'); return bad == 0

if __name__ == '__main__':
    if sys.argv[1:] == ['--test']: sys.exit(0 if test() else 1)
    print(__doc__)
