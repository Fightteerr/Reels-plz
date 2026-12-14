import sys, os
sys.argv = ["render.py", "x"]; os.environ["COVER"] = "1"
os.chdir(os.path.dirname(os.path.abspath(__file__))); src = open("render.py").read().split("if STILLS:")[0]
exec(src)
from PIL import Image, ImageDraw
art = scene_hook(0.95).crop((0, 20, 180, 258))
art = art.resize((art.width * 5, art.height * 5), Image.NEAREST)   # 900 x 1190
cv = Image.new("RGB", (FW, FH), CREAM); d = ImageDraw.Draw(cv)
ax, ay = (FW - art.width) // 2, 640
d.rectangle([ax + 18, ay + 18, ax + art.width + 18, ay + art.height + 18], fill=K)
cv.paste(art, (ax, ay)); d.rectangle([ax, ay, ax + art.width, ay + art.height], outline=K, width=8)
def ctext(y, s, size, col, stroke):
    f = font(SILK, size)
    while d.textlength(s, font=f) > 1000: size -= 4; f = font(SILK, size)
    w = d.textlength(s, font=f)
    d.text(((FW - w) / 2, y), s, font=f, fill=col, stroke_width=stroke, stroke_fill=K)
ctext(250, "PIXEL SCIENCE  EP20", 46, (31, 181, 168), 6)
ctext(340, "WHY SHAKEN SODA", 88, WHITE, 10)
ctext(460, "EXPLODES?", 130, (255, 217, 61), 12)
cv.save("cover.jpg", "JPEG", quality=92); print("ok")
