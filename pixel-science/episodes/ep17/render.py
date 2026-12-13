# EP17 (do we only use 10% of our brain? myth) - built from the ep16 template (engine/fx.py hooks).
import math, subprocess, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# shared finishing effects (punch-in cuts, karaoke subtitles, progress bar, save card) live in engine/fx.py
for _p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine"),
           "/home/claude/reels-plz/pixel-science/engine"):
    if os.path.exists(os.path.join(_p, "fx.py")):
        sys.path.insert(0, os.path.abspath(_p)); break
import fx

W, H = 180, 320          # pixel-art canvas
S = 6                    # upscale -> 1080x1920
FW, FH = W * S, H * S
FPS = 30
DUR = 35.0
OUT = sys.argv[1] if len(sys.argv) > 1 else "video_noaudio.mp4"
STILLS = [float(x) for x in sys.argv[2:]]  # if given, only render these times to PNG

# ---------------- palette ----------------
NAVY = (11, 16, 38)
PURPLE = (22, 14, 46)
TEALBG = (8, 30, 44)
MINT = (95, 242, 200)
CYAN = (57, 198, 255)
YEL = (255, 217, 61)
CORAL = (255, 122, 122)
K = (5, 7, 15)
WHITE = (244, 244, 248)
SHADE = (190, 196, 220)
SKIN = (242, 201, 160)
BLUSH = (255, 150, 140)
GOG = (31, 181, 168)
GOGL = (160, 255, 235)
STRAP = (14, 94, 90)
PANTS = (42, 51, 88)
SHOE = (20, 24, 44)

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def clamp01(t):
    return max(0.0, min(1.0, t))

# ---------------- John sprite (NO NECK) ----------------
JOHN = [
    "....KKKKKKKK....",
    "..KKSSSSSSSSKK..",
    ".KDGGGGDDGGGGDK.",
    "KSDGggGDDGggGDSK",
    "KSSGGGGSSGGGGSSK",
    "KSSSSSSSSSSSSSSK",
    "KSSSESSSSSSESSSK",
    "KSSSESSSSSSESSSK",
    "KSBBSSSSSSSSBBSK",
    ".KSSSSSMMSSSSSK.",
    "..KKKKKKKKKKKK..",
    ".KWWWWWccWWWWWK.",
    "KWWWWWWccWWWWWWK",
    "KWwWWWWWWWWWWwWK",
    "KSwWWWWWWWWWWwSK",
    ".KWWWWWWWWWWWWK.",
    ".KWWWWWKKWWWWWK.",
    "..KPPK....KPPK..",
    "..KOOK....KOOK..",
    "..KKKK....KKKK..",
]
CMAP = {"K": K, "S": SKIN, "D": STRAP, "G": GOG, "g": GOGL, "E": K, "B": BLUSH,
        "M": (170, 60, 70), "W": WHITE, "w": SHADE, "c": CYAN, "P": PANTS, "O": SHOE}

