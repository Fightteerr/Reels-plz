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
DUR = 34.5
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.25, "This honey is thousands of years old, and it never spoiled.", {"thousands", "spoiled."}),
    ("N2-1", 3.55, "Pots of it turned up in ancient Egyptian tombs.", {"Egyptian", "tombs."}),
    ("N2-2", 6.05, "So what's the secret? Zoom in.", {"secret?"}),
    ("N3-1", 8.10, "Nectar is mostly water. Bees fan it with their wings until only about 17% is left.", {"water.", "fan", "17%"}),
    ("N3-2", 13.35, "When a microbe lands in honey, the sugar pulls the water right out of it.", {"microbe", "sugar", "water"}),
    ("N3-3", 16.65, "Bees also add an enzyme that makes hydrogen peroxide, and honey is acidic. Almost nothing can grow.", {"enzyme", "hydrogen", "peroxide,", "acidic.", "nothing"}),
    ("N4-1", 22.50, "Open milk lasts about a week in the fridge.", {"week"}),
    ("N4-2", 24.85, "Sealed honey? Thousands of years.", {"Thousands", "years."}),
    ("N5-1", 27.50, "One catch: keep the lid on. Add water, and honey can ferment.", {"lid", "water,", "ferment."}),
    ("N5-2", 31.00, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"17%": 16}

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

T_POP = 0.15
T_SECRET = word_time("N2-2", "secret?")
T_FAN = word_time("N3-1", "fan")
T_17 = word_time("N3-1", "17%")
T_MIC = word_time("N3-2", "microbe")
T_PULL = word_time("N3-2", "pulls")
T_ENZ = word_time("N3-3", "enzyme")
T_H2O2 = word_time("N3-3", "hydrogen")
T_ACID = word_time("N3-3", "acidic.")
T_NOTH = word_time("N3-3", "nothing")
T_WEEK = word_time("N4-1", "week")
T_THOU = word_time("N4-2", "Thousands")
T_LID = word_time("N5-1", "lid")
T_WATER = word_time("N5-1", "water,")
T_FERM = word_time("N5-1", "ferment.")
T_SAVE = word_time("N5-2", "Save")

SCENES = [(0.0, 3.4), (3.4, 7.9), (7.9, 22.3), (22.3, 27.3), (27.3, DUR)]
S3B, S3C = 13.2, 16.55
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (low-res art) ----------------
CLAY = (176, 98, 52); CLAYD = (120, 60, 34); CLAYL = (214, 140, 80)
HONEY = (255, 176, 36); HONEYL = (255, 214, 110); HONEYD = (196, 112, 10)
SAND = (96, 70, 44); SANDD = (64, 46, 30)
BG["honey"] = make_bg((40, 26, 8))

def hexagon(d, cx, cy, r, fill=None, outline=None, width=1):
    pts = [(cx + r * math.cos(math.pi / 3 * k), cy + r * math.sin(math.pi / 3 * k)) for k in range(6)]
    d.polygon(pts, fill=fill, outline=outline, width=width)
    return pts

def draw_jar(d, gd, tf, lid=0.0, drip=0.0):
    """clay amphora. tf maps local (dx,dy) (origin = base center) -> screen."""
    def R(x0, y0, x1, y1):
        a = tf((x0, y0)); b = tf((x1, y1)); return [a[0], a[1], b[0], b[1]]
    d.ellipse(R(-28, -52, 28, 0), fill=CLAY, outline=K)
    d.rectangle(R(-14, -62, 14, -46), fill=CLAY, outline=K)
    d.rectangle(R(-13, -50, 13, -45), fill=CLAY)
    d.rectangle(R(-17, -66, 17, -60), fill=CLAYD, outline=K)
    d.rectangle(R(-26, -30, 26, -27), fill=CLAYD)
    for k in range(-3, 4):
        d.rectangle(R(k * 7 - 1, -24, k * 7 + 1, -22), fill=YEL)
    d.rectangle(R(-20, -44, -16, -34), fill=CLAYL)
    # honey mouth
    d.rectangle(R(-13, -66, 13, -62), fill=HONEY if lid > 0 else CLAYD)
    if lid > 0:
        gd.ellipse(R(-24, -80, 24, -56), fill=mix((0, 0, 0), HONEY, 0.8 * min(1, lid * 2)))
    if drip > 0:
        L = 30 * drip
        d.rectangle(R(10, -62, 14, -62 + L), fill=HONEY)
        d.rectangle(R(9, -62 + L, 15, -58 + L), fill=HONEY)
        gd.rectangle(R(10, -62, 14, -58 + L), fill=mix((0, 0, 0), HONEY, 0.6))
    # lid flies up and tilts
    lx, ly = 26 * lid, -22 * lid
    d.rectangle(R(-19 + lx, -72 + ly, 19 + lx, -66 + ly), fill=CLAYD, outline=K)
    d.rectangle(R(-5 + lx, -77 + ly, 5 + lx, -72 + ly), fill=CLAY, outline=K)

