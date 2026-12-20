# Jellybean Junction: channel plan and launch kit

A gentle learning channel for ages 2 to 5. Bright jellybean characters teach counting, colors, shapes and first words in short, calm, repeatable episodes.

**What exists today (all in this folder):**

| Item | File |
|---|---|
| Episode 1, "Count to 5" (16:9, 54 s, voiced, music, SFX) | `episode-01/episode-01-landscape.mp4` |
| Episode 1 as a YouTube Short (9:16) | `episode-01/episode-01-portrait.mp4` |
| Thumbnail 1280×720 | `episode-01/thumbnail-1280x720.png` |
| Short cover 1080×1920 | `episode-01/short-cover-1080x1920.png` |
| Channel avatar 800×800 | `brand/avatar-800.png` |
| Channel banner 2560×1440 (text inside the 1546×423 safe area) | `brand/banner-2560x1440.png` |
| Episode 2, "Count to 10" (16:9, 1:09) + thumbnail | `episode-02/` |
| 10 Shorts, each a different mini-lesson, with covers | `shorts/` |
| Upload copy for Episode 2 and all Shorts | `UPLOAD_KIT.md` |
| Renderers (shared engine + per-video scripts) | `tools/jj_engine.py`, `tools/render_ep02.py`, `tools/render_shorts.py`, `tools/render_episode.py` (Ep 1) |

---

## 1. Concept

- **Audience:** toddlers and preschoolers (2 to 5) and the parents who choose what they watch.
- **Promise:** "Learn one thing, calmly, in under 5 minutes." No shouting, no fast cuts, no cliffhangers. Parents trust it, and parents choose the videos.
- **Format:** one concept per episode. A narrator says it, the screen shows it, then there's a pause so the child can repeat it. Recap at the end.
- **Cast:**
  - **Jelly** (purple), the host, who opens and closes every episode.
  - **The Bean Bunch**, five friends named by color: Red, Orange, Yellow, Green, Blue. Each episode can feature one of them.
- **Look:** flat, glossy shapes on a sunny meadow, with a fixed palette (red `#ff3b4e`, orange `#ff8a00`, yellow `#ffcc00`, green `#2ec35a`, blue `#2f8cff`, purple `#8a5cff`). Font: Baloo 2 ExtraBold (Open Font License, included in `brand/fonts`).
- **Voice:** ElevenLabs "Cozy Storyteller", a warm young American female voice (voice id `PLlb1XaXXh5kRitDNgCT`). Keep it on every episode for consistency.
- **Music and sound:** synthesized in code (ukulele-style plucks in C major, boings, chimes), so there are no licensing questions.

## 2. Episode 1 upload kit (copy and paste)

**Title:** Count to 5 with the Jellybeans! 🍬 Numbers & Colors for Toddlers | Jellybean Junction

**Description:**
```
Let's count from 1 to 5 with Jelly and the Bean Bunch! Each number brings a new color: red, orange, yellow, green and blue. Count along, point to each jellybean, and say the colors out loud.

In this video:
0:00 Hello from Jellybean Junction
0:10 Numbers 1 to 5, one color at a time
0:36 Count them all together & bye-bye

Learning goals: counting 1–5, one-to-one correspondence, color names.
Parents: pause after each number and ask "How many?". Kids love to answer!

#counting #toddlerlearning #colors
```
*(Chapter times match the rendered file. YouTube needs 3+ chapters of at least 10 s each. If you re-edit, recheck them.)*

**Tags:** counting to 5, count to 5, numbers for toddlers, learn colors, colors for kids, toddler learning video, preschool counting, learn to count, kids numbers 1-5, jellybean, educational videos for toddlers

**Settings:**
- Audience: **Yes, it's made for kids.** This is legally required (COPPA / FTC settlement). It turns off comments, personalized ads, the notification bell and mini-player, and lowers ad revenue. Don't try to avoid it: the fines are per video.
- Category: Education
- Altered or synthetic content: the visuals are clearly animated, but the voice is AI-generated. Answer the disclosure question honestly. YouTube requires it for realistic synthetic media, so for a cartoon voice it's a judgment call. Disclosing is the safe default.
- Playlist: "Counting with the Jellybeans"
- Short: upload `episode-01-portrait.mp4` with the title "Count to 5! 🍬 #shorts #counting" and the same made-for-kids setting.

## 3. Season 1 (12 episodes)

Each episode reuses the same renderer. Only the narration and the scene choreography change.

