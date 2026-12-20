"""Episode 2: Count to 10. Usage: python3 render_ep02.py [stills t1,t2,...]"""
import json, math, os, random, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jj_engine import *  # noqa

EP = os.path.join(HERE, "..", "episode-02")
W, H = 1920, 1080
words = json.load(open(os.path.join(EP, "timing.json")))["words"]
SEGS = [
    (0.00, 3.64, 0.5, "intro"),
    (3.64, 9.40, 0.6, "today"),
    (9.40, 16.45, 0.8, "warm"),
    (16.45, 20.52, 1.6, "n6"),
    (20.52, 24.36, 1.6, "n7"),
    (24.36, 28.04, 1.6, "n8"),
    (28.04, 31.80, 1.6, "n9"),
    (31.80, 35.96, 1.8, "n10"),
    (35.96, 47.47, 1.0, "recap"),
    (47.47, 50.85, 0.5, "hooray"),
    (50.85, 54.05, 2.4, "bye"),
]
tl = Timeline(load_audio(os.path.join(EP, "narration_raw.mp3")), SEGS, words=words)
mx = Mixer(tl)
st = Stage(W, H)
ORDER5 = ["red", "orange", "yellow", "green", "blue"]
NUMW = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
NCOL = {6: "purple", 7: "pink", 8: "brown", 9: "gray", 10: "rainbow"}
LABEL = {6: "Purple!", 7: "Pink!", 8: "Brown!", 9: "Gray!", 10: "Wow!"}

warm_t = [tl.word(NUMW[i], 0, tl.scene("warm")[1]) for i in range(5)]
ev = {}
for k in range(6, 11):
    _, a, b = tl.scene(f"n{k}")
    num = tl.word(NUMW[k - 1], 0, a - 0.05)
    lab = tl.word(LABEL[k].lower().strip("!"), 0, num + 0.6)
    drops = [num + 0.15 + i * 0.16 for i in range(k)]
    ev[k] = dict(a=a, b=b, num=num, lab=lab, drops=drops)
    mx.add(chime(72 + SCALE[k - 1]), num)
    for i, d in enumerate(drops):
        mx.add(boing(240 + 25 * i), d + 0.22, 0.8)
    mx.add(chime(84 + SCALE[(k - 1) % 8]), lab, 0.6)
for i, t in enumerate(warm_t):
    mx.add(pop(), t); mx.add(chime(72 + SCALE[i], 0.09), t)
ra = tl.scene("recap")[1]
recap_t = [tl.word(NUMW[i], 0, ra + 1.5) for i in range(10)]
for i, t in enumerate(recap_t):
    mx.add(pop(), t); mx.add(chime(72 + SCALE[i]), t, 0.7)
hy = tl.scene("hooray")[1]
for i in range(8):
    mx.add(chime(84 + [0, 4, 7, 12, 7, 12, 16, 19][i]), hy + i * 0.07, 0.6)


def grid_pos(i, k, size, ground, x0=0.38, x1=0.95):
    """Up to 5 in one row; 6-10 as a back row of 5 then a front row."""
    if k <= 5:
        return W * x0 + W * (x1 - x0) * (i + 0.5) / k, ground
    row, j = (0, i) if i < 5 else (1, i - 5)
    n = 5 if row == 0 else k - 5
    return W * x0 + W * (x1 - x0) * (j + 0.5 + (5 - n) / 2) / 5, (ground - size * 1.02 if row == 0 else ground)


def bean_color(k, i):
    return RAINBOW10[i] if k == 10 else NCOL[k]


