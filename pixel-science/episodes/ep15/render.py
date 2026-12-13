# EP15 (why does your foot fall asleep?) - built from the ep14 template (engine/fx.py hooks).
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
    ("N1-1", 0.20, "Your foot didn't fall asleep. You squished its nerves.", {"asleep.", "squished", "nerves."}),
    ("N2-1", 3.10, "Zoom in. Pressure pinches the nerve and cuts its blood flow,", {"Zoom", "Pressure", "blood", "flow,"}),
    ("N2-2", 6.20, "so the signal to your brain goes quiet. Numb.", {"signal", "quiet.", "Numb."}),
    ("N3-1", 8.85, "But why does waking up feel worse?", {"waking", "worse?"}),
    ("N3-2", 10.75, "Blood rushes back, and the nerve fires all at once. Static!", {"rushes", "fires", "once.", "Static!"}),
    ("N4-1", 14.35, "It fades in a couple of minutes. But tingling for no reason? Get it checked.", {"fades", "minutes.", "no", "reason?", "checked."}),
    ("N5-1", 18.30, "Numb foot? Move it, and wait it out.", {"Move", "wait"}),
    ("N5-2", 20.50, "Save this for your next trivia night.", {"Save", "trivia"}),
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
        if w[2][-1] in ".!?:,":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

T_ASLEEP = word_time("N1-1", "asleep.")
T_SQ = word_time("N1-1", "squished")
T_ZOOM = word_time("N2-1", "Zoom")
T_PRESS = word_time("N2-1", "Pressure")
T_BLOOD = word_time("N2-1", "blood")
T_SIG = word_time("N2-2", "signal")
T_QUIET = word_time("N2-2", "quiet.")
T_NUMB = word_time("N2-2", "Numb.")
T_WAKE = word_time("N3-1", "waking")
T_WORSE = word_time("N3-1", "worse?")
T_RUSH = word_time("N3-2", "rushes")
T_FIRES = word_time("N3-2", "fires")
T_STATIC = word_time("N3-2", "Static!")
T_FADES = word_time("N4-1", "fades")
T_BUT = word_time("N4-1", "But")
T_REASON = word_time("N4-1", "reason?")
T_CHECK = word_time("N4-1", "checked.")
T_MOVE = word_time("N5-1", "Move")
T_WAIT = word_time("N5-1", "wait")
T_SAVE = word_time("N5-2", "Save")

