# EP11 (why popcorn pops) - built from the ep10 template (engine/fx.py hooks).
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
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "This kernel bursts at about 9x normal air pressure.", {"bursts", "9x"}),
    ("N1-2", 3.00, "What's building that pressure? Guess.", {"pressure?", "Guess."}),
    ("N2-1", 4.85, "Zoom in. It's water! About 14%.", {"Zoom", "water!", "14%."}),
    ("N3-1", 7.15, "Heat it to about 180°C, and that water turns to steam.", {"180°C,", "steam."}),
    ("N3-2", 10.65, "The tough hull traps the steam, until it bursts.", {"traps", "bursts."}),
    ("N3-3", 13.35, "The soft starch puffs out into white foam.", {"starch", "foam."}),
    ("N4-1", 15.75, "And that pop sound? It's not the shell cracking.", {"pop", "not"}),
    ("N4-2", 17.95, "It's the steam rushing out.", {"steam", "out."}),
    ("N5-1", 19.45, "No pop? The kernel was too dry, or its hull was cracked.", {"dry,", "cracked."}),
    ("N5-2", 22.75, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"9x": 10, "14%.": 16, "180°C,": 18}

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
        if w[2][-1] in ".!?:":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

T_BURSTS = word_time("N1-1", "bursts")
T_9X = word_time("N1-1", "9x")
T_PRESS = word_time("N1-2", "pressure?")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_WATER = word_time("N2-1", "water!")
T_14 = word_time("N2-1", "14%.")
T_HEAT = word_time("N3-1", "Heat")
T_180 = word_time("N3-1", "180°C,")
T_STEAM = word_time("N3-1", "steam.")
T_TRAPS = word_time("N3-2", "traps")
T_BURST2 = word_time("N3-2", "bursts.")
T_STARCH = word_time("N3-3", "starch")
T_FOAM = word_time("N3-3", "foam.")
T_POPQ = word_time("N4-1", "pop")
T_NOT = word_time("N4-1", "not")
T_STEAM2 = word_time("N4-2", "steam")
T_OUT = word_time("N4-2", "out.")
T_DRY = word_time("N5-1", "dry,")
T_CRACKED = word_time("N5-1", "cracked.")
T_SAVE = word_time("N5-2", "Save")

S3B, S3C, S4B, S5B = 10.55, 13.25, 17.85, 22.65
SCENES = [(0.0, 4.75), (4.75, 7.05), (7.05, 15.6), (15.6, 19.35), (19.35, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
GOLD = (236, 166, 44); GOLDD = (176, 104, 26); GOLDL = (255, 214, 110)
TIP = (250, 236, 200)
STARCH = (250, 236, 176); STARCHD = (226, 204, 140)
PAN = (52, 58, 84); PAND = (30, 34, 56); PANL = (96, 104, 140)
WATER = (57, 198, 255)
STEAMC = (226, 240, 255)
POPW = (255, 252, 240); POPS = (214, 206, 186)

def kernel_pts(cx, cy, s):
    pts = []
    for i in range(13):
        a = math.pi * i / 12
        pts.append((cx + 10 * s * math.cos(a), cy - 9 * s * math.sin(a)))
    pts += [(cx - 10 * s, cy + 2 * s), (cx - 8 * s, cy + 8 * s), (cx - 4 * s, cy + 13 * s), (cx, cy + 16 * s),
            (cx + 4 * s, cy + 13 * s), (cx + 8 * s, cy + 8 * s), (cx + 10 * s, cy + 2 * s)]
    return pts

def kernel(d, cx, cy, s=1.0):
    d.polygon(kernel_pts(cx, cy, s), fill=GOLD, outline=K)
    d.polygon([(cx - 3 * s, cy + 11 * s), (cx, cy + 16 * s - 1), (cx + 3 * s, cy + 11 * s), (cx, cy + 9 * s)], fill=TIP)
    d.rectangle([cx - 6 * s, cy - 6 * s, cx - 3 * s, cy - 4 * s], fill=GOLDL)
    d.rectangle([cx + 4 * s, cy + 1 * s, cx + 7 * s, cy + 5 * s], fill=GOLDD)

PUFFS = [(0, 0, 1.0), (-7, -3, 0.75), (7, -4, 0.8), (-4, 6, 0.7), (6, 5, 0.65), (0, -9, 0.7), (-9, 4, 0.55), (9, 2, 0.6)]
def popcorn(d, cx, cy, s=1.0, k=1.0):
    if k <= 0:
        return
    for (u, v, r) in PUFFS:
        rr = 6 * r * s * k
        x, y = cx + u * s * k, cy + v * s * k
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=POPW, outline=POPS)
    d.rectangle([cx - 2 * s * k, cy + 2 * s * k, cx + 2 * s * k, cy + 4 * s * k], fill=GOLD)

def burst(d, gd, x, y, k, col=YEL, r=9):
    """pixel POP star; k = 0..1 life."""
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

def pan(d, gd, y=206, heat=1.0, t=0.0):
    d.rectangle([4, y + 10, 18, y + 14], fill=PAND, outline=K)          # handle
    d.polygon([(16, y), (164, y), (156, y + 18), (24, y + 18)], fill=PAN, outline=K)
    d.line([(18, y + 1), (162, y + 1)], fill=PANL)
    # burner flames
    for j in range(7):
        fx_ = 36 + j * 18
        h = 4 + 3 * abs(math.sin(t * 9 + j * 1.7))
        d.polygon([(fx_ - 3, y + 26), (fx_ + 3, y + 26), (fx_, y + 26 - h - 4)], fill=CORAL if j % 2 else YEL)
        if gd is not None:
            gd.rectangle([fx_ - 4, y + 18, fx_ + 4, y + 27], fill=(110, 50, 20))

POPPERS = [(0.15, 44, 1), (0.60, 128, -1), (1.10, 60, 1), (1.60, 116, -1), (2.20, 36, 1), (2.90, 140, -1), (3.60, 72, 1), (4.20, 104, -1)]
def popper(d, gd, t, tp, x0, dirn, y0=202):
    if t < tp:
        kernel(d, x0, y0 - 6, 0.45)
        return
    dt = t - tp
    vy, g = 150, 140
    land = vy / g
    if dt < land:
        x = x0 + dirn * 14 * dt; y = y0 - 6 - vy * dt + 0.5 * g * dt * dt * 2
        y = min(y, y0 - 6)
    else:
        x = x0 + dirn * 14 * land; y = y0 - 6
    popcorn(d, x, y, 0.6, min(1.0, dt / 0.08))
    burst(d, gd, x0, y0 - 8, dt / 0.35, YEL, 10)

def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))

