# Pixel Science v2 EP31 - "Why Does Spicy Food Feel Hot?", engine C (CHAIN), cycle 2 #2, body.
# Beats: knife slices a chili, oil sprays (SPICY?!) -> REWIND/SLOW -> zoom into the tongue: CAPSAICIN sticks / HEAT SENSORS fire / BRAIN cooling mode -> payoff in hook framing: water vs milk -> stage map -> loop.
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
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N2-1", 3.15, "Look inside.", {"inside."}),
    ("N3-1", 5.30, "Capsaicin, a chili oil, sticks to heat sensors.", {"Capsaicin,", "sensors."}),
    ("N3-2", 9.20, "They fire a heat alarm, though nothing is hot.", {"alarm,", "hot."}),
    ("N3-3", 13.20, "Brain says cool down: sweat, runny nose.", {"sweat,", "nose."}),
    ("N4-1", 17.50, "Water won't wash it off. Milk's casein will.", {"Water", "casein"}),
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
T_HIT = 0.45                 # knife through the chili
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
LEAF = (80, 180, 70)
ORG = (255, 140, 30); ORG2 = (255, 200, 90)
TONG = (255, 150, 165); TONG2 = (235, 110, 135)
TEAL = (31, 181, 168)
BRAIN = (255, 170, 195)
CAS = (170, 90, 220)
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

CX0, CX1 = 40, 152
def chili_h(x):
    u = (x - CX0) / (CX1 - CX0)
    return 17 * (1 - u ** 2.6) ** 0.55 + 3
def chili_y(x):
    u = (x - CX0) / (CX1 - CX0)
    return BOARD_Y - 19 + 9 * u * u - 5 * u
def chili_piece(d, xa, xb, dx=0, dy=0):
    top = [(x + dx, chili_y(x) - chili_h(x) + dy) for x in range(xa, xb + 1, 2)]
    bot = [(x + dx, chili_y(x) + chili_h(x) + dy) for x in range(xb, xa - 1, -2)]
    d.polygon(top + bot, fill=RED, outline=K)
    d.polygon([(x + dx, chili_y(x) - chili_h(x) + 3 + dy) for x in range(xa + 2, xb - 1, 2)][:14] +
              [(xb - 4 + dx, chili_y(xb) - chili_h(xb) + 5 + dy), (xa + 2 + dx, chili_y(xa) - 5 + dy)], fill=(255, 120, 110))
    if xa <= CX0 + 1:   # stem
        d.rectangle([CX0 - 12 + dx, chili_y(CX0) - 10 + dy, CX0 + 2 + dx, chili_y(CX0) + 4 + dy], fill=LEAF, outline=K)

def knife(d, x, tip):
    d.polygon([(x - 2, tip), (x + 6, tip - 8), (x + 6, tip - 96), (x - 4, tip - 96), (x - 4, tip - 6)], fill=(210, 222, 235), outline=K)
    d.rectangle([x - 7, tip - 136, x + 9, tip - 96], fill=PANTS, outline=K)

CUTX = 84
def hook_scene(src):
    img = KIT.copy(); d = ImageDraw.Draw(img)
    draw_john(d, 24, 244, 2, "surprised" if src > T_HIT + 0.1 else "neutral")
    if src > T_HIT + 0.25:   # sweat drop
        d.polygon([(24, 262), (28, 262), (26, 258)], fill=CYAN, outline=K)
    if src < T_HIT:
        chili_piece(d, CX0, CX1)
        k = src / T_HIT
        knife(d, CUTX, int(BOARD_Y - 90 + (90 + 6) * k ** 2) - 0)
    else:
        u = ease((src - T_HIT) / 0.4)
        off = 3 + 14 * u
        chili_piece(d, CX0, CUTX, -int(off))
        chili_piece(d, CUTX, CX1, int(off))
        if src < T_HIT + 0.3:
            knife(d, CUTX, BOARD_Y)
        rr = np.random.default_rng(5)
        for i in range(14):    # oil spray
            a = math.radians(rr.uniform(215, 325)); q = (14 + rr.uniform(0, 30)) + 150 * (src - T_HIT) * rr.uniform(0.5, 1.0)
            px_, py_ = CUTX + math.cos(a) * q, BOARD_Y - 22 + math.sin(a) * q + 60 * (src - T_HIT) ** 2
            d.ellipse([px_ - 2, py_ - 2, px_ + 2, py_ + 2], fill=ORG, outline=K)
    return img

