# Pixel Science EP26 (v2, engine D CUTAWAY) - "Why Ice Cream Gives You Brain Freeze"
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
HAIR = (92, 58, 40); HAIR2 = (66, 40, 28); SHIRT = (255, 140, 70); SHIRT2 = (220, 104, 46)
CONE = (222, 166, 90); CONE2 = (176, 120, 56); SCOOP = (255, 170, 200); SCOOP2 = (230, 130, 170)
ICE = (150, 220, 255); ICE2 = (90, 170, 240); BRAIN = (255, 196, 210); BRAIN2 = (232, 150, 176)
MOUTH = (150, 40, 60); TONGUE = (240, 110, 120); PAL = (255, 160, 160); VES = (230, 40, 60); NERV = (255, 217, 61)
RED = (240, 50, 50)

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
    ("N1", 5.30, "Cold hits the roof of your mouth.", {"roof", "mouth."}),
    ("N2", 9.80, "Blood vessels there squeeze, then swell fast.", {"squeeze,", "swell"}),
    ("N3", 14.30, "A face nerve sends the pain signal up.", {"nerve", "signal"}),
    ("N4", 19.80, "So your forehead hurts, not your brain.", {"forehead", "brain."}),
    ("N5", 22.70, "Eat slower to dodge it.", {"slower"}),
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

T_HIT = 0.5                  # the big bite lands on the roof of the mouth
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.8)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.5, 14.0]        # COLD PALATE -> BLOOD VESSEL -> NERVE SIGNAL
PAY = 19.5                   # variable: payoff (forehead flash) held back to ~20 s
SAVE = 22.5
LOOP = 24.5
CUTS = [SAVE, LOOP]

# ---------------- scenes ----------------
def room_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 8):
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([4, 20, 40, 64], fill=SKY, outline=K)               # window (bg 1)
    d.line([(22, 20), (22, 64)], fill=K); d.line([(4, 42), (40, 42)], fill=K)
    d.ellipse([10, 26, 20, 36], fill=YEL)
    return img
ROOM = room_bg()

def head_base(d, inside=False):
    d.rectangle([66, 214, 108, 246], fill=SKIN, outline=K)          # neck (a normal person, not John)
    d.rounded_rectangle([14, 238, 166, 330], radius=18, fill=SHIRT, outline=K)
    d.rectangle([20, 250, 30, 320], fill=SHIRT2)
    d.rounded_rectangle([30, 84, 146, 222], radius=44, fill=SKIN, outline=K)
    d.polygon([(144, 138), (160, 160), (144, 164)], fill=SKIN, outline=K)   # nose
    if not inside:
        d.rounded_rectangle([26, 76, 148, 114], radius=24, fill=HAIR, outline=K)
        d.rectangle([30, 104, 70, 150], fill=HAIR, outline=None)
        d.line([(30, 104), (30, 150)], fill=K)
        d.ellipse([70, 136, 86, 160], fill=SKIN2, outline=K)        # ear

def cone(d, cx, bite=False):
    cy = 190
    d.polygon([(cx - 10, cy + 5), (cx + 10, cy + 5), (cx + 16, cy + 44)], fill=CONE, outline=K)
    for k in range(3):
        d.line([(cx - 6 + k * 6, cy + 7), (cx + 6 + k * 3, cy + 30)], fill=CONE2)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 10], fill=SCOOP, outline=K)
    d.ellipse([cx - 4, cy - 9, cx + 2, cy - 4], fill=WHITE)
    if bite:
        d.ellipse([cx - 22, cy - 16, cx - 6, cy + 2], fill=CREAM)
        d.arc([cx - 22, cy - 16, cx - 6, cy + 2], 270, 90, fill=K)
    d.ellipse([cx + 8, cy + 38, cx + 26, cy + 54], fill=SKIN, outline=K)   # hand

