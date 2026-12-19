"""Shared drawing helpers for Jellybean Junction: characters, text, backgrounds."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# name -> (main, shade, highlight)
COLORS = {
    "red": ("#ff3b4e", "#c81d33", "#ffb3bb"),
    "orange": ("#ff8a00", "#d46400", "#ffd199"),
    "yellow": ("#ffcc00", "#d9a400", "#fff0a6"),
    "green": ("#2ec35a", "#1e9442", "#a8f0bd"),
    "blue": ("#2f8cff", "#1a62c9", "#b3d6ff"),
    "purple": ("#8a5cff", "#6236d6", "#d6c7ff"),
}


@lru_cache(maxsize=64)
def font(path, size):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_name("ExtraBold")
    except Exception:
        pass
    return f


def draw_text_c(d, center, text, f, fill, stroke="#ffffff", sw=None):
    sw = sw if sw is not None else max(4, f.size // 14)
    x, y = center
    # soft drop shadow
    d.text((x + sw * 0.6, y + sw * 0.9), text, font=f, fill=(60, 30, 90, 90), anchor="mm", stroke_width=sw, stroke_fill=(60, 30, 90, 90))
    d.text((x, y), text, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)


def bean_sprite(color, size, blink=False, mood="smile", ss=3):
    """A jellybean character, `size` px tall. Drawn supersampled, then downscaled (anti-aliased)."""
    main, shade, hi = color
    Hh = size * ss
    Ww = int(Hh * 0.78)
    pad = int(Hh * 0.08)
    img = Image.new("RGBA", (Ww + 2 * pad, Hh + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = pad, pad, pad + Ww, pad + Hh
    # little feet / shadow
    d.ellipse([x0 + Ww * 0.12, y1 - Hh * 0.05, x1 - Ww * 0.12, y1 + Hh * 0.04], fill=(40, 30, 60, 60))
    # body: capsule with a slight bean bulge
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(Ww * 0.5), fill=shade)
    d.rounded_rectangle([x0 + Ww * 0.03, y0, x1 - Ww * 0.06, y1 - Hh * 0.03], radius=int(Ww * 0.47), fill=main)
    # gloss
    d.rounded_rectangle([x0 + Ww * 0.16, y0 + Hh * 0.08, x0 + Ww * 0.32, y0 + Hh * 0.42], radius=int(Ww * 0.08), fill=hi)
    d.ellipse([x0 + Ww * 0.17, y0 + Hh * 0.46, x0 + Ww * 0.29, y0 + Hh * 0.53], fill=hi)
    # face
    ex = [x0 + Ww * 0.36, x0 + Ww * 0.68]
    ey = y0 + Hh * 0.40
    er = Ww * 0.11
    for cx in ex:
        if blink:
            d.arc([cx - er, ey - er * 0.6, cx + er, ey + er * 0.6], 200, 340, fill="#2a1840", width=int(er * 0.35))
        else:
            d.ellipse([cx - er, ey - er * 1.2, cx + er, ey + er * 1.2], fill="#ffffff")
            pr = er * 0.62
            d.ellipse([cx - pr + er * 0.12, ey - pr * 1.15 + er * 0.15, cx + pr + er * 0.12, ey + pr * 1.15 + er * 0.15], fill="#2a1840")
            sr = pr * 0.38
            d.ellipse([cx - sr + er * 0.3, ey - sr - er * 0.25, cx + sr + er * 0.3, ey + sr - er * 0.25], fill="#ffffff")
    # cheeks
    cy = ey + er * 1.9
    for cx in (ex[0] - er * 0.9, ex[1] + er * 0.9):
        d.ellipse([cx - er * 0.75, cy - er * 0.42, cx + er * 0.75, cy + er * 0.42], fill=(255, 120, 150, 150))
    # mouth
    mx = (ex[0] + ex[1]) / 2
    my = ey + er * 2.0
    mw = er * 1.3
    if mood == "open":
        d.chord([mx - mw, my - mw * 0.55, mx + mw, my + mw * 1.1], 0, 180, fill="#5a1530")
        d.chord([mx - mw * 0.55, my + mw * 0.35, mx + mw * 0.55, my + mw * 1.05], 180, 360, fill="#ff6f91")
    else:
        d.arc([mx - mw, my - mw * 0.8, mx + mw, my + mw * 0.8], 20, 160, fill="#2a1840", width=int(er * 0.32))
    return img.resize((img.width // ss, img.height // ss), Image.LANCZOS)


def background(W, H):
    """Sunny sky, rolling hills, a little sun. Rendered once per layout."""
    ss = 2
    w, h = W * ss, H * ss
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    top, bot = (126, 208, 255), (222, 244, 255)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
    # sun with rays
    sx, sy, sr = w * 0.88, h * 0.12, min(w, h) * 0.07
    for i in range(12):
        a = i * math.pi / 6
        d.line([(sx + math.cos(a) * sr * 1.3, sy + math.sin(a) * sr * 1.3), (sx + math.cos(a) * sr * 1.75, sy + math.sin(a) * sr * 1.75)], fill=(255, 210, 60), width=int(sr * 0.18))
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 215, 70))
    # hills
    gy = h * 0.70
    d.ellipse([-w * 0.2, gy - h * 0.10, w * 0.6, gy + h * 0.5], fill=(140, 221, 120))
    d.ellipse([w * 0.4, gy - h * 0.13, w * 1.25, gy + h * 0.5], fill=(122, 208, 104))
    d.rectangle([0, h * 0.78, w, h], fill=(104, 196, 92))
    # flowers
    import random
    r = random.Random(3)
    for _ in range(int(w / 60)):
        fx, fy = r.uniform(0, w), r.uniform(h * 0.82, h * 0.98)
        c = r.choice([(255, 255, 255), (255, 200, 220), (255, 240, 120)])
        pr = r.uniform(6, 11) * ss
        for k in range(5):
            a = k * 2 * math.pi / 5
            d.ellipse([fx + math.cos(a) * pr - pr * 0.7, fy + math.sin(a) * pr - pr * 0.7, fx + math.cos(a) * pr + pr * 0.7, fy + math.sin(a) * pr + pr * 0.7], fill=c)
        d.ellipse([fx - pr * 0.6, fy - pr * 0.6, fx + pr * 0.6, fy + pr * 0.6], fill=(255, 180, 40))
    return img.resize((W, H), Image.LANCZOS)


def cloud(width):
    ss = 2
    w, h = width * ss, int(width * 0.5) * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for cx, cy, r in [(0.28, 0.62, 0.22), (0.5, 0.45, 0.3), (0.72, 0.62, 0.22), (0.5, 0.7, 0.25)]:
        d.ellipse([w * (cx - r), h * cy - w * r, w * (cx + r), h * cy + w * r], fill=(255, 255, 255, 235))
    return img.resize((width, int(width * 0.5)), Image.LANCZOS)