def john_grid(face="neutral", arm=None):
    g = [list(r) for r in JOHN]
    if face == "surprised":
        for r in (6, 7):
            g[r][4] = "E"; g[r][3] = "E"; g[r][11] = "E"; g[r][12] = "E"
        g[5][3] = "E"; g[5][4] = "E"; g[5][11] = "E"; g[5][12] = "E"
        g[9] = list(".KSSSSSKKSSSSSK.")
        g[8] = list("KSBBSSSKKSSSBBSK")
    elif face == "hic":
        g[6] = list("KSSSESSSSSSESSSK")
        g[7] = list("KSSSESSSSSSESSSK")
        g[5][3] = "E"; g[5][4] = "E"; g[5][11] = "E"; g[5][12] = "E"
        g[8] = list("KBBBBSSKKSSBBBBK")
        g[9] = list(".KBBSSSKKSSSBBK.")
    elif face == "yawn":
        g[6] = list("KSSSSSSSSSSSSSSK")
        g[7] = list("KSSEESSSSSSEESSK")
        g[8] = list("KSBBSKMMMMKSBBSK")
        g[9] = list(".KSSSKMMMMKSSSK.")
    elif face == "smile":
        g[8] = list("KSBBSSMSSMSSBBSK")
        g[9] = list(".KSSSSSMMSSSSSK.")
        g[6][4] = "S"; g[7][4] = "E"; g[6][11] = "S"; g[7][11] = "E"
    extra = []
    if arm == "point":   # left arm raised toward upper-left
        for r in (13, 14):
            g[r][1] = "W"
        extra = [(-1, 12, K), (-2, 11, K), (-1, 11, WHITE), (-2, 10, WHITE), (-3, 9, WHITE),
                 (-3, 10, K), (-4, 9, K), (-4, 8, SKIN), (-5, 7, SKIN), (-5, 8, K), (-4, 7, K), (-6, 6, K), (-5, 6, SKIN)]
    if arm == "thumb":   # right arm thumbs-up
        g[14][14] = "W"
        extra = [(16, 12, WHITE), (16, 11, WHITE), (17, 10, WHITE), (16, 13, K), (17, 11, K), (18, 10, K),
                 (17, 9, SKIN), (18, 9, SKIN), (17, 8, SKIN), (16, 9, K), (19, 9, K), (17, 7, SKIN), (18, 8, K),
                 (16, 8, K), (16, 7, K), (18, 7, K), (17, 6, K), (17, 10, K), (16, 10, WHITE)]
    return g, extra

def draw_john(px, x0, y0, s=2, face="neutral", arm=None):
    g, extra = john_grid(face, arm)
    for r, row in enumerate(g):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            col = CMAP[ch]
            px.rectangle([x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1], fill=col)
    for (c, r, col) in extra:
        px.rectangle([x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1], fill=col)

JX, JY = 128, 238   # small John position (bottom-right, inside reels safe area)

# ---------------- backgrounds ----------------
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

def make_bg(base):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
    v = np.clip(d - 0.35, 0, 1)
    th = BAYER[yy % 4, xx % 4]
    dark = (v * 2.2 > th).astype(np.float32)
    lite = ((1 - np.clip(d / 0.5, 0, 1)) * 0.9 > th).astype(np.float32)
    arr = np.zeros((H, W, 3), np.float32) + np.array(base, np.float32)
    arr = arr * (1 - 0.35 * dark[..., None]) + lite[..., None] * 6
    # sparse star pixels
    rng = np.random.default_rng(7)
    for _ in range(40):
        x, y = rng.integers(0, W), rng.integers(0, H)
        arr[y, x] = np.array(base) + 28
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

BG = {"navy": make_bg(NAVY), "purple": make_bg(PURPLE), "teal": make_bg(TEALBG)}

def add_glow(img, glow, strength=1.0, radius=3):
    """glow: RGB image of bright parts. Blur at low-res, quantize to 3 steps (retro), add."""
    b = np.asarray(glow.filter(ImageFilter.GaussianBlur(radius)), np.float32)
    b = np.floor(b / 40.0) * 40.0 * 0.55 * strength
    a = np.asarray(img, np.float32) + b
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def dome_poly(xc, x0, x1, base, h, th, cam=None, n=24):
    up, lo = [], []
    hw = (x1 - x0) / 2
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        y = base - h * (1 - ((x - xc) / hw) ** 2)
        up.append((x, y)); lo.append((x, y + th))
    pts = up + lo[::-1]
    if cam:
        pts = [cam(p) for p in pts]
    return pts

# ---------------- fonts / text ----------------
SILK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Silkscreen-Regular.ttf") if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "Silkscreen-Regular.ttf")) else "/home/claude/reels-plz/pixel-science/engine/Silkscreen-Regular.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def text_runs(d, cx, y, runs, fnt, stroke=8, anchor_center=True):
    """runs: list of (text, color). draws centered line."""
    widths = [d.textlength(t, font=fnt) for t, _ in runs]
    total = sum(widths)
    x = cx - total / 2 if anchor_center else cx
    for (t, col), w in zip(runs, widths):
        d.text((x, y), t, font=fnt, fill=col, stroke_width=stroke, stroke_fill=K)
        x += w




