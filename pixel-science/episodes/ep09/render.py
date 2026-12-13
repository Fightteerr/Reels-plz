# EP09 (sky blue / space black) - built from the ep08 template (engine/fx.py hooks).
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
DUR = 27.6
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "In space, the sky is black, even at noon.", {"space,", "black,", "noon."}),
    ("N1-2", 2.90, "So why is your sky blue? Guess.", {"why", "blue?", "Guess."}),
    ("N2-1", 4.85, "Zoom into the sky. The answer is air.", {"Zoom", "air."}),
    ("N3-1", 7.05, "Sunlight is every color mixed together.", {"every", "color"}),
    ("N3-2", 9.25, "Air molecules scatter blue light almost ten times more than red.", {"blue", "ten", "times", "red."}),
    ("N3-3", 12.90, "So blue bounces all over the sky, and into your eyes.", {"blue", "bounces", "eyes."}),
    ("N4-1", 16.40, "At sunset, light crosses way more air, so the blue gets bounced away.", {"sunset,", "more", "air,", "away."}),
    ("N4-2", 20.30, "Only red and orange make it to you.", {"red", "orange"}),
    ("N5-1", 22.35, "No air, no bounce, black sky.", {"No", "air,", "black", "sky."}),
    ("N5-2", 24.60, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {}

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

T_BLACK = word_time("N1-1", "black,")
T_NOON = word_time("N1-1", "noon.")
T_WHY = word_time("N1-2", "why")
T_BLUE = word_time("N1-2", "blue?")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_AIR = word_time("N2-1", "air.")
T_EVERY = word_time("N3-1", "every")
T_MIXED = word_time("N3-1", "mixed")
T_SCAT = word_time("N3-2", "scatter")
T_TEN = word_time("N3-2", "ten")
T_RED = word_time("N3-2", "red.")
T_BOUNCE = word_time("N3-3", "bounces")
T_EYES = word_time("N3-3", "eyes.")
T_SUNSET = word_time("N4-1", "sunset,")
T_MORE = word_time("N4-1", "more")
T_AWAY = word_time("N4-1", "away.")
T_ORANGE = word_time("N4-2", "orange")
T_NOAIR = word_time("N5-1", "No")
T_BSKY = word_time("N5-1", "black")
T_SAVE = word_time("N5-2", "Save")

S3B, S3C, S4B, S5B = 9.15, 12.8, 20.2, 24.5
SCENES = [(0.0, 4.8), (4.8, 6.95), (6.95, 16.3), (16.3, 22.25), (22.25, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
SKY1 = (64, 150, 236); SKY2 = (150, 214, 255)     # day sky top / bottom
DUSK1 = (70, 40, 110); DUSK2 = (255, 140, 70)     # sunset sky top / bottom
SUNC = (255, 236, 140)
GRASS = (60, 170, 110); GRASSD = (30, 110, 80)
MOON = (120, 124, 150); MOOND = (80, 84, 110)
RED = (255, 80, 80); ORANGE = (255, 150, 60); GREEN = (110, 230, 110); BLUE = (70, 130, 255); VIOLET = (160, 110, 255)
RAINBOW = [RED, ORANGE, YEL, GREEN, CYAN, BLUE]

def grad(img, top, bot, x0, y0, x1, y1):
    """vertical gradient with 4x4 ordered dither (retro banding)."""
    a = np.asarray(img).astype(np.float32).copy()
    yy, xx = np.mgrid[y0:y1, x0:x1]
    f = (yy - y0) / max(1, (y1 - y0 - 1))
    f = np.floor(f * 6 + BAYER[yy % 4, xx % 4]) / 6.0
    f = np.clip(f, 0, 1)[..., None]
    a[y0:y1, x0:x1] = np.array(top, np.float32) * (1 - f) + np.array(bot, np.float32) * f
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def sun(d, gd, cx, cy, r, t, col=SUNC):
    for k in range(8):
        a = k * math.pi / 4 + t * 0.6
        rr = r + 5 + 2 * math.sin(t * 6 + k)
        x = cx + rr * math.cos(a); y = cy + rr * math.sin(a)
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=YEL)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=K)
    d.ellipse([cx - r + 3, cy - r + 3, cx - r + 8, cy - r + 8], fill=WHITE)
    if gd is not None:
        gd.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=(120, 110, 40))

def cloud(d, x, y, s=1.0, col=WHITE):
    for (dx, dy, r) in ((0, 0, 6), (7, -3, 7), (15, 0, 6), (7, 2, 6)):
        d.ellipse([x + dx * s - r * s, y + dy * s - r * s, x + dx * s + r * s, y + dy * s + r * s], fill=col)

