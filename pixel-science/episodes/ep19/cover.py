import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *
from PIL import Image, ImageDraw
cs = cross_section(14.8)
crop = cs.crop((26, 108, 126, 222))            # skin edge + pool + immune cells
art = crop.resize((crop.width * 9, crop.height * 9), Image.NEAREST)   # 900 x 1026
cv = Image.new("RGB", (FW, FH), WALL); d = ImageDraw.Draw(cv)
for i in range(0, FW, 24):
    d.rectangle([i, 0, i + 11, 11], fill=OAK); d.rectangle([i + 12, FH - 12, i + 23, FH - 1], fill=OAK)
ax, ay = (FW - art.width) // 2, 640
d.rectangle([ax + 18, ay + 18, ax + art.width + 18, ay + art.height + 18], fill=K)
cv.paste(art, (ax, ay)); d.rectangle([ax, ay, ax + art.width, ay + art.height], outline=K, width=8)
def ctext(y, s, size, col, stroke):
    f = F(size); w = d.textlength(s, font=f)
    d.text(((FW - w) / 2, y), s, font=f, fill=col, stroke_width=stroke, stroke_fill=K)
ctext(270, "PIXEL SCIENCE  EP01", 46, (95, 230, 210), 6)
ctext(350, "WHY YOUR BRUISE", 88, WHITE, 10)
ctext(470, "TURNS GREEN?", 118, (255, 217, 61), 12)
# colour strip across the bottom of the art
cols = [BLUE, PURP, GREEN, YELLOW]; sw = 150; x0 = (FW - 4 * sw - 3 * 30) // 2; y0 = ay + art.height - 120
for i, c in enumerate(cols):
    x = x0 + i * (sw + 30)
    d.rectangle([x + 10, y0 + 10, x + sw + 10, y0 + 90], fill=K); d.rectangle([x, y0, x + sw, y0 + 80], fill=c, outline=K, width=6)
    if i < 3: d.polygon([(x + sw + 6, y0 + 25), (x + sw + 24, y0 + 40), (x + sw + 6, y0 + 55)], fill=K)
cv.save("cover.jpg", "JPEG", quality=92); print("ok")