def glass_jar(d, gd, cx, by, w=40, h=50, fill=HONEY, lid=True, lid_up=0, level=0.85, glow=0.7):
    x0, x1 = cx - w // 2, cx + w // 2
    d.rounded_rectangle([x0, by - h, x1, by], radius=6, fill=(30, 40, 70), outline=WHITE)
    top = by - h * level
    d.rounded_rectangle([x0 + 2, top, x1 - 2, by - 2], radius=5, fill=fill)
    d.rectangle([x0 + 5, top + 4, x0 + 7, by - 10], fill=mix(fill, WHITE, 0.5))
    gd.rounded_rectangle([x0, top, x1, by], radius=6, fill=mix((0, 0, 0), fill, glow))
    if lid:
        d.rectangle([x0 - 2, by - h - 7 - lid_up, x1 + 2, by - h - lid_up], fill=CORAL, outline=K)
    return top

def scene1(t):
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    # tomb wall bricks
    for row in range(0, 12):
        y = 96 + row * 12
        off = 0 if row % 2 == 0 else 10
        for x in range(-10 + off, W, 20):
            d.rectangle([x, y, x + 18, y + 10], outline=(34, 24, 62))
    d.rectangle([0, 238, W, H], fill=(30, 20, 50)); d.line([(0, 238), (W, 238)], fill=(60, 44, 96))
    lid = ease((t - T_POP) / 0.35)
    shake = 0
    if T_POP <= t < T_POP + 0.25:
        shake = [1, -1, 1, 0][int((t - T_POP) * 16) % 4]
    burst = clamp01(1 - abs(t - 0.45) / 0.7)
    cx, by = 90 + shake, 232
    if burst > 0:
        for k in range(14):
            a = k * math.pi / 7 + 0.1
            for r in range(30, 30 + int(40 * burst), 3):
                x = int(cx + math.cos(a) * r); y = int(by - 70 + math.sin(a) * r * 0.8)
                d.rectangle([x, y, x + 1, y + 1], fill=YEL); gd.rectangle([x, y, x + 1, y + 1], fill=YEL)
    s = 1.35
    draw_jar(d, gd, lambda p: (round(cx + p[0] * s), round(by + p[1] * s)), lid=lid, drip=ease((t - 0.8) / 2.0))
    # sparkles
    for k in range(5):
        ph = (t * 1.3 + k * 0.21) % 1
        x = cx - 30 + k * 15; y = by - 110 - ph * 30
        if lid > 0.5:
            d.point((x, y), fill=WHITE); gd.rectangle([x - 1, y - 1, x + 1, y + 1], fill=YEL)
    img = add_glow(img, glow, 1.3, 4)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_POP + 0.2 else "neutral")
    return img

