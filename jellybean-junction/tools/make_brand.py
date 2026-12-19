"""Channel art: avatar 800x800, banner 2560x1440, Ep1 thumbnails (1280x720 + Short cover 1080x1920)."""
import os, sys, math
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
from jj_art import COLORS, bean_sprite, font, draw_text_c, background, cloud
R = sys.argv[1]; F = os.path.join(R, "brand", "fonts", "Baloo2.ttf")
ORDER = ["red", "orange", "yellow", "green", "blue"]
def bean(img, c, cx, feet, size, mood="smile", rot=0):
    s = bean_sprite(COLORS[c], size, mood=mood)
    if rot: s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(s, (int(cx - s.width / 2), int(feet - s.height)))

# avatar: purple host on a sunny circle (YouTube crops to a circle)
a = Image.new("RGBA", (800, 800), "#ffd84d"); d = ImageDraw.Draw(a)
for i in range(16):
    ang = i * math.pi / 8
    d.polygon([(400, 400), (400 + 600 * math.cos(ang - .1), 400 + 600 * math.sin(ang - .1)), (400 + 600 * math.cos(ang + .1), 400 + 600 * math.sin(ang + .1))], fill="#ffe680")
d.ellipse([90, 90, 710, 710], fill="#8fd6ff")
bean(a, "purple", 400, 700, 560, mood="open")
a.convert("RGB").save(os.path.join(R, "brand", "avatar-800.png"))

# banner 2560x1440; everything important inside the 1546x423 centre safe area
W, H = 2560, 1440
b = background(W, H); d = ImageDraw.Draw(b)
cl = cloud(300)
for x, y in [(200, 250), (700, 180), (1900, 220), (2300, 320)]: b.alpha_composite(cl, (x, y))
draw_text_c(d, (W / 2, 590), "Jellybean Junction", font(F, 140), "#ff4f7b")
draw_text_c(d, (W / 2, 705), "Counting • Colors • Shapes • Songs", font(F, 56), "#7a4cff")
for i, c in enumerate(ORDER + ["purple"]):
    bean(b, c, W / 2 + (i - 2.5) * 140, 925, 175, mood="open" if i % 2 else "smile")
b.convert("RGB").save(os.path.join(R, "brand", "banner-2560x1440.png"))

# thumbnail 1280x720
W, H = 1280, 720
t = background(W, H); d = ImageDraw.Draw(t)
draw_text_c(d, (W / 2, 120), "COUNT TO 5!", font(F, 150), "#ff4f7b", sw=12)
for i, c in enumerate(ORDER):
    x = 170 + i * 235
    draw_text_c(d, (x, 300), str(i + 1), font(F, 120), COLORS[c][0], sw=10)
    bean(t, c, x, 660, 260, mood="open", rot=[-8, 5, -3, 7, -6][i])
t.convert("RGB").save(os.path.join(R, "episode-01", "thumbnail-1280x720.png"))

# Short cover 1080x1920
W, H = 1080, 1920
s = background(W, H); d = ImageDraw.Draw(s)
draw_text_c(d, (W / 2, 330), "Count", font(F, 230), "#ff4f7b", sw=16)
draw_text_c(d, (W / 2, 560), "to 5!", font(F, 230), "#7a4cff", sw=16)
for i, c in enumerate(ORDER):
    x = 140 + i * 200
    draw_text_c(d, (x, 900), str(i + 1), font(F, 130), COLORS[c][0], sw=10)
    bean(s, c, x, 1380, 230, mood="open")
s.convert("RGB").save(os.path.join(R, "episode-01", "short-cover-1080x1920.png"))
print("ok")
