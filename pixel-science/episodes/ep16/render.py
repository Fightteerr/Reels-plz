# EP16 (why does your stomach growl?) - built from the ep15 template (engine/fx.py hooks).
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
DUR = 24.6
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "That growl isn't your stomach begging. It's a cleaning crew.", {"growl", "begging.", "cleaning", "crew."}),
    ("N2-1", 3.10, "About 2 hours after a meal, waves of muscle squeezes start.", {"2", "hours", "squeezes"}),
    ("N2-2", 6.65, "They sweep leftovers, gas and fluid down your gut. Grrr!", {"sweep", "gas", "fluid", "Grrr!"}),
    ("N3-1", 10.55, "So why is it so loud when you're hungry?", {"loud", "hungry?"}),
    ("N3-2", 12.65, "An empty gut is mostly air. Nothing muffles it, like a drum.", {"empty", "air.", "muffles", "drum."}),
    ("N4-1", 15.90, "Full stomachs rumble too, just quieter. Its name? Borborygmi.", {"Full", "quieter.", "Borborygmi."}),
    ("N5-1", 19.50, "Want it quiet? Eating pauses the cleaning wave.", {"Eating", "pauses"}),
    ("N5-2", 22.00, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"2": 3, "Borborygmi.": 12}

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

T_BEG = word_time("N1-1", "begging.")
T_CREW = word_time("N1-1", "cleaning")
T_HOURS = word_time("N2-1", "hours")
T_SQZ = word_time("N2-1", "squeezes")
T_SWEEP = word_time("N2-2", "sweep")
T_GAS = word_time("N2-2", "gas")
T_FLUID = word_time("N2-2", "fluid")
T_GRRR = word_time("N2-2", "Grrr!")
T_LOUD = word_time("N3-1", "loud")
T_EMPTY = word_time("N3-2", "empty")
T_AIR = word_time("N3-2", "air.")
T_MUFF = word_time("N3-2", "muffles")
T_DRUM = word_time("N3-2", "drum.")
T_FULL = word_time("N4-1", "Full")
T_QUIET = word_time("N4-1", "quieter.")
T_NAME = word_time("N4-1", "name?")
T_BORB = word_time("N4-1", "Borborygmi.")
T_EAT = word_time("N5-1", "Eating")
T_PAUSE = word_time("N5-1", "pauses")
T_SAVE = word_time("N5-2", "Save")