# ---------------- narration timing & subtitles ----------------
DUR = 24.4
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "You only use 10% of your brain? Nope. Total myth.", {"10%", "Nope.", "myth."}),
    ("N2-1", 2.95, "Brain scans show you use almost all of it over a day.", {"scans", "almost", "all", "day."}),
    ("N2-2", 5.95, "Even when you sleep, your whole brain stays busy.", {"sleep,", "whole", "busy."}),
    ("N3-1", 8.90, "So why isn't it all lit up at once?", {"all", "once?"}),
    ("N3-2", 10.90, "Parts take turns, like windows in a city at night.", {"turns,", "windows", "city"}),
    ("N4-1", 13.85, "And it's pricey: about 2% of your weight, 20% of your calories.", {"pricey:", "2%", "weight,", "20%", "calories."}),
    ("N5-1", 18.00, "Oh, and no record shows Einstein ever said it.", {"no", "record", "Einstein"}),
    ("N5-2", 21.05, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"10%": 11, "2%": 10, "20%": 13}

WORDS = []   # (t0, t1, word, is_kw, line_idx)
for li, (vid, st, txt, kws) in enumerate(VO):
    ws = txt.split()
    wts = [SPOKEN_LEN.get(w, len(w.strip(",.!?:"))) + 2 for w in ws]
    d = DURS[vid] - 0.12
    tot = sum(wts); acc = st + 0.06
    for w, wt in zip(ws, wts):
        dt = d * wt / tot
        WORDS.append((acc, acc + dt, w, w in kws, li))
        acc += dt

def word_time(line_id, word):
    li = [v[0] for v in VO].index(line_id)
    for w in WORDS:
        if w[4] == li and w[2] == word:
            return w[0]
    raise KeyError(word)

CHUNKS = []
for li in range(len(VO)):
    lw = [w for w in WORDS if w[4] == li]
    cur = []
    for w in lw:
        if cur and (len(cur) >= 4 or sum(len(x[2]) + 1 for x in cur) + len(w[2]) > 22):
            CHUNKS.append(cur); cur = []
        cur.append(w)
        if w[2][-1] in ".!?:,":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

T_NOPE = word_time("N1-1", "Nope.")
T_MYTH = word_time("N1-1", "myth.")
T_SCANS = word_time("N2-1", "scans")
T_ALMOST = word_time("N2-1", "almost")
T_DAY = word_time("N2-1", "day.")
T_SLEEP = word_time("N2-2", "sleep,")
T_WHOLE = word_time("N2-2", "whole")
T_BUSY = word_time("N2-2", "busy.")
T_ONCE = word_time("N3-1", "once?")
T_TURNS = word_time("N3-2", "turns,")
T_WIN = word_time("N3-2", "windows")
T_PRICEY = word_time("N4-1", "pricey:")
T_2 = word_time("N4-1", "2%")
T_20 = word_time("N4-1", "20%")
T_CAL = word_time("N4-1", "calories.")
T_REC = word_time("N5-1", "record")
T_EIN = word_time("N5-1", "Einstein")
T_SAVE = word_time("N5-2", "Save")

