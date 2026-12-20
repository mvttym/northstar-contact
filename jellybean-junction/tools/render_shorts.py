"""Ten vertical Shorts, each a different mini-lesson, cut from one narration (shorts/narration_raw.mp3).

Usage: python3 render_shorts.py [ids e.g. 1,2,3] [stills]
Cue times below are from an ElevenLabs Scribe transcript of the narration (word start times, seconds).
"""
import json, math, os, random, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jj_engine import *  # noqa

OUT = os.path.join(HERE, "..", "shorts")
W, H = 1080, 1920
GROUND = H * 0.74
NARR = None
WORDS = json.load(open(os.path.join(OUT, "timing.json")))["words"]

SHORTS = {
    1: dict(slug="what-color", title="What color?", hook="#ff4f7b",
            segs=[(0.00, 1.88, 1.3, "q1"), (1.88, 3.05, 0.25, "a1"), (3.05, 4.95, 1.3, "q2"), (4.95, 5.92, 0.25, "a2"),
                  (5.92, 6.98, 1.3, "q3"), (6.98, 7.92, 0.25, "a3"), (7.92, 9.45, 1.3, "end")],
            cues=dict(red=1.92, yellow=5.04, blue=7.04)),
    2: dict(slug="how-many", title="How many?", hook="#ff8a00",
            segs=[(9.62, 11.74, 1.4, "q"), (11.74, 12.95, 0.1, "lets"), (12.95, 15.35, 0.3, "count"), (15.35, 18.25, 1.3, "end")],
            cues=dict(one=13.04, two=14.08, three=14.84, three2=15.52)),
    3: dict(slug="blast-off", title="Countdown!", hook="#2f8cff",
            segs=[(18.36, 22.85, 0.3, "intro"), (22.85, 27.15, 0.15, "count"), (27.15, 28.42, 2.2, "blast")],
            cues=dict(five=23.04, four=24.12, three=24.96, two=25.84, one=26.64, blast=27.19)),
    4: dict(slug="big-and-small", title="Big or small?", hook="#2ec35a",
            segs=[(28.45, 30.72, 0.3, "big"), (30.72, 32.62, 0.3, "small"), (32.62, 33.95, 1.4, "q"), (33.95, 36.22, 1.3, "a")],
            cues=dict(big=29.92, small=32.08, thisone=34.08)),
    5: dict(slug="peekaboo", title="Where's Jelly?", hook="#8a5cff",
            segs=[(36.26, 39.42, 0.9, "hide1"), (39.42, 41.56, 0.3, "peek1"), (41.56, 44.44, 0.9, "hide2"), (44.44, 45.58, 1.8, "peek2")],
            cues=dict(peek1=39.52, peek2=44.56)),
    6: dict(slug="jellybean-rainbow", title="Jellybean rainbow", hook="#ff3b4e",
            segs=[(45.60, 48.15, 0.2, "intro"), (48.15, 53.40, 0.3, "colors"), (53.40, 55.32, 1.8, "end")],
            cues=dict(red=48.32, orange=49.4, yellow=50.32, green=51.2, blue=52.04, purple=52.88, rainbow=54.4)),
    7: dict(slug="feelings", title="How does Jelly feel?", hook="#ff6fb5",
            segs=[(55.36, 58.98, 0.8, "happy"), (58.98, 62.32, 0.3, "sleepy"), (62.32, 65.36, 0.4, "surprised"), (65.36, 68.24, 1.6, "recap")],
            cues=dict(happy=65.52, sleepy=66.4, surprised=67.2, oh=64.72)),
    8: dict(slug="jump-and-count", title="Jump & count!", hook="#ff8a00",
            segs=[(68.26, 71.22, 0.3, "intro"), (71.22, 74.98, 0.2, "count"), (74.98, 76.98, 1.6, "end")],
            cues=dict(one=71.36, two=72.08, three=72.8, four=73.52, five=74.24, phew=75.04)),
    9: dict(slug="odd-one-out", title="Which one is different?", hook="#14b8a6",
            segs=[(77.10, 80.62, 2.0, "q"), (80.62, 83.62, 1.8, "a")],
            cues=dict(red=81.12)),
    10: dict(slug="goodnight-stars", title="Goodnight, stars", hook="#ffe15a", night=True, mood="calm",
             segs=[(83.66, 88.22, 0.3, "intro"), (88.22, 92.08, 0.6, "stars"), (92.08, 94.88, 2.4, "end")],
             cues=dict(one=88.4, two=89.68, three=91.0, goodnight=92.24)),
}
COLOR_WORD = {"red": "#ff3b4e", "yellow": "#e0a800", "blue": "#2f8cff"}


