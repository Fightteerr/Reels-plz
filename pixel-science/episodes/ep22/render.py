# Pixel Science v2 TEMPLATE (master prompt v2, 2026-12-14) - "How a Bruise Changes Color", engine A (TIME-LAPSE).
# Copy this folder for every new episode and rewrite the parts marked  # <<< EPISODE.
# v2 skeleton (keep it): 0-1.5 s hook with NO title (everyday moment already happening)
#   -> 1.5-3.0 s REWIND + SLOW replay of the hook (fx.replay_src / fx.replay_fx, channel signature)
#   -> 3.0-5.0 s one continuous zoom / cutaway into the subject (no hard cut)
#   -> 5-17 s 3-4 stages: top-left time/scale tag (fx.time_tag) + ONE noun callout at a time (fx.callout),
#      one motion per stage
#   -> 17-22 s payoff in the SAME framing as the hook (before/after at a glance)
#   -> 22-24.5 s still stage-map save frame (fx.stage_map, >= 1.5 s, nothing moves)
#   -> 24.5-26 s loop: the hook's start pose comes back and fx.loop_blend melts into frame 0.
# Mascot John (NO NECK) appears only in the hook and the loop ending, small. Bright backgrounds
# (cream indoors / cyan sky), side view, subject ~70% of the frame, cross-section style inside.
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
EPI = (252, 214, 186); DERM = (238, 150, 160); FAT = (250, 230, 150); CAP = (200, 40, 60)
RED = (214, 40, 48); BLUE = (60, 90, 200); PURP = (120, 50, 150); GREEN = (110, 170, 60); YELLOW = (230, 200, 60)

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
# EP22 (owner pick, engine F SPLIT, body): Why Does Your Recorded Voice Sound So Different?
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N2-1", 3.15, "You hear yourself two ways.", {"two", "ways."}),
    ("N3-1", 5.20, "Through the air, like everyone else.", {"air,", "everyone"}),
    ("N3-2", 9.20, "And through your skull bones, which boost the deep tones.", {"skull", "bones,", "deep"}),
    ("N3-3", 13.20, "A mic only catches the air, so you sound thinner.", {"mic", "air,", "thinner."}),
    ("N4-1", 18.00, "Same voice. Different path.", {"Same", "Different", "path."}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {}
WORDS = []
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

T_HIT = 0.45                 # playback starts: the thin recorded voice hits John
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.75)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]        # AIR / BONE / MIC
PAY = 17.0
SAVE = 22.0
LOOP = 24.0                  # loop starts 0.5 s earlier: the on-screen share line needs ~2 s (the one variable)
T_GREEN = ST[1] + 0.6        # bone path lights up (SFX)
T_PICK = ST[2] + 0.6
CUTS = [SAVE, LOOP]

# ---------------- scenes ----------------
BONE = (238, 230, 206); ORANGE = (255, 150, 50); HAIR = (70, 50, 40); PINK = (255, 140, 170)
SCREEN = (236, 242, 255); PHONE = (44, 48, 70); GREY = (150, 156, 176)

def desk_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 222, 8):
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([132, 30, 172, 80], fill=SKY, outline=K)          # window
    d.line([(152, 30), (152, 80)], fill=K); d.line([(132, 55), (172, 55)], fill=K)
    d.rectangle([140, 196, 156, 222], fill=(240, 120, 90), outline=K)   # mug
    d.rectangle([156, 202, 161, 214], outline=K)
    return img
DESK = desk_bg()

def draw_desk(d):
    d.rectangle([0, 222, W, 232], fill=WOOD, outline=K)
    d.rectangle([0, 232, W, H], fill=WOOD2)
    for y in range(244, H, 14):
        d.line([(0, y), (W, y)], fill=mix(WOOD2, K, 0.2))

def wave_y(x, t, lo, hi, ph=0.0):
    return lo * math.sin(x * 0.11 + t * 5 + ph) + hi * math.sin(x * 0.85 + t * 22 + ph)

def draw_wave(d, x0, x1, yc, t, lo, hi, col, width):
    pts = [(x, yc + wave_y(x, t, lo, hi)) for x in range(int(x0), int(x1) + 1)]
    d.line(pts, fill=K, width=width + 2)
    d.line(pts, fill=col, width=width)

