# EP13 (why do we get goosebumps?) - built from the ep12 template (engine/fx.py hooks).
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
    ("N1-1", 0.20, "Your skin has about 5 million tiny hair muscles.", {"5", "million", "muscles."}),
    ("N1-2", 2.94, "So why do they fire? Guess.", {"why", "Guess."}),
    ("N2-1", 4.77, "Zoom in. Every hair has its own little muscle.", {"Every", "muscle."}),
    ("N2-2", 6.93, "Cold or scared, it yanks the hair upright.", {"Cold", "scared,", "upright."}),
    ("N3-1", 9.41, "That bump is a goosebump. It's a leftover from our furry ancestors.", {"goosebump.", "leftover", "furry"}),
    ("N3-2", 12.97, "Fluffed-up fur traps warm air, and makes a scared animal look bigger.", {"warm", "air,", "bigger."}),
    ("N4-1", 16.61, "But here's the weird part. In mice, the same nerve also wakes up hair stem cells.", {"weird", "mice,", "stem"}),
    ("N4-2", 20.72, "Long cold spells, new hair.", {"cold", "new", "hair."}),
    ("N5-1", 22.50, "Goosebumps are a fur trick, with no fur left.", {"fur", "trick,", "no"}),
    ("N5-2", 24.98, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"5": 4}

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

T_5 = word_time("N1-1", "5")
T_MUSC = word_time("N1-1", "muscles.")
T_WHY = word_time("N1-2", "why")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_EVERY = word_time("N2-1", "Every")
T_MUSCLE = word_time("N2-1", "muscle.")
T_COLD = word_time("N2-2", "Cold")
T_SCARED = word_time("N2-2", "scared,")
T_YANK = word_time("N2-2", "yanks")
T_UPRIGHT = word_time("N2-2", "upright.")
T_GOOSE = word_time("N3-1", "goosebump.")
T_LEFT = word_time("N3-1", "leftover")
T_FLUFF = word_time("N3-2", "Fluffed-up")
T_WARM = word_time("N3-2", "warm")
T_MAKES = word_time("N3-2", "makes")
T_BIGGER = word_time("N3-2", "bigger.")
T_WEIRD = word_time("N4-1", "weird")
T_MICE = word_time("N4-1", "mice,")
T_NERVE = word_time("N4-1", "nerve")
T_WAKES = word_time("N4-1", "wakes")
T_STEM = word_time("N4-1", "stem")
T_LONG = word_time("N4-2", "Long")
T_NEW = word_time("N4-2", "new")
T_TRICK = word_time("N5-1", "trick,")
T_NO = word_time("N5-1", "no")
T_SAVE = word_time("N5-2", "Save")

