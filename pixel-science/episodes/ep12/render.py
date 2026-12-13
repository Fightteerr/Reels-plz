# EP12 (why an octopus has three hearts) - built from the ep11 template (engine/fx.py hooks).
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
    ("N1-1", 0.20, "This octopus has 3 hearts, and blue blood.", {"3", "blue"}),
    ("N1-2", 2.80, "Why three? Guess.", {"three?", "Guess."}),
    ("N2-1", 3.95, "Zoom in. Two hearts just pump blood through the gills.", {"Two", "gills."}),
    ("N3-1", 6.75, "The third heart pumps it to the rest of the body.", {"third", "body."}),
    ("N3-2", 9.05, "And it's blue because it carries oxygen with copper, not iron like ours.", {"blue", "copper,", "iron"}),
    ("N4-1", 12.95, "But here's the weird part. When it swims, that body heart stops beating.", {"weird", "swims,", "stops"}),
    ("N4-2", 16.75, "So octopuses would rather crawl.", {"crawl."}),
    ("N5-1", 18.95, "3 hearts, and 2 of them only work the gills.", {"3", "2", "gills."}),
    ("N5-2", 21.75, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"3": 5, "2": 3}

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

T_3 = word_time("N1-1", "3")
T_BLUE = word_time("N1-1", "blue")
T_WHY = word_time("N1-2", "Why")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_TWO = word_time("N2-1", "Two")
T_GILLS = word_time("N2-1", "gills.")
T_THIRD = word_time("N3-1", "third")
T_BODY = word_time("N3-1", "body.")
T_BLUE2 = word_time("N3-2", "blue")
T_COPPER = word_time("N3-2", "copper,")
T_IRON = word_time("N3-2", "iron")
T_WEIRD = word_time("N4-1", "weird")
T_SWIMS = word_time("N4-1", "swims,")
T_STOPS = word_time("N4-1", "stops")
T_CRAWL = word_time("N4-2", "crawl.")
T_H3 = word_time("N5-1", "3")
T_H2 = word_time("N5-1", "2")
T_SAVE = word_time("N5-2", "Save")