DROPS = [(-5, -3), (4, -5), (-1, 3), (6, 3), (-6, 6), (2, 9), (-2, -7), (7, -1)]
def xsection(d, gd, cx, cy, s, t, steam=0.0, crack=0.0, glow_water=False):
    """cut-open kernel: hull ring, starch inside, water droplets (or steam bubbles)."""
    d.polygon(kernel_pts(cx, cy, s), fill=GOLDD, outline=K)
    inner = kernel_pts(cx, cy + 0.6 * s, s * 0.82)
    d.polygon(inner, fill=STARCH)
    # dither
    xs = [p[0] for p in inner]; ys = [p[1] for p in inner]
    _m = Image.new("1", (W, H)); ImageDraw.Draw(_m).polygon(inner, fill=1)
    for yy in range(int(min(ys)) + 2, int(max(ys)) - 2, 3):
        for xx in range(int(min(xs)) + 2, int(max(xs)) - 1, 4):
            if (xx // 4 + yy // 3) % 2 == 0 and 0 <= xx < W and 0 <= yy < H and _m.getpixel((xx, yy)):
                d.point((xx, yy), fill=STARCHD)
    for i, (u, v) in enumerate(DROPS):
        x, y = cx + u * s, cy + v * s
        if steam <= 0:
            d.rectangle([x - 1, y - 1, x + 1, y + 2], fill=WATER, outline=K)
            d.point((x, y - 2), fill=WATER)
            if glow_water and gd is not None:
                gd.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(30, 110, 160))
        else:
            r = 1.5 + 2.2 * steam + 0.6 * math.sin(t * 14 + i)
            jx = 1.2 * steam * math.sin(t * 21 + i * 2.1); jy = 1.2 * steam * math.cos(t * 17 + i)
            d.ellipse([x + jx - r, y + jy - r, x + jx + r, y + jy + r], fill=STEAMC, outline=CYAN)
            if gd is not None:
                gd.ellipse([x - r - 2, y - r - 2, x + r + 2, y + r + 2], fill=(50, 70, 90))
    if crack > 0:
        pts = [(cx - 2 * s, cy - 9 * s), (cx + 1 * s, cy - 6 * s), (cx - 1 * s, cy - 3 * s), (cx + 2 * s, cy)]
        n = 1 + int(3 * crack)
        d.line(pts[:n + 1], fill=K, width=2)

