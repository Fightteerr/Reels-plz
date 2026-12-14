# EP01 bruise: chiptune BGM + SFX, no narration.  writes mix.m4a
import numpy as np, subprocess
SR = 44100; DUR = 30.0; N = int(SR * DUR); t = np.arange(N) / SR
def sq(f, tt, duty=0.5): return np.where((tt * f) % 1 < duty, 1.0, -1.0)
def tri(f, tt): return 2 * np.abs(2 * ((tt * f) % 1) - 1) - 1
def note(m): return 440 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(1)
bgm = np.zeros(N, np.float32)
bpm = 120; beat = 60 / bpm; step = beat / 4
chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]  # C Am F G (bright)
for s in range(int(DUR / step)):
    t0 = s * step; i0 = int(t0 * SR); L = int(step * SR); tt = np.arange(L) / SR
    ch = chords[int(t0 / (beat * 4)) % 4]
    m = ch[[0, 1, 2, 1][s % 4]] + 12 + (12 if (s // 4) % 4 == 3 and s % 2 else 0)
    seg_ = 0.09 * sq(note(m), tt, 0.25) * np.exp(-tt * 16)
    if s % 4 == 0:
        bl = int(beat * SR * 0.9); bt = np.arange(bl) / SR
        b = 0.2 * tri(note(ch[0] - 24), bt) * np.minimum(1, np.exp(-bt * 3))
        e = min(N, i0 + bl); bgm[i0:e] += b[:e - i0]
    if s % 4 == 2:
        hl = int(0.03 * SR); h = 0.04 * rng.uniform(-1, 1, hl) * np.exp(-np.arange(hl) / SR * 120)
        e = min(N, i0 + hl); bgm[i0:e] += h[:e - i0]
    e = min(N, i0 + L); bgm[i0:e] += seg_[:e - i0]
env = np.clip((t - 0.8) / 0.4, 0, 1)                 # enters at 0.8 s
duck = 1 - 0.85 * ((t > 1.5) & (t < 3.0))            # nearly silent during rewind/slow replay
duck = np.convolve(duck, np.ones(2000) / 2000, 'same')
bgm *= 0.75 * env * duck * np.minimum(1, (DUR - t) / 0.15)
sfx = np.zeros(N, np.float32)
def add(a, at, g=1.0):
    i = int(at * SR); e = min(N, i + len(a)); sfx[i:e] += g * a[:e - i]
def thunk(pitch=1.0, L=0.25):
    n = int(L * SR); tt = np.arange(n) / SR
    f = (140 * np.exp(-tt * 14) + 50) * pitch; ph = np.cumsum(f) / SR
    body = 0.6 * tri(1, ph) * np.exp(-tt * 12 / (L / 0.25))
    nz = 0.35 * np.random.default_rng(3).uniform(-1, 1, n) * np.exp(-tt * 60 / (L / 0.25))
    return body + nz
def ow():
    n = int(0.22 * SR); tt = np.arange(n) / SR; f = 700 * np.exp(-tt * 4); ph = np.cumsum(f) / SR
    return 0.22 * np.sign(np.sin(2 * np.pi * ph)) * np.exp(-tt * 6)
def clatter():
    out = np.zeros(int(0.35 * SR))
    for k, at in enumerate((0.0, 0.09, 0.16, 0.22)):
        n = int(0.03 * SR); i = int(at * SR)
        out[i:i + n] += (0.35 - k * 0.06) * np.random.default_rng(k).uniform(-1, 1, n) * np.exp(-np.arange(n) / SR * 90)
    return out
def rewind():
    n = int(0.7 * SR); tt = np.arange(n) / SR
    f = 300 + 1800 * (tt / 0.7) + 120 * np.sin(2 * np.pi * 22 * tt); ph = np.cumsum(f) / SR
    return (0.16 * sq(1, ph, 0.5) + 0.06 * np.random.default_rng(5).uniform(-1, 1, n)) * np.minimum(1, (0.7 - tt) * 20)
def whoosh(L=0.8, up=True):
    n = int(L * SR); tt = np.arange(n) / SR
    nz = np.random.default_rng(6).uniform(-1, 1, n); nz = np.convolve(nz, np.ones(18) / 18, 'same')
    return 0.5 * nz * np.sin(np.pi * tt / L)
def zoom(up=True):
    n = int(0.7 * SR); tt = np.arange(n) / SR
    f = 180 * np.exp(tt * 3.0) if up else 1300 * np.exp(-tt * 3.0); ph = np.cumsum(f) / SR
    return (0.16 * np.sign(np.sin(2 * np.pi * ph)) + 0.08 * np.random.default_rng(2).uniform(-1, 1, n)) * np.sin(np.pi * tt / 0.7)
def pop():
    n = int(0.12 * SR); tt = np.arange(n) / SR; f = 900 * np.exp(-tt * 25) + 180; ph = np.cumsum(f) / SR
    return 0.4 * np.sign(np.sin(2 * np.pi * ph)) * np.exp(-tt * 30)
def crack():
    n = int(0.08 * SR); return 0.3 * np.random.default_rng(9).uniform(-1, 1, n) * np.exp(-np.arange(n) / SR * 70)
def sparkle(ms=(84, 88, 91, 96, 100)):
    out = []
    for m in ms:
        n = int(0.06 * SR); tt = np.arange(n) / SR; out.append(0.18 * sq(note(m), tt, 0.25) * np.exp(-tt * 25))
    return np.concatenate(out)
def blip(m, L=0.07):
    n = int(L * SR); tt = np.arange(n) / SR; return 0.16 * sq(note(m), tt, 0.25) * np.exp(-tt * 20)
def shutter():
    n = int(0.12 * SR); tt = np.arange(n) / SR; nz = np.random.default_rng(4).uniform(-1, 1, n)
    return 0.35 * nz * (np.exp(-tt * 80) + 0.6 * np.exp(-np.abs(tt - 0.06) * 120))
add(thunk(), 0.35); add(ow(), 0.42); add(clatter(), 0.62)
add(rewind(), 1.5); add(whoosh(), 2.2, 0.35); add(thunk(0.55, 0.6), 2.6, 0.9)
add(zoom(True), 3.0); add(crack(), 4.6); add(pop(), 5.0); add(pop(), 6.2, 0.6)
add(pop(), 10.0); add(sparkle(), 12.6); add(pop(), 15.0)
for k, at in enumerate((16.4, 17.0, 17.6, 18.2, 18.8)): add(blip(88 + k * 2), at)
add(zoom(False), 20.0); add(np.concatenate([blip(79, 0.1), blip(84, 0.25)]), 22.6)
add(shutter(), 25.0); add(np.concatenate([blip(76, 0.09), blip(72, 0.16)]), 29.6)
mix = bgm + sfx
mix = mix / np.max(np.abs(mix)) * 0.95
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '192k', 'mix.m4a'],
               input=mix.astype(np.float32).tobytes(), check=True)
print('ok')