def build(n):
    cfg = SHORTS[n]
    tl = Timeline(NARR, cfg["segs"], lead=0.35, words=WORDS)
    C = {k: tl.cue(v) for k, v in cfg["cues"].items()}  # onset-corrected
    mx = Mixer(tl, mood=cfg.get("mood", "happy"), music_vol=0.45 if cfg.get("night") else 0.55)
    st = Stage(W, H, night=cfg.get("night", False), seed=n)
    sfx(n, tl, C, mx)
    return cfg, tl, C, mx, st


def sfx(n, tl, C, mx):
    if n == 1:
        for k in ("red", "yellow", "blue"):
            mx.add(chime(84), C[k])
        for q in ("q1", "q2", "q3"):
            mx.add(boing(300), tl.scene(q)[1] + 0.1)
    elif n == 2:
        for i, k in enumerate(("one", "two", "three")):
            mx.add(pop(), C[k]); mx.add(chime(72 + SCALE[i]), C[k], 0.8)
        mx.add(chime(84), C["three2"])
    elif n == 3:
        for i, k in enumerate(("five", "four", "three", "two", "one")):
            mx.add(chime(79 - SCALE[i]), C[k], 0.9)
        mx.add(whoosh(1.4), C["blast"])
    elif n == 4:
        mx.add(boing(180), C["big"] - 0.2); mx.add(boing(520), C["small"] - 0.2); mx.add(chime(84), C["thisone"])
    elif n == 5:
        for k in ("peek1", "peek2"):
            mx.add(boing(420), C[k]); mx.add(chime(88), C[k], 0.7)
    elif n == 6:
        for i, k in enumerate(("red", "orange", "yellow", "green", "blue", "purple")):
            mx.add(chime(72 + SCALE[i]), C[k])
        for i in range(6):
            mx.add(chime(84 + SCALE[i], 0.08), C["rainbow"] + i * 0.08)
    elif n == 7:
        mx.add(boing(500), C["oh"])
        for i, k in enumerate(("happy", "sleepy", "surprised")):
            mx.add(pop(), C[k])
    elif n == 8:
        for i, k in enumerate(("one", "two", "three", "four", "five")):
            mx.add(boing(260 + 30 * i), C[k] + 0.05)
    elif n == 9:
        mx.add(chime(84), C["red"]); mx.add(chime(88), C["red"] + 0.12)
    elif n == 10:
        for i, k in enumerate(("one", "two", "three")):
            mx.add(chime(84 + SCALE[i * 2], 0.1), C[k])


def hop(tt, t0, h=120, dur=0.45):
    if t0 <= tt < t0 + dur:
        return math.sin((tt - t0) / dur * math.pi) * h
    return 0


def appear(tt, t0, d=0.4):
    return ease_out_back((tt - t0) / d) if tt >= t0 else 0


