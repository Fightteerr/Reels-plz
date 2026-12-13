# EP10 (knuckle cracking myth) - built from the ep09 template (engine/fx.py hooks).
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
DUR = 24.2
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "This doctor cracked only one hand for 60 years.", {"cracked", "one", "60"}),
    ("N1-2", 2.95, "Did that hand get arthritis? Guess.", {"arthritis?", "Guess."}),
    ("N2-1", 4.65, "Zoom into the knuckle. Nope! Neither hand did.", {"Zoom", "Nope!", "Neither"}),
    ("N3-1", 7.05, "Your knuckle joint is filled with slippery fluid.", {"joint", "fluid."}),
    ("N3-2", 9.55, "Pull the bones apart, and a gas bubble suddenly forms. That's the pop.", {"Pull", "gas", "bubble", "pop."}),
    ("N4-1", 13.25, "That bubble can take up to 20 minutes to go away.", {"20", "minutes"}),
    ("N4-2", 15.60, "Until then, that knuckle won't crack again.", {"won't", "crack"}),
    ("N5-1", 17.90, "The pop is gas, not damage.", {"gas,", "damage."}),
    ("N5-2", 20.00, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"60": 5, "20": 6}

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

T_CRACKED = word_time("N1-1", "cracked")
T_ONE = word_time("N1-1", "one")
T_60 = word_time("N1-1", "60")
T_ARTH = word_time("N1-2", "arthritis?")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_NOPE = word_time("N2-1", "Nope!")
T_NEITHER = word_time("N2-1", "Neither")
T_JOINT = word_time("N3-1", "joint")
T_FLUID = word_time("N3-1", "fluid.")
T_PULL = word_time("N3-2", "Pull")
T_GAS = word_time("N3-2", "gas")
T_POP = word_time("N3-2", "pop.")
T_20 = word_time("N4-1", "20")
T_WONT = word_time("N4-2", "won't")
T_GAS2 = word_time("N5-1", "gas,")
T_DAMAGE = word_time("N5-1", "damage.")
T_SAVE = word_time("N5-2", "Save")

