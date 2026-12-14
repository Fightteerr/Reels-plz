# EP18 (does wet hair give you a cold? myth) - built from the ep17 template (engine/fx.py hooks).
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
DUR = 25.2
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Wet hair gives you a cold? Nope. Myth.", {"Wet", "cold?", "Nope.", "Myth."}),
    ("N2-1", 2.35, "Colds come from viruses, not water.", {"viruses,", "not", "water."}),
    ("N2-2", 4.50, "No virus, no cold. Wet hair just makes you feel chilly.", {"No", "virus,", "cold.", "chilly."}),
    ("N3-1", 7.90, "But here's the twist.", {"twist."}),
    ("N3-2", 9.10, "In one study, people put their feet in ice water for 20 minutes.", {"study,", "feet", "ice", "20", "minutes."}),
    ("N4-1", 12.70, "29% got cold symptoms, versus 9% without.", {"29%", "9%", "symptoms,"}),
    ("N4-2", 16.35, "Chill shrinks blood vessels in your nose, so a virus already there can win.", {"shrinks", "vessels", "nose,", "already", "win."}),
    ("N5-1", 20.60, "So dry off when you're freezing.", {"dry", "off", "freezing."}),
    ("N5-2", 22.45, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"20": 6, "29%": 18, "9%": 11}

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
T_MYTH = word_time("N1-1", "Myth.")
T_VIR = word_time("N2-1", "viruses,")
T_NOTW = word_time("N2-1", "not")
T_NOV = word_time("N2-2", "No")
T_NOC = word_time("N2-2", "cold.")
T_CHILLY = word_time("N2-2", "chilly.")
T_TWIST = word_time("N3-1", "twist.")
T_STUDY = word_time("N3-2", "study,")
T_ICE = word_time("N3-2", "ice")
T_20 = word_time("N3-2", "20")
T_29 = word_time("N4-1", "29%")
T_9 = word_time("N4-1", "9%")
T_SHRINK = word_time("N4-2", "shrinks")
T_ALREADY = word_time("N4-2", "already")
T_WIN = word_time("N4-2", "win.")
T_DRY = word_time("N5-1", "dry")
T_SAVE = word_time("N5-2", "Save")