S1E = 2.85
S2Z = S1E + 0.6          # end of the zoom-into-the-brain shot
S2B = 5.85               # sub-cut: asleep, brain still busy
S3B = 10.85              # sub-cut: city at night, windows take turns
S4B = T_20 - 0.1         # sub-cut: calories bar fills, brain eats
S5B = 20.85              # save card
SCENES = [(0.0, S1E), (S1E, 8.8), (8.8, 13.75), (13.75, 17.9), (17.9, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
DIM = (96, 84, 120); DIMD = (60, 52, 82)
LITC = [MINT, YEL, CYAN, CORAL, (200, 150, 255), MINT, YEL, CYAN, CORAL, (200, 150, 255), MINT, YEL]
FOOD = (230, 160, 70); FOODD = (170, 100, 40)
BLDG = (30, 36, 70); BLDGD = (20, 24, 50); WIN_ON = (255, 217, 120); WIN_OFF = (40, 46, 84)
PAPER = (236, 228, 200); PAPERD = (180, 170, 140)
BED = (57, 120, 200); BEDD = (36, 80, 150)
SEEDS = [(-26, -12), (-12, -20), (6, -22), (24, -14), (34, 2), (-32, 6), (-14, -2), (6, -4), (20, 10), (-10, 14)]
_BC = {}

def brain_maps(s):
    key = round(s, 2)
    if key in _BC:
        return _BC[key]
    R = int(46 * s) + 3
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(float)
    u, v = xx / s, yy / s
    main = ((u / 40) ** 2 + ((v + 2) / 29) ** 2 <= 1) & (v < 21)
    cer = ((u - 20) / 15) ** 2 + ((v - 22) / 9) ** 2 <= 1
    stem = (np.abs(u - 6) < 5) & (v > 16) & (v < 36)
    mask = main | cer | stem
    uu = u + 2.5 * np.sin(v * 0.45); vv = v + 2.5 * np.sin(u * 0.5)
    dist = np.stack([(uu - a) ** 2 + (vv - b) ** 2 for (a, b) in SEEDS])
    lab = np.argmin(dist, 0)
    lab[cer & ~main] = 10
    lab[stem & ~main & ~cer] = 11
    bd = np.zeros_like(mask)
    bd[:, :-1] |= lab[:, :-1] != lab[:, 1:]
    bd[:-1, :] |= lab[:-1, :] != lab[1:, :]
    bd &= mask
    dil = np.zeros_like(mask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            dil |= np.roll(np.roll(mask, dy, 0), dx, 1)
    edge = dil & ~mask
    _BC[key] = (R, mask, lab, bd, edge)
    return _BC[key]

def brain(img, glow, cx, cy, s, lit, t=0.0):
    """side-view pixel brain with 12 regions; lit[i] in 0..1 lights region i."""
    R, mask, lab, bd, edge = brain_maps(s)
    a = np.asarray(img).copy(); g = np.asarray(glow).copy()
    x0, y0 = int(cx) - R, int(cy) - R
    h, w = mask.shape
    ys, xs = slice(max(0, y0), min(H, y0 + h)), slice(max(0, x0), min(W, x0 + w))
    my, mx = slice(ys.start - y0, ys.stop - y0), slice(xs.start - x0, xs.stop - x0)
    cols = np.zeros((12, 3), np.float32); gc = np.zeros((12, 3), np.float32)
    for i in range(12):
        k = clamp01(lit[i])
        flick = 0.85 + 0.15 * math.sin(t * 9 + i * 1.7)
        cols[i] = np.array(mix(DIM, LITC[i], k * flick), np.float32)
        gc[i] = np.array(LITC[i], np.float32) * 0.45 * k
    pc = cols[lab]; pc[bd] = pc[bd] * 0.55
    sub = a[ys, xs].astype(np.float32); m = mask[my, mx]
    sub[m] = pc[my, mx][m]
    sub[edge[my, mx]] = np.array(K, np.float32)
    a[ys, xs] = sub.astype(np.uint8)
    gs = g[ys, xs].astype(np.float32); gm = mask[my, mx]
    gs[gm] = np.maximum(gs[gm], gc[lab][my, mx][gm])
    g[ys, xs] = gs.astype(np.uint8)
    return Image.fromarray(a), Image.fromarray(g)

def sparks(d, cx, cy, s, t, n=6, col=WHITE):
    for j in range(n):
        ph = (t * 1.3 + j / n) % 1
        a0 = j * 2.4 + t * 0.7
        x = cx + math.cos(a0) * 30 * s * ph; y = cy - 2 * s + math.sin(a0) * 20 * s * ph
        d.rectangle([x, y, x + 1, y + 1], fill=col)

def head(d, cx, cy):
    """sleeping head on a pillow in bed, eyes closed."""
    d.rounded_rectangle([cx - 70, cy + 4, cx + 74, cy + 40], 6, fill=BED, outline=K)          # blanket
    d.line([(cx - 70, cy + 14), (cx + 74, cy + 14)], fill=BEDD, width=2)
    d.rounded_rectangle([cx - 76, cy - 14, cx - 30, cy + 10], 8, fill=WHITE, outline=K)        # pillow
    d.ellipse([cx - 66, cy - 26, cx - 34, cy + 6], fill=SKIN, outline=K)
    d.line([(cx - 60, cy - 12), (cx - 54, cy - 12)], fill=K, width=1)
    d.line([(cx - 48, cy - 12), (cx - 42, cy - 12)], fill=K, width=1)
    d.rectangle([cx - 62, cy - 26, cx - 38, cy - 20], fill=(90, 60, 40))

def city(d, gd, t):
    d.rectangle([0, 236, W, H], fill=BLDGD)
    d.ellipse([12, 104, 32, 124], fill=(240, 236, 200), outline=K)
    d.ellipse([18, 102, 38, 122], fill=(22, 14, 46))
    gd.ellipse([6, 96, 38, 130], fill=(40, 40, 30))
    blds = [(6, 140, 34), (42, 112, 30), (76, 128, 36), (116, 104, 30), (150, 132, 28)]
    for bi, (x, top, w) in enumerate(blds):
        d.rectangle([x, top, x + w, 236], fill=BLDG, outline=K)
        for r in range(int((236 - top - 8) / 10)):
            for c in range(int((w - 4) / 8)):
                wx, wy = x + 4 + c * 8, top + 6 + r * 10
                grp = (bi * 3 + r // 2 + c) % 5
                on = (int(t * 2.2) + grp) % 5 < 2
                d.rectangle([wx, wy, wx + 4, wy + 5], fill=WIN_ON if on else WIN_OFF)
                if on:
                    gd.rectangle([wx - 1, wy - 1, wx + 5, wy + 6], fill=(70, 60, 20))

def cookie(d, x, y, r=9):
    d.ellipse([x - r, y - r, x + r, y + r], fill=FOOD, outline=K)
    for (u, v) in ((-3, -3), (3, -1), (-1, 3), (4, 4)):
        d.rectangle([x + u, y + v, x + u + 1, y + v + 1], fill=(90, 50, 30))

def bar(d, gd, x, y0, y1, k, col):
    d.rectangle([x - 18, y0, x + 18, y1], fill=(20, 24, 50), outline=WHITE)
    if k > 0:
        top = min(y1 - 3, y1 - (y1 - y0 - 4) * k)
        d.rectangle([x - 15, top, x + 15, y1 - 2], fill=col)
        gd.rectangle([x - 18, top - 3, x + 18, y1], fill=mix((0, 0, 0), col, 0.3))

def lit_n(t, start, dur, n=12):
    """light regions one after another starting at `start` over `dur` seconds."""
    return [clamp01((t - start - i * dur / n) / 0.2) for i in range(n)]

def scene1(t):
    """frame 0: pulsing brain with only one slice lit (10%), sparks; on 'Nope' everything lights."""
    img = BG["navy"].copy(); glow = Image.new("RGB", (W, H))
    lit = [1.0 if i == 6 else 0.0 for i in range(12)]
    if t > T_NOPE - 0.1:
        lit = [max(l, c) for l, c in zip(lit, lit_n(t, T_NOPE - 0.1, 0.45))]
    s = 1.55 + 0.04 * math.sin(t * 8)
    img, glow = brain(img, glow, 88, 168, s, lit, t)
    d = ImageDraw.Draw(img)
    sparks(d, 88, 168, s, t, 8, WHITE)
    img = add_glow(img, glow, 1.3, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_NOPE - 0.1 else "neutral")
    return img

def scene2(t):
    t0 = SCENES[1][0]
    img = BG["purple"].copy(); glow = Image.new("RGB", (W, H))
    if t < S2Z:
        za = ease((t - t0) / 0.6)
        img, glow = brain(img, glow, 88, 168, 1.55, [1.0] * 12, t)
        return img, za, "zoom"
    if t < S2B:
        # brain scan over a day: regions light one after another while a 24 h clock runs
        lit = lit_n(t, S2Z, (T_DAY - S2Z) * 0.95)
        lit = [l * (0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 5 + i))) for i, l in enumerate(lit)]
        img, glow = brain(img, glow, 88, 184, 1.6, lit, t)
        d = ImageDraw.Draw(img)
        # scanner ring sweeping
        sy = 184 + 52 * math.sin(t * 3.2)
        d.line([(10, sy), (170, sy)], fill=CYAN, width=1)
        ImageDraw.Draw(glow).line([(10, sy), (170, sy)], fill=(20, 80, 100), width=3)
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="neutral" if t < T_ALMOST else "surprised")
        return img, 1.0, "scan"
    # asleep - brain still busy
    img = BG["navy"].copy(); glow = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    head(d, 88, 186)
    lit = [0.6 + 0.4 * math.sin(t * 6 + i * 1.3) for i in range(12)]
    img, glow = brain(img, glow, 100, 120, 1.15, lit, t)
    d = ImageDraw.Draw(img)
    for j, (bx, by, r) in enumerate(((46, 166, 2), (54, 154, 3), (64, 142, 4))):
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=WHITE, outline=K)
    sparks(d, 100, 120, 1.15, t, 8, WHITE)
    img = add_glow(img, glow, 1.3, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_BUSY - 0.1 else "neutral")
    return img, 1.0, "sleep"