S1E = 3.0
S2Z = S1E + 0.6          # end of the zoom-into-the-belly shot
S2B = 6.55               # sub-cut: gut tube, stuff swept along
S3B = 12.55              # sub-cut: split screen FULL vs EMPTY
S3C = T_DRUM - 0.35      # sub-cut: the drum
S4B = T_NAME - 0.1       # sub-cut: BORBORYGMI
S5B = 21.90              # save card
SCENES = [(0.0, S1E), (S1E, 10.45), (10.45, 15.8), (15.8, 19.4), (19.4, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
PINK = (255, 140, 170); PINKD = (190, 70, 110); PINKL = (255, 196, 216)
SHIRT = (57, 120, 200); SHIRTD = (36, 80, 150)
FOOD = (230, 160, 70); FOODD = (170, 100, 40); FOODG = (120, 200, 90)
FLUIDC = (120, 210, 255)
STONE = (200, 196, 180); STONED = (140, 136, 124)

def thick(d, p0, p1, w, col):
    d.line([p0, p1], fill=col, width=w)
    r = w / 2 - 0.5
    for (x, y) in (p0, p1):
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def stomach_mask(cx, cy, s):
    m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
    md.ellipse([cx - 22 * s, cy - 14 * s, cx + 16 * s, cy + 20 * s], fill=255)
    md.ellipse([cx - 8 * s, cy - 22 * s, cx + 12 * s, cy - 2 * s], fill=255)
    return m

def stomach(img, cx, cy, s=1.0, fill=0.0, bubbles=0.0, t=0.0, wave=None, wob=0.0):
    """J-ish stomach. fill: food level 0..1 (from the bottom), bubbles: air bubbles amount,
    wave: 0..1 position of a squeeze ring travelling from top-left to the exit (None = none)."""
    d = ImageDraw.Draw(img)
    cx += wob * math.sin(t * 40);
    # esophagus in, duodenum out
    thick(d, (cx - 2 * s, cy - 34 * s), (cx + 2 * s, cy - 16 * s), int(9 * s), PINKD)
    thick(d, (cx - 2 * s, cy - 34 * s), (cx + 2 * s, cy - 16 * s), int(5 * s), PINK)
    thick(d, (cx + 12 * s, cy + 12 * s), (cx + 30 * s, cy + 20 * s), int(9 * s), PINKD)
    thick(d, (cx + 30 * s, cy + 20 * s), (cx + 34 * s, cy + 36 * s), int(9 * s), PINKD)
    thick(d, (cx + 12 * s, cy + 12 * s), (cx + 30 * s, cy + 20 * s), int(5 * s), PINK)
    thick(d, (cx + 30 * s, cy + 20 * s), (cx + 34 * s, cy + 36 * s), int(5 * s), PINK)
    m = stomach_mask(cx, cy, s)
    edge = m.filter(ImageFilter.MaxFilter(5))
    img.paste(K, mask=edge)
    inner = Image.new("RGB", (W, H), PINK); idr = ImageDraw.Draw(inner)
    # wall folds
    for j in range(5):
        y = cy - 8 * s + j * 6 * s
        idr.arc([cx - 18 * s, y - 4 * s, cx + 12 * s, y + 4 * s], 200, 340, fill=PINKD)
    if fill > 0:
        top = cy + 20 * s - fill * 38 * s
        idr.rectangle([0, top, W, H], fill=FOOD)
        rng = np.random.default_rng(3)
        for j in range(int(18 * s)):
            x = cx - 22 * s + rng.uniform(0, 38 * s); y = top + 3 + rng.uniform(0, 40 * s)
            c = [FOODD, FOODG, YEL][j % 3]
            idr.rectangle([x, y + math.sin(t * 6 + j) * 0.8, x + 2 * s, y + 2 * s], fill=c)
        idr.line([(0, top), (W, top)], fill=FOODD)
    if bubbles > 0:
        for j in range(int(10 * bubbles)):
            ph = (t * 0.5 + j * 0.13) % 1
            x = cx - 16 * s + (j * 7.3 % 30) * s; y = cy + 16 * s - ph * 34 * s
            r = (1.5 + (j % 3)) * s
            idr.ellipse([x - r, y - r, x + r, y + r], outline=WHITE)
    if wave is not None:
        # squeeze ring: darker band sweeping along the body
        wx = cx - 14 * s + wave * 30 * s; wy = cy - 6 * s + wave * 18 * s
        idr.ellipse([wx - 6 * s, wy - 16 * s, wx + 6 * s, wy + 16 * s], fill=PINKD)
        idr.ellipse([wx - 3 * s, wy - 12 * s, wx + 3 * s, wy + 12 * s], fill=(150, 40, 80))
    img.paste(inner, mask=m)
    return img

def sound_arcs(d, gd, x, y, t, n=3, big=1.0, col=CYAN, side=0):
    for i in range(n):
        ph = (t * 2.2 + i / n) % 1
        r = (8 + 26 * ph) * big
        if ph > 0.85:
            continue
        for sgn in ((-1, 1) if side == 0 else (side,)):
            a0, a1 = (-40, 40) if sgn > 0 else (140, 220)
            d.arc([x - r, y - r, x + r, y + r], a0, a1, fill=col, width=2)
        gd.ellipse([x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6], fill=(0, 30, 40))

def torso(img, d, t, shake=0):
    """front view torso (shirt) with an x-ray circle on the belly showing the stomach."""
    ox = shake
    d.rounded_rectangle([34 + ox, 78, 146 + ox, 236], 18, fill=SHIRT, outline=K)
    d.rectangle([70 + ox, 76, 110 + ox, 84], fill=SKIN, outline=K)           # neck-less collar (John-style)
    d.line([(90 + ox, 84), (90 + ox, 236)], fill=SHIRTD)
    for j in range(4):
        d.rectangle([92 + ox, 100 + j * 30, 95 + ox, 103 + j * 30], fill=WHITE)
    d.ellipse([46 + ox, 112, 134 + ox, 200], fill=K)
    d.ellipse([49 + ox, 115, 131 + ox, 197], fill=(30, 22, 52))
    sub = Image.new("RGB", (W, H), (30, 22, 52))
    stomach(sub, 88 + ox, 160, 1.0, bubbles=1.0, t=t, wave=(t * 0.8) % 1)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse([49 + ox, 115, 131 + ox, 197], fill=255)
    img.paste(sub, mask=m)

def gut_tube(d, gd, t, wx, stuff=True, shake=0):
    """horizontal intestine; squeeze ring at x=wx pushes crumbs, gas and fluid to the right."""
    y0 = 150 + shake
    for x in range(0, W):
        k = math.exp(-((x - wx) / 9.0) ** 2)
        h = 30 * (1 - 0.65 * k)
        d.line([(x, y0 - h), (x, y0 + h)], fill=PINKD)
        d.line([(x, y0 - h + 3), (x, y0 + h - 3)], fill=PINK if k < 0.3 else (230, 100, 140))
    for j in range(8):
        x = (j * 23 + 4) % W
        d.arc([x - 6, y0 - 26, x + 6, y0 - 14], 0, 180, fill=PINKD)
    if stuff:
        rng = np.random.default_rng(5)
        for j in range(14):
            base = wx + 10 + (j % 7) * 5 + rng.uniform(0, 4)
            y = y0 + rng.uniform(-14, 14) + math.sin(t * 8 + j)
            kind = j % 3
            if kind == 0:
                d.rectangle([base - 2, y - 2, base + 2, y + 2], fill=FOODD, outline=K)
            elif kind == 1:
                r = 3 + j % 2
                d.ellipse([base - r, y - r, base + r, y + r], fill=(220, 240, 255), outline=WHITE)
                gd.ellipse([base - 6, y - 6, base + 6, y + 6], fill=(40, 50, 60))
            else:
                d.ellipse([base - 3, y - 2, base + 3, y + 2], fill=FLUIDC)
    # muscle squeeze arrows on the ring
    for sg in (-1, 1):
        yy = y0 + sg * 42
        d.polygon([(wx - 5, yy), (wx + 5, yy), (wx, yy - sg * 8)], fill=YEL, outline=K)

def clock(d, gd, cx, cy, k, r=16):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=K)
    d.pieslice([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], -90, -90 + 360 * k, fill=MINT)
    a = -math.pi / 2 + 2 * math.pi * k
    d.line([(cx, cy), (cx + (r - 4) * math.cos(a), cy + (r - 4) * math.sin(a))], fill=K, width=2)
    gd.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=(30, 80, 70))

