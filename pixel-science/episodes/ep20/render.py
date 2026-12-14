# Pixel Science v2 EP20 - "Why Shaken Soda Explodes", engine C (CHAIN), cycle 1 #2. Built from templates/v2.
# Variable vs EP19 (bruise, 30 s): length 26 s. Beats: hook (tab pops, foam hits John) -> REWIND/SLOW
# -> push-in to a can cross-section -> SHAKE: bubble seeds -> OPEN: pressure drop, CO2 floods the seeds
# -> SECONDS: bubbles balloon, rise, foam out -> payoff in hook framing (tap tap tap... still explodes)
# -> stage-map save frame -> loop (hand reaches for a fresh can).
import math, subprocess, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
for _p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine"),
           "/home/claude/reels-plz/pixel-science/engine"):
    if os.path.exists(os.path.join(_p, "fx.py")):
        sys.path.insert(0, os.path.abspath(_p)); break
import fx

W, H = 180, 320          # pixel-art canvas
S = 6                    # upscale -> 1080x1920
FW, FH = W * S, H * S
FPS = 30
OUT = sys.argv[1] if len(sys.argv) > 1 else "video_noaudio.mp4"
STILLS = [float(x) for x in sys.argv[2:]]
COVER = os.environ.get("COVER")

# ---------------- palette (v2: bright, limited, saturated) ----------------
K = (24, 18, 30)            # dark outline
WHITE = (250, 250, 250)
CREAM = (250, 232, 200)     # indoor wall
CREAM2 = (240, 214, 176)
FLOOR = (196, 146, 104)
FLOOR2 = (170, 120, 84)
WOOD = (214, 156, 92)
WOOD2 = (160, 104, 58)
SKY = (120, 214, 250)
SKIN = (246, 196, 158)
SKIN2 = (222, 160, 124)
SHORTS = (52, 72, 150)
SHOE = (244, 244, 244)
SHOE2 = (190, 196, 214)
YEL = (255, 217, 61)
MINT = (95, 242, 200)
CYAN = (57, 198, 255)
CORAL = (255, 122, 122)
SHADE = (190, 196, 220)
GOG = (31, 181, 168); GOGL = (160, 255, 235); STRAP = (14, 94, 90)
PANTS = (42, 51, 88); JSHOE = (20, 24, 44); BLUSH = (255, 150, 140)
# episode colours  # <<< EPISODE
CANR = (220, 38, 50); CANR2 = (160, 20, 36); CANR3 = (250, 110, 110)
SILV = (206, 212, 226); SILV2 = (140, 148, 168)
SODA = (120, 62, 34); SODA2 = (98, 48, 26)
FOAM = (246, 226, 190); FOAM2 = (214, 184, 140)
CO2 = (150, 220, 255); GAS = (226, 236, 246)

def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def clamp01(t):
    return max(0.0, min(1.0, t))

# ---------------- John sprite (NO NECK - head sits on the shoulders) ----------------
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
        "M": (170, 60, 70), "W": WHITE, "w": SHADE, "c": CYAN, "P": PANTS, "O": JSHOE}

def draw_john(px, x0, y0, s=2, face="neutral"):
    g = [list(r) for r in JOHN]
    if face == "surprised":
        for r in (5, 6, 7):
            g[r][3] = "E"; g[r][4] = "E"; g[r][11] = "E"; g[r][12] = "E"
        g[9] = list(".KSSSSSKKSSSSSK.")
    elif face == "smile":
        g[8] = list("KSBBSSMSSMSSBBSK")
        g[9] = list(".KSSSSSMMSSSSSK.")
    for r, row in enumerate(g):
        for c, ch in enumerate(row):
            if ch != ".":
                px.rectangle([x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1], fill=CMAP[ch])

# ---------------- fonts / text ----------------
_here = os.path.dirname(os.path.abspath(__file__))
SILK = os.path.join(_here, "..", "..", "engine", "Silkscreen-Regular.ttf")
if not os.path.exists(SILK):
    SILK = "/home/claude/reels-plz/pixel-science/engine/Silkscreen-Regular.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