S1E = 2.25
S2Z = S1E + 0.6          # end of the zoom into the air / virus shot
S2B = 4.45               # sub-cut: wet hair, no virus -> just chilly
S3B = 9.0                # sub-cut: feet in ice water + timer
S4B = 16.25              # sub-cut: nose blood vessel shrinks, virus wins
S5B = 20.5               # save card
SCENES = [(0.0, S1E), (S1E, 7.8), (7.8, 12.6), (12.6, S5B - 0.0001), (S5B - 0.0001, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
HAIRW = (40, 70, 140); HAIRWL = (80, 130, 220); HAIRD = (110, 70, 40)
SWEAT = (200, 80, 90); SWEATD = (150, 50, 70)
VIR = (120, 230, 90); VIRD = (50, 140, 50)
VESS = (220, 70, 80); VESSD = (150, 40, 60)
BOWL = (150, 160, 190); BOWLD = (90, 100, 130); WATER = (80, 170, 230)
TOWEL = (255, 160, 120)

def snow(d, t, n=26, seed=3):
    rng = np.random.default_rng(seed)
    xs = rng.uniform(0, W, n); sp = rng.uniform(18, 34, n); ph = rng.uniform(0, H, n)
    for j in range(n):
        y = (ph[j] + t * sp[j]) % (H - 40) + 40
        x = xs[j] + 3 * math.sin(t * 2 + j)
        d.rectangle([x, y, x + 1, y + 1], fill=WHITE)

def person(d, gd, cx, cy, t, wet=True, shiver=0.0, face="cold", drips=True):
    """bust of a person: wet blue hair dripping, sweater, cold face."""
    sx = (1 if (t * 18) % 2 < 1 else -1) * shiver
    cx = cx + sx
    # sweater
    d.rounded_rectangle([cx - 30, cy + 26, cx + 30, cy + 66], 10, fill=SWEAT, outline=K)
    d.line([(cx - 8, cy + 30), (cx + 8, cy + 30)], fill=SWEATD, width=2)
    # head (no neck needed, but this is not John: give a small neck)
    d.rectangle([cx - 6, cy + 18, cx + 6, cy + 28], fill=SKIN, outline=K)
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 24], fill=SKIN, outline=K)
    if wet:
        d.chord([cx - 24, cy - 28, cx + 24, cy + 10], 180, 360, fill=HAIRW, outline=K)
        for j, hx in enumerate(range(-24, 25, 6)):
            L = 10 + (j * 7) % 9
            d.rectangle([cx + hx - 2, cy - 10, cx + hx + 2, cy - 10 + L if abs(hx) > 14 else cy - 6], fill=HAIRW)
        d.line([(cx - 14, cy - 22), (cx - 4, cy - 26)], fill=HAIRWL, width=2)
        if drips:
            for j, hx in enumerate((-22, -16, 16, 22, 0)):
                ph = (t * 1.6 + j * 0.37) % 1
                y = cy + 4 + ph * 48
                d.rectangle([cx + hx, y, cx + hx + 1, y + 2], fill=CYAN)
                gd.rectangle([cx + hx - 1, y - 1, cx + hx + 2, y + 3], fill=(10, 60, 80))
    else:
        d.chord([cx - 24, cy - 28, cx + 24, cy + 10], 180, 360, fill=HAIRD, outline=K)
    # face
    if face == "cold":
        d.rectangle([cx - 10, cy - 2, cx - 7, cy + 1], fill=K); d.rectangle([cx + 7, cy - 2, cx + 10, cy + 1], fill=K)
        for k in range(5):   # chattering zigzag mouth
            d.rectangle([cx - 6 + k * 3, cy + 10 + (k % 2) * 2, cx - 5 + k * 3, cy + 11 + (k % 2) * 2], fill=K)
        d.rectangle([cx - 3, cy + 3, cx + 2, cy + 6], fill=(150, 190, 255))   # blue-ish nose
    elif face == "sick":
        d.line([(cx - 11, cy - 1), (cx - 6, cy + 1)], fill=K, width=2); d.line([(cx + 6, cy + 1), (cx + 11, cy - 1)], fill=K, width=2)
        d.rectangle([cx - 4, cy + 3, cx + 3, cy + 8], fill=CORAL)
        d.ellipse([cx - 4, cy + 12, cx + 4, cy + 17], fill=K)
    else:  # fine
        d.rectangle([cx - 10, cy - 2, cx - 7, cy + 1], fill=K); d.rectangle([cx + 7, cy - 2, cx + 10, cy + 1], fill=K)
        d.line([(cx - 5, cy + 12), (cx, cy + 14), (cx + 5, cy + 12)], fill=K, width=1)
    if shiver > 0:
        for side in (-1, 1):
            for k in range(3):
                x = cx + side * (32 + k * 4); y = cy + 30 + k * 8
                d.line([(x, y), (x + side * 3, y + 3)], fill=CYAN, width=1)

def virus(d, gd, x, y, r, t, col=VIR, dark=VIRD):
    for j in range(8):
        a = j * math.pi / 4 + t * 0.8
        x1 = x + (r + 3) * math.cos(a); y1 = y + (r + 3) * math.sin(a)
        d.line([(x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a)), (x1, y1)], fill=dark, width=1)
        d.rectangle([x1 - 1, y1 - 1, x1 + 1, y1 + 1], fill=col)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=K)
    d.rectangle([x - r * 0.4, y - r * 0.4, x - r * 0.1, y - r * 0.1], fill=dark)
    d.rectangle([x + r * 0.2, y + r * 0.1, x + r * 0.5, y + r * 0.4], fill=dark)
    if gd is not None:
        gd.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=(30, 70, 20))