def scene3(t):
    glow = Image.new("RGB", (W, H))
    if t < S3B:
        img = BG["navy"].copy()
        # everything blinking on at once -> "?"
        on = 1.0 if (t * 4) % 1 < 0.5 else 0.25
        img, glow = brain(img, glow, 80, 172, 1.6, [on] * 12, t)
        d = ImageDraw.Draw(img)
        if t > T_ONCE - 0.15:
            qmark(d, ImageDraw.Draw(glow), 146, 92, YEL, 4)
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised")
        return img, {"part": "a"}
    img = BG["purple"].copy(); d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
    city(d, gd, t)
    img = add_glow(img, glow, 1.1, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile")
    return img, {"part": "b"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); img = BG["teal"].copy()
    d = ImageDraw.Draw(img)
    k2 = ease((t - T_2 + 0.1) / 0.35) * 0.02 if t > T_2 - 0.1 else 0.0
    k20 = ease((t - T_20 + 0.1) / 0.5) * 0.20 if t > T_20 - 0.1 else 0.0
    gd = ImageDraw.Draw(glow)
    # bars are shown x4 so 2% vs 20% is visible (labels carry the real numbers)
    bar(d, gd, 46, 104, 192, k2 * 4, CORAL)
    bar(d, gd, 132, 104, 192, k20 * 4, YEL)
    img, glow = brain(img, glow, 46, 92, 0.42, [1.0] * 12, t)
    chew = t > T_20 - 0.1 and (t * 6) % 1 < 0.5
    img, glow = brain(img, glow, 132 + (1 if chew else 0), 92, 0.42, [1.0] * 12, t)
    d = ImageDraw.Draw(img)
    if t > T_20 - 0.4 and t < T_20 + 1.6:
        k = clamp01((t - T_20 + 0.4) / 0.6)
        if k < 1:
            cookie(d, 172 - 34 * k, 60 + 30 * k, 6)
    if t > T_CAL - 0.1:
        for j in range(3):
            cookie(d, 20 + j * 14, 226 + 4 * math.sin(t * 6 + j), 6)
    img = add_glow(img, glow, 1.1, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_20 - 0.1 else "neutral")
    return img, {"part": "b" if t >= S4B else "a"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    gd = ImageDraw.Draw(glow)
    if t < S5B:
        # a quote sheet searched with a magnifier -> nothing found
        d.rectangle([40, 110, 140, 230], fill=PAPER, outline=K)
        for j in range(8):
            d.line([(50, 126 + j * 12), (130 - (j % 3) * 14, 126 + j * 12)], fill=PAPERD, width=2)
        a = t * 3.0
        mx, my = 90 + 26 * math.cos(a), 168 + 30 * math.sin(a * 1.3)
        d.line([(mx + 10, my + 10), (mx + 22, my + 22)], fill=(150, 100, 60), width=4)
        d.ellipse([mx - 13, my - 13, mx + 13, my + 13], fill=None, outline=K, width=4)
        d.ellipse([mx - 11, my - 11, mx + 11, my + 11], outline=CYAN, width=1)
        gd.ellipse([mx - 14, my - 14, mx + 14, my + 14], fill=(10, 50, 60))
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="neutral" if t < T_REC else "surprised")
        return img, 1.0
    img, glow = brain(img, glow, 88, 176, 1.2, [0.8 + 0.2 * math.sin(t * 5 + i) for i in range(12)], t)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile", arm="thumb" if t >= T_SAVE - 0.05 else None)
    return img, 1.0
def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))

