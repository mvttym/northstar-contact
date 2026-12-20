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


def energy_db(x, hop=441):
    n = len(x) // hop
    fr = x[:n * hop].reshape(n, hop)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)


def speech_threshold(e):
    """Level that separates speech from pauses (breath and room tone sit well below it)."""
    return float(np.median(e) - 20)


def find_runs(mask, min_len):
    runs, k = [], 0
    while k < len(mask):
        if mask[k]:
            j = k
            while j < len(mask) and mask[j]:
                j += 1
            if j - k >= min_len:
                runs.append((k, j))
            k = j
        else:
            k += 1
    return runs


class Aligner:
    """Corrects word timestamps against the real audio.

    TTS/transcript timestamps for this voice run ~0.1-0.5 s late and vary word to word.
    Every word that follows a pause (a phrase start) is anchored to the measured speech
    onset nearest its expected position; words inside a phrase take their anchor's offset."""

    def __init__(self, audio, words, min_quiet=6):
        e = energy_db(audio)
        self.e, self.thr = e, speech_threshold(e)
        quiet = e < self.thr
        self.pauses = find_runs(quiet, min_quiet)          # strict: where cuts may go
        # Onsets use a looser floor (10 dB higher) and a longer gap (100 ms): breaths and
        # mouth noise between phrases sit around thr+5 dB and would otherwise hide the gap
        # (Ep2 "...jellybeans. Now" was placed 0.68 s early because of a breath).
        loose = find_runs(e < self.thr + 10, 10)
        onsets = [b / 100 for a, b in loose if b < len(e)]
        loud = np.nonzero(e >= self.thr + 10)[0]
        if len(loud) and (not onsets or loud[0] / 100 < onsets[0] - 0.05):
            onsets.insert(0, loud[0] / 100)                 # first word: the file start is the "pause"
        self.onsets = np.array(onsets)
        ws = [w for w in sorted(words, key=lambda w: w["start"]) if not w["text"].startswith("[")]
        starts = np.array([w["start"] for w in ws])
        # global lag: median distance from each real onset to the nearest word timestamp
        d0 = [o - starts[np.argmin(abs(starts - o))] for o in self.onsets]
        d0 = [x for x in d0 if abs(x) < 0.6]
        self.lag = float(np.median(d0)) if d0 else 0.0
        # Pauses only happen at punctuation, so only words that open a sentence or clause can own
        # an onset. Each such word takes the real onset (speech after >= 60 ms of quiet) nearest
        # its expected time; an onset claimed twice goes to the closer word.
        cand = [k for k in range(len(ws)) if k == 0 or ws[k - 1]["text"].rstrip()[-1:] in ".!?,…"]
        best, owner = {}, {}
        for k in cand:
            exp = starts[k] + self.lag
            near = self.onsets[abs(self.onsets - exp) < 0.6]
            if len(near) == 0:
                continue
            o = float(near[np.argmin(abs(near - exp))]); err = abs(o - exp)
            if o in owner and owner[o][1] <= err:
                continue
            if o in owner:
                best.pop(owner[o][0], None)
            owner[o] = (k, err); best[k] = (o, err)
        self.anchors = [(ws[k]["start"], best[k][0] - ws[k]["start"], True) for k in sorted(best)]
        if not self.anchors:
            self.anchors = [(ws[0]["start"] if ws else 0.0, self.lag, False)]
        self.matched = len(best)
        self.n_words = len(ws)

    def offset(self, t):
        # exact at anchors; linear between neighbouring anchors (mid-phrase
        # words have no pause before them, so they can't be measured directly)
        prev = [a for a in self.anchors if a[0] <= t + 1e-6]
        nxt = [a for a in self.anchors if a[0] > t + 1e-6]
        if not prev:
            return self.anchors[0][1]
        p = prev[-1]
        if not nxt or abs(p[0] - t) < 1e-6:
            return p[1]
        n = nxt[0]
        f = (t - p[0]) / (n[0] - p[0])
        return p[1] + f * (n[1] - p[1])

    def fix(self, t):
        return t + self.offset(t)

    def words(self, words):
        return [dict(w, start=max(0.0, self.fix(w["start"])), end=self.fix(w["end"]) if not w["text"].startswith("[") else w["end"] + self.offset(w["start"]),
                     raw_start=w["start"]) for w in words]


