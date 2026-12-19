"""Render Jellybean Junction Episode 1 ("Count to 5") from the narration + word timings.

Usage: python3 render_episode.py <project_dir> [landscape|portrait]
Outputs <project_dir>/episode-01/episode-01-<layout>.mp4
Everything visual and musical is drawn/synthesized here; only the narration is external.
"""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = sys.argv[1]
LAYOUT = sys.argv[2] if len(sys.argv) > 2 else "landscape"
W, H = (1920, 1080) if LAYOUT == "landscape" else (1080, 1920)
FPS = 30
SR = 44100
EP = os.path.join(ROOT, "episode-01")
FONT = os.path.join(ROOT, "brand", "fonts", "Baloo2.ttf")
sys.path.insert(0, os.path.dirname(__file__))
from jj_art import COLORS, bean_sprite, font, draw_text_c, background, cloud  # noqa: E402

timing = json.load(open(os.path.join(EP, "timing.json")))

# ---------------------------------------------------------------- audio edit
# Split the narration at segment boundaries and insert pauses so toddlers
# have time to look, point and repeat.
SEGS = [  # (start, end, pause_after, scene)
    (0.00, 3.40, 0.5, "intro"),
    (3.40, 8.12, 0.8, "ready"),
    (8.12, 11.78, 1.6, "n1"),
    (11.78, 15.48, 1.6, "n2"),
    (15.48, 19.32, 1.6, "n3"),
    (19.32, 23.08, 1.6, "n4"),
    (23.08, 26.68, 1.8, "n5"),
    (26.68, 32.965, 1.2, "recap"),
    (32.965, 36.50, 0.6, "hooray"),
    (36.50, 39.55, 2.4, "bye"),
]
LEAD = 0.6  # silence before first word

def load_narration():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(EP, "narration_raw.mp3"),
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()

narr = load_narration()
pieces, scenes, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
offsets = []
for s, e, pad, name in SEGS:
    seg = narr[int(s * SR):int(e * SR)]
    fade = min(len(seg), int(0.01 * SR))
    seg[-fade:] *= np.linspace(1, 0, fade)
    pieces.append(seg); pieces.append(np.zeros(int(pad * SR), np.float32))
    offsets.append((s, e, t - s))
    scenes.append((name, t, t + (e - s) + pad))
    t += (e - s) + pad
voice = np.concatenate(pieces)
DUR = len(voice) / SR

def remap(x):
    for s, e, off in offsets:
        if s - 1e-6 <= x <= e + 1e-6:
            return x + off
    return x

words = [dict(w, t0=remap(w["start"]), t1=remap(w["end"])) for w in timing["words"] if not w["text"].startswith("[")]

def word_time(text, nth=0, after=0.0):
    hits = [w for w in words if w["text"].lower().strip(".!?,") == text and w["t0"] >= after]
    return hits[nth]["t0"]

def scene_at(tt):
    for name, a, b in scenes:
        if a <= tt < b:
            return name, a, b
    return scenes[-1]

# ------------------------------------------------------------- music + sfx
def env(n, a=0.005, r=0.3):
    x = np.arange(n) / SR
    return np.minimum(1, x / a) * np.exp(-x / r)

def pluck(freq, dur=0.5, vol=0.25):
    # Karplus-Strong: a soft ukulele-ish pluck
    n = int(dur * SR); p = max(2, int(SR / freq))
    buf = np.random.uniform(-1, 1, p).astype(np.float32)
    out = np.zeros(n, np.float32)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out * vol

note = lambda m: 440 * 2 ** ((m - 69) / 12)
random.seed(4); np.random.seed(4)
music = np.zeros(len(voice) + SR, np.float32)
bpm = 112; beat = 60 / bpm
prog = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]  # C F G C
melody = [72, 74, 76, 79, 76, 74, 72, None, 77, 76, 74, 72, 74, None, 72, None]
cache = {}
def P(m, d=0.6, v=0.2):
    k = (m, d, v)
    if k not in cache:
        cache[k] = pluck(note(m), d, v)
    return cache[k]
