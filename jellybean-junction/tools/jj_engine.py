"""Reusable engine for Jellybean Junction videos: narration editing, music, SFX, sprites, encoding.

A video is: a narration file + a list of segments (start, end, pause_after, scene name)
+ a frame(tt) function. See render_ep02.py and render_shorts.py.
"""
import math, os, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw

from jj_art import COLORS, bean_sprite, font, draw_text_c, background, cloud

SR = 44100
FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "brand", "fonts", "Baloo2.ttf")

# extra colours introduced in episode 2
COLORS.update({
    "pink": ("#ff6fb5", "#d9478e", "#ffd0e7"),
    "brown": ("#9a5b34", "#73401f", "#e0b59a"),
    "gray": ("#9aa3ad", "#717a85", "#e3e7eb"),
    "teal": ("#14b8a6", "#0e8a7c", "#a7f0e6"),
})
RAINBOW10 = ["red", "orange", "yellow", "green", "blue", "purple", "pink", "brown", "gray", "teal"]


# ---------------------------------------------------------------- audio
def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


class Timeline:
    """Cuts narration into segments, inserts pauses, remaps word times to the edited timeline."""

    def __init__(self, narr, segs, lead=0.6, words=None):
        pieces, self.scenes, self.offsets = [np.zeros(int(lead * SR), np.float32)], [], []
        t = lead
        for s, e, pad, name in segs:
            seg = narr[int(s * SR):int(e * SR)].copy()
            f = min(len(seg), int(0.012 * SR))
            seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
            pieces += [seg, np.zeros(int(pad * SR), np.float32)]
            self.offsets.append((s, e, t - s))
            self.scenes.append((name, t, t + (e - s) + pad))
            t += (e - s) + pad
        self.voice = np.concatenate(pieces)
        self.dur = len(self.voice) / SR
        self.words = [dict(w, t0=self.remap(w["start"]), t1=self.remap(w["end"])) for w in (words or [])
                      if not w["text"].startswith("[")]

    def remap(self, x):
        for s, e, off in self.offsets:
            if s - 1e-6 <= x <= e + 1e-6:
                return x + off
        return x

    def word(self, text, nth=0, after=0.0):
        hits = [w for w in self.words if w["text"].lower().strip(".!?,") == text and w["t0"] >= after]
        return hits[nth]["t0"]

    def scene(self, name):
        return [s for s in self.scenes if s[0] == name][0]

    def at(self, tt):
        for sc in self.scenes:
            if sc[1] <= tt < sc[2]:
                return sc
        return self.scenes[-1]


def _env(n, a=0.005, r=0.3):
    x = np.arange(n) / SR
    return np.minimum(1, x / a) * np.exp(-x / r)


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


def pluck(freq, dur=0.5, vol=0.25, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * SR); p = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p).astype(np.float32)
    out = np.empty(n, np.float32)
    # vectorised Karplus-Strong, one period at a time
    i = 0
    while i < n:
        k = min(p, n - i)
        out[i:i + k] = buf[:k]
        buf = 0.996 * 0.5 * (buf + np.roll(buf, -1))
        i += k
    return out * vol


def music_bed(n, mood="happy", seed=4):
    """Ukulele-style strum + bass + soft melody. mood: happy | calm (slower, softer, for bedtime)."""
    music = np.zeros(n + SR, np.float32)
    bpm = 112 if mood == "happy" else 76
    beat = 60 / bpm
    prog = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)] if mood == "happy" else \
           [(60, 64, 67), (57, 60, 64), (65, 69, 72), (67, 71, 74)]
    mel = [72, 74, 76, 79, 76, 74, 72, None, 77, 76, 74, 72, 74, None, 72, None] if mood == "happy" else \
          [76, None, 74, None, 72, None, 74, None, 76, None, 79, None, 76, None, None, None]
    cache = {}
    def P(m, d, v):
        if (m, d, v) not in cache:
            cache[(m, d, v)] = pluck(note(m), d, v, seed=m)
        return cache[(m, d, v)]
    def put(sig, o):
        if o < len(music):
            music[o:o + len(sig)] += sig[:len(music) - o]
    b = 0
    while b * beat * SR < n:
        t0 = int(b * beat * SR); chord = prog[(b // 4) % 4]
        if b % 2 == 0:
            for j, m in enumerate(chord):
                put(P(m, 1.2 if mood == "calm" else 0.9, 0.12), t0 + int(j * 0.02 * SR))
        put(P(chord[0] - 24, 0.6, 0.16) if b % 2 == 0 else P(chord[2] - 24, 0.4, 0.10), t0)
        for h in range(2):
            m = mel[(b * 2 + h) % len(mel)]
            if m:
                put(P(m, 0.5, 0.07), t0 + int(h * beat / 2 * SR))
        b += 1
    return music[:n]


def boing(f0=300):
    n = int(0.28 * SR); x = np.arange(n) / SR
    f = f0 * (1 + 1.2 * np.exp(-x * 18)) * (1 + 0.08 * np.sin(2 * np.pi * 28 * x))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.003, 0.09) * 0.22).astype(np.float32)