S2Z = 4.67 + 0.6          # end of the zoom-into-the-arm shot
S3A2 = T_LEFT - 0.1       # sub-cut: furry ancestor
S3B = 12.92               # fluffy critter: warm air
S3C = T_MAKES - 0.1       # sub-cut: look bigger
S4B = 20.67               # mouse grows new hair
S5B = 24.88               # save card
SCENES = [(0.0, 4.67), (4.67, 9.31), (9.31, 16.51), (16.51, 22.40), (22.40, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
SKIND = (200, 150, 116)
SKINL = (255, 222, 190)
HAIR = (182, 128, 84)
DERM = (206, 128, 128)
DERMD = (176, 100, 108)
MUSC = (232, 84, 96)
FUR = (196, 142, 92); FURD = (140, 96, 62); FURL = (236, 196, 146)
MOUSE = (150, 150, 168); MOUSED = (104, 104, 124)

def snow(d, t, n=14, y0=66, y1=232, seed=3, speed=1.0):
    for j in range(n):
        ph = (t * 0.22 * speed + j * 0.137) % 1
        x = (j * 53 + 17) % W - 12 * ph * speed + 3 * math.sin(t * 2 + j)
        y = y0 + (y1 - y0) * ph
        c = WHITE if j % 3 else CYAN
        d.point((x % W, y), fill=c)
        if j % 4 == 0:
            d.point(((x + 1) % W, y), fill=c); d.point((x % W, y + 1), fill=c)

def wind(d, t, ys=(88, 100, 178, 196)):
    for j, y in enumerate(ys):
        ph = (t * 1.6 + j * 0.31) % 1
        x = W + 10 - ph * (W + 40)
        d.line([(x, y), (x + 12, y)], fill=mix(CYAN, NAVY, 0.3))

def hair_k(t, i, start=0.15, step=0.035, rise=0.22):
    return ease((t - start - step * i) / rise)

def arm(d, gd, t, start=0.15, tremble=True, k_override=None, hair_len=1.0):
    """forearm seen from the side, filling the frame; hairs stand up in a wave, bumps pop."""
    top = lambda x: 118 - 4 * math.sin((x + 10) / 210 * math.pi)
    poly = [(x, top(x)) for x in range(-4, W + 6, 4)] + [(W + 6, 172), (-4, 176)]
    d.polygon(poly, fill=SKIN)
    d.polygon([(x, 160 + 3 * math.sin(x / 40)) for x in range(-4, W + 6, 4)] + [(W + 6, 172), (-4, 176)], fill=SKIND)
    d.line([(x, top(x)) for x in range(-4, W + 6, 4)], fill=K)
    d.line([(-4, 176), (W + 6, 172)], fill=K)
    for i in range(24):   # hairs on the top edge (silhouette)
        x = 4 + i * 7.4
        k = k_override if k_override is not None else hair_k(t, i, start)
        jit = (0.10 * math.sin(t * 40 + i * 1.7)) if tremble and k > 0.9 else 0.0
        ang = math.radians(-12 - 76 * k) + jit
        y = top(x) - 1.6 * k
        L = 13 * hair_len
        d.line([(x, y), (x + L * math.cos(ang), y + L * math.sin(ang))], fill=HAIR)
        if k > 0.05:
            r = 1.8 * k
            d.ellipse([x - r - 0.5, y - r + 0.8, x + r + 0.5, y + r + 0.8], fill=SKINL)
    for row, y in enumerate((130, 141, 152)):   # surface hairs + bumps
        for i in range(12):
            x = 8 + i * 14.5 + (7 if row % 2 else 0)
            idx = int(x / 7.4)
            k = k_override if k_override is not None else hair_k(t, idx, start)
            if k > 0.05:
                r = 1.9 * k
                d.ellipse([x - r, y - r, x + r, y + r], fill=SKINL)
                d.point((x, y + r + 0.5), fill=SKIND)
            ang = math.radians(-12 - 70 * k)
            L = 6 * hair_len
            d.line([(x, y), (x + L * math.cos(ang), y + L * math.sin(ang))], fill=HAIR)

def xsec(d, gd, t, k, nerve=0.0, stem=0.0, pulses=False, scale_shift=0):
    """skin cross-section: one hair follicle + its arrector pili muscle (+ optional nerve and stem cells)."""
    SY = 122
    P = (92, SY - 6 * k)
    th = math.radians(42 + 44 * k)
    dx, dy = math.cos(th), -math.sin(th)      # hair direction (up-right)
    bump = lambda x: 9 * k * math.exp(-((x - P[0]) / 16) ** 2)
    d.rectangle([0, SY + 10, W, 230], fill=DERM)
    for yy in range(SY + 12, 230, 3):
        for xx in range((yy // 3) % 2 * 2, W, 4):
            if (xx * 7 + yy * 3) % 11 == 0:
                d.point((xx, yy), fill=DERMD)
    top = [(x, SY - bump(x)) for x in range(-2, W + 4, 2)]
    d.polygon(top + [(x, y + 11) for (x, y) in top[::-1]], fill=SKIN)
    d.line(top, fill=K)
    d.line([(x, y + 11) for (x, y) in top], fill=SKIND)
    d.line([(0, 230), (W, 230)], fill=DERMD)
    # follicle (tube under skin) + bulb
    L = 78
    B = (P[0] - dx * L, P[1] - dy * L)
    d.line([P, B], fill=(120, 70, 66), width=7)
    d.line([P, B], fill=(236, 176, 150), width=3)
    d.ellipse([B[0] - 6, B[1] - 5, B[0] + 6, B[1] + 6], fill=(120, 70, 66), outline=K)
    # hair shaft
    d.line([(B[0], B[1]), (P[0] + dx * 44, P[1] + dy * 44)], fill=HAIR, width=2)
    # arrector pili: from mid follicle to anchor just under the skin, on the underside
    M = (P[0] - dx * 44, P[1] - dy * 44)
    A = (P[0] + 34, SY + 14)
    w = int(4 + 3 * k)
    d.line([M, A], fill=K, width=w + 2)
    d.line([M, A], fill=mix(MUSC, YEL, 0.25 * k), width=w)
    for j in range(1, 5):
        u = j / 5
        d.point((M[0] + (A[0] - M[0]) * u, M[1] + (A[1] - M[1]) * u), fill=(150, 40, 60))
    if gd is not None and k > 0.3:
        gd.line([M, A], fill=(90, 30, 30), width=10)
    # stem cells (bulge, just below where the muscle attaches)
    Sx, Sy = P[0] - dx * 54, P[1] - dy * 54
    if stem > 0:
        for j, (ox, oy) in enumerate([(-6, -2), (-7, 4), (-4, 9), (2, 8)]):
            gl = 0.5 + 0.5 * math.sin(t * 8 + j) if stem > 0.9 else 0.0
            col = mix(MINT, WHITE, 0.4 * gl) if stem > 0.9 else mix(DERM, MINT, stem)
            d.ellipse([Sx + ox - 3, Sy + oy - 3, Sx + ox + 3, Sy + oy + 3], fill=col, outline=K)
            if gd is not None and stem > 0.9:
                gd.ellipse([Sx + ox - 7, Sy + oy - 7, Sx + ox + 7, Sy + oy + 7], fill=(20, 90, 70))
    # sympathetic nerve: from bottom right to the muscle, one branch to the stem cells
    if nerve > 0:
        n1 = [(W + 2, 222), (150, 214), (128, 196), ((M[0] + A[0]) / 2 + 4, (M[1] + A[1]) / 2 + 4)]
        n2 = [(128, 196), (100, 204), (Sx + 6, Sy + 10)]
        cut = nerve
        for path in (n1, n2):
            d.line(path, fill=K, width=4)
            d.line(path, fill=YEL, width=2)
        if pulses:
            for path in (n1, n2):
                segs = list(zip(path[:-1], path[1:]))
                for q in range(3):
                    ph = (t * 1.4 + q / 3) % 1
                    si = min(len(segs) - 1, int(ph * len(segs)))
                    u = ph * len(segs) - si
                    (x0, y0), (x1, y1) = segs[si]
                    x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
                    d.rectangle([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=WHITE)
                    if gd is not None:
                        gd.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(110, 100, 20))
    return P, M, A, (Sx, Sy)

def critter(d, gd, cx, cy, s, t, puff=0.0, warm=False, scared=False):
    """original fluffy round mammal; fur length grows with puff."""
    R = 18 * s
    n = 44
    for j in range(n):
        a = j / n * 2 * math.pi
        flen = (3 + 10 * puff) * s * (0.85 + 0.15 * math.sin(j * 2.3))
        wob = 0.08 * math.sin(t * 6 + j) * (1 - puff * 0.5)
        x0 = cx + math.cos(a) * R * 0.85; y0 = cy + math.sin(a) * R * 0.85
        x1 = cx + math.cos(a + wob) * (R + flen); y1 = cy + math.sin(a + wob) * (R + flen)
        d.line([(x0, y0), (x1, y1)], fill=FURD if j % 2 else FUR, width=2)
        d.point((x1, y1), fill=FURL)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=FUR)
    # ears
    for side in (-1, 1):
        ex = cx + side * R * 0.55; ey = cy - R * 0.8
        d.polygon([(ex - 5 * s, ey + 3 * s), (ex + 5 * s, ey + 3 * s), (ex + side * 2 * s, ey - 8 * s - 4 * puff * s)], fill=FURD, outline=K)
    # face
    for side in (-1, 1):
        x = cx + side * 6 * s; y = cy - 2 * s
        if scared:
            d.ellipse([x - 3 * s, y - 3 * s, x + 3 * s, y + 3 * s], fill=WHITE, outline=K)
            d.rectangle([x - 0.8 * s, y - 0.8 * s, x + 0.8 * s, y + 0.8 * s], fill=K)
        else:
            d.rectangle([x - 1.2 * s, y - 1.2 * s, x + 1.2 * s, y + 1.2 * s], fill=K)
    d.rectangle([cx - 1.5 * s, cy + 3 * s, cx + 1.5 * s, cy + 5 * s], fill=BLUSH)
    if scared:
        d.rectangle([cx - 3 * s, cy + 8 * s, cx + 3 * s, cy + 10 * s], fill=K)
    if warm and puff > 0.3:
        for j in range(16):   # warm air trapped in the fur layer
            a = j / 16 * 2 * math.pi + t * 0.6
            rr = R + (2 + 6 * puff) * s * (0.6 + 0.4 * math.sin(t * 3 + j))
            x = cx + math.cos(a) * rr; y = cy + math.sin(a) * rr
            d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=YEL if j % 2 else CORAL)
            if gd is not None:
                gd.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(110, 70, 20))

def mouse(d, gd, cx, cy, t, grow):
    d.line([(cx + 26, cy + 8), (cx + 40, cy + 4 + 3 * math.sin(t * 4)), (cx + 52, cy + 10)], fill=BLUSH, width=2)
    d.ellipse([cx - 30, cy - 16, cx + 30, cy + 16], fill=MOUSE, outline=K)
    d.ellipse([cx - 44, cy - 10, cx - 18, cy + 12], fill=MOUSE, outline=K)
    d.ellipse([cx - 34, cy - 24, cx - 20, cy - 8], fill=MOUSE, outline=K)
    d.ellipse([cx - 31, cy - 21, cx - 23, cy - 11], fill=BLUSH)
    d.rectangle([cx - 38, cy - 4, cx - 36, cy - 2], fill=K)
    d.rectangle([cx - 46, cy + 1, cx - 44, cy + 3], fill=BLUSH)
    # shaved patch on the back regrowing
    px0, px1, py = cx - 10, cx + 20, cy - 12
    d.rectangle([px0, py, px1, py + 10], fill=(232, 176, 170))
    for i in range(10):
        x = px0 + 1.5 + i * 3
        L = 1 + 9 * grow * (0.8 + 0.2 * math.sin(i * 1.7))
        d.line([(x, py + 8), (x + 1, py + 8 - L)], fill=MOUSED if i % 2 else (196, 196, 210))
    if gd is not None and grow > 0.05:
        gd.rectangle([px0 - 3, py - 8, px1 + 3, py + 10], fill=(20, 70, 55))
    d.rectangle([cx - 20, cy + 14, cx - 16, cy + 18], fill=MOUSED)
    d.rectangle([cx + 12, cy + 14, cx + 16, cy + 18], fill=MOUSED)

def shiver(t):
    return int(round(math.sin(t * 50)))

def scene1(t):
    """arm hairs standing up in a wave from frame 0, goosebumps popping, cold wind."""
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    snow(d, t, 16); wind(d, t)
    arm(d, gd, t, start=0.05)
    if t > T_WHY - 0.1:
        ph = (t * 1.4) % 1
        if ph < 0.8:
            qmark(d, gd, 146, 188 - int(ph * 5), CORAL)
            qmark(d, gd, 18, 188 - int(ph * 5), CORAL)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if t < 1.6 or t > T_WHY else "neutral"
    draw_john(d, JX + 6 + shiver(t), JY + 14, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S2Z:
        za = ease((t - t0) / 0.6)
        arm(d, gd, t, k_override=1.0)
        img = add_glow(img, glow, 1.0, 3)
        return img, za, "zoom"
    k = ease((t - T_YANK + 0.05) / 0.45)
    if t < T_COLD:
        k = 0.0
    if T_COLD <= t < T_YANK:
        k = 0.12 * (0.5 + 0.5 * math.sin(t * 30))   # twitch
    if t > T_COLD - 0.1:
        snow(d, t, 10, 66, 112)
    P, M, A, _ = xsec(d, gd, t, k)
    if t > T_EVERY - 0.05 and t < T_COLD:
        ph = (t * 3) % 1
        ax, ay = (M[0] + A[0]) / 2, (M[1] + A[1]) / 2 + 12
        d.polygon([(ax, ay + 2 + 2 * ph), (ax - 5, ay + 10 + 2 * ph), (ax + 5, ay + 10 + 2 * ph)], fill=YEL, outline=K)
    if t > T_SCARED - 0.1 and t < T_UPRIGHT + 0.6:
        # tiny scared emoji face next to the snowflake: cold OR fear
        fxx, fyy = 30, 90
        d.ellipse([fxx - 7, fyy - 7, fxx + 7, fyy + 7], fill=YEL, outline=K)
        d.rectangle([fxx - 4, fyy - 3, fxx - 2, fyy - 1], fill=K); d.rectangle([fxx + 2, fyy - 3, fxx + 4, fyy - 1], fill=K)
        d.ellipse([fxx - 2, fyy + 1, fxx + 2, fyy + 5], fill=K)
    burst(d, gd, P[0], P[1] - 4, (t - T_YANK - 0.3) / 0.4, YEL, 12)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_YANK else "neutral", arm="thumb" if t > T_UPRIGHT else None)
    return img, 1.0, "xsec"

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S3A2:
        # close-up: goosebumps bulging on the skin (top-down)
        k = ease((t - SCENES[2][0]) / 0.5)
        d.rectangle([0, 84, W, 230], fill=SKIN)
        d.line([(0, 84), (W, 84)], fill=K)
        for row in range(6):
            for i in range(8):
                x = 12 + i * 22 + (11 if row % 2 else 0); y = 98 + row * 23
                pul = 0.15 * math.sin(t * 6 + i + row)
                r = (5.5 + pul) * k
                d.ellipse([x - r, y - r, x + r, y + r], fill=SKINL)
                d.arc([x - r, y - r, x + r, y + r], 20, 160, fill=SKIND)
                d.line([(x, y), (x + 1, y - 7 * k)], fill=HAIR)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile")
        return img, {"part": "a"}
    if t < S3B:
        # furry ancestor -> you (fur lost, muscles stayed)
        k = ease((t - S3A2) / 0.35)
        critter(d, gd, 48, 140, 1.2 * k + 0.01, t, puff=0.8)
        if t > T_LEFT + 0.6:
            ph = (t * 3) % 1
            d.polygon([(84 + 3 * ph, 134), (96 + 3 * ph, 140), (84 + 3 * ph, 146)], fill=YEL, outline=K)
            # bare human arm chunk with bumps
            d.rectangle([104, 124, 176, 160], fill=SKIN, outline=K)
            for i in range(5):
                x = 112 + i * 14
                d.ellipse([x - 2, 122, x + 2, 126], fill=SKINL)
                d.line([(x, 124), (x, 119)], fill=HAIR)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_LEFT + 0.6 else "neutral")
        return img, {"part": "b"}
    if t < S3C:
        # cold: fur fluffs up and traps warm air
        puff = ease((t - T_FLUFF) / 0.5)
        snow(d, t, 18, 66, 232, speed=1.3)
        critter(d, gd, 90, 140, 1.5, t, puff=puff, warm=t > T_WARM - 0.1)
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6 + shiver(t), JY + 14, 2, face="neutral")
        return img, {"part": "c"}
    # scared: puffed fur makes it look bigger to a shadowy threat
    puff = 0.4 + 0.6 * ease((t - S3C - 0.2) / 0.4)
    d.polygon([(0, 232), (0, 120), (14, 96), (34, 92), (48, 110), (52, 232)], fill=(26, 20, 52))
    blink = (t * 1.3) % 1 > 0.08
    if blink:
        d.rectangle([18, 112, 22, 115], fill=CORAL); d.rectangle([32, 112, 36, 115], fill=CORAL)
    critter(d, gd, 112, 146, 1.25, t, puff=puff, scared=True)
    if t > T_BIGGER - 0.15:
        rr = 44 + 4 * math.sin(t * 6)
        for j in range(0, 360, 20):
            a = math.radians(j)
            d.point((112 + rr * math.cos(a), 146 + rr * math.sin(a)), fill=YEL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised")
    return img, {"part": "d"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    if t < S4B:
        nerve = 1.0 if t > T_NERVE - 0.1 else 0.0
        stem = ease((t - T_WAKES) / 0.4) if t > T_WAKES else (0.35 if t > T_NERVE else 0.0)
        snow(d, t, 10, 66, 112)
        xsec(d, gd, t, 1.0, nerve=nerve, stem=stem, pulses=t > T_NERVE)
        if t > T_MICE - 0.1:   # tiny mouse badge = "this was in mice"
            mx, my = 22, 96
            d.ellipse([mx - 9, my - 6, mx + 9, my + 6], fill=MOUSE, outline=K)
            d.ellipse([mx - 14, my - 10, mx - 6, my - 2], fill=MOUSE, outline=K)
            d.rectangle([mx - 12, my - 1, mx - 11, my], fill=K)
            d.line([(mx + 9, my + 2), (mx + 16, my - 2)], fill=BLUSH)
        img = add_glow(img, glow, 1.3, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_WEIRD else "neutral")
        return img, {"part": "a"}
    grow = ease((t - T_NEW + 0.2) / 1.2)
    snow(d, t, 18, 66, 232, speed=1.2)
    mouse(d, gd, 84, 150, t, grow)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_NEW else "surprised")
    return img, {"part": "b"}

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S5B:
        k = ease((t - SCENES[4][0]) / 0.35)
        d.rectangle([0, 84, 89, 226], fill=(34, 26, 20)); d.rectangle([91, 84, W, 226], fill=(16, 22, 50))
        d.line([(90, 84), (90, 226)], fill=WHITE)
        critter(d, gd, 45, 150, 1.0 * k + 0.01, t, puff=0.9)
        # right: human arm, bumps up, but almost no fur
        d.rectangle([98, 140, 176, 172], fill=SKIN, outline=K)
        for i in range(6):
            x = 104 + i * 13
            d.ellipse([x - 2.5, 137, x + 2.5, 142], fill=SKINL)
            d.line([(x, 140), (x, 136)], fill=HAIR)
        if t > T_NO - 0.1:
            # ghost outline of the fur that is gone
            for j in range(0, 80, 6):
                d.point((98 + j, 128 + 2 * math.sin(j + t * 4)), fill=SHADE)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_NO else "neutral")
        return img, 1.0
    arm(d, gd, t, k_override=1.0, hair_len=0.8)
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
        n = int(round(5_000_000 * u))
        text_runs(d, FW / 2, 110, [("GOOSEBUMPS", WHITE)], fit(d, "GOOSEBUMPS", 1000, 96), 10)
        num = f"~{n:,}"
        text_runs(d, FW / 2, 215, [(num, YEL if u >= 1 else CORAL)], fit(d, "~5,000,000", 1000, 104), 12)
        if t < T_WHY - 0.05 or COVER:
            if t > 0.5 or COVER:
                label(d, FW / 2, 400, "TINY HAIR MUSCLES", CYAN, 58, center=True)
        else:
            k = min(1.0, (t - T_WHY + 0.05) / 0.15)
            label(d, FW / 2, 400, "WHY? GUESS", CORAL, int(48 + 26 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP13", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY ", YEL), ("GOOSEBUMPS?", WHITE)], fit(d, "WHY GOOSEBUMPS?", 1020, 70), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["1 CM", "1 MM", "0.1 MM"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            if t < T_COLD - 0.05:
                if t > T_EVERY - 0.1:
                    k = min(1.0, (t - T_EVERY + 0.1) / 0.15)
                    label(d, FW / 2, 400, "1 HAIR = 1 MUSCLE", MINT, int(50 + 12 * k), center=True)
            else:
                label(d, FW / 2, 400, "COLD OR SCARED", WHITE, 58, center=True)
                if t > T_YANK - 0.05:
                    k = min(1.0, (t - T_YANK + 0.05) / 0.15)
                    label(d, FW / 2, 480, "-> HAIR UP!", YEL, int(50 + 14 * k), center=True)
            label(d, 690, 1030, "MUSCLE", CORAL, 36)
    if si == 2:
        p = extra["part"]
        if p == "a":
            k = min(1.0, max(0.0, (t - T_GOOSE + 0.1) / 0.15))
            if t > T_GOOSE - 0.1:
                label(d, FW / 2, 400, "GOOSEBUMP!", YEL, int(60 + 16 * k), center=True)
        elif p == "b":
            label(d, FW / 2, 400, "LEFTOVER FROM FUR", WHITE, 54, center=True)
            label(d, 290, 1180, "ANCESTOR", FURL, 38, center=True)
            if t > T_LEFT + 0.6:
                label(d, 840, 1050, "YOU", SKINL, 44, center=True)
        elif p == "c":
            label(d, FW / 2, 400, "FUR UP =", WHITE, 58, center=True)
            if t > T_WARM - 0.1:
                k = min(1.0, (t - T_WARM + 0.1) / 0.15)
                label(d, FW / 2, 480, "WARM AIR TRAP", YEL, int(52 + 12 * k), center=True)
        else:
            label(d, FW / 2, 400, "SCARED?", CORAL, 60, center=True)
            if t > T_BIGGER - 0.15:
                k = min(1.0, (t - T_BIGGER + 0.15) / 0.15)
                label(d, FW / 2, 480, "LOOK BIGGER!", YEL, int(54 + 14 * k), center=True)
    if si == 3:
        if extra["part"] == "a":
            if t < T_NERVE - 0.1:
                label(d, FW / 2, 400, "THE WEIRD PART", CORAL, 60, center=True)
            else:
                label(d, FW / 2, 400, "SAME NERVE...", YEL, 60, center=True)
            if t > T_STEM - 0.1:
                k = min(1.0, (t - T_STEM + 0.1) / 0.15)
                label(d, FW / 2, 480, "-> HAIR STEM CELLS", MINT, int(46 + 10 * k), center=True)
            if t > T_MICE - 0.1:
                label(d, 40, 640, "IN MICE", WHITE, 36)
        else:
            label(d, FW / 2, 400, "LONG COLD", CYAN, 62, center=True)
            if t > T_NEW - 0.1:
                k = min(1.0, (t - T_NEW + 0.1) / 0.15)
                label(d, FW / 2, 480, "-> NEW HAIR", YEL, int(54 + 14 * k), center=True)
            label(d, FW / 2, 1150, "(MOUSE STUDY, 2020)", SHADE, 34, center=True)
    if si == 4:
        if t < S5B:
            label(d, FW * 0.25, 540, "FUR", FURL, 46, center=True)
            label(d, FW * 0.75, 540, "YOU", SKINL, 46, center=True)
            label(d, FW / 2, 400, "FUR TRICK", YEL, 66, center=True)
            if t > T_NO - 0.1:
                label(d, FW * 0.75, 1100, "NO FUR LEFT", WHITE, 36, center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "GOOSEBUMP CARD", ["~5M TINY HAIR MUSCLES", "COLD/FEAR = HAIR UP", "OLD FUR TRICK"], SILK)
    if si > 0 and not COVER:
        fx.progress_bar(d, t, DUR)
    if not COVER:
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 4.6))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode)
        fr = upscale_crop(img, 1.0 + 2.2 * za, cyf=0.37) if mode == "zoom" else upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st)
        fr = upscale_crop(img, 1.03 + (0.06 * ease((t - S3C) / 2.0) if t > S3C else 0.0))
    elif si == 3:
        img, st = scene4(t); extra.update(st); fr = upscale_crop(img, 1.0)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    fr = Image.fromarray(a)
    CUTS = [s for (s, _) in SCENES[1:]] + [S2Z, S3A2, S3B, S3C, S4B, S5B, T_YANK]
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
