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
DUR = 29.0
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Stomach acid can eat holes in a penny.", {"acid", "holes", "penny."}),
    ("N1-2", 2.55, "So why doesn't it eat your stomach? Guess.", {"why", "stomach?", "Guess."}),
    ("N2-1", 5.05, "Zoom into the stomach wall. The answer is slime.", {"Zoom", "slime."}),
    ("N3-1", 7.80, "The acid is hydrochloric, strong enough to dissolve some metals.", {"hydrochloric,", "dissolve", "metals."}),
    ("N3-2", 11.25, "But the wall coats itself in thick, sticky mucus.", {"thick,", "sticky", "mucus."}),
    ("N3-3", 14.10, "That mucus is packed with bicarbonate, which neutralizes the acid.", {"bicarbonate,", "neutralizes"}),
    ("N4-1", 17.75, "In a lab, zinc pennies in stomach acid had holes by day two.", {"zinc", "holes", "day", "two."}),
    ("N4-2", 21.25, "And your stomach lining is replaced every few days.", {"replaced", "few", "days."}),
    ("N5-1", 24.00, "Your stomach wears a slime raincoat.", {"slime", "raincoat."}),
    ("N5-2", 26.30, "Save this for your next trivia night.", {"Save", "trivia"}),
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

T_DROP = 0.15
T_HOLES = word_time("N1-1", "holes")
T_WHY = word_time("N1-2", "why")
T_EATS = word_time("N1-2", "stomach?")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_SLIME = word_time("N2-1", "slime.")
T_HCL = word_time("N3-1", "hydrochloric,")
T_METAL = word_time("N3-1", "dissolve")
T_COAT = word_time("N3-2", "coats")
T_MUCUS = word_time("N3-2", "mucus.")
T_BIC = word_time("N3-3", "bicarbonate,")
T_NEUT = word_time("N3-3", "neutralizes")
T_ZINC = word_time("N4-1", "zinc")
T_DAY2 = word_time("N4-1", "day")
T_REPL = word_time("N4-2", "replaced")
T_FEW = word_time("N4-2", "few")
T_COATR = word_time("N5-1", "raincoat.")
T_SAVE = word_time("N5-2", "Save")

