# Pixel Science v2 EP29 - "How Deep Does the Ocean Go?", engine G (RANKING LADDER), cycle 1 #8. Built from templates/v2 (ladder scaffolding from EP21).
# Beats: coin dropped from a boat SPLASHes (HOW DEEP?!) -> REWIND/SLOW -> follow the coin down the ocean column: DIVER ~40 M / LAST LIGHT ~200 M / TITANIC ~3,800 M / CHALLENGER DEEP ~11,000 M -> payoff in the hook framing: ocean to scale, Everest fits with ~2 km to spare -> stage map -> loop.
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
    ("N2-1", 3.15, "Follow the coin down.", {"coin"}),
    ("N3-1", 5.25, "Divers stop around forty meters.", {"forty", "meters."}),
    ("N3-2", 8.25, "Sunlight fades out near two hundred meters.", {"two", "hundred"}),
    ("N3-3", 11.25, "Titanic: about three point eight kilometers.", {"three", "point", "eight"}),
    ("N3-4", 14.25, "The bottom: nearly eleven kilometers!", {"eleven", "kilometers!"}),
    ("N4-1", 17.70, "Everest would fit, with two kilometers to spare.", {"Everest", "spare."}),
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
T_HIT = 0.45                 # <<< EPISODE: coin hits the sea (SPLASH)
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.85)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 8.0, 11.0, 14.0]  # DIVER / LAST LIGHT / TITANIC / TRENCH (rungs, shallow -> deepest)
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
CUTS = [SAVE, LOOP]
# ---------------- scenes ----------------
SEA = 128                    # sea surface (world y and hook y)
WH = 1100                    # ocean column height (not to scale: one rung per depth)
WAT = [(0, (110, 210, 245)), (330, (60, 160, 230)), (540, (40, 110, 200)), (760, (34, 70, 160)), (1100, (28, 44, 120))]
SAND = (214, 180, 120); SAND2 = (176, 142, 92)
ROCK = (92, 96, 130); ROCK2 = (66, 70, 104)
HULL = (150, 50, 44); HULL2 = (60, 40, 40); FUN = (226, 176, 92)
BOAT = (214, 120, 70); BOAT2 = (160, 80, 50)
COIN = (255, 210, 60); COIN2 = (200, 140, 30)
SUIT = (40, 44, 70); TANK = (255, 217, 61)
SNOW = (245, 248, 255); MTN = (120, 120, 150); MTN2 = (90, 90, 120)
PX = 112
ITEM_Y = {"DIVER": 330, "LIGHT": 540, "TITANIC": 760, "TRENCH": 1000}
ORDER = ["DIVER", "LIGHT", "TITANIC", "TRENCH"]

def water_col(y):
    for (y0, c0), (y1, c1) in zip(WAT, WAT[1:]):
        if y <= y1:
            return mix(c0, c1, (y - y0) / (y1 - y0))
    return WAT[-1][1]

def draw_boat(d, x=6, y=116):
    d.polygon([(x, y), (x + 62, y), (x + 54, y + 16), (x + 8, y + 16)], fill=BOAT, outline=K)
    d.rectangle([x + 2, y + 2, x + 60, y + 4], fill=BOAT2)

def draw_diver(d, x, y, t):
    # side view swimming diver, head right; bubbles rise
    d.rectangle([x - 18, y - 6, x + 12, y + 4], fill=SUIT, outline=K)            # body
    d.rectangle([x - 14, y - 12, x + 6, y - 6], fill=TANK, outline=K)            # tank
    d.rectangle([x + 12, y - 8, x + 22, y + 4], fill=SKIN, outline=K)            # head
    d.rectangle([x + 16, y - 6, x + 23, y - 1], fill=CYAN, outline=K)            # mask
    kick = int(3 * math.sin(t * 6))
    d.polygon([(x - 18, y - 4), (x - 32, y - 8 + kick), (x - 32, y + 2 + kick), (x - 18, y + 4)], fill=TANK, outline=K)  # fins
    for i in range(3):
        by = y - 16 - ((t * 20 + i * 9) % 30)
        d.ellipse([x + 18 + i % 2 * 3, by, x + 21 + i % 2 * 3, by + 3], outline=WHITE)