S1E = 3.0
S2Z = S1E + 0.6          # end of the zoom-into-the-leg shot
S3B = 10.65              # sub-cut: back to the nerve, blood rushes in
S3C = T_STATIC - 0.08    # sub-cut: foot turns into TV static
S4B = T_BUT - 0.1        # sub-cut: get it checked
S5B = 20.40              # save card
SCENES = [(0.0, S1E), (S1E, 8.65), (8.65, 14.2), (14.2, 18.2), (18.2, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
PINKL = (255, 196, 228)
NUMBC = (150, 160, 196)     # "asleep" grey-blue skin
NUMBD = (100, 110, 150)
SKIND = (200, 150, 110)
JEANS = (52, 74, 140); JEANSD = (34, 48, 100)
CHAIR = (120, 80, 60); CHAIRD = (80, 50, 40)
NERVE = YEL; NERVED = (190, 150, 30)
BLOOD = CORAL; BLOODD = (180, 50, 60)

def thick(d, p0, p1, w, col):
    d.line([p0, p1], fill=col, width=w)
    r = w / 2 - 0.5
    for (x, y) in (p0, p1):
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def foot_shape(d, ax, ay, col, outline=K, ang=0.0, s=1.0):
    """side-view foot: ankle at (ax, ay), toes pointing right/down by ang (radians)."""
    pts0 = [(-6, -4), (6, -4), (10, 0), (26, 4), (30, 8), (30, 12), (-8, 12), (-9, 4)]
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(ax + (x * ca - y * sa) * s, ay + (x * sa + y * ca) * s) for x, y in pts0]
    d.polygon(pts, fill=col, outline=outline)
    return pts

def static_fill(img, pts, t, amt=1.0):
    """fill a polygon with flickering TV-static pixels."""
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    rng = np.random.default_rng(int(t * 30))
    noise = rng.integers(0, 4, (H, W))
    pal = np.array([K, WHITE, SHADE, YEL], np.uint8)[noise]
    a = np.asarray(img).copy()
    m = (np.asarray(mask) > 0) & (rng.random((H, W)) < amt)
    a[m] = pal[m]
    return Image.fromarray(a)

def legs(d, t, numb=0.0, wiggle=0.0, dy=-44):
    """sitting side view: chair, bottom leg, top leg crossed over its knee; returns dangling-foot polygon."""
    d.rectangle([4, 176 + dy, 70, 184 + dy], fill=CHAIR, outline=K)       # seat
    d.rectangle([8, 184 + dy, 14, 250 + dy], fill=CHAIRD); d.rectangle([60, 184 + dy, 66, 250 + dy], fill=CHAIRD)
    d.rectangle([0, 250 + dy, W, 254 + dy], fill=(30, 40, 70))            # floor line
    thick(d, (30, 168 + dy), (96, 166 + dy), 18, JEANSD)
    thick(d, (96, 166 + dy), (100, 232 + dy), 15, JEANSD)
    foot_shape(d, 100, 236 + dy, SKIND)
    swing = 0.06 * math.sin(t * 3.2) + wiggle * 0.25 * math.sin(t * 22)
    kx, ky = 104, 150 + dy
    thick(d, (28, 156 + dy), (kx, ky), 18, JEANS)
    ax = kx + 38 * math.sin(0.55 + swing); ay = ky + 60 * math.cos(0.55 + swing)
    thick(d, (kx, ky), (ax, ay), 15, JEANS)
    col = mix(SKIN, NUMBC, numb)
    pts = foot_shape(d, ax, ay + 4, col, ang=0.35 + swing, s=1.25)
    return pts, (kx, ky), (ax, ay)

def zzz(d, x, y, t, col=WHITE):
    for i in range(3):
        ph = (t * 0.9 + i / 3) % 1
        xx = x + 10 * ph + 3 * math.sin(t * 4 + i); yy = y - 34 * ph
        s = 2 + int(2 * ph)
        if ph < 0.9:
            d.line([(xx, yy), (xx + 2 * s, yy)], fill=col)
            d.line([(xx + 2 * s, yy), (xx, yy + 2 * s)], fill=col)
            d.line([(xx, yy + 2 * s), (xx + 2 * s, yy + 2 * s)], fill=col)

def nerve_scene(d, gd, t, pinch, flow, fire=0.0, rush=0.0):
    """close-up: nerve cable (yellow) + blood vessel (coral) running left->right toward a brain icon.
    pinch 0..1: a pressure block squeezes both in the middle. flow 0..1: how much moves past the pinch."""
    # tissue
    d.rectangle([0, 96, W, 236], fill=(70, 30, 50))
    for j in range(14):
        x = (j * 29 + 5) % W; y = 104 + (j * 47) % 124
        d.ellipse([x - 5, y - 2, x + 5, y + 2], fill=(90, 40, 64))
    mid = 84
    def yoff(x, base, amp):
        k = math.exp(-((x - mid) / 16.0) ** 2)
        return base + (amp * pinch * k)
    # vessel (lower) and nerve (upper) as columns of pixels so the pinch narrows them
    for x in range(0, 150):
        k = math.exp(-((x - mid) / 16.0) ** 2) * pinch
        hv = 9 * (1 - 0.8 * k); hn = 7 * (1 - 0.75 * k)
        cy_v = 196 - 10 * k; cy_n = 150 + 12 * k
        d.line([(x, cy_v - hv), (x, cy_v + hv)], fill=BLOODD)
        d.line([(x, cy_v - hv + 2), (x, cy_v + hv - 2)], fill=BLOOD)
        d.line([(x, cy_n - hn), (x, cy_n + hn)], fill=NERVED)
        d.line([(x, cy_n - hn + 2), (x, cy_n + hn - 2)], fill=NERVE)
    # brain icon at the end of the nerve
    bx, by = 162, 150
    lit = flow > 0.5 or fire > 0
    d.ellipse([bx - 15, by - 13, bx + 15, by + 13], fill=PINKL if lit else NUMBD, outline=K)
    d.arc([bx - 9, by - 8, bx + 3, by + 4], 180, 360, fill=K); d.arc([bx - 2, by - 4, bx + 10, by + 8], 0, 180, fill=K)
    if lit:
        gd.ellipse([bx - 20, by - 18, bx + 20, by + 18], fill=(80, 40, 60))
    # blood cells moving right
    spd = 40 + 120 * rush
    for i in range(9):
        x = (i * 19 + t * spd) % 160 - 5
        k = math.exp(-((x - mid) / 16.0) ** 2) * pinch
        if flow < 0.5 and x > mid - 14:
            x = mid - 14 - (i % 3) * 7        # pile up before the pinch
        y = 196 - 10 * (math.exp(-((x - mid) / 16.0) ** 2) * pinch) + 3 * math.sin(i * 2.3)
        d.ellipse([x - 3, y - 2, x + 3, y + 2], fill=(255, 70, 80), outline=BLOODD)
    # nerve signal dots
    if fire <= 0:
        for i in range(5):
            x = (i * 32 + t * 70) % 150
            if flow < 0.5 and x > mid - 8:
                continue
            y = 150 + 12 * math.exp(-((x - mid) / 16.0) ** 2) * pinch
            d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=WHITE)
            gd.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(90, 90, 60))
    else:
        rng = np.random.default_rng(int(t * 24))
        for i in range(int(12 + 18 * fire)):
            x = rng.uniform(0, 150); y = 150 + rng.uniform(-8, 8)
            L = rng.uniform(3, 9)
            d.line([(x, y), (x + L * 0.6, y - L), (x + L * 0.2, y - L * 0.3), (x + L, y - L * 1.6)], fill=WHITE if i % 2 else YEL)
            gd.ellipse([x - 6, y - 10, x + 6, y + 4], fill=(110, 100, 40))
    # pressure block
    if pinch > 0:
        py = 60 + 70 * pinch
        d.rectangle([mid - 20, 40, mid + 20, py], fill=(56, 70, 120), outline=K)
        d.rectangle([mid - 20, py - 6, mid + 20, py], fill=JEANSD)
        for j in range(3):
            d.line([(mid - 8 + j * 8, py - 30), (mid - 8 + j * 8, py - 14)], fill=WHITE)
            d.polygon([(mid - 11 + j * 8, py - 16), (mid - 5 + j * 8, py - 16), (mid - 8 + j * 8, py - 11)], fill=WHITE)