def burst(d, gd, x, y, k, col=YEL, r=9):
    if k <= 0 or k >= 1:
        return
    rr = 3 + r * math.sqrt(k)
    for j in range(8):
        a = j * math.pi / 4
        x1 = x + rr * math.cos(a); y1 = y + rr * math.sin(a)
        x0 = x + rr * 0.45 * math.cos(a); y0 = y + rr * 0.45 * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=col if j % 2 == 0 else WHITE, width=2)
    if gd is not None:
        gd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(90, 80, 20))

def xmark(d, x, y, s=4, col=CORAL):
    for j in range(7):
        d.rectangle([x + j * s, y + j * s, x + j * s + s, y + j * s + s], fill=col, outline=K)
        d.rectangle([x + (6 - j) * s, y + j * s, x + (6 - j) * s + s, y + j * s + s], fill=col, outline=K)

# ---------------- compose a full frame ----------------
def upscale_crop(img, z=1.0, cyf=0.45, shake=(0, 0)):
    if z <= 1.0001 and shake == (0, 0):
        return img.resize((FW, FH), Image.NEAREST)
    big = img.resize((int(W * S * z), int(H * S * z)), Image.NEAREST)
    bw, bh = big.size
    x0 = (bw - FW) // 2 + shake[0] * S
    y0 = int((bh - FH) * cyf) + shake[1] * S
    return big.crop((x0, y0, x0 + FW, y0 + FH))