def draw(n, cfg, tl, C, st, tt):
    img = st.base(tt)
    d = ImageDraw.Draw(img)
    name, a, b = tl.at(tt)
    lt = tt - a
    T = st.text
    # hook title, always on screen (the first frame decides whether people stay)
    T(d, (W / 2, H * 0.11), cfg["title"], 112 if len(cfg["title"]) < 16 else 92, cfg["hook"], sw=9)

    if n == 1:
        order = [("q1", "red"), ("q2", "yellow"), ("q3", "blue")]
        idx = {"q1": 0, "a1": 0, "q2": 1, "a2": 1, "q3": 2, "a3": 2}.get(name, 3)
        if idx < 3:
            q, col = order[idx]
            s0 = tl.scene(q)[1]
            slide = ease_out_back((tt - s0) / 0.5)
            x = W / 2 + (1 - slide) * W
            st.bean(img, col, x, GROUND - 40, 560, sq=1 + 0.03 * math.sin(tt * 5), blink=blinking(tt, idx),
                    mood="open" if name.startswith("a") else "smile")
            if name.startswith("q") and lt > 0.4:
                T(d, (W * 0.82, H * 0.30), "?", 260 * (1 + 0.08 * math.sin(tt * 6)), "#7a4cff")
            if name.startswith("a"):
                T(d, (W / 2, H * 0.27), col.capitalize() + "!", 190 * appear(tt, C[col]), COLOR_WORD[col])
        else:
            for i, (_, col) in enumerate(order):
                st.bean(img, col, W / 2 + (i - 1) * 320, GROUND - hop(tt, a + 0.2 * i + 0.3 * (int(tt * 2) % 2), 60), 300, mood="open")
            T(d, (W / 2, H * 0.30), "You know your colors!", 82, "#7a4cff")
    elif n == 2:
        xs = [W / 2 + (i - 1) * 320 for i in range(3)]
        for i, k in enumerate(("one", "two", "three")):
            st.bean(img, "yellow", xs[i], GROUND - hop(tt, C[k]), 330, blink=blinking(tt, i),
                    mood="open" if 0 < tt - C[k] < 0.45 else "smile")
            if tt >= C[k]:
                T(d, (xs[i], GROUND - 520), str(i + 1), 200 * appear(tt, C[k]), "#ff8a00")
        if name == "q" and lt > 0.5:
            T(d, (W / 2, H * 0.30), "?", 280 * (1 + 0.08 * math.sin(tt * 6)), "#7a4cff")
        if tt >= C["three2"]:
            T(d, (W / 2, H * 0.27), "3 jellybeans!", 140 * appear(tt, C["three2"]), "#ff8a00")
    elif n == 3:
        cols = ["red", "orange", "yellow", "green", "blue"]
        launched = tt >= C["blast"]
        for i, c in enumerate(cols):
            x = W / 2 + (i - 2) * 200
            y = GROUND
            if launched:
                lt2 = tt - C["blast"] - i * 0.06
                y = GROUND - max(0, lt2) ** 2 * 2400
                if lt2 > 0:
                    for p in range(6):  # puff trail
                        py = y + 30 + p * 45; r = 30 + p * 8
                        d.ellipse([x - r, py - r * 0.6, x + r, py + r * 0.6], fill=(255, 255, 255, max(0, 200 - p * 30)))
            st.bean(img, c, x, y + math.sin(tt * 20 + i) * (3 if name == "count" else 0), 220,
                    mood="open" if launched else "smile", blink=blinking(tt, i) and not launched)
        d.rounded_rectangle([W * 0.1, GROUND, W * 0.9, GROUND + 40], radius=20, fill="#5b6b7a")
        if name == "count":
            cur = None
            for i, k in enumerate(("five", "four", "three", "two", "one")):
                if tt >= C[k]:
                    cur = (5 - i, C[k])
            if cur:
                T(d, (W / 2, H * 0.33), str(cur[0]), 420 * appear(tt, cur[1], 0.3), "#2f8cff")
        if launched:
            T(d, (W / 2, H * 0.33), "Blast off!", 170 * appear(tt, C["blast"]), "#ff4f7b")
    elif n == 4:
        if tt >= C["big"] - 0.3:
            st.bean(img, "red", W * 0.36, GROUND - hop(tt, C["thisone"], 140, 0.6), 620 * appear(tt, C["big"] - 0.3),
                    mood="open" if tt >= C["thisone"] else "smile", blink=blinking(tt, 1))
            T(d, (W * 0.36, H * 0.25), "BIG", 170 * appear(tt, C["big"]), "#ff3b4e")
        if tt >= C["small"] - 0.3:
            st.bean(img, "blue", W * 0.78, GROUND, 200 * appear(tt, C["small"] - 0.3), blink=blinking(tt, 2))
            T(d, (W * 0.78, GROUND - 300), "small", 90 * appear(tt, C["small"]), "#2f8cff")
        if name == "q" and lt > 0.3:
            T(d, (W / 2, H * 0.40), "?", 240 * (1 + 0.08 * math.sin(tt * 6)), "#7a4cff")
        if tt >= C["thisone"]:
            hh = hop(tt, C["thisone"], 140, 0.6)
            rx, ry = 300 + 12 * math.sin(tt * 8), 400 + 12 * math.sin(tt * 8)
            cy = GROUND - 330 - hh
            d.ellipse([W * 0.36 - rx, cy - ry, W * 0.36 + rx, cy + ry], outline="#ffcc00", width=14)
    elif n == 5:
        # cloud resting on the meadow (left) and a bush (right)
        cl_x, bu_x = W * 0.33, W * 0.70
        peek = None
        if name == "peek1":
            peek = (cl_x, C["peek1"], 1)
        elif name == "peek2":
            peek = (bu_x, C["peek2"], 0)
        if peek:
            px, t0, side = peek
            k = ease_out_back((tt - t0) / 0.4)
            up = 0 if side else 330 * k  # behind the bush Jelly pops up instead of sideways
            st.bean(img, "purple", px + side * 250 * k, GROUND - 40 - up, 400, mood="open", rot=-side * 8 * k)
        bigc = cloud(560)
        img.alpha_composite(bigc, (int(cl_x - 280), int(GROUND - 300)))
        d = ImageDraw.Draw(img)
        for (dx, dy, r) in [(-120, -60, 120), (0, -130, 150), (120, -60, 120), (0, -20, 130)]:
            d.ellipse([bu_x + dx - r, GROUND + dy - r, bu_x + dx + r, GROUND + dy + r], fill="#2f9e44")
        for (dx, dy) in [(-60, -150), (60, -100), (-110, -50), (90, -190)]:
            d.ellipse([bu_x + dx - 14, GROUND + dy - 14, bu_x + dx + 14, GROUND + dy + 14], fill="#ff6fb5")
        if name.startswith("hide") and lt > 0.5:
            T(d, (W / 2, H * 0.30), "?", 260 * (1 + 0.08 * math.sin(tt * 6)), "#8a5cff")
        if peek and tt >= peek[1]:
            T(d, (W / 2, H * 0.28), "Peekaboo!", 170 * appear(tt, peek[1]), "#ff4f7b")
    elif n == 6:
        cols = ["red", "orange", "yellow", "green", "blue", "purple"]
        cx, cy = W / 2, GROUND + 80
        for i, c in enumerate(cols):
            if tt >= C[c]:
                r = 470 - i * 55
                k = min(1, (tt - C[c]) / 0.5)
                d.arc([cx - r, cy - r, cx + r, cy + r], 180, 180 + 180 * k, fill=COLORS[c][0], width=54)
        for i, c in enumerate(cols):
            if tt >= C[c] - 0.15:
                ang = math.pi + (i + 0.5) / 6 * math.pi
                x, y = cx + 620 * math.cos(ang) * 0.68, cy + 620 * math.sin(ang) * 0.95 + 130
                st.bean(img, c, x, y - hop(tt, C[c], 80), 160 * appear(tt, C[c] - 0.15), blink=blinking(tt, i),
                        mood="open" if tt >= C["rainbow"] else "smile")
                if name == "colors" and tt >= C[c] and (i == 5 or tt < C[cols[i + 1]]):
                    T(d, (W / 2, H * 0.26), c.capitalize(), 170 * appear(tt, C[c]), COLORS[c][0])
        if tt >= C["rainbow"]:
            T(d, (W / 2, H * 0.26), "A rainbow!", 160 * appear(tt, C["rainbow"]), "#7a4cff")
    elif n == 7:
        if name in ("happy", "sleepy", "surprised"):
            face = dict(happy=("smile", False), sleepy=("smile", True), surprised=("open", False))[name]
            pop_k = 1 + 0.15 * math.exp(-lt * 6) * math.cos(lt * 25) if name == "surprised" else 1
            st.bean(img, "purple", W / 2, GROUND, 620 * pop_k, mood=face[0], blink=face[1],
                    rot=math.sin(tt * 1.5) * 6 if name == "sleepy" else 0)
            T(d, (W / 2, H * 0.27), name.capitalize(), 170 * appear(tt, a + 0.3), dict(happy="#ff8a00", sleepy="#2f8cff", surprised="#ff4f7b")[name])
            if name == "sleepy":
                for j in range(3):
                    ph = (tt * 0.6 + j / 3) % 1
                    T(d, (W * 0.68 + ph * 160, GROUND - 600 - ph * 300), "z", 60 + 50 * ph, "#7a4cff")
        else:
            for i, k in enumerate(("happy", "sleepy", "surprised")):
                x = W / 2 + (i - 1) * 330
                on = tt >= C[k] and (k == "surprised" or tt < C[("happy", "sleepy", "surprised")[i + 1]])
                st.bean(img, "purple", x, GROUND - hop(tt, C[k], 90), 300 if on else 250,
                        mood="open" if k == "surprised" else "smile", blink=k == "sleepy")
                T(d, (x, GROUND + 70), k.capitalize(), 64 if on else 52, "#ff4f7b" if on else "#7a4cff")
    elif n == 8:
        ks = ("one", "two", "three", "four", "five")
        h = 0
        cur = 0
        for i, k in enumerate(ks):
            if tt >= C[k]:
                cur = i + 1
            h = max(h, hop(tt, C[k] + 0.05, 420, 0.62))
        sq = 0.85 if any(0 < C[k] + 0.05 - tt < 0.12 for k in ks) else 1.0
        st.bean(img, "orange", W / 2, GROUND - h, 440, sq=sq, mood="open" if h > 40 else "smile", blink=blinking(tt, 4))
        if cur and name == "count":
            T(d, (W / 2, H * 0.26), str(cur), 300 * appear(tt, C[ks[cur - 1]], 0.3), COLORS[["red", "orange", "yellow", "green", "blue"][cur - 1]][0])
        if tt >= C["phew"]:
            T(d, (W / 2, H * 0.27), "Phew!", 170 * appear(tt, C["phew"]), "#ff4f7b")
    elif n == 9:
        odd = 4
        for i in range(6):
            r, c = divmod(i, 3)
            x = W / 2 + (c - 1) * 320
            y = GROUND - (1 - r) * 420
            col = "red" if i == odd else "green"
            found = tt >= C["red"]
            wig = math.sin(tt * 7 + i) * 5 if name == "q" else 0
            st.bean(img, col, x, y - (hop(tt, C["red"], 120, 0.5) if (found and i == odd) else 0), 300, rot=wig,
                    blink=blinking(tt, i), mood="open" if (found and i == odd) else "smile")
            if found and i == odd:
                rr = 230 + 10 * math.sin(tt * 8)
                d.ellipse([x - rr * 0.8, y - 170 - rr, x + rr * 0.8, y - 170 + rr], outline="#ffcc00", width=14)
        if name == "q" and lt > 1.0:
            T(d, (W / 2, H * 0.24), "Can you find it?", 100, "#7a4cff")
        if tt >= C["red"]:
            T(d, (W / 2, H * 0.24), "The red one!", 130 * appear(tt, C["red"]), "#ff3b4e")
    elif n == 10:
        spots = [(W * 0.25, H * 0.30), (W * 0.52, H * 0.22), (W * 0.78, H * 0.34)]
        for i, k in enumerate(("one", "two", "three")):
            if tt >= C[k]:
                x, y = spots[i]
                r = 95 * appear(tt, C[k], 0.5) * (1 + 0.05 * math.sin(tt * 3 + i))
                star(d, x, y, r, sw=5)
                T(d, (x, y + 150), str(i + 1), 110 * appear(tt, C[k]), "#ffe15a", stroke="#2a2a66")
        for i, c in enumerate(["red", "orange", "yellow", "green", "blue"]):
            sleepy = tt >= C["goodnight"]
            st.bean(img, c, W / 2 + (i - 2) * 190, GROUND + math.sin(tt * 1.2 + i) * 4, 210,
                    blink=sleepy or blinking(tt, i), rot=(i - 2) * 4 if sleepy else 0)
        if tt >= C["goodnight"]:
            T(d, (W / 2, H * 0.48), "Goodnight!", 160 * appear(tt, C["goodnight"], 0.6), "#ffe15a", stroke="#2a2a66")
    # brand tag on the meadow
    T(d, (W / 2, H * 0.93), "Jellybean Junction", 60, "#ffffff", stroke="#7a4cff", sw=6)
    fade = max(0, (tt - (tl.dur - 0.5)) / 0.5)
    if fade > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * fade)) if not cfg.get("night") else (10, 12, 40, int(255 * fade))))
    return img.convert("RGB")


COVER_AT = {1: "red", 2: "three2", 3: "blast", 4: "thisone", 5: "peek1", 6: "rainbow", 7: "oh", 8: "three", 9: "red", 10: "three"}


def render(n, stills=False):
    global NARR
    if NARR is None:
        NARR = load_audio(os.path.join(OUT, "narration_raw.mp3"))
    cfg, tl, C, mx, st = build(n)
    base = os.path.join(OUT, f"short-{n:02d}-{cfg['slug']}")
    cover_t = C[COVER_AT[n]] + 0.5
    draw(n, cfg, tl, C, st, cover_t).save(base + "-cover.png")
    if stills:
        return base
    wav = base + "_mix.wav"; mx.write(wav)
    encode(lambda t: draw(n, cfg, tl, C, st, t), int(tl.dur * FPS), W, H, wav, base + ".mp4")
    if not os.environ.get("JJ_KEEP_WAV"): os.remove(wav)
    return f"{n}: {tl.dur:.1f}s"


if __name__ == "__main__":
    ids = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else list(SHORTS)
    stills = len(sys.argv) > 2 and sys.argv[2] == "stills"
    with Pool(4) as p:
        for r in p.starmap(render, [(i, stills) for i in ids]):
            print(r)