def phone(d, src, pay=None):
    """Phone propped on the desk, voice-note screen. pay = 0..1 payoff (two waves on screen)."""
    wob = 1 if (src < T_HIT and int(src * 20) % 2) else 0
    x0, y0 = 56 + wob, 66
    d.rectangle([x0 + 4, y0 + 4, x0 + 68, y0 + 160], fill=mix(CREAM, K, 0.3))
    d.rectangle([x0, y0, x0 + 64, y0 + 156], fill=PHONE, outline=K)
    d.rectangle([x0 + 5, y0 + 10, x0 + 59, y0 + 140], fill=SCREEN)
    d.rectangle([x0 + 26, y0 + 146, x0 + 38, y0 + 149], fill=GREY)     # speaker grille
    if pay is None:
        cx, cy = x0 + 32, y0 + 48
        playing = src >= T_HIT
        r = 13 + (int(2 * (1 + math.sin(src * 12))) if not playing else 0)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CORAL if not playing else CYAN, outline=K)
        if playing:
            d.rectangle([cx - 5, cy - 6, cx - 2, cy + 6], fill=WHITE); d.rectangle([cx + 2, cy - 6, cx + 5, cy + 6], fill=WHITE)
        else:
            d.polygon([(cx - 4, cy - 7), (cx - 4, cy + 7), (cx + 7, cy)], fill=WHITE)
        head = clamp01((src - T_HIT) / 1.0)
        for i, x in enumerate(range(x0 + 9, x0 + 57, 4)):
            h = 3 + int(9 * abs(math.sin(i * 1.7 + 0.5)) * abs(math.sin(i * 0.6)))
            played = (x - x0 - 9) / 48 < head
            col = BLUE if played else GREY
            if played and src >= T_HIT:
                h += int(3 * abs(math.sin(src * 30 + i)))
            d.rectangle([x, y0 + 100 - h, x + 2, y0 + 100 + h], fill=col)
        if src < 0.2 or (int(src * 4) % 2 == 0 and not playing):
            d.ellipse([x0 + 9, y0 + 15, x0 + 14, y0 + 20], fill=RED)   # rec dot blink
        if playing:   # thin sound arcs from the speaker, flying left at John
            for k in range(3):
                rr = ((src - T_HIT) * 60 + k * 12) % 36 + 4
                d.arc([x0 + 32 - rr, y0 + 150 - rr, x0 + 32 + rr, y0 + 150 + rr], 150, 250, fill=CYAN, width=1)
    else:
        a = ease(pay)
        draw_wave(d, x0 + 8, x0 + 56, y0 + 50, src, 12 * a + 1, 2, ORANGE, 3)
        draw_wave(d, x0 + 8, x0 + 56, y0 + 50, src, 0, 2, BLUE, 1)
        d.line([(x0 + 8, y0 + 76), (x0 + 56, y0 + 76)], fill=GREY)
        draw_wave(d, x0 + 8, x0 + 56, y0 + 104, src, 1, 3 * a + 1, BLUE, 1)

def scene_hook(src, john=True, pay=None):
    img = DESK.copy()
    d = ImageDraw.Draw(img)
    if john:
        hit = src >= T_HIT
        jx = 6 - (3 if T_HIT <= src < T_HIT + 0.5 else 0)
        sh = (1 if int(src * 40) % 2 else -1) if T_HIT <= src < T_HIT + 0.3 else 0
        draw_john(d, jx + sh, 184 - (2 if hit else 0), 2, "surprised" if hit else ("smile" if john == "smile" else "neutral"))
        if hit and src < T_HIT + 1.2:
            d.rectangle([jx + 36, 168, jx + 39, 178], fill=YEL, outline=K)     # "!"
            d.rectangle([jx + 36, 181, jx + 39, 184], fill=YEL, outline=K)
    phone(d, src, pay)
    draw_desk(d)
    return img

# ---- split view: YOU HEAR (air + bone) | MIC HEARS (air only) ----
HC = (40, 122); HR = 27
MOUTH = (66, 132); EAR = (34, 124); COCH = (44, 116)
AIR_PATH = [(68, 134), (80, 148), (70, 160), (44, 160), (22, 150), (18, 136), (30, 126)]

def along(path, u):
    seg = len(path) - 1; f = u * seg; i = min(int(f), seg - 1); k = f - i
    return (path[i][0] + (path[i + 1][0] - path[i][0]) * k, path[i][1] + (path[i + 1][1] - path[i][1]) * k)