def fit(d, text, maxw, size):
    while size > 20 and d.textlength(text, font=font(SILK, size)) > maxw:
        size -= 2
    return font(SILK, size)

def label(d, x, y, txt, col, size=40, center=False):
    f = font(SILK, size)
    if center:
        x = x - d.textlength(txt, font=f) / 2
    d.text((x, y), txt, font=f, fill=col, stroke_width=max(4, size // 7), stroke_fill=K)




def stamp(d, cx, y, txt, col, t0, t, size=84):
    k = clamp01((t - t0) / 0.18)
    sz = int(size * (1.6 - 0.6 * k))
    f = font(SILK, sz)
    w = d.textlength(txt, font=f)
    d.rectangle([cx - w / 2 - 24, y - 14, cx + w / 2 + 24, y + sz + 22], outline=col, width=10)
    d.text((cx - w / 2, y), txt, font=f, fill=col, stroke_width=max(4, sz // 7), stroke_fill=K)

def overlay_text(fr, t, si, extra):
    d = ImageDraw.Draw(fr)
    COVER = os.environ.get("COVER")
    if si == 0:
        text_runs(d, FW / 2, 110, [("ONLY 10% BRAIN?", WHITE)], fit(d, "ONLY 10% BRAIN?", 1000, 92), 10)
        if COVER:
            text_runs(d, FW / 2, 215, [("USED: 10%?!", YEL)], fit(d, "USED: 10%?!", 1000, 96), 12)
        elif t < T_NOPE - 0.1:
            u = ease(t / 0.45)
            label(d, 200, 232, "USED:", WHITE, 60)
            label(d, 470, 222, f"{int(round(10 * u))}%", YEL if u >= 1 else MINT, 76)
            label(d, 700, 238, "?", CORAL, 64)
        else:
            stamp(d, FW / 2, 230, "NOPE: MYTH!", CORAL, T_NOPE - 0.1, t, 80)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP17", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("ONLY ", WHITE), ("10%", YEL), (" BRAIN?", WHITE)], fit(d, "ONLY 10% BRAIN?", 1020, 70), 8)
    if si == 1:
        m = extra["mode"]
        if m == "zoom":
            za = extra["za"]
            vals = ["15 CM", "5 CM", "1 CM"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        elif m == "scan":
            label(d, FW / 2, 400, "BRAIN SCAN", CYAN, 60, center=True)
            hrs = int(24 * clamp01((t - S2Z) / max(0.1, (T_DAY - S2Z))))
            label(d, 40, 520, "CLOCK", SHADE, 34)
            label(d, 40, 560, f"{hrs:02d} H", WHITE, 56)
            if t > T_ALMOST - 0.1:
                k = min(1.0, (t - T_ALMOST + 0.1) / 0.15)
                label(d, FW / 2, 480, "ALMOST ALL OF IT", YEL, int(54 + 10 * k), center=True)
        else:
            label(d, FW / 2, 400, "ASLEEP...", WHITE, 64, center=True)
            if t > T_WHOLE - 0.1:
                k = min(1.0, (t - T_WHOLE + 0.1) / 0.15)
                label(d, FW / 2, 480, "STILL BUSY!", MINT, int(60 + 12 * k), center=True)
            label(d, 150, 700, "Z", WHITE, 44); label(d, 60, 780, "Z", WHITE, 60)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 400, "ALL LIT UP", WHITE, 66, center=True)
            if t > T_ONCE - 0.15:
                label(d, FW / 2, 480, "AT ONCE?", CORAL, 66, center=True)
        else:
            label(d, FW / 2, 400, "PARTS TAKE TURNS", YEL, 62, center=True)
            if t > T_WIN - 0.1:
                label(d, FW / 2, 480, "(LIKE CITY WINDOWS)", SHADE, 40, center=True)
    if si == 3:
        label(d, FW / 2, 400, "PRICEY!", CORAL if t > T_PRICEY - 0.1 else WHITE, 66, center=True)
        label(d, 276, 1180, "WEIGHT", WHITE, 44, center=True)
        label(d, 792, 1180, "CALORIES", WHITE, 44, center=True)
        if t > T_2 - 0.1:
            label(d, 276, 1235, "~2%", CORAL, 64, center=True)
        if t > T_20 - 0.1:
            k = min(1.0, (t - T_20 + 0.1) / 0.15)
            label(d, 792, 1235, "~20%", YEL, int(64 + 14 * k), center=True)
    if si == 4:
        if t < S5B:
            label(d, FW / 2, 400, "EINSTEIN SAID IT?", WHITE, 58, center=True)
            if t > T_REC - 0.1:
                stamp(d, FW / 2, 1080, "NO RECORD", CORAL, T_REC - 0.1, t, 72)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "BRAIN CARD", ["10% BRAIN = MYTH", "~2% WEIGHT, ~20% CAL", "PARTS TAKE TURNS"], SILK)
    if si > 0 and not COVER:
        fx.progress_bar(d, t, DUR)
    if not COVER:
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 3.0))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode)
        fr = upscale_crop(img, 1.0 + 2.0 * za, cyf=0.5) if mode == "zoom" else upscale_crop(img, 1.0 + 0.05 * ease((t - S2Z) / 5.0))
    elif si == 2:
        img, st = scene3(t); extra.update(st)
        fr = upscale_crop(img, 1.03)
    elif si == 3:
        img, st = scene4(t); extra.update(st)
        fr = upscale_crop(img, 1.02)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    fr = Image.fromarray(a)
    CUTS = [s for (s, _) in SCENES[1:]] + [S2Z, S2B, S3B, S4B, S5B, T_NOPE - 0.1, T_REC - 0.1]
    fr = fx.flash(fx.punch(fr, t, CUTS), t, CUTS)
    return overlay_text(fr, t, si, extra)
if STILLS:
    for ts in STILLS:
        frame(ts).save(f"still_{ts:05.2f}.png")
    sys.exit()

n = int(DUR * FPS)
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{FW}x{FH}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                      "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(n):
    p.stdin.write(frame(i / FPS).tobytes())
p.stdin.close(); p.wait()
print("done", n)
