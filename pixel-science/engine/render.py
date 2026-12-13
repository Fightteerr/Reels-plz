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
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.40, "Why do you get hiccups?", set()),
    ("N2-1", 2.45, "It starts with your diaphragm, the muscle under your lungs.", {"diaphragm,"}),
    ("N2-2", 5.45, "Suddenly, it jerks down.", {"jerks", "down."}),
    ("N3-1", 8.30, "Eat too fast, or gulp a fizzy drink, and your stomach stretches.", {"fizzy", "stretches."}),
    ("N3-2", 12.10, "That can irritate nearby nerves.", {"irritate", "nerves."}),
    ("N3-3", 14.10, "They fire a signal to your brainstem, and it fires right back at your diaphragm.", {"brainstem,", "diaphragm."}),
    ("N4-1", 19.70, "Air rushes in. Then, about 35 milliseconds later, your vocal cords slam shut.", {"35", "milliseconds", "slam", "shut."}),
    ("N4-2", 24.75, "Hic! That's faster than a blink.", {"Hic!", "blink."}),
    ("N5-1", 28.30, "Hiccups are a reflex, and scientists still aren't sure what they're for.", {"reflex,", "aren't", "sure"}),
    ("N5-2", 32.00, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"35": 11}

WORDS = []   # (t0, t1, word, is_kw, line_idx)
for li, (vid, st, txt, kws) in enumerate(VO):
    ws = txt.split()
    wts = [SPOKEN_LEN.get(w, len(w.strip(",.!?"))) + 2 for w in ws]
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

# chunk words into lines of <=3 words / <=20 chars for display
CHUNKS = []  # (t_start, t_end, [word entries])
for li in range(len(VO)):
    lw = [w for w in WORDS if w[4] == li]
    cur = []
    for w in lw:
        if cur and (len(cur) >= 4 or sum(len(x[2]) + 1 for x in cur) + len(w[2]) > 22):
            CHUNKS.append(cur); cur = []
        cur.append(w)
        if w[2][-1] in ".!?" and w[2] != "35":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

T_SNAP = word_time("N4-1", "shut.") + 0.15
T_SLOW = word_time("N4-1", "later,")
T_HIC = word_time("N4-2", "Hic!")