def broom(d, x, y, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    x1, y1 = x + 26 * sa, y - 26 * ca
    d.line([(x, y), (x1, y1)], fill=CHAIRC, width=3)
    for j in range(-3, 4):
        d.line([(x, y), (x + j * 2.5 - 4 * sa, y + 9)], fill=YEL, width=2)

CHAIRC = (150, 100, 60)

def scene1(t):
    """belly growling from frame 0: x-ray window shows the stomach squeezing, sound arcs burst out."""
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    sh = int(round(1.5 * math.sin(t * 38))) if (t % 1.2) < 0.7 else 0
    torso(img, d, t, sh)
    d = ImageDraw.Draw(img)
    sound_arcs(d, gd, 90, 156, t, 3, 1.6, CYAN)
    if t > T_CREW - 0.1:
        k = ease((t - T_CREW + 0.1) / 0.4)
        broom(d, 70 - 6 * math.sin(t * 9), 214 - 10 * k, 0.4 * math.sin(t * 9))
        broom(d, 112 + 6 * math.sin(t * 9), 214 - 10 * k, -0.4 * math.sin(t * 9))
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t < T_CREW else "smile")
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    if t < S2Z:
        za = ease((t - t0) / 0.6)
        torso(img, d, t)
        return img, za, "zoom"
    if t < S2B:
        k = clamp01((t - T_HOURS + 0.2) / 0.6)
        stomach(img, 84, 165, 1.8, bubbles=0.6, t=t, wave=((t - S2Z) * 0.55) % 1 if t > T_SQZ - 0.1 else None)
        d = ImageDraw.Draw(img)
        clock(d, gd, 34, 96, k)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="neutral" if t < T_SQZ else "surprised")
        return img, 1.0, "stomach"
    wx = 20 + (t - S2B) * 26
    sh = int(round(2 * math.sin(t * 45))) if t > T_GRRR - 0.05 else 0
    gut_tube(d, gd, t, wx % (W + 20), True, sh)
    if t > T_GRRR - 0.05:
        sound_arcs(d, gd, 90, 150, t, 3, 2.2, YEL)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_GRRR - 0.05 else "smile")
    return img, 1.0, "gut"

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        stomach(img, 80, 168, 1.7, bubbles=1.0, t=t, wob=1.0)
        d = ImageDraw.Draw(img)
        sound_arcs(d, gd, 80, 168, t, 3, 2.4, CORAL)
        if t > T_LOUD - 0.1:
            qmark(d, gd, 140, 100, YEL, 4)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised")
        return img, {"part": "a"}
    if t < S3C:
        # split screen: FULL (muffled) vs EMPTY (loud)
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        d.rectangle([0, 70, 89, 236], fill=(16, 24, 52))
        d.rectangle([91, 70, W, 236], fill=(30, 18, 50))
        stomach(img, 44, 160, 1.15, fill=0.9, t=t)
        stomach(img, 134, 160, 1.15, bubbles=1.0 if t > T_EMPTY - 0.1 else 0.4, t=t, wob=0.8)
        d = ImageDraw.Draw(img)
        d.rectangle([89, 70, 91, 236], fill=WHITE)
        sound_arcs(d, gd, 40, 162, t, 2, 0.6, SHADE)
        sound_arcs(d, gd, 134, 162, t, 3, 1.5, YEL)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="neutral")
        return img, {"part": "b"}
    # the drum gag: empty gut = hollow drum
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    cx, cy = 86, 168
    d.rectangle([cx - 40, cy - 22, cx + 40, cy + 30], fill=CORAL, outline=K)
    for j in range(6):
        x = cx - 40 + j * 16
        d.line([(x, cy - 20), (x + 16, cy + 28)], fill=WHITE); d.line([(x + 16, cy - 20), (x, cy + 28)], fill=WHITE)
    d.ellipse([cx - 40, cy + 22, cx + 40, cy + 38], fill=CORAL, outline=K)
    d.ellipse([cx - 40, cy - 30, cx + 40, cy - 14], fill=PINKL, outline=K)
    hit = (t * 5) % 1 < 0.3
    a = -0.5 if hit else -1.1
    d.line([(cx - 4, cy - 22), (cx - 4 + 40 * math.cos(a), cy - 22 + 40 * math.sin(a) - 10)], fill=CHAIRC, width=4)
    d.line([(cx + 12, cy - 22), (cx + 12 + 40 * math.cos(-math.pi - a), cy - 22 + 40 * math.sin(-math.pi - a) - 10)], fill=CHAIRC, width=4)
    sound_arcs(d, gd, cx, cy - 22, t, 3, 2.4, YEL)
    img = add_glow(img, glow, 1.3, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6 + (1 if hit else 0), JY + 14, 2, face="hic")
    return img, {"part": "c"}