b = 0
while b * beat < DUR:
    t0 = int(b * beat * SR); chord = prog[(b // 4) % 4]
    if b % 2 == 0:  # strum on beats 1 & 3
        for j, m in enumerate(chord):
            o = t0 + int(j * 0.018 * SR); s = P(m, 0.9, 0.12); music[o:o + len(s)] += s[:len(music) - o]
    bass = P(chord[0] - 24, 0.5, 0.18) if b % 2 == 0 else P(chord[2] - 24, 0.4, 0.12)
    music[t0:t0 + len(bass)] += bass[:len(music) - t0]
    for h in range(2):  # 8th-note melody (soft)
        m = melody[(b * 2 + h) % len(melody)]
        if m:
            o = t0 + int(h * beat / 2 * SR); s = P(m, 0.4, 0.07); music[o:o + len(s)] += s[:len(music) - o]
    b += 1
music = music[:len(voice)]

# duck music under the voice
venv = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.15), 0, 1)
music *= np.convolve(duck, np.ones(8820) / 8820, mode="same") * 0.55
fx = np.zeros_like(voice)

def add(sig, at, vol=1.0):
    o = int(at * SR)
    if 0 <= o < len(fx):
        fx[o:o + len(sig)] += (sig * vol)[:len(fx) - o]

def boing(f0=300):
    n = int(0.28 * SR); x = np.arange(n) / SR
    f = f0 * (1 + 1.2 * np.exp(-x * 18)) * (1 + 0.08 * np.sin(2 * np.pi * 28 * x))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.09) * 0.22).astype(np.float32)

def chime(m=84):
    n = int(1.0 * SR); x = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * note(m) * k * x) / k ** 1.5 for k in (1, 2, 3))
    return (s * env(n, 0.002, 0.35) * 0.12).astype(np.float32)

def pop():
    n = int(0.08 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * (900 - 6000 * x) * x) * env(n, 0.001, 0.02) * 0.3).astype(np.float32)

# --------------------------------------------------------------- choreography
NUM = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
ORDER = ["red", "orange", "yellow", "green", "blue"]
events = {}
for k in range(1, 6):
    name, a, bb = [s for s in scenes if s[0] == f"n{k}"][0]
    numt = word_time(NUM[k], 0, a - 0.05)
    drops = [numt + 0.15 + i * min(0.28, 1.6 / k) for i in range(k)]
    colt = word_time(ORDER[k - 1], 1 if True else 0, a) if True else None
    events[k] = dict(a=a, b=bb, num=numt, drops=drops, col=colt)
    add(chime(72 + [0, 2, 4, 5, 7][k - 1] + 12), numt)
    for i, d in enumerate(drops):
        add(boing(260 + 40 * i), d + 0.22)
    add(chime(84 + [0, 2, 4, 5, 7][k - 1]), colt, 0.6)
ra = [s for s in scenes if s[0] == "recap"][0]
recap_t = [word_time(NUM[k], 0, ra[1] + 1.5) for k in range(1, 6)]
for i, rt in enumerate(recap_t):
    add(pop(), rt); add(chime(72 + [0, 2, 4, 5, 7][i]), rt, 0.7)
hy = [s for s in scenes if s[0] == "hooray"][0]
for i in range(8):
    add(chime(84 + [0, 4, 7, 12, 7, 12, 16, 19][i]), hy[1] + i * 0.07, 0.6)

mix = voice * 1.0 + music + fx
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
wav = os.path.join(EP, f"_mix_{LAYOUT}.wav")
with wave.open(wav, "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((mix * 32767).astype(np.int16).tobytes())

# ------------------------------------------------------------------ drawing
PORT = LAYOUT == "portrait"
S = W / 1920 if not PORT else 0.95  # sprite scale factor
BG = background(W, H)
CLOUDS = [(random.uniform(0, W), random.uniform(60, H * 0.28), random.uniform(0.6, 1.2), random.uniform(8, 20)) for _ in range(5)]
cloud_img = cloud(int(260 * S))
SPR = {}
def spr(color, size, blink=False, mood="smile"):
    k = (color, size, blink, mood)
    if k not in SPR:
        SPR[k] = bean_sprite(COLORS[color], size, blink=blink, mood=mood)
    return SPR[k]

def ease_out_back(x):
    c1, c3 = 1.70158, 2.70158
    x = min(max(x, 0), 1)
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def paste_bean(img, color, cx, cy, size, sq=1.0, rot=0.0, blink=False, mood="smile"):
    s = spr(color, size, blink, mood)
    if sq != 1.0:
        s = s.resize((max(1, int(s.width / sq ** 0.5)), max(1, int(s.height * sq))), Image.BILINEAR)
    if rot:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height)))  # anchor = feet