S3B, S4B, S5B = 9.45, 15.5, 19.85
SCENES = [(0.0, 4.55), (4.55, 6.95), (6.95, 13.1), (13.1, 17.75), (17.75, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
SKIND = (200, 150, 110)
BONE = (236, 228, 200); BONED = (170, 160, 130)
FLUID = (40, 120, 170); FLUIDL = (80, 170, 220)
GREEN = (110, 230, 110)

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

def hand(d, gd, cx, by, t, cracking=False, sc=1.0, col=SKIN):
    """back of a pixel hand, fingers up. cracking: fingers flex one by one with POP bursts."""
    def R(x0, y0, x1, y1, c, o=K):
        d.rectangle([cx + x0 * sc, by + y0 * sc, cx + x1 * sc, by + y1 * sc], fill=c, outline=o)
    # wrist + sleeve
    R(-11, 8, 11, 30, WHITE); R(-11, 8, 11, 11, SHADE)
    # palm
    R(-15, -16, 15, 10, col)
    lens = [24, 29, 27, 21]
    active = int(t / 0.38) % 4 if cracking else -1
    ph = (t / 0.38) % 1
    for i, L in enumerate(lens):
        x0 = -15 + i * 8
        bend = 0
        if i == active and ph < 0.5:
            bend = int(6 * math.sin(ph / 0.5 * math.pi))
        top = -16 - L + bend
        R(x0, top, x0 + 6, -14, col)
        # knuckle creases
        d.line([(cx + (x0 + 1) * sc, by + (-16 - L * 0.45 + bend) * sc), (cx + (x0 + 5) * sc, by + (-16 - L * 0.45 + bend) * sc)], fill=SKIND)
        d.line([(cx + (x0 + 1) * sc, by + (-14) * sc), (cx + (x0 + 5) * sc, by + (-14) * sc)], fill=SKIND)
        R(x0 + 1, top + 1, x0 + 5, top + 3, (255, 228, 210), None)   # nail
        if i == active:
            burst(d, gd, cx + (x0 + 3) * sc, by + (-16) * sc, (ph - 0.2) / 0.55, YEL, 11 * sc)
    # thumb (on the left side)
    R(-21, -8, -15, 6, col)
    return active

def check(d, x, y, s=3, col=GREEN):
    pts = [(0, 3), (1, 4), (2, 5), (3, 4), (4, 3), (5, 2), (6, 1), (7, 0)]
    for (u, v) in pts:
        d.rectangle([x + u * s, y + v * s, x + u * s + s, y + v * s + s], fill=col, outline=K)

def joint(d, gd, cx, cy, gap, t, bubble=0.0, fluid=True):
    """schematic knuckle joint: upper/lower bone ends, capsule, joint fluid, optional gas bubble (0..1 size)."""
    # capsule
    d.rounded_rectangle([cx - 30, cy - 22 - gap / 2, cx + 30, cy + 22 + gap / 2], radius=14, fill=(26, 34, 70), outline=CYAN, width=2)
    if fluid:
        a = np.zeros(1)
        for yy in range(int(cy - gap / 2 - 6), int(cy + gap / 2 + 7)):
            for xx in range(cx - 26, cx + 27):
                if (xx + yy + int(t * 8)) % 4 == 0:
                    d.point((xx, yy), fill=FLUIDL)
        d.rectangle([cx - 26, cy - gap / 2 - 6, cx + 26, cy + gap / 2 + 6], outline=None)
    # bones
    d.rectangle([cx - 14, cy - gap / 2 - 46, cx + 14, cy - gap / 2 - 8], fill=BONE, outline=K)
    d.rounded_rectangle([cx - 20, cy - gap / 2 - 16, cx + 20, cy - gap / 2], radius=7, fill=BONE, outline=K)
    d.rectangle([cx - 14, cy + gap / 2 + 8, cx + 14, cy + gap / 2 + 46], fill=BONE, outline=K)
    d.rounded_rectangle([cx - 20, cy + gap / 2, cx + 20, cy + gap / 2 + 16], radius=7, fill=BONE, outline=K)
    d.line([(cx - 8, cy - gap / 2 - 40), (cx - 8, cy - gap / 2 - 20)], fill=BONED)
    d.line([(cx - 8, cy + gap / 2 + 20), (cx - 8, cy + gap / 2 + 40)], fill=BONED)
    if bubble > 0:
        r = 2 + (gap / 2 + 2) * bubble
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(210, 240, 255), outline=WHITE)
        d.rectangle([cx - r * 0.5, cy - r * 0.5, cx - r * 0.5 + 2, cy - r * 0.5 + 2], fill=WHITE)
        if gd is not None:
            gd.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill=(40, 90, 120))

def arrow(d, x, y, dy, col=MINT):
    d.line([(x, y), (x, y + dy)], fill=col, width=3)
    s = 1 if dy > 0 else -1
    d.polygon([(x - 5, y + dy), (x + 5, y + dy), (x, y + dy + 6 * s)], fill=col)

def lock(d, x, y, s=2, col=CORAL):
    d.rectangle([x - 6 * s, y, x + 6 * s, y + 9 * s], fill=col, outline=K)
    d.arc([x - 4 * s, y - 7 * s, x + 4 * s, y + 3 * s], 180, 360, fill=K, width=s + 1)
    d.rectangle([x - 1, y + 3 * s, x + 1, y + 6 * s], fill=K)

def clock(d, x, y, r, frac):
    d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=K, width=2)
    a = -math.pi / 2 + 2 * math.pi * frac
    d.pieslice([x - r + 3, y - r + 3, x + r - 3, y + r - 3], -90, -90 + 360 * frac, fill=YEL)
    d.line([(x, y), (x + (r - 4) * math.cos(a), y + (r - 4) * math.sin(a))], fill=K, width=2)

