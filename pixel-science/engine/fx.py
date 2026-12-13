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