# ---------------- narration timing & subtitles ----------------
# <<< EPISODE: v2 narration is optional but this channel keeps it: <= 35 words, one sentence per stage,
# nothing over the hook/replay (0-3 s: visuals + SFX only). Start times are absolute seconds.
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N2-1", 3.15, "Gas hides dissolved in the soda.", {"dissolved"}),
    ("N3-1", 5.30, "Shaking leaves tiny bubble seeds.", {"Shaking", "seeds."}),
    ("N3-2", 9.20, "Pop it: pressure drops, gas floods in.", {"pressure", "drops,", "floods"}),
    ("N3-3", 13.20, "Bubbles balloon and drag soda out.", {"balloon", "out."}),
    ("N4-1", 18.10, "Tapping? Not proven. Wait instead.", {"Not", "proven.", "Wait"}),
    ("N5-1", 22.20, "Save this.", {"Save"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {}
WORDS = []   # (t0, t1, word, is_kw, line_idx)
for li, (vid, st, txt, kws) in enumerate(VO):
    ws = txt.split()
    wts = [SPOKEN_LEN.get(w, len(w.strip(",.!?:"))) + 2 for w in ws]
    dd = DURS[vid] - 0.12
    tot = sum(wts); acc = st + 0.06
    for w, wt in zip(ws, wts):
        dt = dd * wt / tot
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

# v2 fixed beats (seconds). Keep HOOK/REW/SLOW; move the rest only a little.
T_HIT = 0.45                 # <<< EPISODE: tab pops
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.30, 0.90)           # source window replayed in slow motion (contains T_HIT)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]        # SHAKE / OPEN / SECONDS
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
TAPS = [PAY + 1.6, PAY + 1.9, PAY + 2.2]
T_POP2 = PAY + 2.7           # payoff: opened after tapping -> still bursts
CUTS = [SAVE, LOOP]
# ---------------- scenes ----------------
CX0, CY0, CX1, CY1 = 55, 74, 125, 250       # can box in the kitchen view
TAB = (90, CY0)
def kitchen_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 250, 8):
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([134, 30, 172, 80], fill=SKY, outline=K)       # window
    d.line([(153, 30), (153, 80)], fill=K); d.line([(134, 55), (172, 55)], fill=K)
    d.rectangle([0, 250, W, 258], fill=WOOD, outline=K)        # counter top
    d.rectangle([0, 258, W, H], fill=WOOD2)                    # counter front
    for x in range(10, W, 40):
        d.rectangle([x, 270, x + 28, 310], outline=mix(WOOD2, K, 0.4))
    return img
KITCHEN = kitchen_bg()

def draw_can(d, opened=False, tab_up=0.0, dx=0):
    x0, y0, x1, y1 = CX0 + dx, CY0, CX1 + dx, CY1
    d.polygon([(x0, y0 + 10), (x0 + 8, y0), (x1 - 8, y0), (x1, y0 + 10), (x1, y1 - 8), (x1 - 6, y1),
               (x0 + 6, y1), (x0, y1 - 8)], fill=CANR, outline=K)
    d.polygon([(x0 + 1, y0 + 10), (x0 + 8, y0 + 1), (x1 - 8, y0 + 1), (x1 - 1, y0 + 10)], fill=SILV)  # lid shoulder
    d.line([(x0, y0 + 10), (x1, y0 + 10)], fill=K)
    d.polygon([(x0 + 1, y1 - 8), (x1 - 1, y1 - 8), (x1 - 6, y1 - 1), (x0 + 6, y1 - 1)], fill=SILV)
    d.line([(x0, y1 - 8), (x1, y1 - 8)], fill=K)
    d.rectangle([x0 + 6, y0 + 14, x0 + 11, y1 - 12], fill=CANR3)          # highlight
    d.rectangle([x1 - 12, y0 + 14, x1 - 5, y1 - 12], fill=CANR2)          # shade
    for x in range(x0 + 1, x1):                                           # white wave stripe
        y = 160 + int(7 * math.sin((x - x0) / 9.0))
        d.rectangle([x, y - 4, x, y + 4], fill=WHITE)
    tx = TAB[0] + dx
    if opened:
        d.ellipse([tx - 7, y0 + 1, tx + 3, y0 + 6], fill=K)
    if tab_up > 0.5:
        d.rectangle([tx + 1, y0 - 9, tx + 5, y0 + 2], fill=SILV2, outline=K)
    else:
        d.rectangle([tx - 4, y0 - 2, tx + 8, y0 + 2], fill=SILV2, outline=K)