def scene2(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    za = ease((t - T_SECRET + 0.15) / 1.3)
    z = math.exp(math.log(1.0 + 0.12 * ease((t - 3.4) / 3)) * (1 - za) + math.log(26) * za)
    fx = 90; fy = 150 + (206 - 150) * ease(za * 4)
    def cam(p):
        return (round((p[0] - fx) * z + 90), round((p[1] - fy) * z + 150 + (0 if za < 1 else 0)))
    def P(pts):
        return [cam(p) for p in pts]
    # moon + dunes
    d.ellipse(P([(130, 80), (146, 96)]), fill=(230, 230, 200)); gd.ellipse(P([(126, 76), (150, 100)]), fill=(60, 60, 40))
    d.polygon(P([(-200, 250), (40, 236), (200, 244), (400, 250), (400, 600), (-200, 600)]), fill=SANDD)
    # pyramid
    d.polygon(P([(14, 250), (166, 250), (90, 118)]), fill=SAND, outline=K)
    d.polygon(P([(90, 118), (166, 250), (120, 250)]), fill=SANDD)
    for yy in range(130, 250, 10):
        a = cam((90 - (yy - 118) * 0.576, yy)); b = cam((90 + (yy - 118) * 0.576, yy))
        d.line([a, b], fill=(80, 58, 36))
    # cutaway chamber
    d.rectangle(P([(68, 188), (112, 240)]), fill=(20, 14, 30), outline=YEL)
    gd.rectangle(P([(68, 188), (112, 240)]), outline=YEL)
    s = 0.45
    draw_jar(d, gd, lambda p: cam((90 + p[0] * s, 235 + p[1] * s)), lid=1.0, drip=0.6)
    gd.ellipse(P([(78, 194), (102, 214)]), fill=(90, 60, 0))
    # once fully zoomed, the honey fills the view: add bubbles
    if za > 0.8:
        d.rectangle([0, 0, W, H], fill=mix(HONEYD, HONEY, 0.3 + 0.2 * math.sin(t * 3)))
        for k in range(10):
            ph = (t * 0.6 + k * 0.137) % 1
            x = (k * 37) % W; y = H - ph * H
            d.ellipse([x, y, x + 4, y + 4], outline=HONEYL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    if za < 0.3:
        draw_john(d, JX + 6, JY + 10, 2, face="neutral", arm="point")
    return img, z, za

def bee(d, x, y, t):
    up = int(t * 30) % 2 == 0
    if up:
        d.ellipse([x - 6, y - 12, x + 1, y - 3], fill=(220, 240, 255), outline=K)
        d.ellipse([x + 1, y - 12, x + 8, y - 3], fill=(220, 240, 255), outline=K)
    else:
        d.ellipse([x - 9, y - 6, x - 1, y], fill=(220, 240, 255), outline=K)
        d.ellipse([x + 3, y - 6, x + 11, y], fill=(220, 240, 255), outline=K)
    d.ellipse([x - 9, y - 4, x + 11, y + 8], fill=YEL, outline=K)
    for sx in (-3, 3):
        d.rectangle([x + sx, y - 3, x + sx + 2, y + 7], fill=K)
    d.rectangle([x + 7, y, x + 8, y + 1], fill=K)

def microbe(d, cx, cy, s, t, dead=0.0):
    col = mix((120, 220, 90), (110, 110, 120), dead)
    r = 14 * s
    for k in range(10):
        a = k * math.pi / 5 + t * 2
        x0 = cx + math.cos(a) * r; y0 = cy + math.sin(a) * r
        x1 = cx + math.cos(a) * (r + 4 * s); y1 = cy + math.sin(a) * (r + 4 * s)
        d.line([(x0, y0), (x1, y1)], fill=col)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=K)
    if dead > 0.7:
        for ex in (-5, 3):
            d.line([(cx + ex * s, cy - 3 * s), (cx + (ex + 3) * s, cy)], fill=K)
            d.line([(cx + ex * s, cy), (cx + (ex + 3) * s, cy - 3 * s)], fill=K)
    else:
        d.rectangle([cx - 5 * s, cy - 3 * s, cx - 3 * s, cy], fill=K)
        d.rectangle([cx + 3 * s, cy - 3 * s, cx + 5 * s, cy], fill=K)
    d.line([(cx - 3 * s, cy + 5 * s), (cx + 3 * s, cy + 5 * s)], fill=K)

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    st = {}
    if t < S3B:
        # --- honeycomb cell drying ---
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        for (hx, hy) in ((50, 120), (130, 120), (50, 222), (130, 222), (10, 171), (170, 171)):
            hexagon(d, hx, hy, 30, fill=(20, 50, 60), outline=(150, 120, 30), width=2)
        p = ease((t - T_FAN) / (T_17 + 0.4 - T_FAN))
        st["water"] = 80 - (80 - 17) * p
        cx, cy, r = 90, 171, 46
        mask = Image.new("L", (W, H), 0); hexagon(ImageDraw.Draw(mask), cx, cy, r - 2, fill=255)
        liq = Image.new("RGB", (W, H), (0, 0, 0)); ld = ImageDraw.Draw(liq)
        col = mix((120, 200, 230), HONEY, p)
        lvl = cy + r * (-0.75 + 0.5 * p)
        ld.rectangle([0, lvl, W, H], fill=col)
        ld.rectangle([0, lvl, W, lvl + 1], fill=mix(col, WHITE, 0.5))
        inner = Image.new("RGB", (W, H), (14, 30, 40))
        inner.paste(liq, (0, 0), Image.fromarray((np.asarray(liq).sum(2) > 0).astype(np.uint8) * 255))
        img.paste(inner, (0, 0), mask)
        d = ImageDraw.Draw(img)
        hexagon(d, cx, cy, r, outline=YEL, width=3)
        gd.polygon([(cx + r * math.cos(math.pi / 3 * k), cy + r * math.sin(math.pi / 3 * k)) for k in range(6)], outline=YEL, width=3)
        # evaporating water drops
        if T_FAN - 0.2 < t < T_17 + 0.6:
            rng = np.random.default_rng(5)
            for i in range(10):
                ph = (t * 0.9 + rng.random()) % 1
                x = 60 + rng.integers(0, 60) + int(4 * math.sin(t * 6 + i)); y = lvl - ph * 70
                d.polygon([(x, y - 3), (x - 2, y + 1), (x + 2, y + 1)], fill=CYAN)
                gd.rectangle([x - 2, y - 2, x + 2, y + 2], fill=CYAN)
        for i, bx in enumerate((62, 118)):
            bee(d, bx, 98 + int(3 * math.sin(t * 8 + i * 2)), t if t > T_FAN - 0.3 else 0)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile" if p > 0.95 else "neutral")
        st["part"] = "a"
        return img, st
    if t < S3C:
        # --- microbe dehydrated by sugar ---
        img = BG["honey"].copy(); d = ImageDraw.Draw(img)
        for i in range(18):
            hx = 15 + (i * 53) % 160; hy = 90 + ((i * 37) % 150)
            hy += int(2 * math.sin(t * 2 + i))
            if abs(hx - 90) < 26 and abs(hy - 165) < 26:
                continue
            hexagon(d, hx, hy, 7, outline=YEL, width=1); gd.ellipse([hx - 6, hy - 6, hx + 6, hy + 6], fill=(70, 50, 0))
        land = ease((t - T_MIC + 0.3) / 0.6)
        cy = 60 + (165 - 60) * land
        pull = ease((t - T_PULL) / 1.6)
        if t > T_PULL:
            rng = np.random.default_rng(9)
            for i in range(14):
                a = rng.random() * 2 * math.pi
                ph = ((t - T_PULL) * 1.1 + rng.random()) % 1
                rr = 16 + ph * 55
                x = 90 + math.cos(a) * rr; y = cy + math.sin(a) * rr
                d.polygon([(x, y - 3), (x - 2, y + 1), (x + 2, y + 1)], fill=CYAN)
                gd.rectangle([x - 2, y - 2, x + 2, y + 2], fill=CYAN)
        microbe(d, 90, cy, 1.25 - 0.55 * pull, t, dead=pull)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if pull > 0.3 else "neutral")
        st["part"] = "b"; st["pull"] = pull
        return img, st
    # --- enzyme + acid ---
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    ex, ey = 50, 140
    open_ = abs(math.sin(t * 7)) * 0.6 + 0.1
    a0 = math.degrees(open_ / 2)
    d.pieslice([ex - 16, ey - 16, ex + 16, ey + 16], a0, 360 - a0, fill=MINT, outline=K)
    d.rectangle([ex - 2, ey - 10, ex + 1, ey - 7], fill=K)
    gd.ellipse([ex - 18, ey - 18, ex + 18, ey + 18], fill=mix((0, 0, 0), MINT, 0.6))
    for k in range(4):
        ph = ((t - S3C) * 0.7 + k * 0.25) % 1
        hx = ex + 18 + (1 - ph) * 60
        hexagon(d, hx, ey, 5, fill=HONEYD, outline=YEL)
    if t > T_H2O2 - 0.1:
        for k in range(8):
            ph = ((t - T_H2O2) * 0.8 + k * 0.125) % 1
            bx = ex - 10 + (k * 7) % 24 + int(3 * math.sin(t * 5 + k)); byy = ey - 18 - ph * 50
            d.ellipse([bx - 3, byy - 3, bx + 3, byy + 3], outline=WHITE)
            gd.ellipse([bx - 3, byy - 3, bx + 3, byy + 3], fill=(60, 60, 60))
    # pH gauge
    gx, gy0, gy1 = 132, 90, 200
    steps = [(255, 70, 70), (255, 140, 60), (255, 217, 61), (150, 230, 90), (95, 242, 200), (57, 198, 255), (120, 110, 255)]
    hseg = (gy1 - gy0) / len(steps)
    for i, c in enumerate(steps):
        d.rectangle([gx, gy0 + i * hseg, gx + 14, gy0 + (i + 1) * hseg], fill=c)
    d.rectangle([gx, gy0, gx + 14, gy1], outline=K)
    if t > T_ACID - 0.3:
        u = ease((t - T_ACID + 0.3) / 0.6)
        ny = gy1 - (gy1 - (gy0 + hseg * 1.4)) * u   # pH ~4 ~ 2nd step
        d.polygon([(gx - 8, ny - 4), (gx - 1, ny), (gx - 8, ny + 4)], fill=WHITE, outline=K)
        gd.rectangle([gx - 10, ny - 5, gx, ny + 5], fill=(80, 80, 80))
    # microbes that can't grow
    if t > T_NOTH - 0.4:
        for k, mx in enumerate((40, 70, 100)):
            microbe(d, mx, 214, 0.55, t, dead=ease((t - T_NOTH - k * 0.12) / 0.4))
            if t > T_NOTH + 0.3 + k * 0.12:
                d.line([(mx - 9, 205), (mx + 9, 223)], fill=CORAL, width=2)
                d.line([(mx + 9, 205), (mx - 9, 223)], fill=CORAL, width=2)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="smile" if t > T_NOTH else "neutral", arm="point")
    st["part"] = "c"
    return img, st