SCENES = [(0.0, 2.2), (2.2, 8.0), (8.0, 19.4), (19.4, 28.0), (28.0, 35.0)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (low-res art) ----------------
def scene1(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    # hiccup jolt at 0.12-0.45
    jt = (t - 0.12) / 0.33
    if 0 <= jt <= 1:
        off = -int(round(10 * math.sin(math.pi * jt)))
    else:
        off = 0
    burst = clamp01(1 - abs(t - 0.25) / 0.6)
    cx, cy = 90, 150 + off
    # mint burst rays behind chest
    if burst > 0:
        for k in range(12):
            a = k * math.pi / 6 + 0.2
            r0, r1 = 26, 26 + int(30 * burst)
            for r in range(r0, r1, 3):
                x = int(cx + math.cos(a) * r); y = int(cy + 10 + math.sin(a) * r)
                d.rectangle([x, y, x + 1, y + 1], fill=MINT)
                gd.rectangle([x, y, x + 1, y + 1], fill=MINT)
    gd.ellipse([cx - 26, cy - 14, cx + 26, cy + 34], fill=mix((0, 0, 0), MINT, 0.5))
    draw_john(d, 90 - 32, 106 + off, s=4, face="hic" if t < 1.3 else "surprised")
    img = add_glow(img, glow, 1.2, 4)
    return img

def scene2(t):
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    zt = ease((t - 2.35) / 3.0)
    z = 0.8 + (2.0 - 0.8) * zt
    cxw = 90; cyw = 152 + (168 - 152) * zt
    def cam(p):
        return (round((p[0] - cxw) * z + 90), round((p[1] - cyw) * z + 140))
    def R(x0, y0, x1, y1):
        a = cam((x0, y0)); b = cam((x1, y1)); return [a[0], a[1], b[0], b[1]]
    BODY = (30, 38, 80); EDGE = (40, 110, 150)
    # body x-ray silhouette: head sits directly on body (no neck)
    d.rounded_rectangle(R(50, 120, 130, 240), radius=max(2, int(14 * z)), fill=BODY, outline=EDGE, width=max(1, int(z)))
    d.ellipse(R(60, 62, 120, 124), fill=BODY, outline=EDGE, width=max(1, int(z)))
    d.rectangle(R(56, 120, 124, 125), fill=BODY)
    # goggles on x-ray head
    d.rectangle(R(64, 76, 116, 84), fill=STRAP)
    d.rectangle(R(68, 74, 86, 86), fill=GOG); d.rectangle(R(94, 74, 112, 86), fill=GOG)
    # scanlines
    for yw in range(64, 240, 4):
        a = cam((52, yw)); b = cam((128, yw))
        if 0 <= a[1] < H:
            for x in range(max(0, a[0]), min(W, b[0]), 2):
                if img.getpixel((x, a[1])) == BODY:
                    img.putpixel((x, a[1]), (36, 46, 92))
    # lungs
    for (x0, x1) in ((60, 86), (94, 120)):
        d.ellipse(R(x0, 134, x1, 184), fill=mix(BODY, MINT, 0.45), outline=MINT, width=max(1, int(z)))
        gd.ellipse(R(x0, 134, x1, 184), outline=MINT, width=max(1, int(z)))
    # diaphragm with jerk
    j = 0.0
    tj = word_time("N2-2", "jerks")
    if t >= tj:
        if t < tj + 0.07:
            j = (t - tj) / 0.07
        elif t < tj + 0.6:
            j = 1.0
        else:
            j = 1 - ease((t - tj - 0.6) / 0.9)
    poly = dome_poly(90, 54, 126, 190 + 6 * j, 12 - 7 * j, 4, cam)
    d.polygon(poly, fill=CORAL)
    gd.polygon(poly, fill=CORAL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX, JY, 2, face="surprised" if t > tj else "neutral")
    return img, z

def nerve_path():
    return [(70, 188), (40, 188), (40, 81), (74, 81), (106, 81), (140, 81), (140, 147), (128, 147)]

def path_point(pts, f):
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = [math.dist(a, b) for a, b in segs]; tot = sum(L)
    target = f * tot
    for (a, b), l in zip(segs, L):
        if target <= l:
            u = target / l if l else 0
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        target -= l
    return pts[-1]

def scene3(t):
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    pts = nerve_path()
    DIM = (24, 92, 120)
    for a, b in zip(pts[:-1], pts[1:]):
        d.line([a, b], fill=DIM, width=2)
    # brain + brainstem icon (yellow)
    d.ellipse([66, 64, 114, 92], fill=YEL, outline=K)
    FOLD = (196, 146, 20)
    d.line([(90, 66), (90, 82)], fill=FOLD, width=1)
    for pts_ in ([(72, 74), (78, 70), (84, 74)], [(70, 82), (78, 80), (82, 86)], [(96, 72), (102, 68), (108, 74)],
                 [(98, 82), (104, 78), (110, 82)], [(84, 78), (88, 84)], [(94, 86), (100, 88)]):
        d.line(pts_, fill=FOLD, width=1)
    d.polygon([(88, 90), (96, 90), (98, 104), (92, 106)], fill=YEL, outline=K)
    gd.ellipse([66, 64, 114, 92], fill=mix((0, 0, 0), YEL, 0.5))
    # diaphragm
    tj = 17.78
    j = 0.0
    if t >= tj:
        j = 1.0 if t < tj + 0.5 else 1 - ease((t - tj - 0.5) / 0.8)
        if t < tj + 0.06: j = (t - tj) / 0.06
    poly = dome_poly(90, 50, 130, 152 + 5 * j, 9 - 5 * j, 4)
    d.polygon(poly, fill=CORAL); gd.polygon(poly, fill=CORAL)
    # stomach (inflates on "stretches")
    ts = word_time("N3-1", "stretches.")
    sc = 0.8 + 0.3 * ease((t - ts + 0.15) / 0.5)
    cx, cy = 92, 188
    rw, rh = 22 * sc, 14 * sc
    d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=CORAL, outline=K)
    d.ellipse([cx - rw + 4, cy - rh + 3, cx - rw + 10, cy - rh + 7], fill=(255, 190, 180))
    if sc > 1.0:
        for k in range(6):
            a = k * math.pi / 3
            x = cx + math.cos(a) * (rw + 4); y = cy + math.sin(a) * (rh + 4)
            d.point((x, y), fill=WHITE)
    # pulse
    def pulse(f, trail=True):
        for k in range(6 if trail else 1):
            p = path_point(pts, max(0, f - k * 0.012))
            col = WHITE if k == 0 else mix(DIM, CYAN, 1 - k / 6)
            r = 2 if k == 0 else 1
            d.rectangle([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)
            gd.rectangle([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=CYAN)
    t1a, t1b = 12.25, word_time("N3-3", "brainstem,") + 0.1
    t2a, t2b = word_time("N3-3", "fires") , tj
    fb = 0.5  # fraction of path at brainstem
    if t1a <= t < t1b:
        pulse(fb * ease((t - t1a) / (t1b - t1a)))
    elif t1b <= t < t2a:
        p = path_point(pts, fb)
        r = 4 + int(3 * math.sin((t - t1b) * 20))
        gd.ellipse([p[0] - 18, p[1] - 14, p[0] + 18, p[1] + 14], fill=YEL)
        pulse(fb, False)
    elif t2a <= t < t2b:
        pulse(fb + (1 - fb) * ease((t - t2a) / (t2b - t2a)))
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    face = "neutral"; arm = "point"
    draw_john(d, JX, JY, 2, face=face, arm=arm)
    return img

def scene4(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.line([(90, 70), (90, 232)], fill=MINT, width=1)
    gd.line([(90, 70), (90, 232)], fill=MINT, width=1)
    # closing progress
    if t < T_SLOW:
        c = 0.0
    else:
        c = clamp01((t - T_SLOW) / (T_SNAP - T_SLOW))
    left = c ** 2.2  # snaps at the end
    # eyelid: at the hiccup snap (~35 ms) a blink is only ~1/3 down; afterwards blink completes
    if t < T_SNAP:
        lid = 0.3 * c
    else:
        u = (t - T_SNAP - 0.6) / 0.5
        lid = 0.3 if u < 0 else (0.3 + 0.7 * clamp01(u * 2) if u < 0.5 else 1 - clamp01((u - 0.5) * 2))
    # throat tube
    WALL = (110, 44, 70)
    d.rectangle([24, 84, 34, 214], fill=WALL, outline=K)
    d.rectangle([56, 84, 66, 214], fill=WALL, outline=K)
    d.rectangle([35, 84, 55, 214], fill=(14, 20, 46))
    # air particles flow downward until snap
    rng = np.random.default_rng(3)
    tf = min(t, T_SNAP)
    for i in range(16):
        x = 37 + int(rng.integers(0, 17)); ph = rng.random()
        y = 86 + ((ph * 128 + (tf - 19.4) * 70) % 128)
        if t > T_SNAP and y > 140:
            continue
        d.rectangle([x, y, x + 1, y + 1], fill=CYAN); gd.rectangle([x, y, x + 1, y + 1], fill=CYAN)
    # vocal cord flaps
    tip = 37 + (45 - 37) * left
    d.polygon([(35, 132), (35, 150), (tip, 141)], fill=CORAL, outline=K)
    tip2 = 55 - (55 - 45) * left
    d.polygon([(55, 132), (55, 150), (tip2, 141)], fill=CORAL, outline=K)
    if left > 0.98:
        gd.rectangle([33, 134, 57, 148], fill=CORAL)
    # eye
    eye = Image.new("RGB", (W, H), (0, 0, 0)); ed = ImageDraw.Draw(eye)
    ex0, ey0, ex1, ey1 = 106, 120, 166, 160
    ed.ellipse([ex0, ey0, ex1, ey1], fill=WHITE)
    ed.ellipse([126, 130, 146, 150], fill=YEL); ed.ellipse([131, 135, 141, 145], fill=K)
    ed.rectangle([133, 135, 135, 137], fill=WHITE)
    ly = ey0 + (ey1 - ey0) * lid
    ed.rectangle([ex0, ey0 - 1, ex1, ly], fill=SKIN)
    if lid > 0.02:
        ed.line([(ex0, ly), (ex1, ly)], fill=K, width=1)
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).ellipse([ex0, ey0, ex1, ey1], fill=255)
    gd.ellipse([126, 130, 146, 150], fill=mix((0, 0, 0), YEL, 0.6))
    img = add_glow(img, glow, 1.0, 3)
    img.paste(eye, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.ellipse([ex0, ey0, ex1, ey1], outline=K)
    draw_john(d, JX, JY, 2, face="surprised" if t > T_SNAP else "neutral")
    shake = (0, 0)
    if T_SNAP <= t < T_SNAP + 0.2:
        k = int((t - T_SNAP) * FPS)
        shake = [(2, -1), (-2, 1), (1, 2), (-1, -2), (1, 0), (0, 0)][k % 6]
    return img, shake, c, left, lid

def scene5(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    br = 0.75 + 0.25 * math.sin((t - 28) * 3)
    d.line([(78, 142), (104, 142)], fill=CYAN, width=2)
    gd.line([(78, 142), (104, 142)], fill=CYAN, width=3)
    poly = dome_poly(56, 30, 82, 146, 9, 4)
    d.polygon(poly, fill=CORAL); gd.polygon(poly, fill=mix((0, 0, 0), MINT, br))
    WALL = (110, 44, 70)
    d.rectangle([106, 112, 112, 172], fill=WALL, outline=K)
    d.rectangle([140, 112, 146, 172], fill=WALL, outline=K)
    d.rectangle([113, 112, 139, 172], fill=(14, 20, 46))
    d.polygon([(113, 132), (113, 152), (126, 142)], fill=CORAL, outline=K)
    d.polygon([(139, 132), (139, 152), (126, 142)], fill=CORAL, outline=K)
    gd.rectangle([104, 110, 148, 174], fill=mix((0, 0, 0), MINT, br * 0.6))
    img = add_glow(img, glow, 1.0, 4)
    d = ImageDraw.Draw(img)
    thumbs = t >= 32.0
    draw_john(d, JX, JY, 2, face="smile", arm="thumb" if thumbs else None)
    # pixel bookmark icon pops on "Save"
    if thumbs:
        bx, by = 104, 246
        d.polygon([(bx, by), (bx + 12, by), (bx + 12, by + 18), (bx + 6, by + 13), (bx, by + 18)], fill=YEL, outline=K)
    z = 1.12 - 0.12 * ease((t - 28.0) / 6.5)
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

def overlay_text(fr, t, si, extra):
    d = ImageDraw.Draw(fr)
    # ---- top 20% title zone ----
    if si == 0:
        f1 = font(SILK, 86); f2 = font(SILK, 132)
        text_runs(d, FW / 2, 150, [("WHY DO YOU GET", WHITE)], f1, 10)
        pop = clamp01((t - 0.1) / 0.15)
        text_runs(d, FW / 2, 245, [("HICCUPS?", YEL)], f2, 12)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP01", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY DO YOU GET ", WHITE), ("HICCUPS?", YEL)], font(SILK, 54), 8)
    fs = font(SILK, 40)
    # ---- scene labels / counters (edit captions) ----
    if si == 1:
        z = extra["z"]
        cm = 100 * 0.8 / z
        val = "1 m" if cm > 95 else f"{int(round(cm / 5) * 5)} cm"
        d.text((36, 420), "VIEW", font=font(SILK, 34), fill=MINT, stroke_width=5, stroke_fill=K)
        d.text((36, 462), val, font=font(SILK, 56), fill=WHITE, stroke_width=7, stroke_fill=K)
        d.text((36, 530), "1 m > 40 cm", font=font(SILK, 26), fill=(150, 170, 210), stroke_width=4, stroke_fill=K)
        tj = word_time("N2-1", "diaphragm,")
        if t > tj:
            d.text((560, 1150), "DIAPHRAGM", font=fs, fill=CORAL, stroke_width=6, stroke_fill=K)
    if si == 2:
        if t > word_time("N3-1", "stretches.") - 0.1:
            d.text((40, 1135), "STOMACH", font=fs, fill=CORAL, stroke_width=6, stroke_fill=K)
        if t > word_time("N3-2", "nerves."):
            d.text((20, 760), "NERVE", font=font(SILK, 32), fill=CYAN, stroke_width=5, stroke_fill=K)
        if t > word_time("N3-3", "brainstem,"):
            d.text((660, 410), "BRAIN-", font=font(SILK, 34), fill=YEL, stroke_width=5, stroke_fill=K)
            d.text((660, 450), "STEM", font=font(SILK, 34), fill=YEL, stroke_width=5, stroke_fill=K)
        if t > word_time("N3-3", "diaphragm.") - 0.2:
            d.text((640, 960), "DIAPHRAGM", font=font(SILK, 34), fill=CORAL, stroke_width=5, stroke_fill=K)
    if si == 3:
        text_runs(d, FW * 0.25, 400, [("HICCUP", CORAL)], font(SILK, 46), 6)
        text_runs(d, FW * 0.75, 400, [("BLINK", YEL)], font(SILK, 46), 6)
        c = extra["c"]
        if t >= T_SLOW - 0.1 and t < T_SNAP + 1.2:
            text_runs(d, FW / 2, 340, [("SLOW-MO", MINT)], font(SILK, 30), 5)
        if t >= T_SLOW:
            ms = int(round(35 * c))
            text_runs(d, FW * 0.25, 1300 - 30 if False else 470, [(f"~{ms} ms", WHITE if c < 1 else YEL)], font(SILK, 54), 7)
        if T_SNAP <= t < T_SNAP + 1.4:
            text_runs(d, FW * 0.75, 470, [("still", WHITE)], font(SILK, 36), 5)
            text_runs(d, FW * 0.75, 512, [("closing...", WHITE)], font(SILK, 36), 5)
        if t >= T_HIC and t < T_HIC + 1.1:
            k = clamp01((t - T_HIC) / 0.12)
            sz = int(90 + 60 * k)
            text_runs(d, FW * 0.25, 560, [("HIC!", YEL)], font(SILK, sz), 12)
    # ---- word-synced subtitles ----
    ch = None
    for c in CHUNKS:
        if c[0][0] - 0.02 <= t < c[-1][1] + 0.35:
            ch = c
    if ch is not None and ch[0][4] != 0:
        nxt = [c for c in CHUNKS if c[0][0] > ch[0][0]]
        if nxt and t >= nxt[0][0][0] - 0.02:
            ch = None
    if ch is not None and ch[0][4] != 0 and not (si == 3 and T_SLOW <= t < T_SNAP + 1.4 and False):
        f = font(POP, 74)
        runs = []
        for (w0, w1, w, kw, li) in ch:
            if t >= w0 - 0.02:
                runs.append((w + " ", YEL if kw else WHITE))
            else:
                runs.append((w + " ", None))
        widths = [d.textlength(r[0], font=f) for r in runs]
        x = FW / 2 - (sum(widths) - d.textlength(" ", font=f)) / 2
        y = 1238
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t); fr = upscale_crop(img, 1.0 + 0.06 * ease(t / 2.2))
    elif si == 1:
        img, z = scene2(t); extra["z"] = z; fr = upscale_crop(img)
    elif si == 2:
        img = scene3(t); fr = upscale_crop(img, 1.0 + 0.08 * ease((t - 8) / 11.4), cyf=0.4)
    elif si == 3:
        img, sh, c, left, lid = scene4(t); extra.update(c=c); fr = upscale_crop(img, 1.0, shake=sh)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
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