def scene1(t):
    """crossed legs from frame 0; the dangling foot goes grey with Zzz; on 'squished' the knee point flashes."""
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    numb = ease(t / 0.45)
    pts, (kx, ky), (ax, ay) = legs(d, t, numb)
    if t > 0.5:
        zzz(d, ax + 26, ay - 4, t)
    if t > T_SQ - 0.1:
        # squish point: pulsing coral ring where the top leg presses on the bottom knee
        r = 7 + 2 * math.sin(t * 14)
        d.ellipse([kx - 8 - r, ky + 12 - r, kx - 8 + r, ky + 12 + r], outline=CORAL, width=2)
        gd.ellipse([kx - 18, ky, kx + 2, ky + 24], fill=(110, 30, 30))
        burst(d, gd, kx - 8, ky + 12, (t - T_SQ) / 0.35, CORAL, 12)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_SQ else "neutral")
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    if t < S2Z:
        za = ease((t - t0) / 0.6)
        legs(d, t, 1.0)
        img = add_glow(img, glow, 1.0, 3)
        return img, za, "zoom"
    pinch = ease((t - T_PRESS + 0.1) / 0.5)
    flow = 1.0 if t < T_BLOOD else 0.0
    nerve_scene(d, gd, t, pinch, flow)
    if t > T_NUMB - 0.05:
        zzz(d, 156, 132, t)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_BLOOD else "neutral")
    return img, 1.0, "close"

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        # stand up on the sleepy foot: wobble + big question mark
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        d.rectangle([0, 210, W, 214], fill=(30, 40, 70))
        wob = 0.12 * math.sin(t * 9)
        hx, hy = 80, 196
        top = (hx + 70 * math.sin(wob), hy - 120)
        thick(d, (hx - 12, hy), (top[0] - 8, top[1]), 15, JEANSD)
        thick(d, (hx + 12, hy), (top[0] + 8, top[1]), 15, JEANS)
        foot_shape(d, hx - 12, hy + 2, SKIND)
        pts = foot_shape(d, hx + 12, hy + 2, NUMBC)
        for j in range(3):
            d.line([(hx + 46 + j * 4, hy - 4 - j * 6), (hx + 50 + j * 4, hy - 8 - j * 6)], fill=WHITE)
        if t > T_WORSE - 0.1:
            qmark(d, gd, 120, 96, YEL, 4)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="surprised")
        return img, {"part": "a"}
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    if t < S3C:
        pinch = 1 - ease((t - S3B) / 0.35)
        fire = clamp01((t - T_FIRES + 0.05) / 0.3)
        nerve_scene(d, gd, t, pinch, 1.0, fire=fire, rush=1.0)
        img = add_glow(img, glow, 1.3, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6 + (shiver(t) if fire > 0 else 0), JY + 14, 2, face="surprised")
        return img, {"part": "b"}
    # the foot as a fuzzy TV-static block
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    d.rectangle([0, 214, W, 218], fill=(30, 40, 70))
    thick(d, (90, 84), (92, 168), 22, JEANS)
    pts = foot_shape(d, 92, 172, SKIN, s=2.0)
    img = static_fill(img, pts, t, 0.85)
    d = ImageDraw.Draw(img)
    d.polygon(pts, outline=K)
    for j in range(6):
        a = j * math.pi / 3 + t * 3
        x = 120 + 44 * math.cos(a); y = 188 + 20 * math.sin(a)
        d.line([(x, y), (x + 4, y - 4)], fill=YEL)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6 + shiver(t), JY + 14, 2, face="hic")
    return img, {"part": "c"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    if t < S4B:
        # stopwatch: static fades back to normal skin
        t0 = SCENES[3][0]
        k = clamp01((t - t0) / (S4B - t0))
        d.rectangle([0, 212, W, 216], fill=(30, 50, 60))
        thick(d, (60, 96), (62, 186), 18, JEANS)
        pts = foot_shape(d, 62, 190, SKIN, s=1.4)
        img = static_fill(img, pts, t, 0.7 * (1 - k))
        d = ImageDraw.Draw(img)
        d.polygon(pts, outline=K)
        cx, cy = 132, 150
        d.rectangle([cx - 3, cy - 30, cx + 3, cy - 24], fill=SHADE, outline=K)
        d.ellipse([cx - 22, cy - 24, cx + 22, cy + 20], fill=WHITE, outline=K)
        d.pieslice([cx - 18, cy - 20, cx + 18, cy + 16], -90, -90 + 360 * k, fill=MINT)
        a = -math.pi / 2 + 2 * math.pi * k
        d.line([(cx, cy - 2), (cx + 15 * math.cos(a), cy - 2 + 15 * math.sin(a))], fill=K, width=2)
        gd.ellipse([cx - 28, cy - 30, cx + 28, cy + 26], fill=(30, 80, 70))
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile", arm="thumb" if k > 0.7 else None)
        return img, {"part": "a"}
    # warning: tingling for no reason -> doctor clipboard
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    thick(d, (54, 96), (56, 186), 18, JEANS)
    pts = foot_shape(d, 56, 190, SKIN, s=1.4)
    if (t * 6) % 1 < 0.5:
        for j in range(5):
            x = 58 + j * 9; y = 184 - 10 * math.sin(t * 9 + j)
            d.line([(x, y), (x + 3, y - 5), (x + 1, y - 7)], fill=YEL)
    x, y = 128, 124
    if t < T_CHECK - 0.1 or (t * 4) % 1 < 0.7:
        d.polygon([(x, y - 22), (x - 22, y + 16), (x + 22, y + 16)], fill=CORAL, outline=K)
        d.rectangle([x - 2, y - 10, x + 2, y + 5], fill=K); d.rectangle([x - 2, y + 8, x + 2, y + 11], fill=K)
        gd.ellipse([x - 30, y - 30, x + 30, y + 24], fill=(110, 30, 30))
    if t > T_CHECK - 0.1:
        # stethoscope-ish: cross badge
        cx, cy = 128, 186
        d.rectangle([cx - 14, cy - 14, cx + 14, cy + 14], fill=WHITE, outline=K)
        d.rectangle([cx - 3, cy - 10, cx + 3, cy + 10], fill=CORAL); d.rectangle([cx - 10, cy - 3, cx + 10, cy + 3], fill=CORAL)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14 + 0, 2, face="neutral", arm="point" if t > T_CHECK - 0.1 else None)
    return img, {"part": "b"}