def frost(d, t, amt, red=0.0):
    if red > 0:   # forehead throbs red + pain ticks
        d.rounded_rectangle([112, 108, 146, 126], radius=6, fill=mix(SKIN, RED, 0.35 + 0.5 * red))
        for (x0, y0, x1, y1) in ((150, 100, 158, 94), (152, 112, 162, 110), (140, 98, 144, 90)):
            d.line([(x0, y0), (x1, y1)], fill=RED, width=2)
    for i in range(7):
        a = i / 7 * math.pi + 0.3
        r = 34 + 6 * math.sin(t * 6 + i)
        x = 120 + int(r * math.cos(a) * amt); y = 96 - int(r * math.sin(a) * amt * 0.8)
        L = 2 + (i % 2)
        d.line([(x - L, y), (x + L, y)], fill=ICE2, width=1); d.line([(x, y - L), (x, y + L)], fill=ICE2, width=1)
        d.point((x, y), fill=WHITE)

def person(t, cx, bite=False, ouch=False, frost_amt=0.0, red=0.0, john=None):
    img = ROOM.copy()
    d = ImageDraw.Draw(img)
    head_base(d)
    if ouch:   # eyes squeezed shut, mouth tight
        d.line([(118, 128), (126, 132), (118, 136)], fill=K, width=2)
        d.line([(132, 186), (144, 184)], fill=K, width=2)
    else:
        d.rectangle([122, 128, 126, 136], fill=K)
        if cx < 160:
            d.ellipse([132, 178, 146, 192], fill=MOUTH, outline=K)
        else:
            d.line([(134, 186), (144, 186)], fill=K, width=2)
    if frost_amt > 0 or red > 0:
        frost(d, t, frost_amt, red)
    cone(d, cx, bite)
    if john:
        draw_john(d, 6, 270, 2, john)
    return img

def cone_x(src):
    if src < 0:
        return 170 + min(8.0, -src * 8)
    if src < T_HIT:
        return 170 - 18 * ease(src / T_HIT)
    return 152 + 10 * ease((src - T_HIT) / 0.3)

def scene_hook(src):
    hit = src >= T_HIT
    fa = 0.0 if not hit else min(1.0, (src - T_HIT) / 0.15)
    return person(src, cone_x(src), hit, hit, fa, 0.0, "surprised" if hit else "neutral")

# ---- inside: side cross-section of the same head ----
NPATH = [(122, 168), (102, 156), (98, 136), (112, 118), (134, 110)]
def lerp_path(path, u):
    segs = list(zip(path[:-1], path[1:]))
    u = clamp01(u) * len(segs); i = min(int(u), len(segs) - 1); f = u - i
    (x0, y0), (x1, y1) = segs[i]
    return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f

def head_cut(t, cold=0.0, vw=3.0, vglow=0.0, nerve=0.0, red=0.0):
    img = ROOM.copy()
    d = ImageDraw.Draw(img)
    head_base(d, inside=True)
    d.ellipse([40, 90, 138, 150], fill=BRAIN, outline=K)                # brain
    for k in range(4):
        d.arc([52 + k * 18, 100, 76 + k * 18, 130], 200, 340, fill=BRAIN2)
    if red > 0:   # forehead glows: the pain is felt here
        d.ellipse([116, 100, 146, 128], fill=mix(BRAIN, RED, 0.35 + 0.5 * red), outline=RED)
    d.rectangle([96, 168, 144, 198], fill=MOUTH, outline=K)              # mouth cavity
    d.ellipse([98, 182, 144, 202], fill=TONGUE, outline=K)                # tongue
    d.line([(96, 168), (144, 168)], fill=K, width=3)
    d.line([(97, 169), (143, 169)], fill=PAL)                             # palate
    if cold > 0:   # cold spreads along the roof of the mouth
        half = int(4 + 22 * cold)
        d.rectangle([max(97, 130 - half), 169, min(143, 130 + half), 172], fill=ICE)
        for k in range(4):
            ph = (t * 1.2 + k / 4) % 1.0
            x = 130 + int((k - 1.5) * 10 * cold); y = 172 - int(10 * ph)
            d.point((x, y), fill=ICE2)
    d.ellipse([122, 170, 140, 186], fill=SCOOP, outline=K)                # ice cream blob
    vc = mix(VES, (255, 120, 120), vglow)
    w = max(1, int(round(vw)))
    d.line([(64, 161), (142, 161)], fill=K, width=w + 2)
    d.line([(64, 161), (142, 161)], fill=vc, width=w)
    if nerve > 0:
        d.line(NPATH, fill=K, width=4); d.line(NPATH, fill=NERV, width=2)
        for j in range(3):
            u = ((t - ST[2]) * 0.55 + j / 3) % 1.0
            x, y = lerp_path(NPATH, u)
            d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=WHITE, outline=K)
    return img