# --- tongue cross-section: stages 1 and 2 ---
RX = [30, 90, 150]
TY = 130
def tongue_scene(t):
    img = Image.new("RGB", (W, H), (222, 244, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, TY, W, H], fill=TONG, outline=K)
    for x in range(0, W, 12):   # bumpy surface
        d.rectangle([x, TY - 3, x + 6, TY + 1], fill=TONG, outline=K)
    op = ease((t - ST[1]) / 0.5) if t >= ST[1] else 0
    # nerve lines + trunk
    for x in RX:
        d.line([(x, TY + 22), (x, 270)], fill=YEL, width=3)
    d.line([(RX[0], 270), (170, 270)], fill=YEL, width=4)
    d.polygon([(166, 262), (178, 270), (166, 278)], fill=YEL, outline=K)
    if op > 0:
        for i, x in enumerate(RX):
            for j in range(2):
                pt = ((t - ST[1]) * 0.9 + i * 0.27 + j * 0.5) % 1.0
                py_ = TY + 22 + pt * (270 - TY - 22)
                d.rectangle([x - 3, py_ - 3, x + 3, py_ + 3], fill=WHITE, outline=K)
    # receptors (two teal pillars with a gap)
    for x in RX:
        gap = 3 + 6 * op
        d.rectangle([x - 8 - gap // 2, TY - 14, x - gap // 2, TY + 22], fill=TEAL, outline=K)
        d.rectangle([x + gap // 2, TY - 14, x + 8 + gap // 2, TY + 22], fill=TEAL, outline=K)
        if op > 0.2:
            r = 10 + 4 * math.sin(t * 9 + x)
            d.ellipse([x - r, TY + 6 - r, x + r, TY + 6 + r], outline=RED, width=2)
    # capsaicin blobs
    for k in range(6):
        x = RX[k % 3] + (-7 if k < 3 else 7)
        s0 = ST[0] + 0.15 + 0.38 * k
        u = ease((t - s0) / 1.5)
        y = -8 + (TY - 18 + 4 * (k // 3) - (-8)) * u
        if t < ST[0] - 0.5:
            continue
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=ORG, outline=K)
        d.ellipse([x - 2, y - 3, x, y - 1], fill=ORG2)
    # alarm bursts
    if op > 0:
        for x in RX:
            if int(t * 4) % 2 == 0:
                d.polygon([(x - 3, TY - 44), (x + 3, TY - 44), (x + 2, TY - 28), (x - 2, TY - 28)], fill=RED, outline=K)
                d.rectangle([x - 2, TY - 24, x + 2, TY - 20], fill=RED, outline=K)
    return img

# --- brain + body reaction: stage 3 ---
def head_scene(t):
    img = Image.new("RGB", (W, H), (222, 244, 255)); d = ImageDraw.Draw(img)
    d.rectangle([16, 262, 164, H], fill=WHITE, outline=K)
    d.ellipse([34, 84, 150, 260], fill=SKIN, outline=K)
    d.polygon([(147, 176), (168, 200), (147, 208)], fill=SKIN, outline=K)
    d.ellipse([112, 168, 120, 176], fill=K)
    d.line([(110, 232), (136, 232)], fill=(170, 60, 70), width=3)
    glow = 0.5 + 0.5 * math.sin(t * 8)
    d.ellipse([44, 98, 138, 168], fill=mix(BRAIN, RED, 0.5 * glow), outline=K)
    for (a, b) in ((58, 116), (88, 110), (66, 138), (100, 136)):
        d.line([(a, b), (a + 6, b + 6), (a + 12, b), (a + 18, b + 6), (a + 24, b)], fill=K, width=2)
    # HOT bubble
    d.rounded_rectangle([104, 60, 164, 86], 6, fill=RED, outline=K, width=2)
    d.text((110, 64), "HOT!", font=font(SILK, 16), fill=WHITE)
    # sweat drops (forehead) + runny nose
    s = t - ST[2]
    for k in range(4):
        ph = (s * 0.7 + k * 0.25) % 1.0
        x = 46 + k * 14; y = 100 + ph * 60
        d.polygon([(x - 3, y + 5), (x + 3, y + 5), (x, y - 4)], fill=CYAN, outline=K)
    for k in range(3):
        ph = (s * 0.8 + k * 0.33) % 1.0
        x = 164; y = 204 + ph * 40
        d.polygon([(x - 3, y + 5), (x + 3, y + 5), (x, y - 4)], fill=CYAN, outline=K)
    return img

# --- payoff: water vs milk, same kitchen framing as the hook ---
OILS = [(10, 8), (24, 12), (36, 6), (16, 18), (30, 20)]
def glass(d, x0, fill):
    d.rectangle([x0, 130, x0 + 48, 208], fill=fill, outline=K, width=2)
def payoff_scene(t):
    img = KIT.copy(); d = ImageDraw.Draw(img)
    glass(d, 28, (170, 225, 255)); glass(d, 104, (252, 252, 255))
    d.text((32, 218), "WATER", font=font(SILK, 9), fill=K); d.text((114, 218), "MILK", font=font(SILK, 9), fill=K)
    u = ease((t - PAY - 1.2) / 2.4)
    for i, (ox, oy) in enumerate(OILS):
        wx = 28 + ox + 2 * math.sin(t * 2 + i); wy = 134 + oy + 1.5 * math.cos(t * 2.3 + i)
        d.ellipse([wx - 3, wy - 3, wx + 3, wy + 3], fill=ORG, outline=K)          # water: oil stays whole
        mx = 104 + ox; my = 134 + oy
        r = max(0.5, 3 * (1 - 0.8 * u))
        if u > 0.05:
            for j in range(6):
                a = j * 1.047 + t * 0.5
                q = 6 + 1.5 * (1 - u)
                d.rectangle([mx + math.cos(a) * q - 1, my + math.sin(a) * q - 1, mx + math.cos(a) * q + 1, my + math.sin(a) * q + 1], fill=CAS)
        d.ellipse([mx - r, my - r, mx + r, my + r], fill=ORG, outline=K if r > 1.5 else None)
    return img


def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

HZ, HC = 1.3, (90, 192)
def stage_scene(t):
    return tongue_scene(t) if t < ST[2] else head_scene(t)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(hook_scene(src), HZ + 0.03 * ease(t / 1.5), HC), None
    if t < ST[0]:
        u = ease((t - SLOW_END) / (ENTER_END - SLOW_END))
        a = view(hook_scene(KEY[1]), HZ + (7 - HZ) * u ** 1.5, (90 + (CUTX - 90) * u, 192 + 4 * u))
        k = ease((u - 0.72) / 0.28)
        return (Image.blend(a, view(stage_scene(t)), k) if k > 0 else a), None
    if t < PAY:
        return view(stage_scene(t)), max(i for i, s_ in enumerate(ST) if t >= s_)
    if t < SAVE:
        p = view(payoff_scene(t), HZ, HC)
        k = ease((t - PAY) / 0.7)
        if k < 1:
            return Image.blend(view(stage_scene(t), 1 + 2 * k), p, k), None
        return p, None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    return view(hook_scene(0.0), HZ, HC), None

# ---------------- overlays ----------------
TAGS = [("BITE", "OIL STICKS"), ("INSTANT", "NO REAL HEAT"), ("THEN", "BODY REACTS")]
NAMES = ["CAPSAICIN", "HEAT SENSORS", "COOLING MODE"]
TGT = [(83, 114), (90, 135), (90, 130)]
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:
        k = ease((t - T_HIT) / 0.12)
        f = font(SILK, 160); txt = "SPICY?!"; w = d.textlength(txt, font=f)
        d.text(((FW - w) / 2, 300 - int(40 * (1 - k))), txt, font=f, fill=YEL, stroke_width=12, stroke_fill=K)
    if st is not None:
        tag, sub = TAGS[st]
        fx.time_tag(d, t, ST[st], tag, SILK, sub)
        if t >= ST[st] + 0.8:
            gx, gy = TGT[st]
            fx.callout(d, t, ST[st] + 0.8, NAMES[st], (gx * S, gy * S), (300, 1300), SILK, 58, YEL if st == 2 else WHITE)
    if PAY + 1.0 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.0, "SAME BURN", SILK, "WATER VS MILK", col=CORAL)
        if t >= PAY + 2.6:
            fx.callout(d, t, PAY + 2.6, "CASEIN", (128 * S, 180 * S), (600, 1290), SILK, 58, YEL)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "WHY SPICY FEELS HOT", [
            ([ORG, ORG2], "BITE", "CAPSAICIN"),
            ([TEAL, RED], "INSTANT", "HEAT SENSORS"),
            ([BRAIN, CYAN], "THEN", "BRAIN: COOL DOWN"),
            ([CAS, WHITE], "THE FIX", "MILK, NOT WATER"),
        ], SILK, footer="MILK BEATS WATER")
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