S3B, S3C, S4B, S5B = 11.15, 14.0, 21.15, 26.2
SCENES = [(0.0, 4.9), (4.9, 7.7), (7.7, 17.6), (17.6, 23.85), (23.85, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
ACID = (178, 236, 74); ACIDD = (96, 150, 40); ACIDL = (226, 255, 150)
STOM = (236, 132, 152); STOMD = (176, 78, 110); STOML = (255, 186, 200)
MUC = (130, 246, 206)
COP = (214, 120, 60); COPL = (246, 170, 100); COPD = (150, 76, 36)
ZINC = (150, 156, 176)
METAL = (150, 160, 186); METALL = (206, 214, 232)

def bubbles(d, gd, x0, x1, ytop, ybot, t, n=14, seed=3, col=ACIDL):
    rng = np.random.default_rng(seed)
    for k in range(n):
        bx = rng.uniform(x0 + 4, x1 - 6); sp = rng.uniform(18, 40); ph = rng.uniform(0, 1)
        y = ybot - ((t * sp / (ybot - ytop) + ph) % 1) * (ybot - ytop)
        r = 1 + (k % 3)
        d.ellipse([bx - r, y - r, bx + r, y + r], outline=col)
        if gd is not None and k % 3 == 0:
            gd.rectangle([bx - r - 1, y - r - 1, bx + r + 1, y + r + 1], fill=(40, 70, 10))

def acid_tank(img, x0, y0, x1, y1, t, gd=None, alpha=0.3):
    a = np.asarray(img).astype(np.float32)
    reg = a[y0:y1, x0:x1]
    a[y0:y1, x0:x1] = reg * (1 - alpha) + np.array(ACIDD, np.float32) * alpha
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dith = (BAYER[yy % 4, xx % 4] < 0.15) & (((yy - y0) / max(1, (y1 - y0))) > BAYER[yy % 4, xx % 4] * 2)
    a[y0:y1, x0:x1][dith] = np.array((60, 100, 30), np.float32)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for x in range(x0, x1):
        d.point((x, y0 + (1 if (x + int(t * 10)) % 6 < 2 else 0)), fill=ACID)
    return img

def penny(d, cx, cy, r, holes=0.0, seed=1):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=COP, outline=K, width=2)
    d.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], outline=COPD)
    d.rectangle([cx - r + 6, cy - r // 2, cx - r + 8, cy], fill=COPL)
    # simple profile bump (no text/logos)
    d.ellipse([cx - r * 0.35, cy - r * 0.45, cx + r * 0.25, cy + r * 0.35], fill=COPD)
    if holes > 0:
        rng = np.random.default_rng(seed)
        for k in range(6):
            hx = cx + rng.uniform(-0.6, 0.6) * r; hy = cy + rng.uniform(-0.6, 0.6) * r
            hr = holes * rng.uniform(2.0, 4.5) * r / 18
            if hr < 0.8:
                continue
            d.ellipse([hx - hr - 1, hy - hr - 1, hx + hr + 1, hy + hr + 1], fill=ZINC)
            d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=K)

def stomach(d, cx, cy, s=1.0, col=STOM, face=None, cam=None):
    """J-shaped stomach icon made of simple polygons, centered roughly at cx,cy."""
    base = [(-8, -30), (2, -30), (4, -18), (14, -16), (26, -6), (30, 8), (24, 22), (8, 30), (-10, 30),
            (-24, 20), (-30, 4), (-24, -8), (-12, -14), (-10, -22)]
    pts = [(cx + x * s, cy + y * s) for x, y in base]
    if cam:
        pts = [cam(p) for p in pts]
    d.polygon(pts, fill=col, outline=K)
    hi = [(cx + x * s, cy + y * s) for x, y in [(-22, 4), (-18, -4), (-10, -8), (-14, 2), (-18, 14)]]
    if cam:
        hi = [cam(p) for p in hi]
    d.polygon(hi, fill=STOML)
    if face and not cam:
        ex = int(4 * s)
        for sx in (-6, 8):
            x = cx + sx * s; y = cy + 2 * s
            if face == "happy":
                d.line([(x - ex, y + 1), (x, y - ex // 2), (x + ex, y + 1)], fill=K, width=max(1, int(s)))
            else:
                d.rectangle([x - s, y - 2 * s, x + s, y + 2 * s], fill=K)
        if face == "happy":
            d.arc([cx - 6 * s, cy + 6 * s, cx + 8 * s, cy + 16 * s], 10, 170, fill=K, width=max(1, int(s)))
        else:
            d.ellipse([cx - 2 * s, cy + 10 * s, cx + 3 * s, cy + 15 * s], fill=K)

def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))

TANK = (20, 124, 160, 246)   # x0, y0(acid surface), x1, y1

def scene1(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    x0, ys, x1, y1 = TANK
    d.rectangle([x0 - 2, ys - 10, x1 + 2, y1 + 2], fill=(16, 24, 52))
    # penny drop
    u = ease((t - T_DROP) / 0.32) if t >= T_DROP else 0
    py = 70 + 128 * u
    px = 90 - 34 * ease((t - T_WHY + 0.2) / 0.4)
    holes = ease((t - 0.7) / (T_HOLES + 0.5 - 0.7))
    penny(d, px, py, 22, holes)
    # stomach icon arrives on the right during the question
    img = acid_tank(img, x0, ys, x1, y1, t, gd)
    d = ImageDraw.Draw(img)
    if t > T_WHY - 0.15:
        k = ease((t - T_WHY + 0.15) / 0.25)
        stomach(d, 122, 196, 0.8 + 0.25 * k, face="worried")
    bubbles(d, gd, x0, x1, ys + 4, y1 - 2, t)
    # fizz around the penny
    if u >= 1:
        for k in range(8):
            ph = (t * 2.2 + k / 8) % 1
            fx = px - 20 + (k * 6) % 40; fy = py - 8 - ph * 30
            d.rectangle([fx, fy, fx + 1, fy + 1], fill=ACIDL)
    d.rectangle([x0 - 2, ys - 10, x1 + 2, y1 + 2], outline=SHADE, width=2)
    # splash
    ts = T_DROP + 0.22
    if 0 <= t - ts < 0.6:
        v = (t - ts) / 0.6
        for k in range(12):
            ang = math.pi * (0.08 + 0.84 * k / 11)
            r = 10 + 46 * v
            sx = 90 - math.cos(ang) * r; sy = ys - math.sin(ang) * r * 0.9 + 60 * v * v
            d.rectangle([sx, sy, sx + 2, sy + 2], fill=ACID if k % 2 else ACIDL)
    # time-lapse clock while holes form
    if 0.6 < t < T_WHY:
        cx, cy = 36, 104
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=NAVY, outline=WHITE, width=2)
        an = (t - 0.6) * 10
        d.line([(cx, cy), (cx + 7 * math.sin(an), cy - 7 * math.cos(an))], fill=YEL, width=2)
        gd.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(40, 40, 20))
    if t > T_EATS - 0.1:
        for k, (qx, qy) in enumerate(((140, 132), (100, 140), (150, 168))):
            ph = (t * 1.3 + k * 0.3) % 1
            if ph < 0.75:
                qmark(d, gd, qx, qy - int(ph * 6), YEL if k % 2 == 0 else MINT)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_HOLES - 0.1 < t < T_HOLES + 0.9 or t > T_EATS else "neutral"
    draw_john(d, JX + 6, JY + 10, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    return img

def wall_section(t, mucus=0.0, bic=0.0, drops=True, x0=0, x1=W, renew=None):
    """stomach wall cross-section: acid on top, mucus gel, cells, tissue."""
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    wy = 196   # top of cell layer
    # tissue
    d.rectangle([x0, wy + 16, x1, 240], fill=STOMD)
    # cells (row of rounded bumps)
    cw = 16
    for i, cx in enumerate(range(x0 - 4, x1 + 4, cw)):
        off = 0
        col = STOM
        if renew is not None:
            # conveyor: cells slowly shift; one cell pops off and a fresh one rises
            ph = (renew + i * 0.37) % 1
            off = int(-6 * max(0, ph - 0.8) / 0.2)
            col = mix(STOML, STOM, min(1, ph * 2))
        d.rounded_rectangle([cx + 1, wy + off, cx + cw - 1, wy + 18 + off], radius=5, fill=col, outline=K)
        d.rectangle([cx + 6, wy + 7 + off, cx + 9, wy + 10 + off], fill=STOMD)
    # mucus gel
    mh = int(26 * mucus)
    if mh > 0:
        a = np.asarray(img).astype(np.float32)
        y0 = wy - mh
        reg = a[y0:wy + 2, x0:x1]
        a[y0:wy + 2, x0:x1] = reg * 0.25 + np.array(MUC, np.float32) * 0.75
        img = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(img)
        for x in range(x0, x1, 2):
            d.point((x, y0 + (1 if (x // 2 + int(t * 6)) % 5 < 2 else 0)), fill=WHITE)
        gd.rectangle([x0, y0 - 1, x1, y0 + 2], fill=(30, 90, 70))
        # bicarbonate particles inside mucus
        if bic > 0:
            rng = np.random.default_rng(11)
            for k in range(int(18 * bic)):
                bx = rng.uniform(x0 + 2, x1 - 3); by = y0 + 2 + ((rng.uniform(0, 1) + t * 0.3) % 1) * (mh - 4)
                d.rectangle([bx, by, bx + 2, by + 2], fill=CYAN, outline=K)
    # acid drops raining down
    if drops:
        top = wy - mh
        for k in range(10):
            dx = x0 + 8 + (k * 47) % max(10, (x1 - x0 - 16))
            ph = (t * 0.9 + k * 0.137) % 1
            dy = 100 + ph * (top - 100)
            if dy < top - 2:
                d.rectangle([dx, dy, dx + 2, dy + 3], fill=ACID)
                gd.rectangle([dx - 1, dy - 1, dx + 3, dy + 4], fill=(50, 80, 15))
            hit = (t * 0.9 + k * 0.137 + 0.04) % 1 < 0.06
            if hit:
                if bic > 0.5:
                    for (sx, sy) in ((-3, -2), (3, -2), (0, -5)):
                        d.rectangle([dx + sx, top + sy, dx + sx + 1, top + sy + 1], fill=WHITE)
                    gd.rectangle([dx - 4, top - 6, dx + 5, top + 1], fill=(80, 80, 80))
                elif mucus > 0.5:
                    d.rectangle([dx - 2, top - 1, dx + 4, top], fill=ACIDL)
    img = add_glow(img, glow, 1.0, 3)
    return img

def scene2(t):
    if t < T_ZOOM + 0.9:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        za = ease((t - SCENES[1][0]) / 1.0)
        z = math.exp(math.log(7) * za)
        def cam(p):
            return ((p[0] - 112) * z + 90, (p[1] - 214) * z + 190)
        stomach(d, 90, 190, 1.6, cam=cam)
        d = ImageDraw.Draw(img)
        if za < 0.3:
            draw_john(d, JX + 6, JY + 10, 2)
        return img, za, "zoom"
    m = ease((t - T_SLIME + 0.15) / 0.35)
    img = wall_section(t, mucus=m)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_SLIME else "neutral")
    return img, 1.0, "section"

def nut(d, cx, cy, r, col=METAL):
    pts = [(cx + r * math.cos(math.pi / 3 * k), cy + r * math.sin(math.pi / 3 * k)) for k in range(6)]
    d.polygon(pts, fill=col, outline=K)
    if r > 5:
        d.ellipse([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45], fill=NAVY, outline=K)
        d.line([(cx - r * 0.7, cy - r * 0.5), (cx - r * 0.2, cy - r * 0.8)], fill=METALL, width=2)

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        x0, ys, x1, y1 = 30, 120, 150, 236
        d.rectangle([x0 - 2, ys - 8, x1 + 2, y1 + 2], fill=(16, 24, 52))
        sh = ease((t - T_METAL) / 2.2)
        r = 26 * (1 - 0.7 * sh)
        nut(d, 90, 180, r)
        img = acid_tank(img, x0, ys, x1, y1, t, gd)
        d = ImageDraw.Draw(img)
        bubbles(d, gd, x0, x1, ys + 4, y1 - 2, t, n=18 if t > T_METAL else 10, seed=5)
        d.rectangle([x0 - 2, ys - 8, x1 + 2, y1 + 2], outline=SHADE, width=2)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_METAL else "neutral")
        return img, {"part": "a"}
    if t < S3C:
        m = 0.35 + 0.65 * ease((t - T_COAT) / 1.6)
        img = wall_section(t, mucus=m)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile" if t > T_MUCUS else "neutral")
        return img, {"part": "b"}
    bic = ease((t - T_BIC) / 0.8)
    img = wall_section(t, mucus=1.0, bic=bic)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="smile")
    return img, {"part": "c"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S4B:
        # split: penny in acid (left) vs stomach wall with mucus (right)
        right = wall_section(t, mucus=1.0, bic=1.0, x0=92, x1=W)
        img = BG["navy"].copy()
        img.paste(right.crop((92, 0, W, H)), (92, 0))
        d = ImageDraw.Draw(img)
        x0, ys, x1, y1 = 8, 140, 84, 236
        d.rectangle([x0 - 2, ys - 6, x1 + 2, y1 + 2], fill=(16, 24, 52))
        hd = ease((t - SCENES[3][0] - 0.2) / (T_DAY2 - SCENES[3][0] + 0.2))
        penny(d, 46, 196, 22, hd, seed=4)
        img = acid_tank(img, x0, ys, x1, y1, t, gd)
        d = ImageDraw.Draw(img)
        bubbles(d, gd, x0, x1, ys + 4, y1 - 2, t, n=8, seed=8)
        d.rectangle([x0 - 2, ys - 6, x1 + 2, y1 + 2], outline=SHADE, width=2)
        d.line([(90, 96), (90, 240)], fill=MINT); gd.line([(90, 96), (90, 240)], fill=MINT)
        img = add_glow(img, glow, 1.0, 3)
        return img, {"part": "a", "hd": hd}
    ph = (t - S4B) * 0.45
    img = wall_section(t, mucus=1.0, bic=0.6, drops=False, renew=ph)
    d = ImageDraw.Draw(img)
    # circular "renew" arrow
    cx, cy, r = 90, 140, 22
    a0 = (t - S4B) * 3
    for k in range(14):
        a = a0 + k * 0.38
        x = cx + r * math.cos(a); y = cy + r * math.sin(a)
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=MINT if k < 12 else YEL)
    ah = a0 + 13 * 0.38
    tip = (cx + r * math.cos(ah), cy + r * math.sin(ah))
    d.polygon([(tip[0] - 5, tip[1] - 5), (tip[0] + 5, tip[1] - 1), (tip[0] - 1, tip[1] + 5)], fill=YEL, outline=K)
    draw_john(d, JX + 6, JY + 10, 2, face="smile" if t > T_FEW else "neutral")
    return img, {"part": "b"}

def raincoat_stomach(d, gd, cx, cy, s, t):
    stomach(d, cx, cy, s, face="happy")
    # yellow raincoat hood + cape over the top/left side
    hood = [(cx - 26 * s, cy - 2 * s), (cx - 22 * s, cy - 16 * s), (cx - 8 * s, cy - 26 * s), (cx + 8 * s, cy - 26 * s),
            (cx + 22 * s, cy - 14 * s), (cx + 30 * s, cy - 2 * s), (cx + 22 * s, cy - 8 * s), (cx + 6 * s, cy - 16 * s),
            (cx - 10 * s, cy - 14 * s), (cx - 20 * s, cy - 4 * s)]
    d.polygon(hood, fill=YEL, outline=K)
    d.line([(cx - 4 * s, cy - 22 * s), (cx + 12 * s, cy - 20 * s)], fill=WHITE, width=max(1, int(s)))
    gd.polygon(hood, fill=(90, 80, 20))

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S5B:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        # acid rain bouncing off the raincoat
        for k in range(26):
            rx = (k * 37) % W; ry = (k * 53 + t * 210) % 140 + 92
            if 40 < rx < 140 and ry > 120 and ry < 140:
                d.rectangle([rx - 2, ry - 2, rx - 1, ry - 1], fill=ACIDL)
                continue
            d.line([(rx, ry), (rx - 2, ry + 5)], fill=ACID)
        raincoat_stomach(d, gd, 90, 176, 1.9, t)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile")
        return img, 1.0
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    jx, jy = 34, 124
    thumbs = t >= T_SAVE - 0.05
    draw_john(d, jx, jy, 4, face="smile", arm="thumb" if thumbs else None)
    raincoat_stomach(d, gd, 136, 190, 0.9, t)
    if thumbs:
        bx, by2 = 128, 112
        d.polygon([(bx, by2), (bx + 16, by2), (bx + 16, by2 + 24), (bx + 8, by2 + 17), (bx, by2 + 24)], fill=YEL, outline=K)
        gd.rectangle([bx - 3, by2 - 3, bx + 19, by2 + 27], fill=(120, 100, 20))
    img = add_glow(img, glow, 1.2, 3)
    z = 1.06 - 0.06 * ease((t - S5B) / 3)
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
    COVER = os.environ.get("COVER")
    if si == 0:
        u = 1.0 if COVER else ease((t - 0.2) / 1.6)
        v = 7.0 - 5.5 * u
        text_runs(d, FW / 2, 110, [("STOMACH ACID", WHITE)], fit(d, "STOMACH ACID", 1000, 100), 10)
        text_runs(d, FW / 2, 215, [("pH ", WHITE), (f"{v:.1f}", YEL if u >= 1 else CORAL)], fit(d, "pH 7.0", 1000, 110), 12)
        if (T_HOLES - 0.05 < t < T_WHY - 0.1) and not COVER:
            label(d, FW / 2, 400, "HOLES IN A PENNY", CORAL, 52, center=True)
        if t > T_WHY - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_WHY + 0.05) / 0.15)
            label(d, FW / 2, 390, "SO WHY DOESN'T", CORAL, int(36 + 20 * k), center=True)
        if t > T_EATS - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_EATS + 0.05) / 0.15)
            label(d, FW / 2, 465, "IT EAT YOU?", MINT, int(40 + 26 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP08", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("STOMACH ", WHITE), ("VS ACID", YEL)], fit(d, "STOMACH VS ACID", 1020, 66), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["10 CM", "1 MM", "0.1 MM"]
            label(d, 36, 400, "SCALE", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            label(d, FW / 2, 395, "STOMACH WALL", WHITE, 50, center=True)
            if t > T_SLIME - 0.05:
                label(d, FW / 2, 465, "SLIME!", MINT, 80, center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 390, "HYDROCHLORIC ACID", YEL, 52, center=True)
            if t > T_METAL - 0.1:
                label(d, FW / 2, 470, "DISSOLVES SOME METALS", CORAL, 40, center=True)
        elif p == "b":
            label(d, FW / 2, 390, "THICK MUCUS", MINT, 64, center=True)
            if t > T_MUCUS - 0.3:
                label(d, FW / 2, 470, "= SLIME SHIELD", YEL, 50, center=True)
        else:
            label(d, FW / 2, 390, "BICARBONATE", CYAN, 64, center=True)
            if t > T_NEUT - 0.1:
                label(d, FW / 2, 470, "NEUTRALIZES ACID", MINT, 50, center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW * 0.25, 500, "ZINC PENNY", COPL, 36, center=True)
            label(d, FW * 0.75, 500, "STOMACH", STOML, 36, center=True)
            day = min(2, int(extra["hd"] * 2.0 + 0.001))
            label(d, FW / 2, 385, "LAB TEST", WHITE, 44, center=True)
            label(d, FW * 0.25, 1300, f"DAY {day}", YEL if day == 2 else WHITE, 48, center=True)
            if day == 2:
                label(d, FW * 0.25, 580, "HOLES!", CORAL, 48, center=True)
                label(d, FW * 0.75, 580, "SAFE", MINT, 48, center=True)
        else:
            label(d, FW / 2, 385, "NEW LINING", MINT, 64, center=True)
            if t > T_FEW - 0.2:
                label(d, FW / 2, 465, "EVERY FEW DAYS", YEL, 58, center=True)
    if si == 4:
        if t < S5B:
            if t > T_COATR - 0.8:
                label(d, FW / 2, 395, "SLIME RAINCOAT", YEL, 70, center=True)
        else:
            if t < T_SAVE - 0.1:
                label(d, FW / 2, 400, "MUCUS BEATS ACID", YEL, 56, center=True)
            else:
                label(d, FW / 2, 400, "SAVE FOR", WHITE, 56, center=True)
                label(d, FW / 2, 470, "TRIVIA NIGHT", YEL, 66, center=True)
    # ---- word-synced subtitles ----
    ch = None
    for c in CHUNKS:
        if c[0][0] - 0.02 <= t < c[-1][1] + 0.35:
            ch = c
    if ch is not None:
        nxt = [c for c in CHUNKS if c[0][0] > ch[0][0]]
        if nxt and t >= nxt[0][0][0] - 0.02:
            ch = None
    if ch is not None and not COVER:
        f = font(POP, 74)
        runs = []
        for (w0, w1, w, kw, li) in ch:
            runs.append((w + " ", (YEL if kw else WHITE) if t >= w0 - 0.02 else None))
        widths = [d.textlength(r[0], font=f) for r in runs]
        x = FW / 2 - (sum(widths) - d.textlength(" ", font=f)) / 2
        y = 1420
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        t_hit = T_DROP + 0.22
        sh = ([2, -2, 1, -1][int((t - t_hit) * 30) % 4], 0) if 0 <= t - t_hit < 0.2 else (0, 0)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 4.9), shake=sh)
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
    for s0 in [s for (s, _) in SCENES[1:]] + [S3B, S3C, S4B, S5B, T_ZOOM + 0.9]:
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