def chime(m=84, vol=0.12):
    n = int(1.0 * SR); x = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * note(m) * k * x) / k ** 1.5 for k in (1, 2, 3))
    return (s * _env(n, 0.002, 0.35) * vol).astype(np.float32)


def pop():
    n = int(0.08 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * (900 - 6000 * x) * x) * _env(n, 0.001, 0.02) * 0.3).astype(np.float32)


def whoosh(dur=0.9, up=True):
    n = int(dur * SR); rng = np.random.default_rng(1)
    noise = rng.uniform(-1, 1, n).astype(np.float32)
    k = np.linspace(0, 1, n)
    # crude band sweep: moving-average width shrinks as it rises
    out = np.zeros(n, np.float32)
    for i, w in enumerate([40, 24, 14, 8, 4]):
        a, b = i * n // 5, (i + 1) * n // 5
        out[a:b] = np.convolve(noise, np.ones(w) / w, mode="same")[a:b]
    if not up:
        out = out[::-1]
    return (out * np.sin(np.pi * k) * 0.5).astype(np.float32)


SCALE = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16]


class Mixer:
    def __init__(self, tl, mood="happy", music_vol=0.55):
        self.tl = tl
        self.fx = np.zeros_like(tl.voice)
        m = music_bed(len(tl.voice), mood)
        v = tl.voice
        venv = np.convolve(np.abs(v), np.ones(4410) / 4410, mode="same")
        duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.15 + 1e-9), 0, 1)
        self.music = m * np.convolve(duck, np.ones(8820) / 8820, mode="same") * music_vol

    def add(self, sig, at, vol=1.0):
        o = int(at * SR)
        if 0 <= o < len(self.fx):
            self.fx[o:o + len(sig)] += (sig * vol)[:len(self.fx) - o]

    def write(self, path):
        mix = self.tl.voice + self.music + self.fx
        mix = mix / max(1.0, np.abs(mix).max() / 0.95)
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
            wf.writeframes((mix * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- drawing
def ease_out_back(x):
    c1, c3 = 1.70158, 2.70158
    x = min(max(x, 0), 1)
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def blinking(tt, seed):
    return ((tt + seed * 1.7) % 3.3) < 0.12


class Stage:
    def __init__(self, W, H, night=False, seed=3):
        self.W, self.H = W, H
        self.portrait = H > W
        self.bg = background(W, H)
        if night:
            self.bg = night_version(self.bg)
        rnd = random.Random(seed)
        self.clouds = [(rnd.uniform(0, W), rnd.uniform(60, H * 0.28), rnd.uniform(8, 20)) for _ in range(5)]
        self.cloud = cloud(int(260 * (W / 1920 if W > H else 0.95)))
        self.night = night
        self._spr = {}

    def spr(self, color, size, blink=False, mood="smile"):
        k = (color, size, blink, mood)
        if k not in self._spr:
            self._spr[k] = bean_sprite(COLORS[color], size, blink=blink, mood=mood)
        return self._spr[k]

    def base(self, tt, clouds=True):
        img = self.bg.copy()
        if clouds and not self.night:
            for x0, y, sp in self.clouds:
                x = (x0 + tt * sp) % (self.W + 400) - 200
                img.alpha_composite(self.cloud, (int(x), int(y)))
        return img

    def bean(self, img, color, cx, feet, size, sq=1.0, rot=0.0, blink=False, mood="smile", alpha=1.0):
        s = self.spr(color, int(size), blink, mood)
        if sq != 1.0:
            s = s.resize((max(1, int(s.width / sq ** 0.5)), max(1, int(s.height * sq))), Image.BILINEAR)
        if rot:
            s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
        if alpha < 1:
            s = s.copy(); s.putalpha(s.getchannel("A").point(lambda a: int(a * alpha)))
        img.alpha_composite(s, (int(cx - s.width / 2), int(feet - s.height)))

    def text(self, d, xy, txt, size, color, **kw):
        draw_text_c(d, xy, txt, font(FONT, max(8, int(size))), color, **kw)


def night_version(img):
    """Darken the day background into a starry-evening palette."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    tint = np.array([40, 45, 110], np.float32)
    arr = arr * 0.32 + tint * 0.55
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(out)
    W, H = out.size
    rnd = random.Random(9)
    for _ in range(int(W * H / 9000)):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H * 0.55)
        r = rnd.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 230, rnd.randint(120, 255)))
    # moon
    mx, my, mr = W * 0.82, H * 0.12, min(W, H) * 0.07
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(255, 245, 200))
    d.ellipse([mx - mr * 0.55, my - mr * 1.05, mx + mr * 1.35, my + mr * 0.85], fill=(52, 58, 120))
    return out


def star(d, cx, cy, r, fill="#ffe15a", outline="#ffffff", sw=4):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline, width=sw)


def encode(frame_fn, n_frames, W, H, wav, out, crf=20):
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                           "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for i in range(n_frames):
        ff.stdin.write(frame_fn(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