def scene1(t):
    """split: cracked hand (left, popping from frame 0) vs never-cracked hand (right)."""
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.rectangle([90, 0, W, H], fill=(18, 22, 52))
    d.line([(90, 84), (90, 232)], fill=WHITE)
    hand(d, gd, 48, 178, t + 0.2, cracking=True, sc=1.5)
    hand(d, gd, 136, 178, t, cracking=False, sc=1.5)
    if t > T_ARTH - 0.1:
        ph = (t * 1.4) % 1
        if ph < 0.8:
            qmark(d, gd, 40, 96 - int(ph * 5), CORAL)
            qmark(d, gd, 128, 96 - int(ph * 5), CORAL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_60 - 0.1 < t < T_60 + 0.9 or t > T_ARTH else "neutral"
    draw_john(d, JX + 6, JY + 14, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    return img

def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    za = ease((t - t0) / 0.9)
    if t < t0 + 1.0:
        # zoom into the cracked hand's middle knuckle
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        z = math.exp(math.log(3.2) * za)
        kx, ky = 46 + (-15 + 8 + 3) * 1.25, 192 - 16 * 1.25
        cx = 90 + (46 - kx) * z; cy = 160 + (192 - ky) * z
        hand(d, None, cx, cy, 0.9, cracking=False, sc=1.25 * z)
        if za > 0.6:
            joint(d, gd, 90, 160, 10, t, 0.0)
        img = add_glow(img, glow, 1.0, 3)
        return img, za, "zoom"
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    # verdict: both hands fine
    hand(d, gd, 50, 200, 0.9, sc=1.0)
    hand(d, gd, 130, 200, 0.9, sc=1.0)
    if t > T_NOPE - 0.05:
        check(d, 36, 120, 3)
    if t > T_NEITHER:
        check(d, 116, 120, 3)
        for j in range(6):
            a = j * 1.05 + t * 2
            d.point((90 + 70 * math.cos(a), 150 + 40 * math.sin(a)), fill=YEL)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_NOPE else "surprised", arm="thumb" if t > T_NEITHER else None)
    return img, 1.0, "verdict"

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S3B:
        wob = 1.0 * math.sin(t * 4)
        joint(d, gd, 84, 160 + wob, 10, t)
        # fluid sparkle callout
        if t > T_FLUID - 0.3:
            for j in range(4):
                ph = (t * 1.5 + j * 0.25) % 1
                d.point((60 + j * 16, 160 - ph * 8), fill=WHITE)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_FLUID else "neutral")
        return img, {"part": "a"}
    # pull apart -> gas bubble forms -> POP
    pull = ease((t - T_PULL) / 0.9)
    gap = 10 + 16 * pull
    bub = ease((t - T_GAS + 0.15) / 0.35) if t > T_GAS - 0.15 else 0.0
    shake = (1 if int(t * 30) % 2 else -1) if 0 < (t - T_GAS) < 0.3 else 0
    joint(d, gd, 84 + shake, 160, gap, t, bub)
    if 0 < pull < 1 or (t > T_PULL and t < T_GAS + 0.4):
        arrow(d, 132, 132, -22); arrow(d, 132, 188, 22)
    burst(d, gd, 84, 160, (t - T_GAS) / 0.5, YEL, 22)
    burst(d, gd, 84, 160, (t - T_POP + 0.1) / 0.5, CORAL, 30)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_GAS else "neutral")
    return img, {"part": "b", "shake": shake}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    t0 = SCENES[3][0]
    if t < S4B:
        fr_ = ease((t - T_20 + 0.2) / 0.9)
        joint(d, gd, 70, 162, 14, t, 1.0 - 0.45 * fr_)
        clock(d, 136, 128, 16, fr_)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_20 else "neutral")
        return img, {"part": "a", "frac": fr_}
    # try again: finger flexes, but no pop -> lock
    hand(d, gd, 84, 210, (t - S4B) * 0.6 % 0.38 + 0.38, cracking=False, sc=1.4)
    tryk = math.sin((t - S4B) * 7)
    if t > T_WONT - 0.1:
        k = ease((t - T_WONT + 0.1) / 0.2)
        lock(d, 84, int(150 - 20 * (1 - k)), 3)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_WONT else "neutral")
    return img, {"part": "b"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S5B:
        hand(d, gd, 52, 214, t, cracking=True, sc=1.1)
        hand(d, gd, 128, 214, t, cracking=False, sc=1.1)
        if t > T_DAMAGE - 0.1:
            check(d, 38, 128, 3); check(d, 114, 128, 3)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_GAS2 else "neutral")
        return img, 1.0
    # SAVE card ending: card drawn in overlay_text; art stays below it
    hand(d, gd, 60, 222, t, cracking=True, sc=0.9)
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
        # hook: years counter rolls 0 -> 60 by ~0.45 s
        u = 1.0 if COVER else ease((t - 0.0) / 0.45)
        yrs = int(round(60 * u))
        text_runs(d, FW / 2, 110, [("ONE HAND CRACKED", WHITE)], fit(d, "ONE HAND CRACKED", 1000, 90), 10)
        text_runs(d, FW / 2, 215, [(f"{yrs} YEARS", YEL if u >= 1 else CORAL)], fit(d, "60 YEARS", 1000, 110), 12)
        label(d, FW * 0.25, 1345, "CRACKED", YEL, 46, center=True)
        label(d, FW * 0.75, 1345, "NEVER", WHITE, 46, center=True)
        if t > T_ARTH - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_ARTH + 0.05) / 0.15)
            label(d, FW / 2, 400, "ARTHRITIS?", CORAL, int(44 + 30 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP10", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("KNUCKLE ", YEL), ("CRACKING", WHITE)], fit(d, "KNUCKLE CRACKING", 1020, 70), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["1 CM", "1 MM", "JOINT"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            if t > T_NOPE - 0.05:
                k = min(1.0, (t - T_NOPE + 0.05) / 0.15)
                label(d, FW / 2, 390, "NOPE!", MINT, int(60 + 40 * k), center=True)
            if t > T_NEITHER - 0.05:
                label(d, FW / 2, 500, "BOTH HANDS FINE", WHITE, 54, center=True)
    if si == 2:
        if extra["part"] == "a":
            label(d, FW / 2, 390, "INSIDE A KNUCKLE", WHITE, 56, center=True)
            label(d, 680, 760, "BONE", BONE, 40)
            if t > T_FLUID - 0.15:
                label(d, FW / 2, 470, "SLIPPERY FLUID", CYAN, 58, center=True)
        else:
            label(d, FW / 2, 390, "PULL APART", MINT, 60, center=True)
            if t > T_GAS - 0.1:
                label(d, FW / 2, 470, "GAS BUBBLE!", WHITE, 64, center=True)
            if t > T_POP - 0.1:
                k = min(1.0, (t - T_POP + 0.1) / 0.15)
                label(d, FW / 2, 1150, "= POP", YEL, int(60 + 40 * k), center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 390, "BUBBLE FADES", WHITE, 58, center=True)
            m = max(1, int(round(20 * extra["frac"])))
            if t > T_20 - 0.25:
                label(d, FW / 2, 470, f"UP TO {m} MIN", YEL if m == 20 else CORAL, 64, center=True)
        else:
            label(d, FW / 2, 390, "TRY AGAIN?", WHITE, 60, center=True)
            if t > T_WONT - 0.1:
                label(d, FW / 2, 470, "NO POP. LOCKED", CORAL, 58, center=True)
    if si == 4:
        if t < S5B:
            if t > T_GAS2 - 0.1:
                label(d, FW / 2, 390, "POP = GAS", YEL, 72, center=True)
            if t > T_DAMAGE - 0.1:
                label(d, FW / 2, 475, "NOT DAMAGE", MINT, 64, center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "KNUCKLE CARD", ["POP = GAS BUBBLE", "NO ARTHRITIS IN 60 YR", "PAIN? SEE A DOCTOR"], SILK)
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
    CUTS = [s for (s, _) in SCENES[1:]] + [S3B, S4B, S5B, SCENES[1][0] + 1.0]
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