S3B, S4B, S5B = 8.95, 16.65, 21.65
SCENES = [(0.0, 3.85), (3.85, 6.65), (6.65, 12.85), (12.85, 18.85), (18.85, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
OCT = (238, 108, 92); OCTD = (176, 62, 70); OCTL = (255, 168, 150)
XR = (60, 40, 80)       # x-ray mantle fill
BLOOD = CYAN
REDB = (220, 50, 60)
SAND = (120, 98, 70); SANDD = (88, 70, 52)

def beat(t, rate=1.5, ph=0.0):
    x = (t * rate + ph) % 1
    return math.exp(-x * 9)

def heart(d, gd, cx, cy, s, col, glow_col=None):
    r = 3.2 * s
    d.ellipse([cx - 2 * r, cy - r, cx, cy + r], fill=col, outline=K)
    d.ellipse([cx, cy - r, cx + 2 * r, cy + r], fill=col, outline=K)
    d.polygon([(cx - 2 * r + 0.5, cy + 0.3 * r), (cx + 2 * r - 0.5, cy + 0.3 * r), (cx, cy + 2.6 * r)], fill=col, outline=K)
    d.polygon([(cx - 2 * r + 1.5, cy + 0.2 * r), (cx + 2 * r - 1.5, cy + 0.2 * r), (cx, cy + 2.4 * r)], fill=col)
    d.rectangle([cx - 1.3 * r, cy - 0.5 * r, cx - 0.8 * r, cy], fill=WHITE)
    if gd is not None and glow_col:
        gd.ellipse([cx - 3 * r, cy - 2 * r, cx + 3 * r, cy + 3.5 * r], fill=glow_col)

def arm_pts(cx, cy, s, i, t, mode):
    n = 12
    base_ang = math.radians(28 + i * (124 / 7))     # wide fan 28..152 deg
    L = 46 * s
    x = cx + (i - 3.5) * 4.0 * s; y = cy + 24 * s
    pts = [(x, y)]
    for j in range(1, n + 1):
        u = j / n
        if mode == "trail":      # swimming: arms stream behind (down), tight
            ang = math.radians(90 + (i - 3.5) * 3) + 0.25 * math.sin(t * 8 + i + u * 4) * u
        elif mode == "crawl":    # arms spread out sideways along the floor
            side = -1 if i < 4 else 1
            ang = math.radians(90 - side * (25 + 40 * u + (i % 4) * 6)) + 0.35 * math.sin(t * 5 + i * 1.3 + u * 3) * u
        else:
            ang = base_ang + (0.9 - 0.5 * abs(i - 3.5) / 3.5) * math.sin(t * 3.2 + i * 0.9 + u * 3.0) * u + (0.6 if i < 4 else -0.6) * u * u * 0.6
        x += math.cos(ang) * L / n; y += math.sin(ang) * L / n
        pts.append((x, y))
    return pts

def octopus(d, gd, cx, cy, s, t, xray=0.0, mode="wiggle", body_beat=True, show_hearts=True, flow=0.0, gill_flow=0.0):
    # arms (behind)
    arms = [arm_pts(cx, cy, s, i, t, mode) for i in range(8)]
    for pts in arms:
        for j, (x, y) in enumerate(pts):
            r = max(1.0, (4.8 - 3.6 * j / len(pts)) * s * 0.8)
            d.ellipse([x - r, y - r, x + r, y + r], fill=OCT if j % 3 else OCTD)
        for j in range(2, len(pts) - 1, 2):
            x, y = pts[j]
            d.point((x, y + 1), fill=OCTL)
    # blood flowing down the arms (body heart output)
    if flow > 0:
        for k, pts in enumerate(arms):
            ph = (t * 1.3 + k * 0.13) % 1
            j = int(ph * (len(pts) - 1))
            x, y = pts[j]
            d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=BLOOD)
            if gd is not None:
                gd.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(20, 70, 100))
    # mantle
    rx, ry = 26 * s, 30 * s
    my = cy - 2 * s
    body_col = mix(OCT, XR, xray)
    d.ellipse([cx - rx, my - ry, cx + rx, my + ry + 6 * s], fill=body_col, outline=K)
    if xray < 0.5:
        d.ellipse([cx - rx * 0.55, my - ry * 0.8, cx - rx * 0.15, my - ry * 0.45], fill=OCTL)
        for (u, v) in [(0.3, -0.3), (-0.4, 0.2), (0.5, 0.35), (0.0, -0.6)]:
            d.ellipse([cx + u * rx - 1.5 * s, my + v * ry - 1.5 * s, cx + u * rx + 1.5 * s, my + v * ry + 1.5 * s], fill=OCTD)
    else:
        for yy in range(int(my - ry) + 2, int(my + ry), 3):
            for xx in range(int(cx - rx) + 2, int(cx + rx), 4):
                if ((xx - cx) / rx) ** 2 + ((yy - my - 3 * s) / (ry + 3 * s)) ** 2 < 0.85 and (xx // 4 + yy // 3) % 2 == 0:
                    d.point((xx, yy), fill=mix(XR, OCT, 0.35))
    # eyes
    ey = cy + 18 * s
    for ex in (cx - 11 * s, cx + 11 * s):
        d.ellipse([ex - 5 * s, ey - 4 * s, ex + 5 * s, ey + 4 * s], fill=WHITE, outline=K)
        d.rectangle([ex - 3 * s, ey - 1 * s, ex + 3 * s, ey + 1 * s], fill=K)
    if not show_hearts:
        return
    a = 0.35 + 0.65 * xray   # how visible the organs are
    # gills (feathery)
    for side in (-1, 1):
        gx = cx + side * 15 * s; gy0 = my - 6 * s
        col = mix(body_col, MINT, a)
        d.line([(gx, gy0), (gx, gy0 + 16 * s)], fill=col, width=max(1, int(s)))
        for j in range(5):
            yy = gy0 + 2 * s + j * 3 * s
            d.line([(gx - 3 * s, yy - s), (gx, yy), (gx + 3 * s, yy - s)], fill=col)
    # gill-flow particles: loop gill heart -> up gill -> back
    if gill_flow > 0:
        for side in (-1, 1):
            gx = cx + side * 15 * s
            for k in range(4):
                ph = (t * 1.1 + k / 4) % 1
                yy = my + 14 * s - ph * 22 * s
                xx = gx + side * 3 * s * math.sin(ph * math.pi)
                d.rectangle([xx - 1, yy - 1, xx + 1, yy + 1], fill=BLOOD)
                if gd is not None:
                    gd.ellipse([xx - 3, yy - 3, xx + 3, yy + 3], fill=(20, 70, 100))
    # hearts: 2 gill hearts (mint) + body heart (yellow)
    gb = beat(t, 1.6)
    hs = (0.55 + 0.12 * gb) * s
    for side in (-1, 1):
        heart(d, gd, cx + side * 15 * s, my + 13 * s, hs, mix(body_col, MINT, a), (30, 90, 70) if xray > 0.3 else None)
    bb = beat(t, 1.6, 0.5) if body_beat else 0.0
    heart(d, gd, cx, my + 2 * s, (0.8 + 0.18 * bb) * s, mix(body_col, YEL, a) if body_beat else mix(body_col, (120, 120, 130), a),
          (100, 90, 20) if xray > 0.3 and body_beat else None)

def bubbles(d, t, x, y, n=5, spread=10):
    for j in range(n):
        ph = (t * 0.9 + j / n) % 1
        bx = x + spread * math.sin(j * 2.1 + t * 2)
        by = y - ph * 60
        d.ellipse([bx - 2, by - 2, bx + 2, by + 2], outline=mix(CYAN, NAVY, ph * 0.7))

def ecg(d, gd, x0, y0, x1, h, t, stop_t=None):
    d.rectangle([x0 - 2, y0 - h - 4, x1 + 2, y0 + 6], fill=(6, 22, 20), outline=MINT)
    pts = []
    for x in range(x0, x1 + 1):
        tt = t - (x1 - x) / 60.0
        if stop_t is not None and tt > stop_t:
            v = 0.0
        else:
            ph = (tt * 1.6) % 1
            v = 1.0 if 0.10 < ph < 0.14 else (-0.4 if 0.14 <= ph < 0.18 else (0.25 * math.sin((ph - 0.35) / 0.2 * math.pi) if 0.35 < ph < 0.55 else 0.0))
        pts.append((x, y0 - h * 0.35 - v * h * 0.55))
    flat = stop_t is not None and t > stop_t + 0.1
    d.line(pts, fill=CORAL if flat else MINT, width=1)
    if gd is not None:
        gd.rectangle([x0, y0 - h, x1, y0], fill=(40, 20, 20) if flat else (10, 50, 40))

def drop(d, cx, cy, s, col):
    d.polygon([(cx, cy - 12 * s), (cx - 8 * s, cy + 2 * s), (cx + 8 * s, cy + 2 * s)], fill=col, outline=K)
    d.ellipse([cx - 8 * s, cy - 6 * s, cx + 8 * s, cy + 10 * s], fill=col, outline=K)
    d.polygon([(cx - 7 * s, cy + 1 * s), (cx + 7 * s, cy + 1 * s), (cx, cy - 11 * s)], fill=col)
    d.rectangle([cx - 4 * s, cy - 1 * s, cx - 2 * s, cy + 3 * s], fill=WHITE)

def tile(d, x, y, sym, col):
    d.rectangle([x, y, x + 26, y + 26], fill=col, outline=K)
    d.rectangle([x + 2, y + 2, x + 24, y + 24], outline=WHITE)
    f = font(SILK, 12)
    d.text((x + 13 - d.textlength(sym, font=f) / 2, y + 5), sym, font=f, fill=K)

def scene1(t):
    """octopus wiggling with 3 hearts beating visible through its skin from frame 0."""
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    bubbles(d, t, 30, 200, 4); bubbles(d, t + 0.4, 150, 180, 4)
    bob = 3 * math.sin(t * 2.4)
    octopus(d, gd, 88, 120 + bob, 1.45, t, xray=0.3 + 0.35 * ease((t - 1.0) / 1.5), flow=1.0 if t > T_BLUE - 0.1 else 0.0)
    if t > T_WHY - 0.1:
        ph = (t * 1.4) % 1
        if ph < 0.8:
            qmark(d, gd, 142, 96 - int(ph * 5), CORAL)
            qmark(d, gd, 22, 96 - int(ph * 5), CORAL)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_3 - 0.1 < t < T_3 + 1.2 or t > T_WHY else "neutral"
    draw_john(d, JX + 6, JY + 14, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    za = ease((t - t0) / 0.9)
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    s = 1.45 + 0.75 * za
    cy = 120 + 12 * za
    octopus(d, gd, 88, cy, s, t, xray=0.8 + 0.2 * za, gill_flow=1.0 if t > T_TWO - 0.1 else 0.0)
    if t > T_TWO - 0.05:
        # arrows to the two gill hearts
        my = cy - 2 * s
        for side in (-1, 1):
            hx = 88 + side * 15 * s; hy = my + 13 * s
            ph = (t * 3) % 1
            ax = hx + side * (22 + 3 * ph)
            d.polygon([(ax, hy), (ax + side * 8, hy - 5), (ax + side * 8, hy + 5)], fill=MINT, outline=K)
    img = add_glow(img, glow, 1.3, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_GILLS else "surprised", arm="thumb" if t > T_GILLS else None)
    return img, za, ("zoom" if t < t0 + 1.0 else "reveal")

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        octopus(d, gd, 88, 118, 1.6, t, xray=1.0, flow=1.0 if t > T_THIRD else 0.3, gill_flow=0.0)
        if t > T_THIRD - 0.1:
            ph = (t * 3) % 1
            my = 118 - 3.2
            d.polygon([(88 + 30 + 3 * ph, my + 3), (88 + 38 + 3 * ph, my - 2), (88 + 38 + 3 * ph, my + 8)], fill=YEL, outline=K)
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_THIRD else "neutral")
        return img, {"part": "a"}
    # b: split screen - our blood (iron, red) vs octopus blood (copper, blue)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    k1 = ease((t - S3B) / 0.4)
    d.rectangle([0, 70, 89, 226], fill=(40, 14, 26)); d.rectangle([91, 70, W, 226], fill=(10, 26, 48))
    d.line([(90, 70), (90, 226)], fill=WHITE)
    bob = 2 * math.sin(t * 4)
    drop(d, 45, 132 + bob, 1.6 * k1 + 0.01, REDB)
    drop(d, 135, 132 - bob, 1.6 * k1 + 0.01, CYAN)
    gd.ellipse([105, 100, 165, 170], fill=(20, 70, 110))
    if t > T_COPPER - 0.15:
        tile(d, 122, 170, "Cu", (226, 140, 80))
        burst(d, gd, 135, 183, (t - T_COPPER + 0.15) / 0.4, YEL, 14)
    if t > T_IRON - 0.15:
        tile(d, 32, 170, "Fe", (170, 170, 184))
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_COPPER else "surprised")
    return img, {"part": "b"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    if t < S4B:
        # swimming: jets up-right across the screen, body heart flatlines
        sw = clamp01((t - T_SWIMS + 0.2) / 3.0)
        x = 70 + 30 * sw + 3 * math.sin(t * 6); y = 130 - 12 * sw
        if t > T_SWIMS - 0.2:
            for j in range(5):   # jet water trail
                ph = (t * 3 + j / 5) % 1
                d.ellipse([x - 2 - 6 * ph + j, y + 70 + 26 * ph - 2, x + 2 + j, y + 70 + 26 * ph + 2], outline=mix(CYAN, TEALBG, ph))
        octopus(d, gd, x, y, 1.25, t, xray=0.85, mode="trail" if t > T_SWIMS - 0.2 else "wiggle",
                body_beat=t < T_STOPS)
        ecg(d, gd, 14, 222, 120, 26, t, stop_t=T_STOPS)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_WEIRD else "neutral")
        return img, {"part": "a"}
    # b: crawling along the sea floor, heart beating again
    d.rectangle([0, 206, W, 232], fill=SAND)
    for xx in range(0, W, 6):
        d.point((xx + (xx // 6) % 3, 210 + (xx // 6) % 4 * 4), fill=SANDD)
    x = 60 + 18 * clamp01((t - S4B) / 2.2)
    octopus(d, gd, x, 148 + 1.5 * math.sin(t * 5), 1.05, t, xray=0.6, mode="crawl")
    img = add_glow(img, glow, 1.1, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile")
    return img, {"part": "b"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S5B:
        k = [ease((t - SCENES[4][0] - 0.25 * i) / 0.3) for i in range(3)]
        for i, (hx, col, ph) in enumerate([(40, MINT, 0.0), (90, YEL, 0.5), (140, MINT, 0.0)]):
            if k[i] > 0:
                bb = beat(t, 1.6, ph)
                heart(d, gd, hx, 124, (2.0 + 0.3 * bb) * k[i] + 0.01, col, (60, 60, 30))
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_H2 else "neutral")
        return img, 1.0
    octopus(d, gd, 46, 196, 0.6, t, xray=0.0, show_hearts=False)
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
        u = 1.0 if COVER else ease((t - 0.0) / 0.45)
        n = int(round(3 * u))
        text_runs(d, FW / 2, 110, [("OCTOPUS HEARTS", WHITE)], fit(d, "OCTOPUS HEARTS", 1000, 90), 10)
        text_runs(d, FW / 2, 215, [(f"{n} HEARTS", YEL if u >= 1 else CORAL)], fit(d, "3 HEARTS", 1000, 110), 12)
        if t < T_WHY - 0.05 or COVER:
            if t > 0.5 or COVER:
                label(d, FW / 2, 400, "+ BLUE BLOOD", CYAN, 60, center=True)
        else:
            k = min(1.0, (t - T_WHY + 0.05) / 0.15)
            label(d, FW / 2, 400, "WHY 3? GUESS", CORAL, int(44 + 26 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP12", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY 3 ", YEL), ("HEARTS?", WHITE)], fit(d, "WHY 3 HEARTS?", 1020, 70), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["10 CM", "5 CM", "INSIDE"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            if t > T_TWO - 0.05:
                k = min(1.0, (t - T_TWO + 0.05) / 0.15)
                label(d, FW / 2, 390, "2 GILL HEARTS", MINT, int(54 + 16 * k), center=True)
            if t > T_GILLS - 0.1:
                label(d, FW / 2, 480, "PUMP BLOOD -> GILLS", WHITE, 46, center=True)
    if si == 2:
        if extra["part"] == "a":
            label(d, FW / 2, 390, "HEART #3", YEL, 64, center=True)
            if t > T_BODY - 0.25:
                label(d, FW / 2, 480, "-> WHOLE BODY", WHITE, 54, center=True)
        else:
            label(d, FW / 2, 390, "WHY BLUE?", WHITE, 64, center=True)
            label(d, FW * 0.25, 540, "US", CORAL, 48, center=True)
            label(d, FW * 0.75, 540, "OCTOPUS", CYAN, 44, center=True)
            if t > T_COPPER - 0.1:
                label(d, FW * 0.75, 1190, "COPPER", YEL, 42, center=True)
            if t > T_IRON - 0.1:
                label(d, FW * 0.25, 1190, "IRON", WHITE, 42, center=True)
    if si == 3:
        if extra["part"] == "a":
            if t < T_SWIMS - 0.1:
                label(d, FW / 2, 390, "THE WEIRD PART", CORAL, 60, center=True)
            else:
                label(d, FW / 2, 390, "WHEN IT SWIMS...", WHITE, 58, center=True)
            if t > T_STOPS - 0.05:
                k = min(1.0, (t - T_STOPS + 0.05) / 0.15)
                label(d, FW / 2, 480, "BODY HEART STOPS!", CORAL, int(44 + 12 * k), center=True)
                label(d, 760, 1180, "0 BPM", CORAL, 44)
        else:
            k = min(1.0, max(0.0, (t - T_CRAWL + 0.1) / 0.15))
            label(d, FW / 2, 390, "SO IT CRAWLS", YEL, int(56 + 10 * k), center=True)
            label(d, FW / 2, 480, "CRAWL > SWIM", WHITE, 52, center=True)
    if si == 4:
        if t < S5B:
            label(d, FW * 0.22, 1000, "GILL", MINT, 40, center=True)
            label(d, FW * 0.5, 1000, "BODY", YEL, 40, center=True)
            label(d, FW * 0.78, 1000, "GILL", MINT, 40, center=True)
            label(d, FW / 2, 390, "3 HEARTS", WHITE, 70, center=True)
            if t > T_H2 - 0.1:
                label(d, FW / 2, 480, "2 JUST FOR GILLS", MINT, 52, center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "OCTOPUS CARD", ["2 GILL HEARTS + 1 BODY", "BLUE BLOOD = COPPER", "SWIMS? HEART PAUSES"], SILK)
    if si > 0 and not COVER:
        fx.progress_bar(d, t, DUR)
    if not COVER:
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 3.8))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.03)
    elif si == 3:
        img, st = scene4(t); extra.update(st)
        sh = ((1 if int(t * 30) % 2 else -1), 0) if 0 < t - T_STOPS < 0.25 else (0, 0)
        fr = upscale_crop(img, 1.0, shake=sh)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    fr = Image.fromarray(a)
    CUTS = [s for (s, _) in SCENES[1:]] + [S3B, S4B, S5B, SCENES[1][0] + 1.0, T_SWIMS]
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