def scene4(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.line([(90, 74), (90, 236)], fill=MINT, width=1); gd.line([(90, 74), (90, 236)], fill=MINT)
    spoil = ease((t - T_WEEK) / 0.6)
    # milk carton
    mc = mix(WHITE, (150, 200, 110), spoil)
    cx, by = 45, 200
    d.rectangle([cx - 16, by - 52, cx + 16, by], fill=mc, outline=K)
    d.polygon([(cx - 16, by - 52), (cx, by - 66), (cx + 16, by - 52)], fill=mix(CYAN, (110, 150, 90), spoil), outline=K)
    d.rectangle([cx - 2, by - 72, cx + 2, by - 64], fill=mix(CYAN, (110, 150, 90), spoil), outline=K)
    d.rectangle([cx - 11, by - 36, cx + 11, by - 18], fill=mix(CYAN, (110, 150, 90), spoil))
    d.ellipse([cx - 5, by - 31, cx + 5, by - 23], fill=mc)
    if spoil > 0.3:
        for k in range(3):
            x = cx - 14 + k * 14
            for j in range(5):
                y = by - 76 - j * 4 - int(((t * 12) % 4))
                d.point((x + int(2 * math.sin(j + t * 6)), y), fill=(150, 230, 90))
                d.point((x + 1 + int(2 * math.sin(j + t * 6)), y), fill=(150, 230, 90))
    # honey jar sealed
    top = glass_jar(d, gd, 135, 200, w=40, h=56, glow=0.6 + 0.3 * math.sin(t * 4))
    if t > T_THOU:
        for k in range(6):
            ph = (t * 1.2 + k / 6) % 1
            a = k * math.pi / 3 + t
            x = 135 + math.cos(a) * 30; y = 170 + math.sin(a) * 34
            if ph < 0.6:
                d.point((x, y), fill=WHITE); gd.rectangle([x - 1, y - 1, x + 1, y + 1], fill=YEL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    return img, spoil

def scene5(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    lid_up = 0
    if T_WATER - 0.5 < t < T_FERM + 1.6:
        lid_up = int(18 * ease((t - T_WATER + 0.5) / 0.3) * (1 - ease((t - T_FERM - 1.2) / 0.4)))
    ferm = ease((t - T_FERM + 0.2) / 0.8) * (1 - ease((t - T_SAVE + 0.2) / 0.5))
    col = mix(HONEY, (210, 190, 120), ferm * 0.7)
    cx, by = 80, 214
    top = glass_jar(d, gd, cx, by, w=60, h=80, fill=col, lid_up=lid_up, glow=0.7)
    # water drop
    if T_WATER - 0.2 < t < T_WATER + 0.6:
        u = (t - T_WATER + 0.2) / 0.8
        y = 90 + (top - 90) * ease(u)
        d.polygon([(cx, y - 6), (cx - 4, y + 2), (cx + 4, y + 2)], fill=CYAN); d.ellipse([cx - 4, y - 2, cx + 4, y + 5], fill=CYAN)
        gd.ellipse([cx - 6, y - 6, cx + 6, y + 6], fill=CYAN)
    if ferm > 0.05:
        rng = np.random.default_rng(4)
        for i in range(int(16 * ferm)):
            ph = (t * 0.8 + rng.random()) % 1
            x = cx - 24 + rng.integers(0, 48); y = by - 4 - ph * (by - top - 6)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], outline=WHITE)
    if t > T_LID - 0.1 and lid_up == 0 and ferm < 0.05:
        gd.rectangle([cx - 34, by - 92, cx + 34, by - 78], fill=(60, 30, 30))
    img = add_glow(img, glow, 1.0, 4)
    d = ImageDraw.Draw(img)
    thumbs = t >= T_SAVE
    draw_john(d, JX, JY, 2, face="smile" if ferm < 0.3 else "surprised", arm="thumb" if thumbs else None)
    if thumbs:
        bx, by2 = 104, 246
        k = ease((t - T_SAVE) / 0.2)
        d.polygon([(bx, by2), (bx + 12, by2), (bx + 12, by2 + 18), (bx + 6, by2 + 13), (bx, by2 + 18)], fill=YEL, outline=K)
    z = 1.1 - 0.1 * ease((t - 27.3) / 7)
    return img, z, ferm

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
        text_runs(d, FW / 2, 140, [("HONEY THAT", WHITE)], fit(d, "HONEY THAT", 980, 96), 10)
        text_runs(d, FW / 2, 245, [("NEVER SPOILS", YEL)], fit(d, "NEVER SPOILS", 1000, 120), 12)
        # age counter
        u = ease((t - 0.1) / 1.5)
        n = int(round(2000 * u / 100) * 100)
        val = f"{n:,} YRS" if u < 1 else "2,000+ YRS"
        label(d, FW / 2, 420, "AGE", MINT, 36, center=True)
        label(d, FW / 2, 462, val, YEL if u >= 1 else WHITE, 72, center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP02", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY HONEY ", WHITE), ("NEVER SPOILS", YEL)], fit(d, "WHY HONEY NEVER SPOILS", 1020, 54), 8)
    if si == 1:
        z, za = extra["z"], extra["za"]
        meters = 30 / z
        if za < 0.02:
            val = "30 m"
        elif meters >= 1:
            val = f"{int(round(meters))} m"
        elif meters >= 0.01:
            val = f"{int(round(meters * 100))} cm"
        else:
            val = f"{int(round(meters * 1000))} mm"
        label(d, 36, 420, "VIEW", MINT, 34)
        label(d, 36, 462, val, WHITE, 56)
        if t > word_time("N2-1", "Egyptian") and za < 0.2:
            label(d, FW / 2, 600, "EGYPTIAN TOMB", YEL, 44, center=True)
        if za > 0.85:
            label(d, FW / 2, 820, "INSIDE THE HONEY", YEL, 54, center=True)
    if si == 2:
        if extra["part"] == "a":
            label(d, 36, 420, "WATER", CYAN, 34)
            w = extra["water"]
            val = f"{int(round(w))}%" if t < T_17 + 0.4 else "~17%"
            label(d, 36, 462, val, YEL if t >= T_17 + 0.4 else WHITE, 64)
            label(d, 36, 540, "NECTAR" if w > 50 else "HONEY", (150, 170, 210) if w > 50 else YEL, 30)
        elif extra["part"] == "b":
            if t > T_MIC:
                label(d, FW / 2, 400, "MICROBE", (150, 240, 110), 44, center=True)
            if t > T_PULL:
                label(d, 40, 1110, "SUGAR", YEL, 36)
                label(d, 720, 1110, "WATER", CYAN, 36)
                label(d, FW / 2, 470, "OUT!", CORAL, 52, center=True)
        else:
            label(d, 150, 1000, "ENZYME", MINT, 36)
            if t > T_H2O2:
                label(d, 120, 460, "H2O2", WHITE, 44)
            label(d, 680, 470, "pH", WHITE, 36)
            if t > T_ACID - 0.1:
                label(d, 640, 640, "~4", YEL, 56)
                label(d, 600, 720, "ACIDIC", CORAL, 34)
    if si == 3:
        text_runs(d, FW * 0.25, 400, [("OPEN MILK", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW * 0.75, 400, [("SEALED HONEY", YEL)], fit(d, "SEALED HONEY", 500, 40), 6)
        u = ease((t - 22.4) / (T_WEEK - 22.4 + 0.2))
        day = max(1, int(round(7 * u)))
        text_runs(d, FW * 0.25, 470, [(f"DAY {day}" if u < 1 else "~1 WEEK", WHITE if u < 1 else CORAL)], font(SILK, 54), 7)
        if t > T_THOU - 0.6:
            v = ease((t - T_THOU + 0.6) / 1.2)
            n = int(round(2000 * v / 100) * 100)
            text_runs(d, FW * 0.75, 470, [(f"{n:,} YRS" if v < 1 else "2,000+ YRS", WHITE if v < 1 else YEL)], font(SILK, 54), 7)
        if extra["spoil"] > 0.5:
            text_runs(d, FW * 0.25, 540, [("SPOILED", (150, 230, 90))], font(SILK, 40), 6)
    if si == 4:
        if t > T_LID - 0.1 and t < T_WATER - 0.2:
            label(d, 640, 820, "LID ON", MINT, 44)
            label(d, 640, 880, "= SAFE", MINT, 44)
        if t > T_WATER - 0.2 and t < T_SAVE - 0.2:
            label(d, 640, 820, "+ WATER", CYAN, 44)
            if t > T_FERM - 0.1:
                label(d, 640, 880, "FERMENT", CORAL, 44)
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
        y = 1400
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t); fr = upscale_crop(img, 1.0 + 0.06 * ease(t / 3.4))
    elif si == 1:
        img, z, za = scene2(t); extra.update(z=z, za=za); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.04)
    elif si == 3:
        img, spoil = scene4(t); extra["spoil"] = spoil; fr = upscale_crop(img)
    else:
        img, z, ferm = scene5(t); fr = upscale_crop(img, z)
    # white flash on scene cuts
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    for (s0, _) in SCENES[1:]:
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