def stars(d, x0, y0, x1, y1, t, n=26, seed=4):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x = rng.uniform(x0, x1); y = rng.uniform(y0, y1)
        on = (math.sin(t * 5 + k * 1.7) > -0.3)
        d.point((x, y), fill=WHITE if on else SHADE)
        if k % 5 == 0 and on:
            d.point((x + 1, y), fill=WHITE); d.point((x - 1, y), fill=WHITE)
            d.point((x, y + 1), fill=WHITE); d.point((x, y - 1), fill=WHITE)

def molecule(d, x, y, s=2, col=WHITE, ang=0.0):
    dx = math.cos(ang) * s * 1.3; dy = math.sin(ang) * s * 1.3
    for sx in (-1, 1):
        cx = x + sx * dx; cy = y + sx * dy
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=col, outline=K)

def wave(d, x0, y0, x1, y1, col, t, amp=2, lam=8, w=2):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    pts = []
    for i in range(int(L) + 1):
        o = amp * math.sin(2 * math.pi * (i / lam) - t * 14)
        pts.append((x0 + ux * i - uy * o, y0 + uy * i + ux * o))
    d.line(pts, fill=col, width=w)

def eye(d, cx, cy, s=1.0, look=0.0):
    pts = [(cx - 16 * s, cy), (cx - 8 * s, cy - 8 * s), (cx + 8 * s, cy - 8 * s), (cx + 16 * s, cy),
           (cx + 8 * s, cy + 8 * s), (cx - 8 * s, cy + 8 * s)]
    d.polygon(pts, fill=WHITE, outline=K)
    d.ellipse([cx - 6 * s, cy - 6 * s + look, cx + 6 * s, cy + 6 * s + look], fill=BLUE, outline=K)
    d.ellipse([cx - 2 * s, cy - 2 * s + look, cx + 2 * s, cy + 2 * s + look], fill=K)

def hill(d, x0, x1, y, col=GRASS, dark=GRASSD):
    pts = [(x0, y + 8)] + [(x, y + 4 * math.sin((x - x0) / 14.0)) for x in range(x0, x1 + 1, 3)] + [(x1, H), (x0, H)]
    d.polygon(pts, fill=col)
    d.line(pts[1:-2], fill=dark, width=2)

def moon_ground(d, x0, x1, y):
    d.rectangle([x0, y, x1, H], fill=MOON)
    d.line([(x0, y), (x1, y)], fill=SHADE, width=1)
    for (cx, cy, r) in ((x0 + 14, y + 12, 5), (x0 + 50, y + 22, 7), (x0 + 72, y + 9, 3)):
        if x0 < cx < x1:
            d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2], fill=MOOND, outline=K)

def helmet(d, x0, y0, s=2):
    d.ellipse([x0 - 3 * s, y0 - 3 * s, x0 + 19 * s, y0 + 13 * s], outline=CYAN, width=2)
    d.point((x0 + 2 * s, y0), fill=WHITE)

def scene1(t):
    """split: Earth day sky (left) vs space at noon (right), one sun on the divider."""
    img = BG["navy"].copy()
    img = grad(img, SKY1, SKY2, 0, 0, 90, H)
    d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.rectangle([90, 0, W, H], fill=K)
    stars(d, 92, 70, W, 240, t)
    # drifting clouds + flapping bird (motion from frame 0)
    for k, (cy, sp, s) in enumerate(((150, 9, 1.0), (196, 6, 0.8))):
        cx = (8 + k * 40 + t * sp) % 110 - 20
        cloud(d, cx, cy, s)
    bx = 14 + t * 10; by = 170 + 3 * math.sin(t * 3)
    fl = 2 if int(t * 6) % 2 else -2
    d.line([(bx - 4, by + fl), (bx, by), (bx + 4, by + fl)], fill=K, width=1)
    # satellite gliding across space
    sx = 175 - t * 12; sy = 104 + t * 2
    d.rectangle([sx - 1, sy - 1, sx + 1, sy + 1], fill=SHADE)
    d.rectangle([sx - 6, sy, sx - 2, sy], fill=CYAN); d.rectangle([sx + 2, sy, sx + 6, sy], fill=CYAN)
    hill(d, 0, 90, 232)
    moon_ground(d, 90, W, 236)
    # the same sun sits on the divider, pulsing in at 0.15 s
    k = ease((t - 0.0) / 0.3)
    sun(d, gd, 90, 118, int(10 + 6 * k), t)
    d.line([(90, 66), (90, 100)], fill=WHITE); d.line([(90, 138), (90, 250)], fill=WHITE)
    if t > T_BLUE - 0.1:
        for j, (qx, qy) in enumerate(((22, 96), (56, 84))):
            ph = (t * 1.3 + j * 0.3) % 1
            if ph < 0.75:
                qmark(d, gd, qx, qy - int(ph * 6), YEL if j == 0 else MINT)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_BLACK - 0.1 < t < T_NOON + 0.8 or t > T_BLUE else "neutral"
    draw_john(d, JX + 6, JY + 14, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    helmet(d, JX + 6, JY + 14)
    return img

def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))