def column(d, x, y, h):
    d.rectangle([x - 9, y, x + 9, y + 5], fill=STONE, outline=K)
    d.rectangle([x - 7, y + 5, x + 7, y + h - 5], fill=STONE, outline=K)
    for j in (-3, 1, 5):
        d.line([(x + j - 1, y + 7), (x + j - 1, y + h - 7)], fill=STONED)
    d.rectangle([x - 9, y + h - 5, x + 9, y + h], fill=STONE, outline=K)

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    if t < S4B:
        stomach(img, 84, 168, 1.8, fill=0.85, t=t, wave=((t - SCENES[3][0]) * 0.6) % 1, wob=0.4)
        d = ImageDraw.Draw(img)
        if t > T_QUIET - 0.1:
            sound_arcs(d, gd, 84, 172, t, 2, 0.9, SHADE)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile")
        return img, {"part": "a"}
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    column(d, 22, 120, 110); column(d, 158, 120, 110)
    stomach(img, 86, 170, 1.3, bubbles=0.8, t=t, wob=1.0)
    d = ImageDraw.Draw(img)
    sound_arcs(d, gd, 86, 172, t, 3, 1.3, YEL)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised", arm="point")
    return img, {"part": "b"}

def cookie(d, x, y, r=9):
    d.ellipse([x - r, y - r, x + r, y + r], fill=FOOD, outline=K)
    for (u, v) in ((-3, -3), (3, -1), (-1, 3), (4, 4)):
        d.rectangle([x + u, y + v, x + u + 1, y + v + 1], fill=(90, 50, 30))