def draw_hand(d, hx, hy):
    """Hand from the right; fingertip at (hx, hy)."""
    _r = d.rectangle
    def rect(b, **kw):
        if b[0] <= b[2]:
            _r(b, **kw)
    d = type("D", (), {"rectangle": staticmethod(rect)})()
    d.rectangle([hx + 8, hy - 6, W + 4, hy + 8], fill=SKIN, outline=K)        # forearm
    d.rectangle([hx + 30, hy - 9, hx + 40, hy + 11], fill=WHITE, outline=K)   # shirt cuff
    d.rectangle([hx + 40, hy - 9, W + 4, hy + 11], fill=(120, 170, 230), outline=K)  # sleeve
    d.rectangle([hx, hy - 2, hx + 10, hy + 3], fill=SKIN, outline=K)          # finger
    d.rectangle([hx + 6, hy - 6, hx + 22, hy + 6], fill=SKIN, outline=K)      # knuckles

def foam_path(s, target):
    """Quadratic bezier from the opening up to an apex and down to target."""
    p0 = (TAB[0] - 2, CY0 - 2); p1 = (60, -40); p2 = target
    return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
            (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1])

def draw_foam(d, k, target, splat=0.0):
    n = int(46 * clamp01(k))
    for i in range(n):
        s = i / 46
        x, y = foam_path(s, target)
        r = 6 + 3 * math.sin(i * 1.7) + 4 * s
        d.ellipse([x - r, y - r, x + r, y + r], fill=FOAM, outline=FOAM2)
    for i in range(0, n, 5):     # bubbly specks
        x, y = foam_path(i / 46, target)
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=WHITE)
    if splat > 0:
        tx, ty = target
        for j in range(7):
            a = math.radians(200 + j * 22); r = 6 + 16 * splat
            x, y = tx + r * math.cos(a), ty + 4 + r * 0.5 * math.sin(a) * -1
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=FOAM, outline=FOAM2)

def kitchen(src_state):
    """src_state: dict(opened, tab_up, foam, target, splat, john, clip_drop, hand=(hx,hy), shake)."""
    s = src_state
    img = KITCHEN.copy()
    d = ImageDraw.Draw(img)
    if s.get("john"):
        jx, jy = 8, 210
        draw_john(d, jx, jy, 2, s["john"])
        cy = jy + 26 + int(14 * ease(s.get("clip_drop", 0))); cx = jx + 30 + int(8 * s.get("clip_drop", 0))
        d.rectangle([cx, cy, cx + 9, cy + 12], fill=WOOD, outline=K)
        d.rectangle([cx + 2, cy + 3, cx + 7, cy + 9], fill=WHITE)
    draw_can(d, s.get("opened", False), s.get("tab_up", 0), s.get("shake", 0))
    if s.get("hand"):
        draw_hand(d, *s["hand"])
    if s.get("foam", 0) > 0:
        draw_foam(d, s["foam"], s.get("target", (24, 214)), s.get("splat", 0))
    return img

def hook_state(src):
    hx, hy = TAB[0] + 4, TAB[1] - 4
    if src < T_HIT:
        lift = ease(src / T_HIT)
        return dict(john="neutral", hand=(hx, hy - int(3 * lift)), tab_up=0)
    k = src - T_HIT
    foam = clamp01(k / 0.45)
    splat = clamp01((k - 0.42) / 0.25)
    jitter = (1 if int(src * 40) % 2 else -1) if k < 0.2 else 0
    return dict(john="surprised" if k > 0.35 else "neutral", hand=(hx + 6 + int(20 * ease(k / 0.3)), hy - 8),
                opened=True, tab_up=1, foam=foam, splat=splat, clip_drop=clamp01((k - 0.5) / 0.3), shake=jitter)

def scene_hook(src):
    img = kitchen(hook_state(src))
    if T_HIT <= src < T_HIT + 0.3:     # "pssht" burst lines at the opening
        d = ImageDraw.Draw(img); k = (src - T_HIT) / 0.3; r = int(5 + 12 * k)
        for a in range(-160, -10, 30):
            x1 = TAB[0] + r * math.cos(math.radians(a)); y1 = CY0 + r * math.sin(math.radians(a))
            d.line([(TAB[0], CY0 - 2), (x1, y1)], fill=WHITE if a % 60 else YEL, width=2)
    return img

# ---- cross-section of the can ----
IX0, IY0, IX1, IY1 = 34, 92, 146, 304     # inner can walls
HEAD = 116                                 # soda surface (headspace above)
OPEN_X = 90
RNG = np.random.default_rng(7)
DOTS = [(RNG.uniform(IX0 + 6, IX1 - 6), RNG.uniform(HEAD + 6, IY1 - 6)) for _ in range(110)]
SEEDS = [(RNG.uniform(IX0 + 12, IX1 - 12), RNG.uniform(HEAD + 30, IY1 - 16)) for _ in range(18)]
HGAS = [(RNG.uniform(IX0 + 4, IX1 - 4), RNG.uniform(IY0 + 3, HEAD - 3)) for _ in range(16)]
def nearest_seed(p):
    return min(range(len(SEEDS)), key=lambda i: (SEEDS[i][0] - p[0]) ** 2 + (SEEDS[i][1] - p[1]) ** 2)