MOLS = []
_r = np.random.default_rng(21)
for i in range(30):
    MOLS.append((_r.uniform(8, 172), _r.uniform(78, 252), _r.uniform(0, 6.28), _r.uniform(0.8, 1.6)))

def air_field(d, t, s=3, n=30, cols=(WHITE, MINT)):
    for i, (x, y, a, sp) in enumerate(MOLS[:n]):
        jx = 2 * math.sin(t * 3 * sp + i); jy = 2 * math.cos(t * 2.5 * sp + i * 1.3)
        molecule(d, x + jx, y + jy, s, cols[i % len(cols)], a + t * sp)

def scene2(t):
    t0 = SCENES[1][0]
    za = ease((t - t0) / 1.0)
    if za < 1:
        img = BG["navy"].copy()
        img = grad(img, mix(SKY1, NAVY, za * 0.8), mix(SKY2, TEALBG, za * 0.9), 0, 0, W, H)
        d = ImageDraw.Draw(img)
        z = math.exp(math.log(14) * za)
        # clouds rush outward, molecules grow in from the centre
        for k, (cx, cy) in enumerate(((40, 130), (120, 190), (70, 220))):
            cloud(d, 90 + (cx - 90) * z, 165 + (cy - 165) * z, 1.0 * z)
        if za > 0.35:
            s = max(1, int(2 * (za - 0.35) / 0.65 + 0.5))
            for i, (x, y, a, sp) in enumerate(MOLS):
                px = 90 + (x - 90) * (0.2 + 0.8 * za); py = 165 + (y - 165) * (0.2 + 0.8 * za)
                molecule(d, px, py, s, WHITE if i % 2 else MINT, a)
        if za < 0.3:
            draw_john(d, JX + 6, JY + 14, 2)
        return img, za, "zoom"
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    air_field(d, t)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_AIR else "neutral")
    return img, 1.0, "air"