def blinking(tt, seed):
    return ((tt + seed * 1.7) % 3.3) < 0.12

def frame(tt):
    img = BG.copy()
    for i, (x0, y, sc, sp) in enumerate(CLOUDS):
        x = (x0 + tt * sp) % (W + 400) - 200
        c = cloud_img if sc > 0.9 else cloud_img.resize((int(cloud_img.width * sc), int(cloud_img.height * sc)))
        img.alpha_composite(c, (int(x), int(y)))
    d = ImageDraw.Draw(img)
    name, a, b = scene_at(tt)
    lt = tt - a
    ground = H * (0.80 if not PORT else 0.72)

    if name == "intro":
        k = ease_out_back(lt / 0.8)
        fs = int((150 if not PORT else 120) * S / (S if PORT else 1) * (1 if not PORT else 1))
        draw_text_c(d, (W / 2, H * 0.30 - (1 - k) * 300), "Jellybean", font(FONT, int(170 * (W / 1920 if not PORT else 1.0))), "#ff4f7b")
        draw_text_c(d, (W / 2, H * 0.30 + 150 * (W / 1920 if not PORT else 1.0) - (1 - k) * 300), "Junction", font(FONT, int(170 * (W / 1920 if not PORT else 1.0))), "#7a4cff")
        for i, c in enumerate(ORDER):
            st = 0.4 + i * 0.15
            hop = abs(math.sin((tt - st) * 5 + i)) * 40 * S if lt > st else 0
            yy = ground - hop if lt > st else ground - 900 * (1 - lt / st)
            spacing = (W * 0.16)
            paste_bean(img, c, W / 2 + (i - 2) * spacing, yy, int(180 * S), blink=blinking(tt, i))
    elif name == "ready":
        wob = math.sin(tt * 6) * 6
        paste_bean(img, "purple", W / 2, ground + math.sin(tt * 4) * 8, int(380 * S), rot=wob, blink=blinking(tt, 9), mood="open")
        draw_text_c(d, (W / 2, H * (0.20 if not PORT else 0.22)), "Let's count to 5!", font(FONT, int(130 * (W / 1920 if not PORT else 0.95))), "#ff8a00")
    elif name.startswith("n"):
        k = int(name[1]); ev = events[k]; col = ORDER[k - 1]
        # numeral
        p = ease_out_back((tt - ev["num"]) / 0.5) if tt >= ev["num"] else 0
        if p > 0:
            pulse = 1 + 0.05 * math.sin(tt * 6)
            nx, ny = (W * 0.20, H * 0.47) if not PORT else (W / 2, H * 0.24)
            draw_text_c(d, (nx, ny), str(k), font(FONT, max(10, int(520 * p * pulse * (1 if not PORT else 0.9)))), COLORS[col][0])
        # beans
        size = int((230 if k <= 3 else (175 if not PORT else 190)) * S)
        if not PORT:
            area_x0, area_x1 = W * 0.40, W * 0.92
        else:
            area_x0, area_x1 = W * 0.08, W * 0.92
        for i, dt in enumerate(ev["drops"]):
            if k <= 3 or not PORT:
                xs = area_x0 + (area_x1 - area_x0) * (i + 0.5) / k
                ys = ground
            else:
                row = 0 if i < 3 else 1
                n_in_row = 3 if row == 0 else k - 3
                j = i if row == 0 else i - 3
                xs = area_x0 + (area_x1 - area_x0) * (j + 0.5) / n_in_row
                ys = ground - (0 if row == 1 else 0) - (size * 0.95 if row == 0 else 0)
                ys = ground if row == 1 else ground - size * 1.05
            if tt < dt:
                continue
            fall = (tt - dt) / 0.22
            if fall < 1:
                y = ys - (1 - fall ** 2) * (ys + 50)
                paste_bean(img, col, xs, y, size, sq=1.12)
            else:
                st = tt - dt - 0.22
                sq = 1 - 0.25 * math.exp(-st * 9) * math.cos(st * 30)
                bob = math.sin(tt * 3 + i) * 5
                paste_bean(img, col, xs, ys + bob, size, sq=sq, blink=blinking(tt, i + k))
        # colour word
        if tt >= ev["col"] - 0.1:
            q = ease_out_back((tt - ev["col"] + 0.1) / 0.4)
            label = f"{k} {col.upper()}"
            draw_text_c(d, (W / 2 if PORT else W * 0.62, H * (0.13 if not PORT else 0.40)), label,
                        font(FONT, max(10, int(150 * q * (W / 1920 if not PORT else 0.9)))), COLORS[col][0])
    elif name == "recap":
        spacing = W / 5.6 if not PORT else W / 5.4
        size = int((200 if not PORT else 170) * S)
        for i, c in enumerate(ORDER):
            x = W / 2 + (i - 2) * spacing
            rt = recap_t[i]
            hop = 0
            if tt >= rt:
                h = (tt - rt) / 0.45
                hop = math.sin(min(h, 1) * math.pi) * 120 * S if h < 1 else 0
            paste_bean(img, c, x, ground - hop, size, blink=blinking(tt, i), mood="open" if 0 < tt - rt < 0.45 else "smile")
            if tt >= rt:
                q = ease_out_back((tt - rt) / 0.4)
                draw_text_c(d, (x, ground - size * 1.25 - 120 * S), str(i + 1), font(FONT, max(10, int(170 * q * S))), COLORS[c][0])
        if lt < 1.6:
            draw_text_c(d, (W / 2, H * 0.14), "All together!", font(FONT, int(120 * (W / 1920 if not PORT else 0.9))), "#7a4cff")
    elif name == "hooray":
        rnd = random.Random(7)
        for i in range(90):
            x0 = rnd.uniform(0, W); sp = rnd.uniform(250, 500); ph = rnd.uniform(0, 6)
            y = -40 + (lt * sp + rnd.uniform(0, 200)) % (H + 80)
            x = x0 + math.sin(lt * 3 + ph) * 30
            c = COLORS[ORDER[i % 5]][0]
            r = 12 * S
            d.rounded_rectangle([x - r, y - r / 2, x + r, y + r / 2], radius=4, fill=c)
        draw_text_c(d, (W / 2, H * 0.28), "Hooray!", font(FONT, int(240 * (W / 1920 if not PORT else 0.9) * (1 + 0.04 * math.sin(tt * 8)))), "#ff4f7b")
        spacing = W / 5.6
        for i, c in enumerate(ORDER):
            hop = abs(math.sin(tt * 6 + i * 0.9)) * 70 * S
            paste_bean(img, c, W / 2 + (i - 2) * spacing, ground - hop, int((200 if not PORT else 170) * S), mood="open")
    else:  # bye
        wob = math.sin(tt * 5) * 10
        paste_bean(img, "purple", W / 2, ground, int(380 * S), rot=wob, blink=blinking(tt, 3), mood="open" if (tt % 0.6) < 0.3 and lt < 3 else "smile")
        draw_text_c(d, (W / 2, H * 0.17), "Bye-bye!", font(FONT, int(190 * (W / 1920 if not PORT else 0.9))), "#7a4cff")
        draw_text_c(d, (W / 2, H * 0.17 + 160 * (W / 1920 if not PORT else 0.9)), "See you next time!", font(FONT, int(90 * (W / 1920 if not PORT else 0.9))), "#ff8a00")
        fade = max(0, (tt - (DUR - 0.6)) / 0.6)
        if fade > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * fade))))
    return img.convert("RGB")

if __name__ == "__main__":
    out = os.path.join(EP, f"episode-01-{LAYOUT}.mp4")
    nframes = int(DUR * FPS)
    if os.environ.get("JJ_STILLS"):
        for tt in [float(x) for x in os.environ["JJ_STILLS"].split(",")]:
            frame(tt).save(os.path.join(EP, f"_still_{LAYOUT}_{tt:05.1f}.png"))
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for i in range(nframes):
        ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    json.dump({"duration": DUR, "scenes": scenes}, open(os.path.join(EP, f"_scenes_{LAYOUT}.json"), "w"), indent=1)
    print("wrote", out, round(DUR, 2), "s")