def thermo(d, gd, x, y, h, frac):
    d.rounded_rectangle([x - 5, y - h, x + 5, y], radius=5, fill=WHITE, outline=K)
    d.ellipse([x - 9, y - 4, x + 9, y + 14], fill=CORAL, outline=K)
    top = y - (h - 6) * frac
    d.rectangle([x - 2, top, x + 2, y + 2], fill=CORAL)
    for j in range(5):
        d.line([(x + 6, y - 8 - j * (h - 12) / 4), (x + 9, y - 8 - j * (h - 12) / 4)], fill=WHITE)
    if gd is not None and frac > 0.8:
        gd.ellipse([x - 12, y - 8, x + 12, y + 16], fill=(120, 40, 40))

def gauge(d, gd, x, y, r, frac):
    d.pieslice([x - r, y - r, x + r, y + r], 180, 360, fill=WHITE, outline=K)
    d.arc([x - r + 3, y - r + 3, x + r - 3, y + r - 3], 180, 270, fill=GREEN_, width=3)
    d.arc([x - r + 3, y - r + 3, x + r - 3, y + r - 3], 270, 325, fill=YEL, width=3)
    d.arc([x - r + 3, y - r + 3, x + r - 3, y + r - 3], 325, 360, fill=CORAL, width=3)
    a = math.pi + math.pi * frac
    d.line([(x, y), (x + (r - 5) * math.cos(a), y + (r - 5) * math.sin(a))], fill=K, width=2)
    d.rectangle([x - 2, y - 2, x + 2, y + 1], fill=K)
    d.line([(x - r, y), (x + r, y)], fill=K)
GREEN_ = (110, 230, 110)

def xmark(d, x, y, s=4, col=CORAL):
    for j in range(7):
        d.rectangle([x + j * s, y + j * s, x + j * s + s, y + j * s + s], fill=col, outline=K)
        d.rectangle([x + (6 - j) * s, y + j * s, x + (6 - j) * s + s, y + j * s + s], fill=col, outline=K)

def waves(d, x, y, t, col=YEL, n=3):
    for j in range(n):
        ph = (t * 1.8 + j / n) % 1
        r = 6 + 30 * ph
        d.arc([x - r, y - r, x + r, y + r], 200, 340, fill=col if ph < 0.7 else mix(col, NAVY, 0.5), width=2)

def steam_jet(d, gd, x, y, t, k=1.0):
    for j in range(9):
        ph = (t * 2.2 + j / 9) % 1
        px = x + 6 * math.sin(j * 2.3 + t * 3) * ph
        py = y - 46 * ph * k
        r = 2 + 5 * ph
        d.ellipse([px - r, py - r, px + r, py + r], fill=mix(STEAMC, NAVY, ph * 0.6))
        if gd is not None:
            gd.ellipse([px - r, py - r, px + r, py + r], fill=(40, 50, 60))