def shiver(t):
    return int(round(math.sin(t * 50)))

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S5B:
        wig = 1.0 if t > T_MOVE - 0.1 else 0.0
        pts, _, (ax, ay) = legs(d, t, 0.0, wiggle=wig)
        if wig:
            for j in range(3):
                d.arc([ax + 18 + j * 6, ay - 6 - j * 4, ax + 34 + j * 6, ay + 22 + j * 4], -60, 60, fill=MINT)
        if t > T_WAIT - 0.1:
            # hourglass
            hx, hy = 150, 110
            k = ((t - T_WAIT) / 1.2) % 1
            d.polygon([(hx - 10, hy - 16), (hx + 10, hy - 16), (hx, hy)], fill=WHITE, outline=K)
            d.polygon([(hx - 10, hy + 16), (hx + 10, hy + 16), (hx, hy)], fill=WHITE, outline=K)
            d.polygon([(hx - 7 * (1 - k), hy - 4 - 10 * (1 - k)), (hx + 7 * (1 - k), hy - 4 - 10 * (1 - k)), (hx, hy - 2)], fill=YEL)
            d.polygon([(hx - 8 * k, hy + 15), (hx + 8 * k, hy + 15), (hx, hy + 15 - 9 * k)], fill=YEL)
            d.rectangle([hx - 12, hy - 18, hx + 12, hy - 16], fill=CHAIR); d.rectangle([hx - 12, hy + 16, hx + 12, hy + 18], fill=CHAIR)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile")
        return img, 1.0
    # behind the save card: a happy foot with a sleep mask pushed up
    legs(d, t, 0.0)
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



