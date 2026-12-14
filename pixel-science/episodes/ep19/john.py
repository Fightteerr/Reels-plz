K=(5,7,15)
WHITE=(244,244,248)
SHADE=(190,196,220)
SKIN=(242,201,160)
BLUSH=(255,150,140)
GOG=(31,181,168)
GOGL=(160,255,235)
STRAP=(14,94,90)
PANTS=(42,51,88)
SHOE=(20,24,44)
CYAN=(57,198,255)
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