def bowl_scene(d, gd, t, t0):
    """two feet lowering into a bowl of ice water."""
    k = ease((t - t0) / 0.6)
    fy = 100 + 30 * k
    for fx_ in (66, 104):
        d.rectangle([fx_, 92, fx_ + 16, fy], fill=PANTS, outline=K)                  # legs
        d.rectangle([fx_ + 1, fy - 6, fx_ + 15, fy + 26], fill=SKIN, outline=K)      # shin/foot
        d.rectangle([fx_ + 1, fy + 20, fx_ + 24, fy + 30], fill=SKIN, outline=K)
    # bowl in front of the feet
    d.rectangle([40, 150, 140, 158], fill=BOWL, outline=K)
    d.polygon([(42, 158), (138, 158), (128, 212), (52, 212)], fill=BOWL, outline=K)
    d.rectangle([48, 160, 132, 168], fill=WATER)
    for j in range(5):
        ix = 52 + j * 16 + 2 * math.sin(t * 3 + j)
        d.rectangle([ix, 154 + (j % 2) * 3, ix + 8, 162 + (j % 2) * 3], fill=(220, 245, 255), outline=K)
        gd.rectangle([ix - 2, 152, ix + 10, 166], fill=(20, 60, 80))
    d.line([(52, 200), (128, 200)], fill=BOWLD, width=2)
    # splash on entry
    if 0 < t - t0 - 0.4 < 0.5:
        q = (t - t0 - 0.4) / 0.5
        for j in range(8):
            a = math.pi + j * math.pi / 7
            x = 90 + 50 * q * math.cos(a); y = 152 + 30 * q * math.sin(a)
            d.rectangle([x, y, x + 2, y + 2], fill=CYAN)
    # shiver lines
    if t - t0 > 0.6:
        for side, x in ((-1, 58), (1, 128)):
            o = 2 if (t * 14) % 2 < 1 else 0
            d.line([(x + side * o, 90), (x + side * (o + 4), 96)], fill=CYAN, width=1)
            d.line([(x + side * o, 104), (x + side * (o + 4), 110)], fill=CYAN, width=1)

def bars(d, gd, t):
    """chilled vs not chilled: % with cold symptoms (drawn x2.5 so 9% is visible; labels show real numbers)."""
    k29 = ease((t - T_29 + 0.1) / 0.5) * 0.29 if t > T_29 - 0.1 else 0.0
    k9 = ease((t - T_9 + 0.45) / 0.4) * 0.09 if t > T_9 - 0.45 else 0.0
    for x, k, col in ((50, k29, CORAL), (130, k9, MINT)):
        y0, y1 = 110, 206
        d.rectangle([x - 22, y0, x + 22, y1], fill=(20, 24, 50), outline=WHITE)
        if k > 0:
            top = min(y1 - 3, y1 - (y1 - y0 - 4) * k * 2.5)
            d.rectangle([x - 19, top, x + 19, y1 - 2], fill=col)
            gd.rectangle([x - 22, top - 3, x + 22, y1], fill=mix((0, 0, 0), col, 0.3))

def ice_cube(d, x, y, s=10):
    d.rectangle([x, y, x + s, y + s], fill=(220, 245, 255), outline=K)
    d.rectangle([x + 2, y + 2, x + 4, y + 3], fill=WHITE)

def nose_scene(d, gd, t):
    """cross-section: a blood vessel feeding white-cell guards narrows; a sleeping virus wakes and multiplies."""
    k = ease((t - T_SHRINK + 0.1) / 0.8) if t > T_SHRINK - 0.1 else 0.0
    # nose tissue band
    d.rectangle([0, 92, W, 214], fill=(120, 60, 80))
    d.rectangle([0, 92, W, 96], fill=K); d.rectangle([0, 210, W, 214], fill=K)
    # vessel
    hw = 20 - 13 * k
    d.rectangle([0, 128 - hw, W, 128 + hw], fill=VESS, outline=K)
    d.rectangle([0, 128 - hw + 2, W, 128 - hw + 3], fill=(255, 130, 130))
    if k > 0.05:
        for x in (20, 70, 120, 160):   # squeeze arrows
            d.polygon([(x, 98), (x + 6, 98), (x + 3, 104)], fill=YEL)
            d.polygon([(x, 206), (x + 6, 206), (x + 3, 200)], fill=YEL)
    # white cells flowing (fewer when narrow)
    n = 6 if k < 0.5 else 2
    for j in range(n):
        x = (t * 40 + j * W / n) % (W + 20) - 10
        d.ellipse([x - 4, 124, x + 4, 132], fill=WHITE, outline=K)
    # virus near the surface: sleeping (dim) until 'already', then multiplying
    base = [(40, 182), (100, 176), (146, 186), (70, 196), (124, 198)]
    awake = t > T_ALREADY - 0.1
    cnt = 1 if not awake else min(len(base), 1 + int((t - T_ALREADY) * 3.5))
    for j in range(cnt):
        x, y = base[j]
        if awake:
            virus(d, gd, x, y + math.sin(t * 6 + j), 6, t)
        else:
            virus(d, None, x, y, 6, 0, (70, 110, 70), (40, 70, 40))
            d.text((x + 8, y - 12), "z", fill=WHITE)