def frame(tt):
    img = st.base(tt)
    d = ImageDraw.Draw(img)
    name, a, b = tl.at(tt)
    lt = tt - a
    ground = H * 0.82
    if name == "intro":
        q = ease_out_back(lt / 0.8)
        st.text(d, (W / 2, H * 0.28 - (1 - q) * 300), "Jellybean", 170, "#ff4f7b")
        st.text(d, (W / 2, H * 0.28 + 150 - (1 - q) * 300), "Junction", 170, "#7a4cff")
        for i, c in enumerate(ORDER5 + ["purple"]):
            s0 = 0.3 + i * 0.12
            hop = abs(math.sin((tt - s0) * 5 + i)) * 40 if lt > s0 else 0
            y = ground - hop if lt > s0 else ground - 900 * (1 - lt / s0)
            st.bean(img, c, W / 2 + (i - 2.5) * 260, y, 170, blink=blinking(tt, i))
    elif name == "today":
        st.bean(img, "purple", W * 0.30, ground + math.sin(tt * 4) * 8, 380, rot=math.sin(tt * 6) * 6,
                blink=blinking(tt, 9), mood="open")
        ten_t = tl.word("ten", 0, a)
        st.text(d, (W * 0.66, H * 0.18), "Let's count to", 110, "#ff8a00")
        if tt > ten_t - 0.1:
            q = ease_out_back((tt - ten_t + 0.1) / 0.5)
            st.text(d, (W * 0.66, H * 0.50), "10", 420 * q * (1 + 0.04 * math.sin(tt * 7)), "#7a4cff")
    elif name == "warm":
        st.text(d, (W / 2, H * 0.14), "Warm up: 1 to 5", 110, "#2ec35a")
        for i, c in enumerate(ORDER5):
            x = W / 2 + (i - 2) * 300
            t0 = warm_t[i]; hop = 0
            if tt >= t0 and tt - t0 < 0.45:
                hop = math.sin((tt - t0) / 0.45 * math.pi) * 110
            st.bean(img, c, x, ground - hop, 190, blink=blinking(tt, i), mood="open" if 0 < tt - t0 < 0.45 else "smile")
            if tt >= t0:
                st.text(d, (x, ground - 350), str(i + 1), 150 * ease_out_back((tt - t0) / 0.4), COLORS[c][0])
    elif name.startswith("n"):
        k = int(name[1:]); e = ev[k]
        col = "#7a4cff" if k == 10 else COLORS[NCOL[k]][0]
        if tt >= e["num"]:
            p = ease_out_back((tt - e["num"]) / 0.5)
            st.text(d, (W * 0.19, H * 0.47), str(k), 470 * p * (1 + 0.05 * math.sin(tt * 6)), col)
        size = 165
        for i, dt in enumerate(e["drops"]):
            if tt < dt:
                continue
            x, y = grid_pos(i, k, size, ground)
            f = (tt - dt) / 0.22
            c = bean_color(k, i)
            if f < 1:
                st.bean(img, c, x, y - (1 - f ** 2) * (y + 50), size, sq=1.12)
            else:
                s2 = tt - dt - 0.22
                sq = 1 - 0.25 * math.exp(-s2 * 9) * math.cos(s2 * 30)
                st.bean(img, c, x, y + math.sin(tt * 3 + i) * 4, size, sq=sq, blink=blinking(tt, i + k),
                        mood="open" if k == 10 and tt > e["lab"] else "smile")
        if tt >= e["lab"] - 0.1:
            q = ease_out_back((tt - e["lab"] + 0.1) / 0.4)
            label = f"{k} RAINBOW" if k == 10 else f"{k} {NCOL[k].upper()}"
            st.text(d, (W * 0.56, H * 0.12), label, 140 * q, col)
    elif name == "recap":
        size = 150
        for i in range(10):
            row, j = divmod(i, 5)
            x = W / 2 + (j - 2) * 330
            y = ground - (0 if row else 330)
            t0 = recap_t[i]; hop = 0
            if tt >= t0 and tt - t0 < 0.45:
                hop = math.sin((tt - t0) / 0.45 * math.pi) * 70
            c = RAINBOW10[i]
            st.bean(img, c, x + 55, y - hop, size, blink=blinking(tt, i), mood="open" if 0 < tt - t0 < 0.45 else "smile")
            if tt >= t0:
                st.text(d, (x - 75, y - 90), str(i + 1), 120 * ease_out_back((tt - t0) / 0.4), COLORS[c][0])
        if lt < 1.8:
            st.text(d, (W / 2, H * 0.10), "All together!", 110, "#7a4cff")
    elif name == "hooray":
        rnd = random.Random(7)
        for i in range(110):
            x0 = rnd.uniform(0, W); sp = rnd.uniform(250, 500); ph = rnd.uniform(0, 6)
            y = -40 + (lt * sp + rnd.uniform(0, 200)) % (H + 80)
            x = x0 + math.sin(lt * 3 + ph) * 30
            d.rounded_rectangle([x - 12, y - 6, x + 12, y + 6], radius=4, fill=COLORS[RAINBOW10[i % 10]][0])
        st.text(d, (W / 2, H * 0.26), "You counted to 10!", 150 * (1 + 0.03 * math.sin(tt * 8)), "#ff4f7b")
        for i in range(10):
            st.bean(img, RAINBOW10[i], W / 2 + (i - 4.5) * 175, ground - abs(math.sin(tt * 6 + i * 0.7)) * 60, 150, mood="open")
    else:
        st.bean(img, "purple", W / 2, ground, 380, rot=math.sin(tt * 5) * 10, blink=blinking(tt, 3),
                mood="open" if (tt % 0.6) < 0.3 and lt < 3 else "smile")
        st.text(d, (W / 2, H * 0.17), "Bye-bye!", 190, "#7a4cff")
        st.text(d, (W / 2, H * 0.17 + 160), "See you next time!", 90, "#ff8a00")
        fade = max(0, (tt - (tl.dur - 0.6)) / 0.6)
        if fade > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * fade))))
    return img.convert("RGB")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "stills":
        for t in map(float, sys.argv[2].split(",")):
            frame(t).save(os.path.join(EP, f"_still_{t:05.1f}.png"))
        sys.exit()
    wav = os.path.join(EP, "_mix.wav"); mx.write(wav)
    encode(frame, int(tl.dur * FPS), W, H, wav, os.path.join(EP, "episode-02-count-to-10.mp4"))
    if not os.environ.get("JJ_KEEP_WAV"): os.remove(wav)
    json.dump({"duration": tl.dur, "scenes": tl.scenes}, open(os.path.join(EP, "scenes.json"), "w"), indent=1)
    print("ok", round(tl.dur, 2))