NEAR = [nearest_seed(p) for p in DOTS]

def scene_inside(t):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    shake = int(5 * math.sin((t - ST[0]) * 26)) if ST[0] + 0.2 <= t < ST[0] + 2.0 else 0
    x0, x1 = IX0 + shake, IX1 + shake
    opened = t >= ST[1] + 0.3
    # soda level drops as foam leaves (stage 3)
    lvl = HEAD + int(46 * ease((t - ST[2] - 0.6) / 3.0))
    d.rectangle([x0 - 4, IY0 - 4, x1 + 4, IY1 + 4], fill=SILV, outline=K)        # can wall
    d.rectangle([x0, IY0, x1, IY1], fill=GAS)                                     # headspace
    d.rectangle([x0, lvl, x1, IY1], fill=SODA)
    for y in range(lvl + 4, IY1, 10):
        d.line([(x0, y), (x1, y)], fill=SODA2)
    if opened:                                                                    # opening in the lid
        d.rectangle([OPEN_X - 7 + shake, IY0 - 5, OPEN_X + 7 + shake, IY0], fill=GAS)
    # headspace gas escaping through the opening (stage 2)
    for i, (gx, gy) in enumerate(HGAS):
        if t >= ST[1] + 0.3:
            k = clamp01((t - ST[1] - 0.3 - 0.05 * i) / 0.7)
            gx = gx + (OPEN_X - gx) * ease(min(1, k * 1.6)); gy = gy - (gy + 60) * k ** 2
            if k >= 1:
                continue
        d.rectangle([gx - 1 + shake, gy - 1, gx + 1 + shake, gy + 1], fill=SILV2)
    # bubble radius per seed
    grow = clamp01((t - ST[1] - 0.6) / 2.4)
    rise = clamp01((t - ST[2]) / 3.4)
    seeds_on = clamp01((t - ST[0] - 0.5) / 1.8)
    # dissolved CO2 dots: drift, then stream into the seeds and vanish
    for i, (px_, py_) in enumerate(DOTS):
        if t >= ST[1] + 0.6:
            k = clamp01((t - ST[1] - 0.6 - (i % 10) * 0.12) / 1.0)
            if k >= 1:
                continue
            sx, sy = SEEDS[NEAR[i]]
            px_ = px_ + (sx - px_) * ease(k); py_ = py_ + (sy - py_) * ease(k)
        wob = math.sin(t * 3 + i) * 1.2
        if py_ < lvl + 2:
            continue
        d.rectangle([px_ + wob - 1 + shake, py_ - 1, px_ + wob + 1 + shake, py_ + 1], fill=CO2)
    # bubbles
    for i, (sx, sy) in enumerate(SEEDS):
        if i / len(SEEDS) > seeds_on:
            continue
        r = 2.2 + 5.5 * ease(grow) * (0.8 + 0.4 * ((i * 7) % 5) / 4)
        y = sy - (sy - (IY0 - 30)) * ease(clamp01(rise * 1.3 - (i % 6) * 0.06)) ** 1.4
        x = sx + (OPEN_X - sx) * ease(clamp01((HEAD + 40 - y) / 80)) * 0.8 + shake
        if y < lvl - 2:
            continue
        d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=CO2)
        if r > 3:
            d.rectangle([x - r * 0.5, y - r * 0.5, x - r * 0.5 + 1, y - r * 0.5 + 1], fill=CO2)
    # foam column out of the opening (stage 3)
    if t >= ST[2] + 0.5:
        k = clamp01((t - ST[2] - 0.5) / 1.6)
        top = IY0 - 4 - int(78 * ease(k))
        for j, y in enumerate(range(IY0 + 2, top, -5)):
            w = 9 + 3 * math.sin(j * 1.3 + t * 8) + j * 0.6
            d.ellipse([OPEN_X - w, y - 5, OPEN_X + w, y + 5], fill=FOAM, outline=FOAM2)
        # foam layer on the soda surface
        for x in range(x0 + 4, x1 - 2, 9):
            d.ellipse([x - 5, lvl - 6, x + 5, lvl + 3], fill=FOAM, outline=FOAM2)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