def scene1(t):
    """pan full of kernels popping from frame 0; hero kernel center under pressure."""
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    pan(d, gd, 206, 1.0, t)
    for (tp, x0, dirn) in POPPERS:
        popper(d, gd, t, tp, x0, dirn)
    # hero kernel trembling with pressure
    amp = 0.6 + 1.4 * clamp01(t / 2.5)
    jx = amp * math.sin(t * 47); jy = 0.5 * amp * math.cos(t * 39)
    kernel(d, 90 + jx, 146 + jy, 2.3)
    gd.ellipse([60, 116, 120, 196], fill=(70, 50, 10))
    if t > T_PRESS - 0.1:
        ph = (t * 1.4) % 1
        if ph < 0.8:
            qmark(d, gd, 128, 116 - int(ph * 5), CORAL)
            qmark(d, gd, 38, 116 - int(ph * 5), CORAL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_9X - 0.1 < t < T_9X + 1.0 or t > T_PRESS else "neutral"
    draw_john(d, JX + 6, JY + 14, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    za = ease((t - t0) / 0.9)
    if t < t0 + 1.0:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        s = 2.3 + 1.7 * za
        kernel(d, 90, 146, s)
        if za > 0.55:
            xsection(d, gd, 90, 146, s, t)
        img = add_glow(img, glow, 1.0, 3)
        return img, za, "zoom"
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    xsection(d, gd, 90, 146, 4.0, t, glow_water=t > T_WATER - 0.05)
    if t > T_WATER - 0.05:
        for j in range(6):
            a = j * 1.05 + t * 2
            d.point((90 + 58 * math.cos(a), 150 + 64 * math.sin(a)), fill=CYAN)
    img = add_glow(img, glow, 1.3, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_WATER else "surprised", arm="thumb" if t > T_14 else None)
    return img, 1.0, "reveal"

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S3B:
        heat = ease((t - T_HEAT) / max(0.3, T_180 + 0.4 - T_HEAT))
        st = ease((t - T_STEAM + 0.1) / 0.5)
        xsection(d, gd, 78, 148, 3.4, t, steam=st)
        thermo(d, gd, 152, 178, 70, 0.15 + 0.85 * heat)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_STEAM else "neutral")
        return img, {"part": "a", "heat": heat}
    if t < S3C:
        pr = ease((t - S3B) / max(0.5, T_BURST2 - S3B))
        shake = 0
        if t < T_BURST2:
            amp = 0.5 + 2.0 * pr
            jx = amp * math.sin(t * 53)
            xsection(d, gd, 78 + jx, 150, 3.4, t, steam=1.0)
            if t > T_TRAPS - 0.1:
                # hull highlighted (traps)
                d.polygon(kernel_pts(78 + jx, 150, 3.4), outline=CORAL)
        else:
            k = (t - T_BURST2)
            popcorn(d, 78, 146, 3.0, ease(k / 0.35) * 0.9 + 0.1)
            for j in range(6):
                a = j * math.pi / 3 + 0.4
                r = 26 + 60 * ease(k / 0.5)
                d.polygon([(78 + r * math.cos(a), 146 + r * math.sin(a)), (78 + r * math.cos(a) + 5, 146 + r * math.sin(a) + 2),
                           (78 + r * math.cos(a) + 2, 146 + r * math.sin(a) + 6)], fill=GOLD, outline=K)
            burst(d, gd, 78, 146, k / 0.45, YEL, 40)
            shake = (1 if int(t * 30) % 2 else -1) if k < 0.3 else 0
        gauge(d, gd, 150, 120, 20, min(1.0, pr))
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_BURST2 - 0.3 else "neutral")
        return img, {"part": "b", "press": pr, "shake": shake}
    # c: soft starch puffs into foam
    k = ease((t - S3C) / 1.6)
    popcorn(d, 90, 148, 3.0 + 1.2 * k, 1.0)
    for j in range(5):
        ph = (t * 0.8 + j / 5) % 1
        d.point((40 + j * 25, 200 - ph * 90), fill=POPW)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_FOAM - 0.2 else "surprised")
    return img, {"part": "c"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    if t < S4B:
        cr = ease((t - SCENES[3][0]) / 0.8)
        kernel(d, 90, 146, 3.2)
        pts = [(84, 118), (92, 126), (86, 134), (95, 144)]
        n = 1 + int(2.99 * cr)
        d.line(pts[:n + 1], fill=K, width=3)
        if t > T_NOT - 0.1:
            xmark(d, 62, 112, 8)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_NOT else "neutral")
        return img, {"part": "a"}
    # b: steam rushing out of the crack = the sound
    kernel(d, 90, 166, 3.2)
    d.line([(84, 138), (92, 146), (86, 154), (95, 164)], fill=K, width=3)
    steam_jet(d, gd, 88, 136, t, 0.85 * ease((t - S4B) / 0.3))
    if t > T_STEAM2 - 0.1:
        waves(d, 56, 140, t, YEL); waves(d, 124, 140, t + 0.3, YEL)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_OUT - 0.2 else "surprised")
    return img, {"part": "b"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S5B:
        d.rectangle([90, 70, W, 232], fill=(18, 22, 52))
        d.line([(90, 90), (90, 228)], fill=WHITE)
        # left: too dry (empty droplet)
        kernel(d, 46, 150, 2.0)
        if t > T_DRY - 0.15:
            d.polygon([(40, 116), (46, 104), (52, 116), (46, 122)], outline=CYAN)
            d.line([(38, 104), (54, 122)], fill=CORAL, width=2)
        # right: cracked hull leaking steam
        kernel(d, 134, 150, 2.0)
        if t > T_CRACKED - 0.6:
            d.line([(130, 134), (136, 140), (131, 146)], fill=K, width=2)
            steam_jet(d, gd, 132, 132, t, 0.5)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="neutral" if t < T_DRY else "surprised")
        return img, 1.0
    popcorn(d, 58, 214, 1.3)
    popcorn(d, 40, 222, 1.0)
    popcorn(d, 78, 224, 1.0)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile", arm="thumb" if t >= T_SAVE - 0.05 else None)
    return img, 1.0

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