def pause_icon(d, gd, x, y):
    d.rounded_rectangle([x - 16, y - 16, x + 16, y + 16], 6, fill=WHITE, outline=K)
    d.rectangle([x - 8, y - 9, x - 3, y + 9], fill=K); d.rectangle([x + 3, y - 9, x + 8, y + 9], fill=K)
    gd.ellipse([x - 24, y - 24, x + 24, y + 24], fill=(40, 70, 60))

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    t0 = SCENES[4][0]
    eaten = t > T_PAUSE - 0.1
    if t < S5B:
        stomach(img, 80, 168, 1.8, fill=0.35 * ease((t - T_EAT) / 0.8) if t > T_EAT else 0.0,
                bubbles=0.0 if eaten else 0.8, t=t, wave=None if eaten else ((t - t0) * 0.7) % 1)
        d = ImageDraw.Draw(img)
        if t > T_EAT - 0.2 and not eaten:
            k = ease((t - T_EAT + 0.2) / 0.6)
            cookie(d, 24 + 50 * k, 124 - 16 * k)
        if not eaten:
            sound_arcs(d, gd, 80, 168, t, 3, 1.6, CORAL)
        else:
            pause_icon(d, gd, 148, 104)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile" if eaten else "neutral")
        return img, 1.0
    stomach(img, 80, 168, 1.8, fill=0.35, t=t)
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