CAN_PT = (90, 170)
def payoff_state(t):
    hx, hy = TAB[0] + 4, TAB[1] - 4
    s = dict(hand=(hx, hy), tab_up=0)
    for tt in TAPS:                      # three taps on the lid
        if tt - 0.12 <= t < tt + 0.14:
            s["hand"] = (hx - 6, hy + (3 if t >= tt else -4))
    if t >= T_POP2:
        k = t - T_POP2
        s.update(opened=True, tab_up=1, hand=(hx + 6 + int(20 * ease(k / 0.3)), hy - 8),
                 foam=clamp01(k / 0.45), target=(26, 246), splat=clamp01((k - 0.42) / 0.25),
                 shake=(1 if int(t * 40) % 2 else -1) if k < 0.2 else 0)
    return s

def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), 1.0 + 0.03 * ease(t / 1.5)), None
    if t < ENTER_END:          # one continuous push-in from the closed can into its cross-section
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(kitchen(dict(hand=None)), 1.0 + 2.2 * ease(min(1, u / 0.62)) ** 1.4, CAN_PT)
        if u < 0.5:
            return outside, None
        inside = view(scene_inside(t), 1.4 - 0.4 * ease((u - 0.5) / 0.5), (90, 170))
        return Image.blend(outside, inside, ease((u - 0.5) / 0.2)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_inside(t), 1.0 + 0.04 * ease((t - ST[st]) / 4)), st
    if t < SAVE:               # payoff: pull back to the hook's framing, tap tap tap, open -> still bursts
        u = clamp01((t - PAY) / 1.2)
        ins = view(scene_inside(t), 1.0 + 0.4 * ease(u / 0.5), (90, 170))
        out = view(kitchen(payoff_state(t)), 1.0 + 2.2 * (1 - ease((u - 0.3) / 0.7)) ** 1.4, CAN_PT)
        if u < 0.3:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.3) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    u = clamp01((t - LOOP) / (DUR - LOOP))     # loop: hand reaches for a fresh can (= frame 0 pose)
    hx, hy = TAB[0] + 4, TAB[1] - 4
    return view(kitchen(dict(john="neutral", hand=(hx + int(90 * (1 - ease(u))), hy - int(8 * (1 - ease(u)))))), 1.0), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if SLOW_END + 1.1 <= t < ENTER_END:
        fx.callout(d, t, SLOW_END + 1.1, "DISSOLVED CO2", (480, 1150), (560, 760), SILK, 50, CYAN)
    if st == 0:
        fx.time_tag(d, t, ST[0], "BEFORE OPENING", SILK, "SHAKE")
        fx.callout(d, t, ST[0] + 1.2, "BUBBLE SEEDS", (int(SEEDS[3][0] * S), int(SEEDS[3][1] * S)), (560, 760), SILK)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "0 SEC", SILK, "OPEN")
        fx.callout(d, t, ST[1] + 0.5, "PRESSURE DROP", (OPEN_X * S, (IY0 - 6) * S), (560, 760), SILK)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "SECONDS", SILK, "FOAM OUT")
        fx.callout(d, t, ST[2] + 0.8, "FOAM", (OPEN_X * S + 30, (IY0 - 40) * S), (700, 640), SILK, 64)
    if PAY + 1.4 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.4, "TAPPED 3X", SILK, "STILL BURSTS")
        fx.callout(d, t, PAY + 1.6, "TAPPING? NOT PROVEN", ((TAB[0] - 2) * S, (TAB[1] - 6) * S), (560, 1000), SILK, 52, CORAL)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "SHAKEN SODA", [
            ([WHITE, CO2], "SHAKE", "BUBBLE SEEDS"),
            ([GAS], "OPEN", "PRESSURE DROP"),
            ([FOAM, SODA], "SECONDS", "FOAM OUT"),
        ], SILK, footer="TAPPING? NO. WAIT A FEW MIN")
    if not (SAVE <= t < LOOP):
        fx.progress_bar(d, t, DUR)
    fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

FIRST = None
def frame(t):
    global FIRST
    img, st = frame_img(t)
    fr = img.convert("RGB")
    fr = fx.flash(fx.punch(fr, t, CUTS), t, CUTS)
    fr = fx.replay_fx(fr, t, SILK, HOOK_END, REW_END, SLOW_END)
    fr = overlay(fr, t, st)
    if t >= DUR - 0.4:
        if FIRST is None:
            FIRST = overlay(frame_img(0.0)[0].convert("RGB"), 0.0, None)
        fr = fx.loop_blend(fr, t, DUR, FIRST, 0.35)
    return fr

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
