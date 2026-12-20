"""Episode 2 thumbnail, 1280x720."""
import os, sys
from PIL import ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jj_engine import *  # noqa
W, H = 1280, 720
st = Stage(W, H)
img = st.base(0, clouds=False); d = ImageDraw.Draw(img)
st.text(d, (W / 2, 105), "COUNT TO 10!", 140, "#7a4cff", sw=12)
for i, c in enumerate(RAINBOW10):
    row, j = divmod(i, 5)
    x = 150 + j * 245
    feet = 470 if row == 0 else 690
    st.text(d, (x - 85, feet - 120), str(i + 1), 80, COLORS[c][0], sw=7)
    st.bean(img, c, x + 25, feet, 200, mood="open" if i % 3 == 0 else "smile", rot=[-6, 4, -3, 6, -5][j])
img.convert("RGB").save(os.path.join(HERE, "..", "episode-02", "thumbnail-1280x720.png"))