def draw_beam(img, y_end):
    # slanted sunbeams fading to nothing at y_end (world)
    d = ImageDraw.Draw(img)
    for bx in (70, 110, 150):
        for y in range(SEA, y_end, 3):
            k = (y - SEA) / (y_end - SEA)
            if (y // 3) % 2 == 0 and k < 0.98:
                x = bx + int((y - SEA) * 0.12)
                c = mix(mix(water_col(y), (255, 245, 170), 0.55), water_col(y), k ** 0.7)
                d.rectangle([x, y, x + 5, y + 1], fill=c)

def draw_fish(d, x, y, t):
    d.ellipse([x - 7, y - 4, x + 7, y + 4], fill=(120, 150, 210), outline=K)
    d.polygon([(x - 7, y), (x - 13, y - 4), (x - 13, y + 4)], fill=(120, 150, 210), outline=K)
    d.rectangle([x + 3, y - 2, x + 4, y - 1], fill=K)
    if int(t * 3) % 2 == 0:   # tiny glow dot (lanternfish-ish)
        d.rectangle([x - 2, y + 1, x - 1, y + 2], fill=(160, 255, 235))

def draw_titanic(d, x, y):
    # wreck resting on a mud mound, slightly tilted
    d.ellipse([x - 60, y + 2, x + 60, y + 30], fill=SAND2, outline=K)
    d.polygon([(x - 46, y - 10), (x + 44, y - 14), (x + 40, y + 6), (x - 40, y + 8)], fill=HULL2, outline=K)
    d.polygon([(x - 44, y - 2), (x + 42, y - 5), (x + 40, y + 6), (x - 40, y + 8)], fill=HULL, outline=K)
    d.rectangle([x - 30, y - 18, x + 28, y - 11], fill=(230, 224, 210), outline=K)
    for i, fx_ in enumerate((-22, -8, 6, 20)):
        d.rectangle([x + fx_, y - 30, x + fx_ + 6, y - 18], fill=FUN, outline=K)
        d.rectangle([x + fx_, y - 30, x + fx_ + 6, y - 27], fill=K)
    for i in range(6):
        d.rectangle([x - 34 + i * 12, y - 7, x - 31 + i * 12, y - 6], fill=(255, 230, 150))

def draw_trench(d):
    # V trench walls + floor at ITEM_Y["TRENCH"]
    fy = ITEM_Y["TRENCH"]
    d.polygon([(0, fy - 150), (60, fy - 100), (92, fy), (0, WH), (0, fy - 150)], fill=ROCK, outline=K)
    d.polygon([(W, fy - 170), (160, fy - 110), (140, fy), (W, WH)], fill=ROCK, outline=K)
    d.rectangle([0, fy, W, WH], fill=ROCK2)
    d.line([(92, fy), (140, fy)], fill=K)
    for x in range(4, W, 16):
        d.rectangle([x, fy + 8 + (x * 7) % 12, x + 3, fy + 10 + (x * 7) % 12], fill=ROCK)

def ocean_static():
    img = Image.new("RGB", (W, WH), SKY)
    d = ImageDraw.Draw(img)
    for y in range(SEA, WH):
        d.line([(0, y), (W, y)], fill=water_col(y))
    for cx, cy, r in ((128, 40, 10), (140, 35, 13), (154, 41, 9)):   # cloud
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    draw_beam(img, ITEM_Y["LIGHT"])
    d = ImageDraw.Draw(img)
    # ladder = depth ruler (starts below the hook view)
    d.rectangle([14, 300, 19, WH], fill=WOOD, outline=K); d.rectangle([42, 300, 47, WH], fill=WOOD, outline=K)
    for y in range(316, WH, 22):
        d.rectangle([19, y, 42, y + 3], fill=WOOD2, outline=K)
    d.rectangle([47, ITEM_Y["TITANIC"] + 14, W, ITEM_Y["TITANIC"] + 30], fill=ROCK, outline=K)   # ledge
    draw_titanic(d, PX, ITEM_Y["TITANIC"])
    draw_trench(d)
    return img
OCEAN = ocean_static()

def waves(d, t, y=SEA):
    for x in range(0, W, 12):
        o = int(2 * math.sin(t * 3 + x / 9))
        d.rectangle([x, y - 2 + o, x + 7, y + o], fill=WHITE)

def coin_hook(src):
    if src < T_HIT:
        k = src / T_HIT
        return 66 + 22 * k, 94 + (SEA - 94) * k ** 2
    return 88 + 2 * math.sin(src * 7), SEA + 6 + 34 * (src - T_HIT)

CAM_HOOK = 160
CAM = {"DIVER": 330, "LIGHT": 540, "TITANIC": 760, "TRENCH": WH - 160}
def cam_y(t):
    if t < SLOW_END:
        return CAM_HOOK
    if t < ST[0]:
        return CAM_HOOK + (CAM["DIVER"] - CAM_HOOK) * ease((t - SLOW_END) / (ST[0] - SLOW_END))
    cy = CAM["DIVER"]
    for i in range(1, 4):
        if t >= ST[i]:
            cy = CAM[ORDER[i - 1]] + (CAM[ORDER[i]] - CAM[ORDER[i - 1]]) * ease((t - ST[i]) / 0.8)
    if t >= PAY:   # pull straight back up to the surface
        cy = CAM["TRENCH"] + (CAM_HOOK - CAM["TRENCH"]) * ease((t - PAY) / 0.8)
    return cy

def coin_world(t):
    if t < SLOW_END:
        return coin_hook(fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY) or t)
    x0, y0 = coin_hook(KEY[1])
    u = clamp01((t - SLOW_END) / (ENTER_END - SLOW_END))
    x = x0 + (150 - x0) * ease(u) + 2 * math.sin(t * 5)
    y = cam_y(t) - CAM_HOOK + y0
    land = ITEM_Y["TRENCH"] - 4
    if t >= ST[3]:
        y = min(land, y + 60 * ease((t - ST[3]) / 1.0))
        if t >= ST[3] + 1.0:
            x = 120
        else:
            x = x + (120 - x) * ease((t - ST[3]) / 1.0)
    return x, y

