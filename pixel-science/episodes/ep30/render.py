# Pixel Science v2 EP30 - "Why Do Apples Turn Brown?", engine A (TIME-LAPSE), cycle 2 #1.
# Beats: knife splits an apple (BROWN?!) -> REWIND/SLOW -> zoom into the flesh: CELLS BREAK / QUINONES / MELANIN -> payoff in hook framing: plain half browns, lemon half stays pale -> stage map -> loop.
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
# <<< EPISODE: <= 35 words, one sentence per stage, nothing over the hook/replay (0-3 s).
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N2-1", 3.15, "Let's look inside.", {"inside."}),
    ("N3-1", 5.30, "The knife breaks cells and frees an enzyme.", {"cells", "enzyme."}),
    ("N3-2", 9.20, "With oxygen, it makes colorless quinones.", {"oxygen,", "quinones."}),
    ("N3-3", 13.20, "Those link into melanin, a brown pigment.", {"melanin,", "brown"}),
    ("N4-1", 17.50, "Lemon juice is acid, so the enzyme slows down.", {"Lemon", "slows"}),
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

# v2 fixed beats (seconds)
T_HIT = 0.45                 # knife through the apple
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.85)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
CUTS = [SAVE, LOOP]
# ---------------- scenes ----------------
RED = (226, 52, 52); RED2 = (170, 30, 40)
FLESH = (252, 244, 196); BROWN = (170, 110, 48); BROWN2 = (110, 66, 28)
LEAF = (80, 180, 70)
ENZ = (60, 200, 110); PHE = (170, 90, 220); O2 = (60, 170, 255); QUI = (255, 190, 90)
BOARD_Y = 214

def kitchen():
    img = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(img)
    d.rectangle([108, 70, 158, 120], fill=SKY, outline=K)
    d.line([(133, 70), (133, 120)], fill=K); d.line([(108, 95), (158, 95)], fill=K)
    d.rectangle([0, BOARD_Y + 30, W, H], fill=FLOOR, outline=K)
    d.rectangle([8, BOARD_Y, 172, BOARD_Y + 34], fill=WOOD, outline=K)
    for y in (BOARD_Y + 10, BOARD_Y + 22):
        d.line([(16, y), (164, y)], fill=WOOD2)
    return img
KIT = kitchen()

def whole_apple(d, cx, cy, r=46):
    d.ellipse([cx - r, cy - r + 4, cx + r, cy + r], fill=RED, outline=K)
    d.ellipse([cx - r + 10, cy - r + 14, cx - r + 24, cy - r + 30], fill=(255, 150, 140))
    d.rectangle([cx - 2, cy - r - 10, cx + 2, cy - r + 8], fill=WOOD2, outline=K)
    d.ellipse([cx + 3, cy - r - 12, cx + 26, cy - r + 1], fill=LEAF, outline=K)

def half_apple(d, cx, cy, r, brown=0.0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=K)
    fc = mix(FLESH, BROWN, brown * 0.85)
    d.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], fill=fc, outline=mix(fc, K, 0.4))
    if brown > 0.15:
        rr = np.random.default_rng(3)
        for _ in range(int(26 * brown)):
            a = rr.uniform(0, 6.28); q = rr.uniform(0, r - 9)
            x, y = cx + math.cos(a) * q, cy + math.sin(a) * q; z = rr.integers(1, 4)
            d.rectangle([x - z, y - z, x + z, y + z], fill=mix(fc, BROWN2, 0.55))
    for i in range(5):
        a = -1.57 + i * 1.256
        x, y = cx + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3
        d.ellipse([x - 3, y - 4, x + 3, y + 4], fill=(90, 50, 30), outline=K)
    d.rectangle([cx - 2, cy - r - 8, cx + 2, cy - r + 2], fill=WOOD2, outline=K)

def knife(d, x, tip):
    d.polygon([(x - 2, tip), (x + 6, tip - 8), (x + 6, tip - 96), (x - 4, tip - 96), (x - 4, tip - 6)], fill=(210, 222, 235), outline=K)
    d.rectangle([x - 7, tip - 136, x + 9, tip - 96], fill=PANTS, outline=K)

def hook_scene(src):
    img = KIT.copy(); d = ImageDraw.Draw(img)
    draw_john(d, 12, 244, 2, "surprised" if src > T_HIT + 0.1 else "neutral")
    cx, cy = 90, BOARD_Y - 38
    if src < T_HIT:
        whole_apple(d, cx, cy)
        k = src / T_HIT
        knife(d, cx, int(cy - 34 + (BOARD_Y - cy + 34) * k ** 2))
    else:
        u = ease((src - T_HIT) / 0.4)
        off = 6 + 40 * u
        half_apple(d, int(cx - off), cy + 2, 39)
        half_apple(d, int(cx + off), cy + 2, 39)
        if src < T_HIT + 0.3:
            knife(d, cx, BOARD_Y)
            for i in range(6):
                a = math.radians(200 + i * 28); q = 20 + 120 * (src - T_HIT)
                px_, py_ = cx + math.cos(a) * q, cy - 20 + math.sin(a) * q
                d.ellipse([px_ - 2, py_ - 2, px_ + 2, py_ + 2], fill=O2, outline=K)
    return img