def signal_bars(d, cx, y, n, col):
    """phone-style signal bars drawn at full res (n of 4 lit)."""
    bw, gap = 26, 10
    x0 = cx - (4 * bw + 3 * gap) / 2
    for i in range(4):
        h = 22 + i * 18
        x = x0 + i * (bw + gap)
        d.rectangle([x, y + 76 - h, x + bw, y + 76], fill=col if i < n else (60, 66, 90), outline=K, width=5)

def overlay_text(fr, t, si, extra):
    d = ImageDraw.Draw(fr)
    COVER = os.environ.get("COVER")
    if si == 0:
        text_runs(d, FW / 2, 110, [("FOOT ASLEEP?", WHITE)], fit(d, "FOOT ASLEEP?", 1000, 92), 10)
        if COVER:
            text_runs(d, FW / 2, 215, [("NO SIGNAL", CORAL)], fit(d, "NO SIGNAL", 1000, 96), 12)
        elif t < T_SQ - 0.05:
            u = ease(t / 0.45)
            n = int(round(4 * (1 - u)))
            if n > 0:
                label(d, 300, 228, "SIGNAL", WHITE, 64)
                signal_bars(d, 740, 222, n, MINT)
            else:
                text_runs(d, FW / 2, 215, [("NO SIGNAL", CORAL)], fit(d, "NO SIGNAL", 1000, 96), 12)
        else:
            k = min(1.0, (t - T_SQ + 0.05) / 0.15)
            text_runs(d, FW / 2, 215, [("NOT ASLEEP:", WHITE)], fit(d, "NOT ASLEEP:", 1000, 80), 10)
            label(d, FW / 2, 400, "SQUISHED!", YEL, int(64 + 16 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP15", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("FOOT ", YEL), ("ASLEEP?", WHITE)], fit(d, "FOOT ASLEEP?", 1020, 70), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["50 CM", "5 CM", "5 MM"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            label(d, 60, 1060, "NERVE", YEL, 40)
            label(d, 60, 1280, "BLOOD", CORAL, 40)
            if t < T_BLOOD - 0.05:
                label(d, FW / 2, 400, "PRESSURE", WHITE, 64, center=True)
            elif t < T_SIG - 0.05:
                k = min(1.0, (t - T_BLOOD + 0.05) / 0.15)
                label(d, FW / 2, 400, "BLOOD FLOW: CUT", CORAL, int(50 + 10 * k), center=True)
            elif t < T_NUMB - 0.05:
                label(d, FW / 2, 400, "SIGNAL: QUIET", WHITE, 60, center=True)
            else:
                k = min(1.0, (t - T_NUMB + 0.05) / 0.15)
                label(d, FW / 2, 400, "= NUMB", MINT, int(64 + 16 * k), center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 400, "STAND UP...", WHITE, 62, center=True)
            if t > T_WORSE - 0.1:
                k = min(1.0, (t - T_WORSE + 0.1) / 0.15)
                label(d, FW / 2, 480, "WHY WORSE?", YEL, int(56 + 12 * k), center=True)
        elif p == "b":
            label(d, FW / 2, 400, "BLOOD RUSHES BACK", CORAL, 52, center=True)
            if t > T_FIRES - 0.1:
                k = min(1.0, (t - T_FIRES + 0.1) / 0.15)
                label(d, FW / 2, 480, "ALL FIRE AT ONCE", YEL, int(48 + 10 * k), center=True)
        else:
            label(d, FW / 2, 400, "STATIC!", YEL, 80, center=True)
            label(d, FW / 2, 500, "PINS & NEEDLES", WHITE, 54, center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 400, "IT FADES", MINT, 64, center=True)
            if t > T_FADES + 0.3:
                label(d, FW / 2, 480, "IN A COUPLE OF MIN", WHITE, 48, center=True)
        else:
            label(d, FW / 2, 400, "TINGLING FOR", WHITE, 58, center=True)
            label(d, FW / 2, 480, "NO REASON?", CORAL, 64, center=True)
            if t > T_CHECK - 0.1:
                k = min(1.0, (t - T_CHECK + 0.1) / 0.15)
                label(d, FW / 2, 1120, "GET IT CHECKED", YEL, int(50 + 10 * k), center=True)
    if si == 4:
        if t < S5B:
            label(d, FW / 2, 400, "NUMB FOOT?", WHITE, 62, center=True)
            if t > T_MOVE - 0.1:
                k = min(1.0, (t - T_MOVE + 0.1) / 0.15)
                label(d, FW / 2, 480, "1. MOVE IT", MINT, int(50 + 8 * k), center=True)
            if t > T_WAIT - 0.1:
                k = min(1.0, (t - T_WAIT + 0.1) / 0.15)
                label(d, FW / 2, 560, "2. WAIT IT OUT", YEL, int(50 + 8 * k), center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "FOOT CARD", ["NUMB = NERVE SQUISHED", "MOVE IT, WAIT IT OUT", "NO REASON? GET CHECKED"], SILK)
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
        fr = upscale_crop(img, 1.0 + 2.2 * za, cyf=0.48) if mode == "zoom" else upscale_crop(img, 1.0 + 0.05 * ease((t - S2Z) / 5.0))
    elif si == 2:
        img, st = scene3(t); extra.update(st)
        sh = (shiver(t), 0) if st["part"] != "a" and t > T_FIRES else (0, 0)
        fr = upscale_crop(img, 1.03, shake=sh)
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
    CUTS = [s for (s, _) in SCENES[1:]] + [S2Z, S3B, S3C, S4B, S5B, T_SQ]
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