def draw_coin(d, x, y, glint=False):
    x, y = int(x), int(y)
    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=COIN, outline=K)
    d.rectangle([x - 1, y - 2, x + 1, y + 1], fill=COIN2)
    if glint:
        d.rectangle([x + 5, y - 8, x + 6, y - 5], fill=WHITE); d.rectangle([x + 4, y - 7, x + 7, y - 6], fill=WHITE)

def ocean_frame(t, src=None, john=True):
    """World crop at the camera. src = hook source time (hook/replay/loop), else the column below."""
    img = OCEAN.copy(); d = ImageDraw.Draw(img)
    tt = src if src is not None else t
    waves(d, tt)
    draw_diver(d, PX, ITEM_Y["DIVER"], t)
    draw_fish(d, PX + int(10 * math.sin(t)), ITEM_Y["LIGHT"], t)
    if john:
        face = "surprised" if (src is not None and src > T_HIT + 0.1) else "neutral"
        draw_john(d, 22, 78, 2, face)
    draw_boat(d)
    if src is not None:
        cx, cy = coin_hook(src)
        if src >= T_HIT:   # splash crown + rings
            k = clamp01((src - T_HIT) / 0.45)
            if k < 1:
                for i in range(5):
                    a = math.radians(200 + i * 35)
                    px_, py_ = 88 + math.cos(a) * 16 * k, SEA - 4 - math.sin(math.radians(30 + i * 30)) * 22 * k * (1.2 - k)
                    d.rectangle([px_ - 1, py_ - 1, px_ + 1, py_ + 1], fill=WHITE)
            r = 4 + 18 * clamp01((src - T_HIT) / 0.6)
            d.arc([88 - r, SEA - 3, 88 + r, SEA + 3], 0, 360, fill=WHITE)
    else:
        cx, cy = coin_world(t)
    if src is not None or t < PAY:
        draw_coin(d, cx, cy, glint=(src is None and t >= ST[3] + 1.0))
    top = int(min(max((CAM_HOOK if src is not None else cam_y(t)) - H / 2, 0), WH - H))
    return img.crop((0, top, W, top + H)), top