def scene_split(t, cover=False):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    d.rectangle([90, 70, 91, 212], fill=K)                                 # split line
    talk = int(t * 8) % 2
    bone_on = clamp01((t - ST[1] - 0.2) / 0.8)
    # left: head cross-section (no neck: head sits on the shoulders), facing right
    d.rectangle([12, 150, 70, 172], fill=SHORTS, outline=K)                # shoulders
    hx, hy = HC
    d.ellipse([hx - HR, hy - HR, hx + HR, hy + HR], fill=mix(BONE, ORANGE, 0.55 * bone_on * (0.6 + 0.4 * math.sin(t * 9))), outline=K)
    d.ellipse([hx - HR + 4, hy - HR + 4, hx + HR - 4, hy + HR - 4], fill=SKIN)
    d.chord([hx - HR - 1, hy - HR - 1, hx + HR + 1, hy + HR + 1], 190, 300, fill=HAIR, outline=K)
    d.polygon([(66, 116), (72, 124), (66, 126)], fill=SKIN, outline=K)     # nose
    d.rectangle([60, 110, 62, 113], fill=K)                                # eye
    d.rectangle([61, 130 - talk, 67, 133 + talk], fill=(170, 60, 70), outline=K)   # talking mouth
    d.ellipse([28, 116, 38, 132], fill=SKIN2, outline=K)                   # outer ear
    d.ellipse([COCH[0] - 5, COCH[1] - 5, COCH[0] + 5, COCH[1] + 5], fill=PINK, outline=K)   # cochlea
    d.arc([COCH[0] - 3, COCH[1] - 3, COCH[0] + 3, COCH[1] + 3], 0, 270, fill=K)
    # air path (always): blue dots from the mouth, around, into the ear
    if t >= ST[0] - 1.5 or cover:
        for k in range(6):
            u = ((t * 0.55) + k / 6) % 1.0
            x, y = along(AIR_PATH, u)
            d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=CYAN, outline=K)
        for k in range(3):
            rr = (t * 18 + k * 7) % 21 + 3
            d.arc([MOUTH[0] - rr, MOUTH[1] - rr, MOUTH[0] + rr, MOUTH[1] + rr], -60, 60, fill=CYAN, width=1)
    # bone path (stage 2 on): orange rings through the skull to the cochlea
    if bone_on > 0:
        for k in range(3):
            rr = ((t - ST[1]) * 16 + k * 8) % 24 + 2
            if rr < 2:
                continue
            d.ellipse([60 - rr, 128 - rr, 60 + rr, 128 + rr], outline=ORANGE)
        for k in range(4):
            u = ((t * 0.9) + k / 4) % 1.0
            x = 60 + (COCH[0] - 60) * u; y = 128 + (COCH[1] - 128) * u
            d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=ORANGE, outline=K)
    # right: microphone, air only
    mic_on = clamp01((t - ST[2]) / 0.4)
    for k in range(3):
        rr = (t * 18 + k * 7) % 21 + 3
        d.arc([100 - rr, 112 - rr, 100 + rr, 112 + rr], -50, 50, fill=CYAN, width=1)
    for k in range(3):
        x = 100 + ((t * 30 + k * 9) % 22)
        d.rectangle([x - 2, 110, x + 2, 114], fill=CYAN, outline=K)
    mc = mix(GREY, YEL, mic_on * (0.5 + 0.5 * math.sin(t * 10)))
    d.rectangle([132, 124, 134, 168], fill=K)
    d.rectangle([122, 168, 144, 172], fill=PHONE, outline=K)
    d.ellipse([124, 96, 142, 128], fill=mc, outline=K)
    for yy in range(102, 124, 4):
        d.line([(127, yy), (139, yy)], fill=mix(mc, K, 0.4))
    if mic_on > 0:   # no-bone sign: grey bone with a red cross
        d.rectangle([118, 76, 146, 84], fill=GREY, outline=K)
        d.ellipse([114, 72, 122, 80], fill=GREY, outline=K); d.ellipse([114, 80, 122, 88], fill=GREY, outline=K)
        d.ellipse([142, 72, 150, 80], fill=GREY, outline=K); d.ellipse([142, 80, 150, 88], fill=GREY, outline=K)
        d.line([(114, 70), (150, 90)], fill=RED, width=3); d.line([(114, 90), (150, 70)], fill=RED, width=3)
    # waveform panels
    grow = clamp01((t - ST[0] + 1.0) / 1.0)
    for (a, b) in ((6, 86), (95, 155)):
        d.rectangle([a, 178, b, 214], fill=WHITE, outline=K)
    draw_wave(d, 10, 82, 196, t, 11 * bone_on, 3 * grow, ORANGE if bone_on > 0.05 else BLUE, 3 if bone_on > 0.05 else 1)
    if bone_on > 0.05:
        draw_wave(d, 10, 82, 196, t, 0, 3 * grow, BLUE, 1)
    draw_wave(d, 99, 151, 196, t, 0.5 * grow, 4 * grow, BLUE, 1)
    draw_desk(d)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

