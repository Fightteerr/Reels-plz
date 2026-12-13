import math, subprocess, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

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
DUR = 31.4
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Lightning can heat the air to 50,000 degrees Fahrenheit.", {"Lightning", "50,000"}),
    ("N2-1", 3.45, "And it gets that hot in a few millionths of a second.", {"millionths"}),
    ("N2-2", 5.85, "Zoom into the bolt.", {"Zoom"}),
    ("N3-1", 7.25, "A massive electric current rips through a thin channel of air and superheats it.", {"current", "channel", "superheats"}),
    ("N3-2", 11.15, "That air expands so violently, it blasts outward as a shock wave.", {"expands", "shock", "wave."}),
    ("N3-3", 14.75, "And that shock wave is the thunder you hear.", {"thunder"}),
    ("N4-1", 17.10, "The surface of the Sun? About 10,000 degrees.", {"Sun?", "10,000"}),
    ("N4-2", 19.75, "Lightning is about five times hotter.", {"five", "hotter."}),
    ("N5-1", 22.20, "Pro tip: count the seconds from flash to boom, then divide by five.", {"count", "seconds", "divide", "five."}),
    ("N5-2", 26.20, "That's roughly how many miles away it hit.", {"miles"}),
    ("N5-3", 28.35, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"50,000": 13, "10,000": 11}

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

T_STRIKE = 0.15
T_50K = word_time("N1-1", "50,000")
T_MILL = word_time("N2-1", "millionths")
T_ZOOM = word_time("N2-2", "Zoom")
T_CURR = word_time("N3-1", "current")
T_CHAN = word_time("N3-1", "channel")
T_SUPER = word_time("N3-1", "superheats")
T_EXP = word_time("N3-2", "expands")
T_SHOCK = word_time("N3-2", "shock")
T_THUN = word_time("N3-3", "thunder")
T_SUN = word_time("N4-1", "Sun?")
T_10K = word_time("N4-1", "10,000")
T_FIVE = word_time("N4-2", "five")
T_COUNT = word_time("N5-1", "count")
T_FLASH = word_time("N5-1", "flash")
T_BOOM = word_time("N5-1", "boom,")
T_DIV = word_time("N5-1", "divide")
T_MILES = word_time("N5-2", "miles")
T_SAVE = word_time("N5-3", "Save")

SCENES = [(0.0, 3.4), (3.4, 7.1), (7.1, 16.9), (16.9, 22.0), (22.0, DUR)]
S3B, S3C = 11.05, 14.65
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (low-res art) ----------------
CLOUD = (58, 50, 92); CLOUDL = (84, 76, 124); CLOUDD = (36, 30, 62)
HILL = (16, 40, 46); HILLL = (24, 58, 62)
HOUSE = (70, 60, 110)
BOLTC = (255, 250, 210)
ORANGE = (255, 160, 60)
WOODD = (86, 52, 30)
BG["storm"] = make_bg((18, 14, 40))

def bolt_path(x0, y0, x1, y1, seed, n=12, jit=9):
    rng = np.random.default_rng(seed)
    pts = [(x0, y0)]
    for i in range(1, n):
        u = i / n
        pts.append((x0 + (x1 - x0) * u + rng.uniform(-jit, jit), y0 + (y1 - y0) * u + rng.uniform(-2, 2)))
    pts.append((x1, y1))
    return pts

def draw_bolt(d, gd, pts, w=2, branches=True, seed=0):
    d.line(pts, fill=BOLTC, width=w); gd.line(pts, fill=(220, 230, 255), width=w + 4)
    d.line(pts, fill=WHITE, width=max(1, w - 1))
    if branches:
        rng = np.random.default_rng(seed + 50)
        for k in (3, 6, 9):
            if k < len(pts) - 1:
                bx, by = pts[k]
                bp = bolt_path(bx, by, bx + rng.choice([-1, 1]) * rng.uniform(14, 26), by + rng.uniform(16, 30), seed + k, 4, 4)
                d.line(bp, fill=BOLTC, width=1); gd.line(bp, fill=(160, 170, 220), width=3)

def cloud(d, x, y, s=1.0):
    for (dx, dy, r, c) in ((-24, 6, 14, CLOUDD), (22, 6, 14, CLOUDD), (-10, 0, 16, CLOUD), (12, -2, 17, CLOUD), (0, -8, 14, CLOUDL), (-30, 10, 10, CLOUD), (32, 10, 10, CLOUD)):
        d.ellipse([x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s], fill=c)