CELLS = [(x, y) for y in range(58, 280, 52) for x in (8, 64, 120)]
def cell_scene(t):
    img = Image.new("RGB", (W, H), (255, 252, 226)); d = ImageDraw.Draw(img)
    b = ease((t - ST[0]) / 1.2) if t >= ST[0] else 0
    q = ease((t - ST[1] - 0.6) / 2.0)
    m = ease((t - ST[2] - 0.4) / 2.6)
    bg = mix(FLESH, BROWN, 0.55 * m)
    for i, (x, y) in enumerate(CELLS):
        d.rounded_rectangle([x, y, x + 52, y + 48], 8, fill=bg, outline=mix(LEAF, BROWN2, m), width=2)
        if b > 0.3:   # walls torn
            d.rectangle([x + 20, y - 1, x + 32, y + 2], fill=bg); d.rectangle([x + 50, y + 16, x + 53, y + 30], fill=bg)
        for j in range(3):
            hx, hy = x + 12 + j * 13, y + 13       # enzyme (green squares), top
            px_, py_ = x + 12 + j * 13, y + 36     # phenols (purple), bottom
            hy += int(12 * b + 3 * math.sin(t * 2 + i + j)); py_ -= int(12 * b + 3 * math.cos(t * 2 + i * 2 + j))
            if m > (i * 3 + j) / 40 + 0.15:
                c = mix(BROWN, BROWN2, (j % 2) * 0.7)
                d.rectangle([px_ - 6, py_ - 5, px_ + 6, py_ + 5], fill=c, outline=K)
            elif q > (i * 3 + j) / 40:
                d.ellipse([px_ - 4, py_ - 4, px_ + 4, py_ + 4], fill=QUI, outline=K)
            else:
                d.ellipse([px_ - 4, py_ - 4, px_ + 4, py_ + 4], fill=PHE, outline=K)
            d.rectangle([hx - 4, hy - 4, hx + 4, hy + 4], fill=ENZ, outline=K)
    if ST[1] <= t:
        fade = 1 - m
        for k in range(int(14 * fade)):
            y = 40 + ((t - ST[1]) * 55 + k * 41) % 260
            x = 10 + (k * 47) % 160 + 5 * math.sin(t * 2 + k)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=O2, outline=WHITE)
    return img

def payoff_scene(t):
    img = KIT.copy(); d = ImageDraw.Draw(img)
    cy = BOARD_Y - 36
    u = ease((t - PAY - 0.7) / 2.6)
    half_apple(d, 44, cy, 39, u)
    half_apple(d, 136, cy, 39, 0.12 * u)
    # lemon wedge above the right half
    d.pieslice([108, 92, 164, 148], 0, 180, fill=YEL, outline=K)
    d.pieslice([113, 97, 159, 143], 0, 180, fill=(255, 246, 170), outline=K)
    for k in range(3):
        y = 150 + ((t * 40 + k * 8) % 24)
        d.ellipse([129 + k * 5, y, 133 + k * 5, y + 5], fill=YEL, outline=K)
    return img

def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

HZ, HC = 1.04, (90, 172)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(hook_scene(src), HZ + 0.03 * ease(t / 1.5), HC), None
    if t < ST[0]:
        u = ease((t - SLOW_END) / (ENTER_END - SLOW_END))
        a = view(hook_scene(KEY[1]), HZ + (7 - HZ) * u ** 1.5, (90 + 36 * u, 172 + 16 * u))
        k = ease((u - 0.72) / 0.28)
        return (Image.blend(a, view(cell_scene(t)), k) if k > 0 else a), None
    if t < PAY:
        return view(cell_scene(t)), max(i for i, s_ in enumerate(ST) if t >= s_)
    if t < SAVE:
        p = view(payoff_scene(t))
        k = ease((t - PAY) / 0.7)
        if k < 1:
            return Image.blend(view(cell_scene(t), 1 + 2 * k), p, k), None
        return p, None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    return view(hook_scene(0.0), HZ, HC), None

# ---------------- overlays ----------------
TAGS = [("SECONDS", "JUST CUT"), ("MINUTES", "AIR GETS IN"), ("30+ MIN", "VARIES BY APPLE")]
NAMES = ["CELLS BREAK", "QUINONES", "MELANIN"]
TGT = [(90, 135), (90, 190), (90, 190)]
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:
        k = ease((t - T_HIT) / 0.12)
        f = font(SILK, 160); txt = "BROWN?!"; w = d.textlength(txt, font=f)
        d.text(((FW - w) / 2, 300 - int(40 * (1 - k))), txt, font=f, fill=YEL, stroke_width=12, stroke_fill=K)
    if st is not None:
        tag, sub = TAGS[st]
        fx.time_tag(d, t, ST[st], tag, SILK, sub)
        if t >= ST[st] + 0.8:
            gx, gy = TGT[st]
            fx.callout(d, t, ST[st] + 0.8, NAMES[st], (gx * S, gy * S), (300, 1300), SILK, 58, YEL if st == 2 else WHITE)
    if PAY + 1.0 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.0, "SAME APPLE", SILK, "RIGHT: LEMON", col=CORAL)
        if t >= PAY + 2.6:
            fx.callout(d, t, PAY + 2.6, "LEMON JUICE", (136 * S, 196 * S), (600, 1290), SILK, 58, YEL)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "WHY IT TURNS BROWN", [
            ([ENZ, PHE], "SECONDS", "CELLS BREAK"),
            ([O2, QUI], "MINUTES", "QUINONES"),
            ([BROWN, BROWN2], "30+ MIN", "MELANIN"),
            ([YEL, FLESH], "THE FIX", "LEMON JUICE"),
        ], SILK, footer="LEMON = SLOWER")
    else:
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