def scene1(t):
    """frame 0: wet-haired person shivering in falling snow, hair dripping."""
    img = BG["navy"].copy(); glow = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
    snow(d, t)
    person(d, gd, 84, 150, t, wet=True, shiver=1.0, face="cold")
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_NOPE - 0.1 else "neutral")
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H))
    if t < S2B:
        img = BG["purple"].copy(); d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
        za = ease((t - t0) / 0.6)
        # a cloud of cold viruses (the real cause), water drops crossed out
        for j, (x, y, r) in enumerate(((60, 140, 12), (112, 128, 9), (92, 182, 14), (140, 176, 8), (36, 196, 8))):
            virus(d, gd, x + 2 * math.sin(t * 2 + j), y + 2 * math.cos(t * 2.3 + j), r, t + j)
        if t > T_NOTW - 0.1:
            for (x, y) in ((24, 104), (148, 214)):
                d.polygon([(x + 6, y), (x + 12, y + 10), (x + 6, y + 14), (x, y + 10)], fill=CYAN, outline=K)
                xmark(d, x - 3, y - 2, 3, CORAL)
        img = add_glow(img, glow, 1.3, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="neutral" if t < T_VIR else "surprised")
        return img, za, "virus"
    # wet hair, but no virus -> just chilly
    img = BG["navy"].copy(); d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
    snow(d, t, 16, 5)
    person(d, gd, 84, 150, t, wet=True, shiver=1.0 if t > T_CHILLY - 0.2 else 0.0, face="cold" if t > T_CHILLY - 0.2 else "fine")
    # crossed-out virus floating near the head
    virus(d, gd, 146, 106, 9, t)
    xmark(d, 132, 92, 4, CORAL)
    img = add_glow(img, glow, 1.1, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile")
    return img, 1.0, "novirus"

def scene3(t):
    glow = Image.new("RGB", (W, H))
    if t < S3B:
        img = BG["purple"].copy(); d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
        person(d, gd, 70, 150, t, wet=True, shiver=0.0, face="fine", drips=True)
        qmark(d, gd, 128, 104, YEL, 5)
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised")
        return img, {"part": "a"}
    img = BG["teal"].copy(); d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
    bowl_scene(d, gd, t, S3B)
    img = add_glow(img, glow, 1.1, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_ICE else "neutral")
    return img, {"part": "b"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); img = BG["navy"].copy()
    d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
    if t < S4B:
        bars(d, gd, t)
        if t > T_29 + 0.4:
            # sneeze burst above the chilled bar
            burst(d, gd, 50, 206 - 92 * 0.725, ((t - T_29 - 0.4) * 1.5) % 1, CORAL, 10)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_29 else "neutral")
        return img, {"part": "a"}
    nose_scene(d, gd, t)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_ALREADY else "neutral")
    return img, {"part": "b"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); img = BG["navy"].copy(); d = ImageDraw.Draw(img); gd = ImageDraw.Draw(glow)
    snow(d, t, 18, 9)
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
        text_runs(d, FW / 2, 110, [("WET HAIR = COLD?", WHITE)], fit(d, "WET HAIR = COLD?", 1000, 92), 10)
        if COVER:
            text_runs(d, FW / 2, 215, [("COLD RISK: 100%?", YEL)], fit(d, "COLD RISK: 100%?", 1000, 90), 12)
        elif t < T_NOPE - 0.1:
            u = ease(t / 0.45)
            label(d, 150, 232, "COLD RISK:", WHITE, 56)
            label(d, 650, 222, f"{int(round(100 * u))}%", YEL if u >= 1 else MINT, 76)
            label(d, 900, 238, "?", CORAL, 64)
        else:
            stamp(d, FW / 2, 230, "NOPE: MYTH!", CORAL, T_NOPE - 0.1, t, 80)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP18", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WET HAIR = ", WHITE), ("COLD?", YEL)], fit(d, "WET HAIR = COLD?", 1020, 70), 8)
    if si == 1:
        m = extra["mode"]
        if m == "virus":
            za = extra["za"]
            vals = ["1 CM", "1 MM", "~30 NM"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
            if t > T_VIR - 0.1:
                k = min(1.0, (t - T_VIR + 0.1) / 0.15)
                label(d, FW / 2 + 120, 410, "VIRUSES", VIR, int(60 + 12 * k), center=True)
            if t > T_NOTW - 0.1:
                label(d, FW / 2 + 120, 495, "NOT WATER", CORAL, 54, center=True)
        else:
            label(d, FW / 2, 400, "NO VIRUS =", WHITE, 62, center=True)
            if t > T_NOC - 0.1:
                k = min(1.0, (t - T_NOC + 0.1) / 0.15)
                label(d, FW / 2, 480, "NO COLD", MINT, int(62 + 12 * k), center=True)
            if t > T_CHILLY - 0.15:
                stamp(d, 300, 1060, "JUST CHILLY", CYAN, T_CHILLY - 0.15, t, 56)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 400, "BUT...", WHITE, 80, center=True)
            if t > T_TWIST - 0.15:
                stamp(d, FW / 2, 1080, "THE TWIST", YEL, T_TWIST - 0.15, t, 66)
        else:
            label(d, FW / 2, 400, "FEET IN ICE WATER", CYAN, 56, center=True)
            label(d, FW / 2, 470, "(CARDIFF STUDY, 2005)", SHADE, 36, center=True)
            mins = int(20 * clamp01((t - S3B - 0.3) / 2.6))
            label(d, 40, 1180, "TIMER", SHADE, 34)
            label(d, 40, 1220, f"{mins:02d} MIN", YEL if mins >= 20 else WHITE, 60)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 400, "GOT COLD SYMPTOMS", WHITE, 52, center=True)
            label(d, FW / 2, 1310, "(WITHIN 4-5 DAYS)", SHADE, 36, center=True)
            label(d, 300, 1250, "CHILLED", WHITE, 40, center=True)
            label(d, 780, 1250, "NOT", WHITE, 40, center=True)
            if t > T_29 - 0.1:
                k = min(1.0, (t - T_29 + 0.1) / 0.15)
                label(d, 300, 545, "29%", CORAL, int(64 + 16 * k), center=True)
            if t > T_9 - 0.45:
                label(d, 780, 545, "9%", MINT, 72, center=True)
        else:
            label(d, FW / 2, 400, "INSIDE YOUR NOSE", WHITE, 56, center=True)
            if t > T_SHRINK - 0.1:
                label(d, FW / 2, 1310, "VESSELS SHRINK", YEL, 50, center=True)
            if t > T_WIN - 0.1:
                stamp(d, FW / 2, 470, "VIRUS WINS", CORAL, T_WIN - 0.1, t, 60)
    if si == 4:
        label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
        fx.save_card(fr, d, t, S5B, "COLD CARD", ["COLD = VIRUS", "WET HAIR ALONE: NO", "CHILLED? DRY OFF"], SILK)
    if si > 0 and not COVER:
        fx.progress_bar(d, t, DUR)
    if not COVER:
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 2.2))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode)
        fr = upscale_crop(img, 1.0 + 0.06 * za, cyf=0.5) if mode == "virus" else upscale_crop(img, 1.0 + 0.05 * ease((t - S2B) / 3.0))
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
    CUTS = [s for (s, _) in SCENES[1:]] + [S2B, S3B, S4B, T_NOPE - 0.1, T_29 - 0.1, T_WIN - 0.1]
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