def ground(d, y=226):
    d.rectangle([0, y, W, H], fill=HILL)
    d.polygon([(0, y), (40, y - 8), (90, y - 2), (140, y - 10), (180, y - 4), (180, y + 4), (0, y + 4)], fill=HILLL)
    # tiny house + tree
    d.rectangle([24, y - 16, 44, y - 4], fill=HOUSE, outline=K)
    d.polygon([(21, y - 16), (34, y - 26), (47, y - 16)], fill=CORAL, outline=K)
    d.rectangle([32, y - 11, 36, y - 4], fill=YEL)
    d.rectangle([150, y - 20, 152, y - 8], fill=WOODD)
    d.ellipse([143, y - 32, 159, y - 16], fill=(20, 90, 70), outline=K)

def strokes_on(t, times, life=0.55):
    for c in times:
        if 0 <= t - c < life:
            return t - c, c
    return None, None

def scene1(t):
    img = BG["storm"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    dt, c = strokes_on(t, [T_STRIKE, 1.55, 2.6])
    flash = 0.0
    if dt is not None:
        flash = max(0.0, 1 - dt / 0.25) * (0.7 if int(dt * 20) % 2 == 0 else 0.4)
    if flash > 0:
        a = np.asarray(img, np.float32); a = a + (np.array((150, 150, 210)) - a) * flash * 0.5
        img = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(img)
    ground(d)
    cloud(d, 60, 102); cloud(d, 128, 98, 1.1)
    if dt is not None:
        draw_bolt(d, gd, bolt_path(96, 104, 102, 222, int(c * 10) + 3), 2, True, int(c * 10))
        gd.ellipse([84, 212, 120, 232], fill=(200, 200, 255))
        for k in range(6):  # ground sparks
            a_ = k * math.pi / 5 + math.pi
            r = 4 + dt * 40
            d.rectangle([102 + math.cos(a_) * r, 222 + math.sin(a_) * r * 0.5, 103 + math.cos(a_) * r, 223 + math.sin(a_) * r * 0.5], fill=YEL)
    # rain
    rng = np.random.default_rng(3)
    for i in range(50):
        x = rng.uniform(0, W); y0 = rng.uniform(0, H)
        y = 100 + (y0 + t * 260) % 140
        d.line([(x - (y - 100) * 0.05, y), (x - (y - 100) * 0.05 - 1, y + 4)], fill=(80, 100, 160))
    img = add_glow(img, glow, 1.4, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_STRIKE + 0.1 else "neutral")
    return img

def scene2(t):
    img = BG["storm"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    za = ease((t - T_ZOOM + 0.1) / 1.1)
    z = math.exp(math.log(30) * za)
    fx, fy = 98, 165
    def cam(p):
        return ((p[0] - fx) * z + 90, (p[1] - fy) * z + 165)
    cloud(d, *cam((60, 102)), s=z) if z < 4 else None
    if z < 4:
        cloud(d, *cam((128, 98)), s=1.1 * z)
        gy = cam((0, 226))[1]
        if gy < H:
            ground(d, int(gy))
    pts = [cam(p) for p in bolt_path(96, 104, 102, 222, 1, 12, 9)]
    w = max(2, int(2 * z))
    if za < 0.85:
        # frozen bolt; flicker stops = "time frozen"
        d.line(pts, fill=BOLTC, width=w); gd.line(pts, fill=(220, 230, 255), width=w + 6)
        d.line(pts, fill=WHITE, width=max(1, w - 2))
        # stopwatch icon (left)
        if t < T_ZOOM - 0.1:
            cx, cy = 40, 150
            d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=WHITE, outline=K, width=2)
            d.rectangle([cx - 3, cy - 22, cx + 3, cy - 17], fill=K)
            ang = (t - 3.4) * 40
            d.line([(cx, cy), (cx + 12 * math.sin(ang), cy - 12 * math.cos(ang))], fill=CORAL, width=2)
            d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=K)
    else:
        img2 = BG["purple"].copy(); d2 = ImageDraw.Draw(img2)
        channel(d2, gd, t, 1.0)
        img = img2
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    if za < 0.3:
        draw_john(d, JX + 6, JY + 10, 2, face="neutral", arm="point")
    return img, z, za

def channel(d, gd, t, heat):
    # vertical plasma channel in the middle
    x0, x1 = 80, 100
    d.rectangle([x0, 66, x1, 250], fill=mix(CYAN, WHITE, 0.4 * heat))
    d.rectangle([x0 + 5, 66, x1 - 5, 250], fill=mix(YEL, WHITE, 0.5 + 0.5 * heat))
    gd.rectangle([x0 - 6, 66, x1 + 6, 250], fill=(200, 200, 255))
    # electrons racing down
    for k in range(10):
        y = 66 + ((t * 260 + k * 19) % 184)
        x = 84 + (k * 7) % 12
        d.rectangle([x, y, x + 2, y + 3], fill=CORAL if k % 2 else ORANGE)