def overlay_text(fr, t, si, extra):
    d = ImageDraw.Draw(fr)
    COVER = os.environ.get("COVER")
    if si == 0:
        # hook: pressure counter rolls 0 -> 135 PSI by ~0.45 s
        u = 1.0 if COVER else ease((t - 0.0) / 0.45)
        psi = int(round(135 * u))
        text_runs(d, FW / 2, 110, [("POPCORN PRESSURE", WHITE)], fit(d, "POPCORN PRESSURE", 1000, 90), 10)
        text_runs(d, FW / 2, 215, [(f"~{psi} PSI", YEL if u >= 1 else CORAL)], fit(d, "~135 PSI", 1000, 110), 12)
        if t < T_PRESS - 0.05 and not COVER:
            if t > 0.5:
                label(d, FW / 2, 400, "~9X AIR PRESSURE", MINT, 56, center=True)
        else:
            k = 1.0 if COVER else min(1.0, (t - T_PRESS + 0.05) / 0.15)
            label(d, FW / 2, 400, "WHAT'S INSIDE?", CORAL, int(44 + 26 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP11", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY POPCORN ", YEL), ("POPS", WHITE)], fit(d, "WHY POPCORN POPS", 1020, 70), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["5 MM", "1 MM", "INSIDE"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            if t > T_WATER - 0.05:
                k = min(1.0, (t - T_WATER + 0.05) / 0.15)
                label(d, FW / 2, 390, "WATER!", CYAN, int(60 + 40 * k), center=True)
            if t > T_14 - 0.05:
                label(d, FW / 2, 500, "ABOUT 14%", WHITE, 58, center=True)
    if si == 2:
        if extra["part"] == "a":
            temp = int(20 + 160 * extra["heat"])
            label(d, FW / 2, 390, "HEAT IT UP", WHITE, 56, center=True)
            label(d, 780, 1120, f"{temp}°C", YEL if temp >= 180 else CORAL, 44, center=True)
            if t > T_STEAM - 0.1:
                label(d, FW / 2, 470, "WATER -> STEAM", CYAN, 58, center=True)
        elif extra["part"] == "b":
            label(d, FW / 2, 390, "HULL TRAPS STEAM", WHITE, 54, center=True)
            label(d, 900, 790, "PRESSURE", CORAL, 30, center=True)
            if t > T_BURST2 - 0.1:
                k = min(1.0, (t - T_BURST2 + 0.1) / 0.15)
                label(d, FW / 2, 1150, "BANG!", YEL, int(70 + 40 * k), center=True)
        else:
            label(d, FW / 2, 390, "STARCH PUFFS", WHITE, 58, center=True)
            if t > T_FOAM - 0.15:
                label(d, FW / 2, 470, "= WHITE FOAM", MINT, 60, center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 390, "THE POP SOUND =", WHITE, 56, center=True)
            label(d, FW / 2, 470, "SHELL CRACKING?", CORAL, 56, center=True)
        else:
            label(d, FW / 2, 390, "THE POP SOUND =", WHITE, 56, center=True)
            k = min(1.0, max(0.0, (t - T_STEAM2 + 0.1) / 0.15))
            if t > T_STEAM2 - 0.1:
                label(d, FW / 2, 470, "STEAM RUSHING OUT", YEL, int(46 + 12 * k), center=True)
    if si == 4:
        if t < S5B:
            label(d, FW / 2, 390, "NO POP?", WHITE, 72, center=True)
            if t > T_DRY - 0.15:
                label(d, FW * 0.25, 1180, "TOO DRY", CYAN, 46, center=True)
            if t > T_CRACKED - 0.15:
                label(d, FW * 0.75, 1180, "CRACKED", CORAL, 46, center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "POPCORN CARD", ["POPS AT ~180°C", "POP SOUND = STEAM", "DUD = DRY OR CRACKED"], SILK)
    # ---- progress bar + karaoke subtitles (engine/fx.py) ----
    if si > 0 and not COVER:
        fx.progress_bar(d, t, DUR)
    if not COVER:
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 4.5))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.03, shake=(st.get("shake", 0), 0))
    elif si == 3:
        img, st = scene4(t); extra.update(st); fr = upscale_crop(img, 1.0)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    fr = Image.fromarray(a)
    # every cut (scene starts + sub-cuts): punch-in zoom + short flash
    CUTS = [s for (s, _) in SCENES[1:]] + [S3B, S3C, S4B, S5B, SCENES[1][0] + 1.0]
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