def beam(d, gd, x0, x1, ymid, t, split=1.0, gap=4, colors=RAINBOW):
    n = len(colors)
    for i, c in enumerate(colors):
        off = (i - (n - 1) / 2) * gap * split
        col = mix(WHITE, c, split)
        wave(d, x0, ymid + off, x1, ymid + off, col, t + i * 0.1, amp=1.5, lam=6 + i * 0.0, w=2)
    if gd is not None:
        gd.rectangle([x0, ymid - 3 * gap, x1, ymid + 3 * gap], fill=(50, 50, 50))

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        sun(d, gd, 26, 160, 14, t)
        reach = ease((t - SCENES[2][0]) / 0.5)
        split = ease((t - T_EVERY + 0.1) / 0.6)
        beam(d, gd, 42, 42 + 136 * reach, 160, t, split, gap=5)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_MIXED else "neutral")
        return img, {"part": "a"}
    if t < S3C:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        sun(d, gd, 14, 160, 10, t)
        # beam passes a small cloud of air molecules; red/orange go straight on, blue sprays everywhere
        beam(d, gd, 26, W, 160, t, 1.0, gap=3, colors=[RED, ORANGE, YEL])
        beam(d, None, 26, 84, 170, t, 1.0, gap=3, colors=[GREEN, CYAN, BLUE])
        for i in range(9):
            molecule(d, 96 + (i % 3) * 14 + 2 * math.sin(t * 3 + i), 150 + (i // 3) * 12 + 2 * math.cos(t * 2 + i), 2,
                     WHITE if i % 2 else MINT, t + i)
        k = ease((t - T_SCAT) / 0.4)
        n = int(4 + 22 * ease((t - T_SCAT) / (T_RED - T_SCAT + 0.3)))
        for j in range(n):
            a = j * 2.399 + 0.3
            ph = ((t - T_SCAT) * 0.9 + j * 0.173) % 1
            r = 6 + 70 * ph
            x = 110 + r * math.cos(a); y = 165 + r * math.sin(a) * 1.1
            if k > 0 and 70 < y < 262:
                d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=BLUE if j % 3 else CYAN)
                gd.rectangle([x - 2, y - 2, x + 2, y + 2], fill=(20, 40, 90))
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_TEN else "neutral")
        return img, {"part": "b"}
    # blue fills the whole sky and lands in your eye
    k = ease((t - S3C) / 1.6)
    img = BG["navy"].copy()
    img = grad(img, mix(NAVY, SKY1, k), mix(NAVY, SKY2, k), 0, 0, W, H)
    d = ImageDraw.Draw(img)
    air_field(d, t, 1, 22, (WHITE,))
    for j in range(16):
        ph = (t * 0.7 + j * 0.0625) % 1
        x0 = 10 + (j * 47) % 160; y0 = 80 + (j * 29) % 60
        pts = [(x0 + (90 - x0) * (q / 4) + (6 if q % 2 else -6), y0 + (196 - y0) * (q / 4)) for q in range(5)]
        seg = int(ph * 4)
        u = ph * 4 - seg
        if seg < 4:
            px = pts[seg][0] + (pts[seg + 1][0] - pts[seg][0]) * u
            py = pts[seg][1] + (pts[seg + 1][1] - pts[seg][1]) * u
            d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=BLUE, outline=K)
    if t > T_EYES - 0.4:
        s = 1.6 + 0.2 * ease((t - T_EYES + 0.4) / 0.3)
        eye(d, 90, 214, s, look=-2)
    hill(d, 0, W, 246)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_BOUNCE else "neutral")
    return img, {"part": "c", "k": k}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S4B:
        # Earth curve + air shell; noon path (short, straight down) vs sunset path (long, along the air)
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        ecx, ecy, er = 90, 420, 200
        d.ellipse([ecx - er - 26, ecy - er - 26, ecx + er + 26, ecy + er + 26], fill=(30, 70, 120))
        d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er], fill=(40, 110, 90), outline=K)
        d.ellipse([ecx - er + 30, ecy - er + 14, ecx - er + 80, ecy - er + 34], fill=GRASS)
        px, py = 90, ecy - er
        d.rectangle([px - 2, py - 7, px + 2, py - 1], fill=YEL, outline=K)   # you
        # noon beam: short trip through the air
        wave(d, px, py - 70, px, py - 8, WHITE, t, amp=1.2, lam=6)
        sun(d, gd, px, py - 80, 8, t)
        # sunset beam: long trip through the air from the far right, blue peels off along the way
        prog = ease((t - T_SUNSET) / 1.6)
        sx0, sy0 = 166, py - 6
        sun(d, gd, sx0, sy0 - 4, 8, t, col=ORANGE)
        L = int((sx0 - 12 - px) * prog)
        if L > 2:
            wave(d, sx0 - 12, sy0, sx0 - 12 - L, sy0, mix(WHITE, ORANGE, ease((t - T_MORE) / 1.5)), t, amp=1.2, lam=6)
        for j in range(10):
            bxj = sx0 - 20 - j * 7
            if sx0 - 12 - L < bxj and t > T_MORE:
                ph = ((t - T_MORE) * 1.2 + j * 0.13) % 1
                d.rectangle([bxj - 1, sy0 - 4 - ph * 30, bxj + 1, sy0 - 2 - ph * 30], fill=BLUE)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_MORE else "neutral")
        return img, {"part": "a", "prog": prog}
    img = BG["navy"].copy()
    img = grad(img, DUSK1, DUSK2, 0, 0, W, 240)
    d = ImageDraw.Draw(img)
    sink = ease((t - S4B) / 2.0)
    sun(d, gd, 70, 222 + 6 * sink, 18, t, col=ORANGE)
    for k, (cy, sp) in enumerate(((150, 5), (176, 3))):
        cloud(d, (20 + k * 70 + t * sp) % 200 - 20, cy, 1.0, CORAL)
    hill(d, 0, W, 236, (40, 24, 60), K)
    img = add_glow(img, glow, 1.2, 4)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile")
    return img, {"part": "b"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = Image.new("RGB", (W, H), K); d = ImageDraw.Draw(img)
    stars(d, 0, 60, W, 260, t, n=40, seed=9)
    if t < S5B:
        sun(d, gd, 60, 150, 16, t)
        # a few air molecules drift away and vanish: no air left
        for i in range(8):
            v = clamp01((t - T_NOAIR + 0.2 - i * 0.05) / 0.9)
            if v < 1:
                x = 120 + (i % 4) * 12 + 40 * v; y = 120 + (i // 4) * 16 - 30 * v
                molecule(d, x, y, 2, mix(WHITE, K, v), i)
        moon_ground(d, 0, W, 244)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_BSKY else "surprised")
        helmet(d, JX + 6, JY + 14)
        return img, 1.0
    # SAVE card ending: the card itself is drawn in overlay_text; art stays below the card
    sun(d, gd, 40, 214, 10, t)
    moon_ground(d, 0, W, 248)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile", arm="thumb" if t >= T_SAVE - 0.05 else None)
    helmet(d, JX + 6, JY + 14)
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
        # hook: clock rolls from 06:00 to 12:00 (noon), sky labels on each half
        u = 1.0 if COVER else ease((t - 0.0) / 0.45)
        mins = int(360 + 360 * u)
        hh, mm = mins // 60, (mins % 60) // 15 * 15
        text_runs(d, FW / 2, 110, [("SKY AT NOON", WHITE)], fit(d, "SKY AT NOON", 1000, 100), 10)
        text_runs(d, FW / 2, 215, [(f"{hh:02d}:{mm:02d}", YEL if u >= 1 else CORAL)], fit(d, "12:00", 1000, 110), 12)
        label(d, FW * 0.25, 1300, "EARTH", WHITE, 50, center=True)
        label(d, FW * 0.75, 1300, "SPACE", WHITE, 50, center=True)
        if (T_BLACK - 0.05 < t < T_WHY - 0.1) and not COVER:
            label(d, FW * 0.75, 400, "BLACK!", CORAL, 60, center=True)
        if t > T_WHY - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_WHY + 0.05) / 0.15)
            label(d, FW / 2, 390, "SO WHY IS", CORAL, int(36 + 20 * k), center=True)
        if t > T_BLUE - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_BLUE + 0.05) / 0.15)
            label(d, FW / 2, 465, "YOURS BLUE?", CYAN, int(40 + 26 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP09", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("BLUE SKY ", CYAN), ("BLACK SPACE", WHITE)], fit(d, "BLUE SKY BLACK SPACE", 1020, 66), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["1 KM", "1 MM", "1 NM"]
            label(d, 36, 400, "SCALE", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            label(d, FW / 2, 395, "AIR MOLECULES", WHITE, 50, center=True)
            if t > T_AIR - 0.05:
                label(d, FW / 2, 465, "AIR!", MINT, 90, center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 390, "SUNLIGHT =", YEL, 60, center=True)
            if t > T_EVERY - 0.1:
                label(d, FW / 2, 470, "EVERY COLOR", MINT, 60, center=True)
        elif p == "b":
            label(d, FW / 2, 390, "BLUE SCATTERS", CYAN, 60, center=True)
            v = ease((t - T_SCAT) / (T_TEN - T_SCAT + 0.2))
            n = 1 + int(round(9 * v))
            label(d, FW / 2, 470, ("~" if n == 10 else "") + f"x{n} VS RED", YEL if n == 10 else WHITE, 60, center=True)
            label(d, 820, 1180, "RED: STRAIGHT", CORAL, 30, center=True)
        else:
            label(d, FW / 2, 390, "BLUE EVERYWHERE", WHITE, 56, center=True)
            if t > T_EYES - 0.3:
                label(d, FW / 2, 470, "-> YOUR EYES", MINT, 52, center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 385, "LIGHT'S TRIP", WHITE, 54, center=True)
            label(d, 300, 940, "NOON: SHORT", YEL, 40, center=True)
            if t > T_SUNSET - 0.1:
                label(d, FW / 2, 465, "SUNSET: WAY LONGER", ORANGE, 46, center=True)
            if t > T_AWAY - 0.2:
                label(d, 760, 1150, "BLUE LOST", CYAN, 34, center=True)
        else:
            label(d, FW / 2, 395, "ONLY RED", CORAL, 70, center=True)
            if t > T_ORANGE - 0.1:
                label(d, FW / 2, 475, "+ ORANGE LEFT", ORANGE, 56, center=True)
    if si == 4:
        if t < S5B:
            if t > T_NOAIR - 0.1:
                label(d, FW / 2, 395, "NO AIR", WHITE, 70, center=True)
            if t > T_BSKY - 0.1:
                label(d, FW / 2, 475, "= BLACK SKY", YEL, 64, center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "SKY CARD", ["BLUE: AIR SCATTERS IT", "RED SUNSET: LONG PATH", "SPACE: NO AIR = BLACK"], SILK)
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
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 4.8))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.03)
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