def molecule(d, gd, x, y, col, hot=0.0):
    d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col, outline=K)
    d.ellipse([x + 1, y - 2, x + 7, y + 4], fill=col, outline=K)
    if hot > 0.3:
        gd.ellipse([x - 5, y - 5, x + 9, y + 7], fill=mix((0, 0, 0), col, 0.6))

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    st = {}
    rng = np.random.default_rng(11)
    mols = [(rng.uniform(8, 170), rng.uniform(80, 236)) for _ in range(34)]
    mols = [(x, y) for (x, y) in mols if not (72 < x < 108)]
    if t < S3B:
        img = BG["purple"].copy(); d = ImageDraw.Draw(img)
        heat = ease((t - T_SUPER) / 1.0)
        on = t > T_CURR - 0.2
        if on:
            channel(d, gd, t, heat)
        else:
            d.rectangle([80, 66, 100, 250], outline=(80, 80, 130))
        jit = 1 + 5 * heat
        for i, (x, y) in enumerate(mols):
            col = mix(CYAN, mix(CORAL, WHITE, 0.3), heat if abs(x - 90) < 60 else heat * 0.6)
            molecule(d, gd, x + jit * math.sin(t * 31 + i), y + jit * math.cos(t * 27 + i * 2), col, heat)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        # heat gauge (left)
        gx = 10
        d.rectangle([gx, 120, gx + 8, 220], fill=K, outline=WHITE)
        hh = int(96 * (0.1 + 0.9 * heat))
        d.rectangle([gx + 2, 218 - hh, gx + 6, 218], fill=CORAL if heat > 0.5 else ORANGE)
        d.ellipse([gx - 3, 216, gx + 11, 230], fill=CORAL, outline=K)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if heat > 0.5 else "neutral")
        st["part"] = "a"; st["heat"] = heat
        return img, st
    if t < S3C:
        img = BG["purple"].copy(); d = ImageDraw.Draw(img)
        e = clamp01((t - T_EXP + 0.2) / 2.6)
        channel(d, gd, t, 1.0)
        # shock rings
        if t > T_EXP - 0.2:
            for k in range(3):
                ph = ((t - T_EXP) * 0.9 + k / 3) % 1
                r = 14 + ph * 110
                col = mix(WHITE, PURPLE, ph)
                d.ellipse([90 - r, 158 - r * 0.9, 90 + r, 158 + r * 0.9], outline=col, width=2)
                gd.ellipse([90 - r, 158 - r * 0.9, 90 + r, 158 + r * 0.9], outline=mix((0, 0, 0), WHITE, 0.5 * (1 - ph)), width=3)
        for i, (x, y) in enumerate(mols):
            dx, dy = x - 90, y - 158
            n = math.hypot(dx, dy) + 1e-3
            push = 60 * ease(e) * (1.2 - min(1, n / 120))
            molecule(d, gd, x + dx / n * push, y + dy / n * push, mix(CORAL, WHITE, 0.3), 1)
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised")
        st["part"] = "b"
        return img, st
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    # sound arcs from left hit big John
    for k in range(4):
        ph = ((t - S3C) * 0.8 + k / 4) % 1
        x = -10 + ph * 110
        d.arc([x - 30, 110, x + 30, 210], -60, 60, fill=mix(YEL, TEALBG, ph * 0.7), width=3)
        gd.arc([x - 30, 110, x + 30, 210], -60, 60, fill=(120, 110, 20), width=5)
    hit = t > T_THUN - 0.1
    sh = [2, -2, 1, -1][int(t * 24) % 4] if hit and t - T_THUN < 0.6 else 0
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, 94 + sh, 124, 4, face="surprised" if hit else "neutral")
    st["part"] = "c"
    return img, st

def thermo(d, gd, cx, base, blocks, block_h, col, grow):
    n_full = blocks * grow
    for i in range(blocks):
        f = clamp01(n_full - i)
        if f <= 0:
            break
        y1 = base - i * block_h; y0 = min(y1, y1 - int(block_h * f) + 1)
        d.rectangle([cx - 12, y0, cx + 12, y1], fill=col, outline=K)
        gd.rectangle([cx - 14, y0 - 2, cx + 14, y1 + 2], fill=mix((0, 0, 0), col, 0.4))