# ---- payoff: hook framing again, the whole ocean squeezed to scale under the boat ----
KM = (308 - SEA) / 11.0          # 11 km -> 180 px
EV_H = 8.849 * KM
def payoff_scene(t):
    img = Image.new("RGB", (W, H), SKY); d = ImageDraw.Draw(img)
    for y in range(SEA, H):
        d.line([(0, y), (W, y)], fill=water_col(SEA + (y - SEA) * (WH - SEA) / (H - SEA)))
    for cx, cy, r in ((128, 40, 10), (140, 35, 13), (154, 41, 9)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    waves(d, t)
    fy = 308; ab = SEA + 4.0 * KM   # abyssal plain ~4 km (illustrative), trench to ~11 km
    d.polygon([(0, ab), (34, ab), (64, fy), (136, fy), (166, ab), (W, ab), (W, H), (0, H)], fill=ROCK, outline=K)
    d.rectangle([0, fy, W, H], fill=ROCK2)
    # Titanic marker on the plain (~3.8 km) and a tiny diver just under the surface
    tx, ty = 18, SEA + 3.8 * KM
    d.rectangle([tx - 8, ty - 3, tx + 8, ty + 1], fill=HULL, outline=K)
    d.rectangle([tx - 4, ty - 6, tx + 3, ty - 3], fill=FUN, outline=K)
    d.rectangle([150, SEA + 3, 160, SEA + 6], fill=SUIT, outline=K); d.rectangle([152, SEA + 1, 156, SEA + 3], fill=TANK)
    draw_boat(d)
    # Everest rises from below into the trench
    u = ease((t - (PAY + 0.9)) / 1.3)
    off = int((1 - u) * 200)
    base = fy + off; peak = fy - EV_H + off
    cx = 100
    d.polygon([(cx - 46, base + 1), (cx - 8, peak + 10), (cx, peak), (cx + 10, peak + 12), (cx + 46, base + 1)], fill=MTN, outline=K)
    d.polygon([(cx + 2, peak + 4), (cx + 10, peak + 12), (cx + 46, base + 1), (cx + 14, base + 1)], fill=MTN2)
    d.polygon([(cx - 8, peak + 10), (cx, peak), (cx + 10, peak + 12), (cx + 4, peak + 16), (cx - 4, peak + 12)], fill=SNOW, outline=K)
    if u >= 1 and t >= PAY + 2.2:   # "still ~2 km of water" bracket
        bx = 112
        d.line([(bx, SEA + 2), (bx, int(peak) - 2)], fill=YEL, width=2)
        d.line([(bx - 4, SEA + 2), (bx + 4, SEA + 2)], fill=YEL, width=2)
        d.line([(bx - 4, int(peak) - 2), (bx + 4, int(peak) - 2)], fill=YEL, width=2)
    return img, peak

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

HZ, HC = 1.45, (70, 150)   # hook close-up: boat + coin fill the frame
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        img, _ = ocean_frame(t, src)
        return view(img, HZ + 0.04 * ease(t / 1.5), HC), None
    if t < ST[0]:   # entry: one continuous dive, following the coin down
        img, _ = ocean_frame(t)
        u = ease((t - SLOW_END) / 1.3)
        return view(img, HZ + (1.0 - HZ) * u, (HC[0] + (90 - HC[0]) * u, HC[1] + (160 - HC[1]) * u)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        img, _ = ocean_frame(t)
        return view(img), st
    if t < SAVE:   # payoff: rush back up to the hook framing, then the to-scale ocean with Everest
        if t < PAY + 0.8:
            img, _ = ocean_frame(t, john=False)
            return view(img), None
        pimg, _ = payoff_scene(t)
        if t < PAY + 1.0:
            img, _ = ocean_frame(PAY + 0.8, john=False)
            return Image.blend(view(img), view(pimg), ease((t - PAY - 0.8) / 0.2)), None
        return view(pimg), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    img, _ = ocean_frame(t, 0.0)    # loop: hook start pose (= frame 0)
    return view(img, HZ, HC), None

# ---------------- overlays ----------------
TAGS = [("~40 M", "SCUBA LIMIT"), ("~200 M", "SUNLIGHT ENDS"), ("~3,800 M", "TITANIC WRECK"), ("~11,000 M", "#1 DEEPEST")]
NAMES = ["DIVER", "LAST LIGHT", "TITANIC", "CHALLENGER DEEP"]
TGT = {"DIVER": (PX + 4, 330), "LIGHT": (PX + 34, 528), "TITANIC": (PX + 30, 742), "TRENCH": (120, 996)}
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:   # hook word (adopted default since EP23/EP24)
        k = ease((t - T_HIT) / 0.12)
        f = font(SILK, 128); txt = "HOW DEEP?!"; w = d.textlength(txt, font=f)
        d.text(((FW - w) / 2, 1290 - int(40 * (1 - k))), txt, font=f, fill=YEL, stroke_width=10, stroke_fill=K)
    if st is not None:
        top = int(min(max(cam_y(t) - H / 2, 0), WH - H))
        tag, sub = TAGS[st]
        fx.time_tag(d, t, ST[st], tag, SILK, sub)
        if t >= ST[st] + 0.8:   # camera has arrived
            gx, gy = TGT[ORDER[st]]
            sx, sy = gx * S, (gy - top) * S
            fx.callout(d, t, ST[st] + 0.8, NAMES[st], (sx, sy), (300, min(sy + 260, 1240)), SILK,
                       50 if st == 3 else 58, YEL if st == 3 else WHITE)
    if PAY + 1.2 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.2, "EVEREST FITS", SILK, "~2 KM TO SPARE", col=CORAL)
        if t >= PAY + 2.4:
            _, peak = payoff_scene(t)
            fx.callout(d, t, PAY + 2.4, "EVEREST 8,849 M", (100 * S, int(peak) * S + 30), (300, 1240), SILK, 50, WHITE)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "HOW DEEP IS THE SEA?", [
            ([SUIT, TANK], "~40 M", "SCUBA DIVER"),
            ([(255, 240, 160), (40, 110, 200)], "~200 M", "SUNLIGHT ENDS"),
            ([HULL, FUN], "~3,800 M", "TITANIC"),
            ([(28, 44, 120), COIN], "~11,000 M", "MARIANA TRENCH"),
        ], SILK, footer="EVEREST FITS INSIDE")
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