def vessel_w(t):
    if t < ST[1]:
        return 3.0
    u = t - ST[1]
    if u < 1.6:
        return 3.0 - 1.8 * ease(u / 0.6)            # squeeze
    return 1.2 + 4.0 * ease((u - 1.6) / 0.8) + (0.8 * math.sin(t * 9) if u > 2.4 else 0)   # swell + throb

def scene_inside(t):
    cold = ease((t - ST[0]) / 2.5) if t >= ST[0] else 0.4
    vglow = (0.5 + 0.5 * math.sin(t * 8)) if ST[1] + 1.6 <= t < ST[2] else 0.0
    nerve = 1.0 if t >= ST[2] else 0.0
    red = 0.0
    if t >= PAY - 0.2:
        red = 0.55 + 0.45 * math.sin((t - PAY) * 10)
    return head_cut(t, cold, vessel_w(t), vglow, nerve, red)

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

MOUTH_PT = (118, 170)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), 1.0 + 0.04 * ease(t / 1.5), (100, 170)), None
    if t < ENTER_END:   # push in on the mouth, x-ray dissolve into the cut-away, ease back out
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        z = 1.0 + 0.9 * ease(min(1, u / 0.5)) - 0.9 * ease((u - 0.55) / 0.45)
        out = view(person(t, 162, True, False, 0.0), z, MOUTH_PT)
        if u < 0.35:
            return out, None
        ins = view(scene_inside(t), z, MOUTH_PT)
        return Image.blend(out, ins, ease((u - 0.35) / 0.25)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_inside(t), 1.0 + 0.05 * ease((t - ST[st]) / 4.5), (100, 160)), st
    if t < SAVE:   # payoff: forehead flashes red, then back to the hook framing
        u = t - PAY
        ins = view(scene_inside(t), 1.05, (100, 160))
        red = 0.55 + 0.45 * math.sin(u * 10)
        out = view(person(t, 162, True, True, 1.0, red, None), 1.0, (100, 170))
        if u < 1.0:
            return ins, None
        return Image.blend(ins, out, ease((u - 1.0) / 0.4)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    return view(scene_hook((t - DUR) * 0.5), 1.0, (100, 170)), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:   # hook word (default since EP23)
        k = ease((t - T_HIT) / 0.12)
        for i, txt in enumerate(("BRAIN", "FREEZE?!")):
            f = font(SILK, 112); w = d.textlength(txt, font=f)
            y = 300 + i * 130 - int(40 * (1 - k))
            d.text(((FW - w) / 2, y), txt, font=f, fill=CYAN, stroke_width=10, stroke_fill=K)
    if st == 0:
        fx.time_tag(d, t, ST[0], "STEP 1", SILK, "ICE HITS THE TOP")
        fx.callout(d, t, ST[0] + 0.6, "COLD PALATE", (780, 1015), (560, 1260), SILK, 60, ICE)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "STEP 2", SILK, "SQUEEZE, THEN SWELL")
        fx.callout(d, t, ST[1] + 0.6, "BLOOD VESSEL", (480, 966), (120, 1260), SILK, 60, CORAL)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "STEP 3", SILK, "MESSAGE GOES UP")
        fx.callout(d, t, ST[2] + 0.6, "FACE NERVE", (600, 810), (200, 1260), SILK, 60, YEL)
    if PAY + 0.3 <= t < SAVE:
        fx.time_tag(d, t, PAY + 0.3, "OUCH: FOREHEAD", SILK, "NOT YOUR BRAIN")
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "HOW BRAIN FREEZE WORKS", [
            ([ICE], "1  COLD PALATE", "ROOF OF MOUTH"),
            ([CORAL], "2  SQUEEZE+SWELL", "BLOOD VESSELS"),
            ([YEL], "3  PAIN SIGNAL", "FACE NERVE"),
            ([RED], "4  FOREHEAD HURTS", "REFERRED PAIN"),
        ], SILK, footer="EAT IT SLOWER")
    if not (SAVE <= t < LOOP):
        fx.progress_bar(d, t, DUR)
    if not (SAVE <= t < LOOP):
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