def sun(d, gd, cx, cy, r, t):
    gd.ellipse([cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8], fill=(160, 120, 20))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ORANGE, outline=K)
    d.ellipse([cx - r + 3, cy - r + 3, cx + r - 6, cy + r - 6], fill=YEL)
    for k in range(8):
        a = k * math.pi / 4 + t * 0.6
        d.rectangle([cx + math.cos(a) * (r + 5) - 1, cy + math.sin(a) * (r + 5) - 1, cx + math.cos(a) * (r + 5) + 1, cy + math.sin(a) * (r + 5) + 1], fill=YEL)

def scene4(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.line([(90, 70), (90, 240)], fill=MINT); gd.line([(90, 70), (90, 240)], fill=MINT)
    BH = 16
    sun(d, gd, 45, 118, 18, t)
    thermo(d, gd, 45, 236, 1, BH, YEL, ease((t - T_10K + 0.1) / 0.5))
    if int(t * 8) % 5 or t > T_FIVE:
        draw_bolt(d, gd, bolt_path(132, 94, 138, 146, 7, 6, 6), 2, False)
    thermo(d, gd, 135, 236, 5, BH, CORAL, 5 * ease((t - T_FIVE + 0.2) / 1.2) / 5 if t > T_FIVE - 0.2 else 0)
    # ghost outline of 5 sun-blocks on the right before it grows
    if T_10K < t < T_FIVE:
        for i in range(5):
            y1 = 236 - i * BH
            d.rectangle([123, y1 - BH + 1, 147, y1], outline=(60, 70, 110))
    img = add_glow(img, glow, 1.0, 3)
    return img

def scene5(t):
    img = BG["storm"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.rectangle([0, 206, W, H], fill=HILL)
    d.polygon([(0, 206), (50, 198), (100, 204), (180, 196), (180, 210), (0, 210)], fill=HILLL)
    cloud(d, 34, 110, 0.7)
    if 0 <= t - T_FLASH < 0.45:
        draw_bolt(d, gd, bolt_path(32, 116, 36, 200, 21, 8, 5), 1, False)
        gd.ellipse([0, 90, 70, 210], fill=(120, 120, 180))
    # sound arcs travelling toward John after flash, arriving at "boom"
    if T_FLASH < t < T_BOOM + 0.6:
        u = clamp01((t - T_FLASH) / max(0.3, T_BOOM - T_FLASH))
        for k in range(2):
            x = 36 + (u - k * 0.12) * 64
            if x > 36:
                d.arc([x - 16, 140, x + 16, 200], -55, 55, fill=YEL, width=2)
    jx, jy = 96, 118
    thumbs = t >= T_SAVE
    face = "surprised" if T_BOOM - 0.05 < t < T_BOOM + 0.5 else "smile"
    draw_john(d, jx, jy, 4, face=face, arm="thumb" if thumbs else None)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    if thumbs:
        bx, by2 = 152, 110
        d.polygon([(bx, by2), (bx + 14, by2), (bx + 14, by2 + 20), (bx + 7, by2 + 14), (bx, by2 + 20)], fill=YEL, outline=K)
    z = 1.06 - 0.06 * ease((t - 22.0) / 5)
    return img, z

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
    if si == 0:
        text_runs(d, FW / 2, 110, [("LIGHTNING HEATS", WHITE)], fit(d, "LIGHTNING HEATS", 980, 92), 10)
        text_runs(d, FW / 2, 215, [("AIR THIS HOT", YEL)], fit(d, "AIR THIS HOT", 1000, 110), 12)
        u = ease((t - 0.05) / 1.7)
        n = int(round(50000 * u / 100.0)) * 100
        label(d, FW / 2, 368, "TEMP", MINT, 36, center=True)
        label(d, FW / 2, 412, f"{n:,}°F" if u < 1 else "~50,000°F", YEL if u >= 1 else WHITE, 84, center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP04", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("LIGHTNING ", WHITE), ("VS THE SUN", YEL)], fit(d, "LIGHTNING VS THE SUN", 1020, 58), 8)
    if si == 1:
        za = extra["za"]
        if t < T_ZOOM - 0.2:
            if t > T_MILL - 0.3:
                label(d, FW / 2, 400, "0 -> 50,000°F IN", WHITE, 46, center=True)
                label(d, FW / 2, 470, "A FEW MILLIONTHS", YEL, 56, center=True)
                label(d, FW / 2, 540, "OF A SECOND", YEL, 56, center=True)
        else:
            vals = ["1 KM", "100 M", "10 M", "1 M"]
            val = vals[min(3, int(za * 3.999))]
            label(d, 36, 420, "VIEW", MINT, 34)
            label(d, 36, 462, val, WHITE if za < 1 else YEL, 56)
            if za > 0.9:
                label(d, FW / 2, 1300, "INSIDE THE BOLT", YEL, 54, center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            if t > T_CURR - 0.1:
                label(d, FW / 2, 400, "ELECTRIC CURRENT", ORANGE, 50, center=True)
            if t > T_SUPER - 0.1:
                label(d, FW / 2, 470, "AIR SUPERHEATED", CORAL, 46, center=True)
                label(d, 20, 1390 - 40, "HOT!", CORAL, 30)
        elif p == "b":
            if t > T_EXP - 0.1:
                label(d, FW / 2, 400, "AIR EXPLODES OUT", WHITE, 50, center=True)
            if t > T_SHOCK - 0.1:
                label(d, FW / 2, 470, "= SHOCK WAVE", YEL, 56, center=True)
        else:
            if t > T_THUN - 0.1:
                label(d, FW / 2, 400, "BOOM!", YEL, 110, center=True)
                label(d, FW / 2, 530, "= THUNDER", WHITE, 56, center=True)
    if si == 3:
        label(d, FW * 0.25, 400, "SUN SURFACE", YEL, 44, center=True)
        label(d, FW * 0.75, 400, "LIGHTNING", CORAL, 44, center=True)
        if t > T_10K - 0.1:
            label(d, FW * 0.25, 1160, "~10,000°F", YEL, 46, center=True)
        if t > T_FIVE + 0.6:
            label(d, FW * 0.75, 470, "~50,000°F", CORAL, 46, center=True)
        if t > T_FIVE - 0.1:
            k = min(1.0, (t - T_FIVE + 0.1) / 0.2)
            label(d, FW / 2, 640, "x5", WHITE, int(60 + 60 * k), center=True)
    if si == 4:
        if t > T_COUNT - 0.1 and t < T_SAVE - 0.1:
            if t < T_DIV - 0.1:
                u = clamp01((t - T_FLASH) / max(0.3, T_BOOM - T_FLASH))
                n = int(u * 5) if t > T_FLASH else 0
                label(d, FW / 2, 400, "FLASH ... BOOM", WHITE, 52, center=True)
                label(d, FW / 2, 475, f"{min(n, 5)} SEC", YEL, 72, center=True)
            else:
                label(d, FW / 2, 400, "SECONDS ÷ 5", YEL, 64, center=True)
                label(d, FW / 2, 485, "= MILES AWAY", WHITE, 56, center=True)
                if t > T_MILES - 0.1:
                    label(d, FW / 2, 575, "(5 SEC ~ 1 MILE)", MINT, 40, center=True)
        if t >= T_SAVE - 0.1:
            label(d, FW / 2, 400, "SECONDS ÷ 5", YEL, 64, center=True)
            label(d, FW / 2, 485, "= MILES AWAY", WHITE, 56, center=True)
            label(d, FW / 2, 575, "SAVE FOR STORM SEASON", MINT, 38, center=True)
    # ---- word-synced subtitles ----
    ch = None
    for c in CHUNKS:
        if c[0][0] - 0.02 <= t < c[-1][1] + 0.35:
            ch = c
    if ch is not None:
        nxt = [c for c in CHUNKS if c[0][0] > ch[0][0]]
        if nxt and t >= nxt[0][0][0] - 0.02:
            ch = None
    if ch is not None and not os.environ.get("COVER"):
        f = font(POP, 74)
        runs = []
        for (w0, w1, w, kw, li) in ch:
            runs.append((w + " ", (YEL if kw else WHITE) if t >= w0 - 0.02 else None))
        widths = [d.textlength(r[0], font=f) for r in runs]
        x = FW / 2 - (sum(widths) - d.textlength(" ", font=f)) / 2
        y = 1400 if si != 3 else 1460
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        dt, _ = strokes_on(t, [T_STRIKE, 1.55, 2.6], 0.2)
        sh = ([2, -2, 1, -1][int(dt * 30) % 4], 0) if dt is not None else (0, 0)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 3.4), shake=sh)
    elif si == 1:
        img, z, za = scene2(t); extra.update(z=z, za=za); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.04)
    elif si == 3:
        img = scene4(t); fr = upscale_crop(img)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    for (s0, _) in SCENES[1:] + [(S3B, 0), (S3C, 0)]:
        if 0 <= t - s0 < 0.1:
            k = 1 - (t - s0) / 0.1
            a = (a * (1 - 0.6 * k) + 255 * 0.6 * k).astype(np.uint8)
    fr = Image.fromarray(a)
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