| # | Episode | Teaches | Reuses |
|---|---|---|---|
| 1 | Count to 5 ✅ made | 1–5, five colors | — |
| 2 | Count to 10 ✅ made | 6–10, four new colors | number scenes |
| 3 | Color Hide-and-Seek | colors (find the bean that's hiding) | beans + background |
| 4 | Shape Parade | circle, square, triangle, star, heart | new shape sprites |
| 5 | Big and Small | size words | bean scaling |
| 6 | Up and Down, In and Out | position words | motion only |
| 7 | Jelly's Feelings | happy, sad, sleepy, surprised | new face moods |
| 8 | Five Little Jellybeans (counting-down song) | 5 → 0, subtraction idea | number scenes |
| 9 | Rainbow Order | color sequence | recap scene |
| 10 | Opposites | fast/slow, loud/quiet | — |
| 11 | ABC with Jelly, part 1 (A–F) | letters and sounds | new letter scenes |
| 12 | Goodnight Jellybeans (calm bedtime count) | wind-down routine | slower music |

From episode 4 on, also make **compilations** (3 to 4 episodes joined, 10+ minutes). These are what parents leave playing, and on kids' YouTube they drive most of the watch time.

## 4. First 30 days

- **Week 1:** set up the channel (name, avatar, banner, made-for-kids default on the channel). Publish Ep 1 and its Short. Then publish 3 more Shorts cut from Ep 1, one per number pair.
- **Weeks 2 to 4:** 2 long episodes a week (Tue/Fri) and 1 Short a day cut from them. Week 4: the first compilation.
- **Every week:** look at YouTube Studio retention. If viewers drop in the first 5 seconds, shorten the intro. If they rewatch a scene, make more of it.

## 5. Production pipeline (about an hour per episode once set up)

1. Write the script (about 150 words, with deliberate pauses). Template: Ep 1's script in `episode-01/timing.json`.
2. Generate the narration with ElevenLabs: same voice, `eleven_v4`, 1 take (Ep 1 cost about 238 credits ≈ $0.04). Save the word timings it returns as `timing.json`.
3. Edit `SEGS` and the scene functions in `render_episode.py` for the new concept. Run `python3 tools/render_episode.py . landscape` and then `portrait`.
4. Audio is mixed and mastered by the renderer (`jj_engine.balance_mix` + `loudnorm_filter`: music 15 dB under the voice, −15 LUFS, peaks ≤ −1 dBTP). Before upload, run `python3 tools/qa/precheck.py`, `tools/qa/final_check.py` and `tools/qa/snr.py`; all must pass. Don't run a separate one-pass `loudnorm` afterwards: it silently switches to dynamic mode.
5. Make the thumbnail with `make_brand.py`. Keep the pattern: big word, big numbers, characters with open mouths.
6. **Have a person watch every episode before upload.** See the risks below.

## 6. Monetization and policy risks you need to know

- **YouTube Partner Program** needs 1,000 subscribers plus either 4,000 public watch hours in 12 months or 10M Shorts views in 90 days. Made-for-kids videos earn noticeably lower ad rates, so plan for merch, licensing or a YouTube Kids presence as the long game.
- **"Inauthentic / mass-produced content" policy:** YouTube demonetizes channels that upload templated, repetitive AI videos. Protect the channel by giving every episode a distinct concept, its own script and real variation, with a person reviewing every upload. Don't batch-upload near-duplicates.
- **YouTube Kids quality principles:** it rewards age-appropriate, enriching, calm content. It penalizes clickbait, overstimulation and "commercial" pushes. Never tell kids to "subscribe" or "click": the end card in Ep 1 says "See you next time!" on purpose.
- **Name check:** "Jellybean Junction" has *not* been trademark-checked. Before you invest, search the USPTO and YouTube for conflicts. Changing the name later is cheap now and expensive later.

## 7. Open-source skills found on GitHub (reviewed, not installed)

These came out of a GitHub search for Claude Code skills related to video and YouTube. None are installed. Read a repo's code before you add it.

| Repo | Why it's relevant |
|---|---|
| `AgriciDaniel/claude-youtube` | Channel audits, video SEO, Shorts optimization, analytics |
| `TubeLabHQ/youtube-research-skills` | Niche validation, outlier videos, title and thumbnail formulas |
| `doorlessai/stickman-video-director` | Script → animated video with voiceover and captions (code-rendered, like ours) |
| `mromidev/claude-animated-shorts` | 2D characters in a 3D world (three.js + Remotion): a possible upgrade path for richer animation |
| `zhuyansen/awesome-claude-video-skills` | Curated, security-graded list of about 180 video skills |

Already connected in this workspace and useful once the channel exists: **vidIQ** (keyword research, title and thumbnail scoring, upload and scheduling), **ElevenLabs** (voice), **Subscribr** (ideas and scripts), and **Canva / Adobe Express** (thumbnail variants).

## 8. Decisions only you can make

1. Keep the name **Jellybean Junction** or choose another (after a trademark check)?
2. Keep the narrator voice, or audition others?
3. Which Google account owns the channel? I didn't create the channel or upload anything.
4. Budget for AI generation (voice is about $0.04 per episode; generated video clips cost far more and aren't needed for this style).

*Note: the Instagram link you sent couldn't be opened from here (the host is blocked in this environment). If it held specific instructions, paste the caption or a screenshot.*