def snap_cuts(audio, times, aligner, max_shift=0.45):
    """Move each cut into the nearest real pause (>= 60 ms below the speech threshold),
    keeping 20 ms of quiet on each side of the cut. Returns (snapped_times, report)."""
    out, rep = [], []
    n = len(aligner.e)
    for t in times:
        i = t * 100
        if i <= 0.5 or i >= n - 1:
            out.append(t); continue
        best = min(aligner.pauses, key=lambda r: 0 if r[0] <= i <= r[1] else min(abs(i - r[0]), abs(i - r[1])))
        c = min(max(i, best[0] + 2), best[1] - 2)
        nt = c / 100
        if abs(nt - t) > max_shift:
            raise ValueError(f"no pause within {max_shift}s of cut {t:.2f}s (nearest {nt:.2f}s)")
        out.append(nt); rep.append((t, nt, float(aligner.e[int(c)]), (best[1] - best[0]) * 10))
    return out, rep


class Timeline:
    """Cuts narration into segments at real pauses, inserts gaps, and maps corrected word times
    onto the edited timeline. segs: (start, end, pause_after, name) in the words' raw time base."""

    def __init__(self, narr, segs, lead=0.6, words=None):
        words = words or []
        self.aligner = al = Aligner(narr, [w for w in words if not w["text"].startswith("[")] or [{"text": "x", "start": 0, "end": 0}])
        bounds = sorted({x for s_, e_, _, _ in segs for x in (s_, e_)})
        # shift each boundary by the correction of the phrase that starts right after it
        def corr(b):
            nxt = [w["start"] for w in words if w["start"] >= b - 1e-6]
            return b + al.offset(nxt[0]) if nxt else b + al.offset(b)
        fixed = [corr(b) if 0 < b else b for b in bounds]
        snapped, self.cut_report = snap_cuts(narr, fixed, al)
        m = dict(zip(bounds, snapped))
        self.cut_map = m
        segs = [(m[s_], m[e_], pad, name) for s_, e_, pad, name in segs]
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
        self.fixed_words = al.words(words)
        self.words = [dict(w, t0=self.remap(w["start"]), t1=self.remap(w["end"])) for w in self.fixed_words
                      if not w["text"].startswith("[")]
        self.segs_used = segs

    def cue(self, raw_t):
        """Raw timestamp of a word start -> time on the edited timeline, corrected to the real onset."""
        return self.remap(self.aligner.fix(raw_t))

    def remap(self, x):
        for s, e, off in self.offsets:
            if s - 1e-6 <= x <= e + 1e-6:
                return x + off
        # a cue that fell just outside a (snapped) segment: use the nearest segment
        s, e, off = min(self.offsets, key=lambda o: min(abs(x - o[0]), abs(x - o[1])))
        return min(max(x, s), e) + off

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


def _frame_rms(x, hop=441):
    n = len(x) // hop
    return np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)


def _dilate(a, r):
    out = a.copy()
    for k in range(1, r + 1):
        out[k:] = np.maximum(out[k:], a[:-k]); out[:-k] = np.maximum(out[:-k], a[k:])
    return out


def _smooth(a, n):
    return np.convolve(np.pad(a, (n, n), mode="edge"), np.ones(n) / n, mode="same")[n:-n]


def balance_mix(voice, music, fx, bed_db=-15.0, duck_db=-9.0, fx_speech_db=-14.0, fx_gap_db=-3.0):
    """Mix with the voice on top, by measurement rather than fixed gains.
    - music bed sits `bed_db` under the voice's speaking level, and ducks a further
      `duck_db` while anyone is talking (starts 150 ms early, releases slowly);
    - sound effects may never come closer than `fx_speech_db` to the voice around
      a word (tracked within 50 ms, so a ringing chime can't sit on a word's tail), and stay `fx_gap_db` under the speaking level in the gaps.
    The first mixes had the bed only ~3.5 dB under the voice (Short 10: above it),
    and chimes on top of counting words, which made words hard to hear."""
    hop = 441
    n = len(voice) // hop * hop
    voice, music, fx = voice[:n], music[:n], fx[:n]
    vr = _frame_rms(voice)
    e = 20 * np.log10(vr)
    active = e > speech_threshold(e) + 10
    va = float(np.sqrt(np.mean(vr[active] ** 2))) if active.any() else float(np.sqrt(np.mean(vr ** 2)))
    # music
    mr = float(np.sqrt(np.mean(music ** 2))) + 1e-12
    music = music * (va * 10 ** (bed_db / 20) / mr)
    near = _dilate(active.astype(float), 15)                  # +-150 ms around speech
    duck = _smooth(np.where(near > 0, 10 ** (duck_db / 20), 1.0), 20)
    music = music * np.repeat(duck, hop)
    # sound effects
    fr = _frame_rms(fx)
    vloc = _dilate(vr * active, 5)
    allowed = np.where(near > 0, np.maximum(vloc, va * 0.3) * 10 ** (fx_speech_db / 20), va * 10 ** (fx_gap_db / 20))
    g = np.minimum(1.0, allowed / np.maximum(fr, 1e-9))
    g = _smooth(-_dilate(-g, 5), 3)                           # take the min nearby, then smooth (no zipper)
    fx = fx * np.repeat(np.minimum(g, 1.0), hop)
    mix = voice + music + fx
    return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)