def overlay_text(fr, t, si, extra):
    d = ImageDraw.Draw(fr)
    COVER = os.environ.get("COVER")
    if si == 0:
        text_runs(d, FW / 2, 110, [("STOMACH GROWL?", WHITE)], fit(d, "STOMACH GROWL?", 1000, 92), 10)
        if COVER:
            text_runs(d, FW / 2, 215, [("NOT HUNGER?!", CORAL)], fit(d, "NOT HUNGER?!", 1000, 96), 12)
        elif t < T_BEG + 0.1:
            u = ease(t / 0.45)
            h = 2.0 * u
            label(d, 150, 232, "LAST MEAL:", WHITE, 56)
            label(d, 640, 222, f"{h:.1f} H AGO", YEL if u >= 1 else MINT, 68)
            if t > 0.5:
                label(d, FW / 2, 330, "GRRR!", CORAL, 64, center=True)
        elif t < T_CREW - 0.05:
            text_runs(d, FW / 2, 215, [("NOT HUNGER...", WHITE)], fit(d, "NOT HUNGER...", 1000, 84), 10)
        else:
            k = min(1.0, (t - T_CREW + 0.05) / 0.15)
            text_runs(d, FW / 2, 215, [("NOT HUNGER:", WHITE)], fit(d, "NOT HUNGER:", 1000, 80), 10)
            label(d, FW / 2, 330, "CLEANING CREW!", YEL, int(60 + 14 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP16", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("STOMACH ", YEL), ("GROWL?", WHITE)], fit(d, "STOMACH GROWL?", 1020, 70), 8)
    if si == 1:
        m = extra["mode"]
        if m == "zoom":
            za = extra["za"]
            vals = ["40 CM", "10 CM", "2 CM"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        elif m == "stomach":
            label(d, 330, 540, "~2 H AFTER", WHITE, 48)
            label(d, 330, 600, "A MEAL", WHITE, 48)
            if t > T_SQZ - 0.1:
                k = min(1.0, (t - T_SQZ + 0.1) / 0.15)
                label(d, FW / 2, 400, "SQUEEZE WAVES", YEL, int(56 + 10 * k), center=True)
        else:
            label(d, FW / 2, 400, "SWEEP!", MINT, 72, center=True)
            items = [(T_SWEEP, "LEFTOVERS", FOOD), (T_GAS, "GAS", WHITE), (T_FLUID, "FLUID", CYAN)]
            x = 120
            shown = [(n, c) for (tt, n, c) in items if t > tt - 0.1]
            if shown:
                f = font(SILK, 46)
                tot = sum(d.textlength(n, font=f) for n, _ in shown) + 50 * (len(shown) - 1)
                x = FW / 2 - tot / 2
                for n, c in shown:
                    d.text((x, 490), n, font=f, fill=c, stroke_width=6, stroke_fill=K)
                    x += d.textlength(n, font=f) + 50
            if t > T_GRRR - 0.05:
                k = min(1.0, (t - T_GRRR + 0.05) / 0.15)
                label(d, FW / 2, 1120, "GRRR!", YEL, int(80 + 24 * k), center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 400, "WHY SO LOUD", WHITE, 66, center=True)
            if t > T_LOUD + 0.3:
                label(d, FW / 2, 480, "WHEN HUNGRY?", CORAL, 66, center=True)
        elif p == "b":
            label(d, 270, 420, "FULL", MINT, 64, center=True)
            label(d, 810, 420, "EMPTY", YEL, 64, center=True)
            label(d, 270, 1130, "MUFFLED", SHADE, 44, center=True)
            if t > T_AIR - 0.1:
                label(d, 810, 1130, "AIR = LOUD", YEL, 44, center=True)
        else:
            label(d, FW / 2, 400, "EMPTY GUT", WHITE, 62, center=True)
            k = min(1.0, (t - S3C) / 0.15)
            label(d, FW / 2, 480, "= DRUM", YEL, int(66 + 14 * k), center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 400, "FULL? IT RUMBLES TOO", WHITE, 50, center=True)
            if t > T_QUIET - 0.1:
                label(d, FW / 2, 480, "(JUST QUIETER)", MINT, 50, center=True)
        else:
            label(d, FW / 2, 400, "ITS NAME:", WHITE, 54, center=True)
            k = min(1.0, (t - S4B) / 0.2)
            label(d, FW / 2, 480, "BORBORYGMI", YEL, int(66 + 14 * k), center=True)
            label(d, FW / 2, 590, "(GREEK FOR 'RUMBLING')", SHADE, 36, center=True)
    if si == 4:
        if t < S5B:
            label(d, FW / 2, 400, "WANT IT QUIET?", WHITE, 62, center=True)
            if t > T_EAT - 0.1:
                k = min(1.0, (t - T_EAT + 0.1) / 0.15)
                label(d, FW / 2, 480, "EAT SOMETHING", MINT, int(52 + 8 * k), center=True)
            if t > T_PAUSE - 0.1:
                k = min(1.0, (t - T_PAUSE + 0.1) / 0.15)
                label(d, FW / 2, 1120, "WAVE: PAUSED", YEL, int(54 + 10 * k), center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "GROWL CARD", ["GROWL = GUT CLEANING", "EMPTY GUT = LOUDER", "FOOD PAUSES THE WAVE"], SILK)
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
    CUTS = [s for (s, _) in SCENES[1:]] + [S2Z, S2B, S3B, S3C, S4B, S5B, T_CREW, T_GRRR]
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
