"""Pixel Science shared finishing effects (imported by every episode's render.py).

Episodes do:   sys.path.insert(0, ENGINE_DIR); import fx
and call, in frame():
    fr = fx.punch(fr, t, CUTS)                 # 1.05x -> 1.0x punch-in right after each cut
    fr = fx.flash(fr, t, CUTS)                 # short white flash on cuts (replaces the old per-episode flash loop)
and in overlay_text():
    fx.progress_bar(d, t, DUR)                 # chunky pixel progress bar under the title (retention)
    fx.subtitles(d, t, CHUNKS, POPFONT)        # karaoke subtitles: whole chunk visible, current word pops
    fx.save_card(fr, d, t, T0, "TITLE", ["line 1", "line 2"], SILKFONT)   # final 'save this' cheat card

Everything here is pure PIL/numpy on the 1080x1920 frame and never raises on odd input
(each helper is wrapped), so a bug here degrades the look but never kills a scheduled run.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FW, FH = 1080, 1920
K = (5, 7, 15)
WHITE = (244, 244, 248)
YEL = (255, 217, 61)
MINT = (95, 242, 200)
CYAN = (57, 198, 255)
CORAL = (255, 122, 122)
NAVY = (11, 16, 38)
CARD = (20, 28, 64)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _safe(fn):
    def w(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:  # never break a render
            import sys
            print("fx warning:", fn.__name__, e, file=sys.stderr)
            return a[0] if a and isinstance(a[0], Image.Image) else None
    w.__name__ = fn.__name__
    return w


@_safe
def punch(fr, t, cuts, amount=0.05, length=0.18):
    """Quick punch-in zoom right after a cut: starts at 1+amount and settles to 1.0."""
    since = [t - c for c in cuts if 0 <= t - c < length]
    if not since:
        return fr
    z = 1 + amount * (1 - _ease(since[0] / length))
    w, h = int(FW * z), int(FH * z)
    big = fr.resize((w, h), Image.NEAREST)
    x0, y0 = (w - FW) // 2, int((h - FH) * 0.45)
    return big.crop((x0, y0, x0 + FW, y0 + FH))


@_safe
def flash(fr, t, cuts, strength=0.5, length=0.08):
    since = [t - c for c in cuts if 0 <= t - c < length]
    if not since:
        return fr
    k = strength * (1 - since[0] / length)
    a = np.asarray(fr).astype(np.float32)
    return Image.fromarray((a * (1 - k) + 255 * k).astype(np.uint8))


@_safe
def progress_bar(d, t, dur, y=318, x0=150, x1=930, blocks=26):
    """Segmented pixel progress bar. Filled blocks mint, the leading block blinks yellow."""
    bw = (x1 - x0) / blocks
    filled = t / max(0.1, dur) * blocks
    d.rectangle([x0 - 6, y - 6, x1 + 6, y + 18], fill=K)
    for i in range(blocks):
        bx = x0 + i * bw
        if i < int(filled):
            col = MINT
        elif i == int(filled):
            col = YEL if int(t * 6) % 2 == 0 else (70, 80, 120)
        else:
            col = (40, 48, 86)
        d.rectangle([bx + 2, y, bx + bw - 3, y + 12], fill=col)


@_safe
def subtitles(d, t, chunks, fnt, y=1420, kw_col=YEL, maxw=900):
    """Karaoke subtitles. chunks = engine CHUNKS: list of [(t0, t1, word, is_kw, line_idx), ...].
    The whole chunk is visible as soon as it starts (easier to read than word-by-word typing);
    the word being spoken is drawn bigger and in yellow (keywords stay yellow after they are spoken)."""
    ch = None
    for c in chunks:
        if c[0][0] - 0.02 <= t < c[-1][1] + 0.35:
            ch = c
    if ch is not None:
        nxt = [c for c in chunks if c[0][0] > ch[0][0]]
        if nxt and t >= nxt[0][0][0] - 0.02:
            ch = None
    if ch is None:
        return
    size = fnt.size
    f = fnt
    words = [w[2] for w in ch]
    while d.textlength(" ".join(words), font=f) > maxw and size > 40:
        size -= 4
        f = ImageFont.truetype(fnt.path, size)
    fb = ImageFont.truetype(f.path, int(size * 1.14))
    rise = int(14 * (1 - _ease((t - ch[0][0]) / 0.12)))
    sp = d.textlength(" ", font=f)
    act = [w0 - 0.02 <= t < w1 for (w0, w1, w, kw, li) in ch]
    widths = [d.textlength(w[2], font=fb if a else f) for w, a in zip(ch, act)]
    x = FW / 2 - (sum(widths) + sp * (len(ch) - 1)) / 2
    for (w0, w1, w, kw, li), wd, active in zip(ch, widths, act):
        if active:
            d.text((x, y + rise - int((fb.size - size) * 0.75)), w, font=fb, fill=kw_col, stroke_width=10, stroke_fill=K)
        else:
            col = kw_col if (kw and t >= w1) else WHITE
            d.text((x, y + rise), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
        x += wd + sp


def _bookmark(d, x, y, s, col=YEL):
    d.polygon([(x, y), (x + 4 * s, y), (x + 4 * s, y + 6 * s), (x + 2 * s, y + 4.5 * s), (x, y + 6 * s)],
              fill=col, outline=K)


@_safe
def save_card(fr, d, t, t0, title, lines, silk, y=520):
    """Screenshot-worthy 'cheat card' for the end of the video: pops in at t0, holds.
    Keep title <= 16 chars and each line <= 22 chars (auto-shrinks if longer). 1-3 lines."""
    if t < t0:
        return
    k = _ease((t - t0) / 0.25)
    LH = 108
    w, h = 940, 175 + LH * len(lines)
    cx = FW / 2
    yy = y + int(60 * (1 - k))
    x0, x1 = cx - w / 2, cx + w / 2
    # pixel shadow + card + border
    d.rectangle([x0 + 18, yy + 18, x1 + 18, yy + h + 18], fill=K)
    d.rectangle([x0, yy, x1, yy + h], fill=CARD, outline=K, width=8)
    d.rectangle([x0 + 12, yy + 12, x1 - 12, yy + h - 12], outline=MINT, width=6)
    _bookmark(d, x1 - 120, yy - 18, 18)
    f = ImageFont.truetype(silk, 74)
    while d.textlength(title, font=f) > w - 220 and f.size > 34:
        f = ImageFont.truetype(silk, f.size - 4)
    d.text((x0 + 50, yy + 42), title, font=f, fill=YEL, stroke_width=6, stroke_fill=K)
    for i, ln in enumerate(lines):
        if t < t0 + 0.25 + 0.18 * i:
            continue
        fl = ImageFont.truetype(silk, 60)
        while d.textlength(ln, font=fl) > w - 150 and fl.size > 26:
            fl = ImageFont.truetype(silk, fl.size - 2)
        ly = yy + 150 + LH * i
        d.rectangle([x0 + 52, ly + 20, x0 + 74, ly + 42], fill=MINT)
        d.text((x0 + 98, ly), ln, font=fl, fill=WHITE, stroke_width=5, stroke_fill=K)


# ======================= v2 helpers (Pixel Science master prompt v2, 2026-12-14) =======================
# Structure: 0-1.5 s hook (no title) -> 1.5-3.0 s REWIND + SLOW replay of the hook -> one continuous
# zoom/cutaway into the subject -> 3-4 stages (top-left time/scale tag + one noun callout with a thin
# leader line, one label at a time) -> same-angle payoff -> >=1.5 s still stage-map save frame -> loop.
#
#   src = fx.replay_src(t, hook_end=1.5, rew_end=2.1, slow_end=3.0, key=(0.25, 0.7))
#       -> source time for the hook footage (None once t >= slow_end). Render the hook scene at src.
#   fr  = fx.replay_fx(fr, t)            # VHS look + "<< REWIND" / "SLOW x0.5" badge during the replay
#   fx.time_tag(d, t, t0, "DAYS 1-5", silk, sub="BLUE > PURPLE")     # top-left stage label
#   fx.callout(d, t, t0, "HEMOGLOBIN", (tx, ty), (lx, ly), silk)     # noun label + leader line
#   fx.stage_map(fr, d, t, t0, "BRUISE COLOR GUIDE", rows, silk, footer="GONE IN ~2-3 WEEKS")
#       rows = [([colors], "DAYS 1-5", "HEMOGLOBIN"), ...]  (3-4 rows) - the still save frame
#   fr  = fx.loop_blend(fr, t, dur, first_frame, span=0.35)          # last frames melt into frame 0
REPLAY = dict(hook_end=1.5, rew_end=2.1, slow_end=3.0)


def replay_src(t, hook_end=1.5, rew_end=2.1, slow_end=3.0, key=(0.25, 0.7), rew_to=0.1):
    """Map output time -> hook source time. Hook plays 1:1, then rewinds (fast, backwards) to rew_to,
    then replays the key moment slowly. Returns None after the replay (scene continues in real time)."""
    try:
        if t < hook_end:
            return t
        if t < rew_end:
            u = (t - hook_end) / (rew_end - hook_end)
            return hook_end - (hook_end - rew_to) * _ease(u)
        if t < slow_end:
            u = (t - rew_end) / (slow_end - rew_end)
            return key[0] + (key[1] - key[0]) * u
    except Exception:
        pass
    return None


def _badge(d, x, y, text, col, silk, size=56, icon=None):
    f = ImageFont.truetype(silk, size)
    w = d.textlength(text, font=f)
    iw = int(size * 1.2) if icon else 0
    d.rectangle([x + 10, y + 10, x + w + iw + 60, y + size + 46], fill=K)
    d.rectangle([x, y, x + w + iw + 50, y + size + 36], fill=K, outline=col, width=6)
    if icon == "rew":
        s = size * 0.5
        for k in range(2):
            ox = x + 24 + k * s * 0.9
            d.polygon([(ox + s, y + 18), (ox + s, y + 18 + 2 * s * 0.9), (ox, y + 18 + s * 0.9)], fill=col)
    elif icon == "slow":
        s = size * 0.5
        d.polygon([(x + 26, y + 18), (x + 26, y + 18 + 2 * s * 0.9), (x + 26 + s * 1.3, y + 18 + s * 0.9)], fill=col)
    d.text((x + 25 + iw, y + 16), text, font=f, fill=col, stroke_width=4, stroke_fill=K)


@_safe
def replay_fx(fr, t, silk=None, hook_end=1.5, rew_end=2.1, slow_end=3.0):
    """Channel signature: VHS rewind look (scanlines, tracking jitter, cool tint) then a slow-mo badge."""
    if not (hook_end <= t < slow_end):
        return fr
    if silk is None:
        import os
        silk = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Silkscreen-Regular.ttf")
    a = np.asarray(fr).astype(np.float32)
    rew = t < rew_end
    if rew:
        # cool desaturated tint + scanlines + a couple of jittered tracking bands
        g = a.mean(axis=2, keepdims=True)
        a = a * 0.55 + g * 0.45
        a[..., 2] = np.minimum(255, a[..., 2] * 1.12 + 10)
        a[::6] *= 0.72
        rng = np.random.default_rng(int(t * 30))
        for _ in range(3):
            y0 = int(rng.integers(0, FH - 60)); h = int(rng.integers(12, 40)); s = int(rng.integers(-36, 36))
            a[y0:y0 + h] = np.roll(a[y0:y0 + h], s, axis=1) * 0.9 + 25
    else:
        # slow-mo: slight letterbox + warm contrast
        a = np.clip((a - 128) * 1.08 + 128, 0, 255)
        a[:150] *= 0.25; a[-150:] *= 0.25
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    if rew:
        _badge(d, 50, 380, "REWIND", WHITE, silk, 60, "rew")
    else:
        if int(t * 4) % 2 == 0 or t - rew_end < 0.3:
            _badge(d, 50, 380, "SLOW x0.3", YEL, silk, 60, "slow")
    return out


@_safe
def time_tag(d, t, t0, text, silk, sub=None, x=50, y=380, col=YEL):
    """Top-left time/scale label for the current stage (MINUTES / HOURS / DAY 6 / 1 MM / 10 UM)."""
    if t < t0:
        return
    k = _ease((t - t0) / 0.2)
    xx = x - int(80 * (1 - k))
    f = ImageFont.truetype(silk, 64)
    w = d.textlength(text, font=f)
    d.rectangle([xx + 10, y + 10, xx + w + 60, y + 110], fill=K)
    d.rectangle([xx, y, xx + w + 50, y + 100], fill=K, outline=col, width=6)
    d.text((xx + 25, y + 14), text, font=f, fill=col, stroke_width=4, stroke_fill=K)
    if sub:
        fs = ImageFont.truetype(silk, 46)
        d.text((xx + 4, y + 118), sub, font=fs, fill=WHITE, stroke_width=7, stroke_fill=K)


@_safe
def callout(d, t, t0, text, target, label_xy, silk, size=56, col=WHITE):
    """One noun label (1-3 words, CAPS) with a thin pixel leader line drawn out from the target."""
    if t < t0:
        return
    k = _ease((t - t0) / 0.25)
    tx, ty = target
    lx, ly = label_xy
    f = ImageFont.truetype(silk, size)
    w = d.textlength(text, font=f)
    # leader line grows from the target, label pops in when the line arrives
    ex, ey = tx + (lx - tx) * k, ty + (ly - ty) * k
    d.line([(tx, ty), (ex, ey)], fill=K, width=12)
    d.line([(tx, ty), (ex, ey)], fill=col, width=5)
    d.rectangle([tx - 12, ty - 12, tx + 12, ty + 12], fill=col, outline=K, width=4)
    if k > 0.6:
        bx = lx if lx >= tx else lx - w - 30
        bx = max(20, min(FW - w - 50, bx))
        by = ly - size // 2 - 14
        d.rectangle([bx + 8, by + 8, bx + w + 38, by + size + 36], fill=K)
        d.rectangle([bx, by, bx + w + 30, by + size + 28], fill=(20, 24, 44), outline=col, width=4)
        d.text((bx + 15, by + 10), text, font=f, fill=col, stroke_width=3, stroke_fill=K)


@_safe
def stage_map(fr, d, t, t0, title, rows, silk, footer=None, bg=(250, 238, 214)):
    """Still 'save frame': every stage on one screenshot-able card. rows = [([colors], time, name)].
    Hold it >= 1.5 s with nothing moving except a tiny bookmark blink."""
    if t < t0:
        return
    d.rectangle([0, 0, FW, FH], fill=bg)
    ft = ImageFont.truetype(silk, 84)
    while d.textlength(title, font=ft) > 1000 and ft.size > 40:
        ft = ImageFont.truetype(silk, ft.size - 4)
    tw = d.textlength(title, font=ft)
    d.text(((FW - tw) / 2, 300), title, font=ft, fill=(40, 30, 60), stroke_width=0)
    _bookmark(d, 960, 170, 16, (255, 150, 60))
    n = len(rows)
    top, rh = 480, min(270, int(900 / max(1, n)))
    fn = ImageFont.truetype(silk, 70)
    fs = ImageFont.truetype(silk, 54)
    for i, (cols, when, name) in enumerate(rows):
        y = top + i * rh
        # chips
        for j, c in enumerate(cols):
            cx = 70 + j * 150
            d.rectangle([cx + 10, y + 10, cx + 140, y + 140], fill=K)
            d.rectangle([cx, y, cx + 130, y + 130], fill=c, outline=K, width=6)
        tx = 70 + max(2, len(cols)) * 150 + 20
        f2 = fn
        while d.textlength(name, font=f2) > FW - tx - 40 and f2.size > 30:
            f2 = ImageFont.truetype(silk, f2.size - 4)
        d.text((tx, y - 4), name, font=f2, fill=(30, 24, 50))
        d.text((tx, y + 76), when, font=fs, fill=(200, 80, 60))
        if i < n - 1:   # arrow down to the next stage
            ax = 135
            d.rectangle([ax - 6, y + 148, ax + 6, y + rh - 40], fill=(30, 24, 50))
            d.polygon([(ax - 26, y + rh - 46), (ax + 26, y + rh - 46), (ax, y + rh - 14)], fill=(30, 24, 50))
    if footer:
        ff = ImageFont.truetype(silk, 58)
        w = d.textlength(footer, font=ff)
        yb = top + n * rh + 10
        d.rectangle([(FW - w) / 2 - 30, yb, (FW + w) / 2 + 30, yb + 90], fill=(30, 24, 50))
        d.text(((FW - w) / 2, yb + 14), footer, font=ff, fill=YEL)


@_safe
def loop_blend(fr, t, dur, first, span=0.35):
    """Cross-fade the last `span` seconds into the first frame so the reel loops seamlessly."""
    if first is None or t < dur - span:
        return fr
    k = _ease((t - (dur - span)) / span)
    a = np.asarray(fr.convert("RGB")).astype(np.float32)
    b = np.asarray(first.convert("RGB")).astype(np.float32)
    return Image.fromarray((a * (1 - k) + b * k).astype(np.uint8))