SPK = (88, 216)   # phone speaker
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), 1.0 + 0.03 * ease(t / 1.5)), None
    if t < ENTER_END:          # push into the phone speaker, dissolve into the split
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(scene_hook(1.2 + (t - SLOW_END)), 1.0 + 6.0 * ease(min(1, u / 0.62)) ** 1.6, SPK)
        if u < 0.5:
            return outside, None
        inside = view(scene_split(t), 1.5 - 0.5 * ease((u - 0.5) / 0.5), (90, 150))
        return Image.blend(outside, inside, ease((u - 0.5) / 0.2)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_split(t), 1.0 + 0.04 * ease((t - ST[st]) / 4)), st
    if t < SAVE:               # payoff: back to the hook framing, the phone now shows both waves
        u = clamp01((t - PAY) / 1.2)
        ins = view(scene_split(t), 1.0 + 0.5 * ease(u / 0.5), (90, 150))
        out = view(scene_hook(t, None, clamp01((t - PAY - 0.8) / 1.5)), 1.0 + 6.0 * (1 - ease((u - 0.3) / 0.7)) ** 1.6, SPK)
        if u < 0.3:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.3) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    return view(scene_hook(0.0 + 0.1 * ((t - LOOP) % 0.5)), 1.0), None

# ---------------- overlays ----------------
def ctext(d, y, s, size, col):
    f = font(SILK, size)
    w = d.textlength(s, font=f)
    d.text(((FW - w) / 2, y), s, font=f, fill=col, stroke_width=8, stroke_fill=K)

def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if ST[0] - 0.5 <= t < PAY:   # split headers (part of the F engine), inside the wave panels
        fh = font(SILK, 30)
        d.text((48, 1078), "YOU HEAR", font=fh, fill=(40, 30, 60))
        d.text((582, 1078), "MIC HEARS", font=fh, fill=(40, 30, 60))
    if st == 0:
        fx.time_tag(d, t, ST[0], "PATH 1", SILK, "EVERYONE")
        fx.callout(d, t, ST[0] + 0.5, "AIR WAVES", (490, 790), (600, 470), SILK)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "PATH 2", SILK, "ONLY YOU")
        fx.callout(d, t, ST[1] + 0.5, "SKULL BONE", (380, 600), (560, 440), SILK, 56, ORANGE)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "MIC", SILK, "NO BONE")
        fx.callout(d, t, ST[2] + 0.5, "AIR ONLY", (800, 620), (820, 440), SILK, 56, CYAN)
    if PAY + 1.4 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.4, "SAME VOICE", SILK, "DIFFERENT PATH")
        if t < PAY + 3.2:
            fx.callout(d, t, PAY + 1.8, "YOU HEAR", (460, 696), (620, 620), SILK, 52, ORANGE)
        else:
            fx.callout(d, t, PAY + 3.2, "MIC HEARS", (460, 1020), (620, 1180), SILK, 52, CYAN)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "WHY YOUR VOICE SOUNDS WEIRD", [
            ([CYAN], "PATH 1 - EVERYONE", "AIR"),
            ([CYAN, ORANGE], "PATH 2 - ONLY YOU", "AIR + BONE = DEEP"),
            ([CYAN], "MICS + RECORDINGS", "AIR ONLY = THIN"),
        ], SILK, footer="SAME VOICE. DIFFERENT PATH.")
    if LOOP <= t < DUR - 0.3:    # the one variable: the share line on screen, not only in the caption
        k = ease((t - LOOP) / 0.2)
        y0 = 420 - int(60 * (1 - k))
        d.rectangle([40, y0, FW - 40, y0 + 330], fill=(20, 24, 44), outline=YEL, width=8)
        ctext(d, y0 + 30, "SEND THIS TO", 64, WHITE)
        ctext(d, y0 + 125, "SOMEONE WHO HATES", 64, YEL)
        ctext(d, y0 + 220, "THEIR VOICE", 64, WHITE)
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