def write_wav(path, mix):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())


class Mixer:
    def __init__(self, tl, mood="happy", music_vol=0.55):
        self.tl = tl
        self.fx = np.zeros_like(tl.voice)
        self.music = music_bed(len(tl.voice), mood)[:len(tl.voice)]
        self.bed_db = -15.0 + 20 * np.log10(music_vol / 0.55)

    def add(self, sig, at, vol=1.0):
        o = int(at * SR)
        if 0 <= o < len(self.fx):
            self.fx[o:o + len(sig)] += (sig * vol)[:len(self.fx) - o]

    def write(self, path):
        write_wav(path, balance_mix(self.tl.voice, self.music, self.fx, bed_db=self.bed_db))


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


def _measure(wav, pre=""):
    import json as _json
    af = (pre + "," if pre else "") + "loudnorm=print_format=json"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", af, "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = _json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    return float(m["input_i"]), float(m["input_tp"])


COMP = "acompressor=threshold=0.04:ratio=4:attack=4:release=120:knee=6"


def loudnorm_filter(wav, target=-15.0, ceiling=-2.5):
    """4:1 voice-style compressor, static gain to hit `target` LUFS, then a peak
    limiter at `ceiling` dBFS that only catches stray peaks.  -15 LUFS rather
    than YouTube's -14 reference: at -14 the limiter worked 4-6 dB on these
    peaky mixes and AAC still pushed true peak above 0 dBTP (tested all 12 mixes).
    History: ffmpeg's loudnorm silently fell back to dynamic mode (-15..-16 LUFS,
    peaks over 0 dBTP after AAC); a bare limiter then had to pull peaks down by
    up to 9 dB, which pumps.  The compressor spreads that out: measured on Ep1
    the limiter now works >2 dB on ~2% of loud frames instead of ~10%.
    latency=1 stops alimiter delaying the audio against the picture."""
    lim = (f"aresample=192000,alimiter=limit={10 ** (ceiling / 20):.4f}:attack=5:release=80:level=false:latency=1,"
           "aresample=48000")  # 4x oversampled so inter-sample peaks are caught too
    gain = target - _measure(wav, COMP)[0]
    for _ in range(2):
        gain += target - _measure(wav, f"{COMP},volume={gain:.2f}dB,{lim}")[0]
    return f"{COMP},volume={gain:.2f}dB,{lim}"


def ensure_true_peak(out, wav, max_tp=-1.0, ceiling=-2.5, tries=3):
    """AAC can overshoot the limiter by 1-2 dB. Measure the encoded file; if its true
    peak is above `max_tp`, lower the limiter ceiling by the excess and remux the audio."""
    import json as _json, shutil
    for _ in range(tries):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        tp = float(_json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_tp"])
        if tp <= max_tp:
            return tp
        ceiling -= tp - max_tp + 0.3
        tmp = out + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", loudnorm_filter(wav, ceiling=ceiling), "-ar", "48000", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", "-movflags", "+faststart", tmp], check=True)
        shutil.move(tmp, out)
    return tp


def encode(frame_fn, n_frames, W, H, wav, out, crf=20):
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                           "-pix_fmt", "yuv420p", "-af", loudnorm_filter(wav), "-ar", "48000",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for i in range(n_frames):
        ff.stdin.write(frame_fn(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    ensure_true_peak(out, wav)
