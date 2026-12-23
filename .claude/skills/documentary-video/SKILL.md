---
name: documentary-video
description: Act as documentary researcher, scriptwriter, motion designer and editor, taking a video through six approved phases - study a reference channel, pitch ideas, research and script, Kokoro voiceover, word-synced HyperFrames visuals, then a checked final MP4 with titles, description, chapters and thumbnail concepts. Use it whenever the user asks for a documentary, a narrated or faceless YouTube video, a history, science, business or biography video, or "a video about X"; when they paste a YouTube channel to study for style; and to continue, re-voice, re-time, re-render or check one already here, even if they don't say "documentary".
---

# Documentary video

Work as researcher, scriptwriter, motion designer and editor. Six phases, and **stop for the user's approval at the end of every one.** Each phase builds on the last, so a mistake approved early is cheap and one found in Phase 6 is not. Show what you made, say what is weak in it, and ask one clear question. Approval of one phase isn't approval of the next.

## Before Phase 1

Get these from the user; ask in one message for any that are missing, and don't guess the channel or niche:

- **Reference channel** link
- **Niche**, such as architecture failures, deep sea or business scandals
- **Language**: English or Hindi
- **Length**: 8-10 minutes unless they say otherwise. Always 1920x1080, 30 fps.

Pick a short slug (`tacoma-bridge`) once the idea is chosen. Files:

| What | Where |
|---|---|
| Channel study | `research/style-guide.md` |
| Claims and sources | `research/facts.md` (one section per video) |
| Music, SFX and image licences | `research/licences.md` (one section per video) |
| Script | `scripts/<slug>/01-name.txt`, ... one file per scene, spoken words only |
| Storyboard | `scripts/<slug>/storyboard.md` |
| Voice, samples, timings | `audio/<slug>/`, with `timeline.json` |
| HyperFrames project | `visuals/<slug>/` |
| Output | `renders/<slug>.mp4` |

**Starting partway.** If files exist, resume at the first unfinished phase. If the user brings their own topic or script, skip what it replaces, but still source its claims. If they ask for one job only, such as re-rendering, do just that.

**Setup.** Run commands from the project root. `$SKILL` below means this skill's folder; set it to the real path. If `.venv` or `node_modules` is missing, tell the user it downloads about 2 GB, then run `bash "$SKILL/scripts/setup.sh"`. If it lists missing system tools, ask before installing them, from official sources. Keep its pinned versions: newer PyTorch and PyAV broke Kokoro and faster-whisper. Only Ubuntu is tested. Models come from huggingface.co on first use; cloud sessions may need that host and download.pytorch.org allowed.

## Phase 1: Study the channel

Collect titles, views, thumbnails and available captions for its 5 most-viewed videos. Metadata and captions only: never download or reuse the channel's footage, audio or artwork. Look at thumbnails to analyse them, and keep them out of the project.

```bash
.venv/bin/yt-dlp --flat-playlist --print "%(view_count)s | %(id)s | %(title)s" "<channel>/videos" | sort -rn | head
.venv/bin/yt-dlp --js-runtimes node --skip-download --write-subs --write-auto-subs --sub-langs "en.*,hi.*" -o "<temp folder>/%(id)s" "<video link>"
```

YouTube often answers cloud machines with "confirm you're not a bot". Don't use login cookies to get past it. Say it is blocked, then ask the user to run the commands on their own computer, or to paste the titles, views and transcripts. Web search can fill gaps if you label where each figure came from.

Analyse:
- **Story:** the hook, structure, twists, ending. Quote timestamps from the captions.
- **Packaging:** patterns across titles and thumbnails.
- **Look:** colours, shapes, text, pacing. Captions can't show this. **If you haven't seen it, ask for screenshots** (the opening, a typical scene, a text moment, a transition) and mark the section "waiting for screenshots". Don't describe a style you are inferring.

Save it to `research/style-guide.md`, with facts separated from your interpretation. End with **How this channel will be different**: specific choices for palette, type, shapes, motion, narration and structure. The aim is to learn why the videos work, not to make a lookalike; if a viewer could mistake one for the other, change it.

**Stop: approve the style guide.**

## Phase 2: Ideas

First list what the reference channel has covered (all its titles, not just the top 5) and reject any idea on that list. If you couldn't get the full list, say the check is incomplete.

Give 5 ideas. For each: title, one-line hook, why people would click, thumbnail concept, and how easy sources are to find, naming two real sources you checked exist. Rank them, recommend one and say why the others lose. "Why people would click" is a judgement, so don't invent search volumes or view predictions.

**Stop: wait for their choice.**

## Phase 3: Research and script

**Facts.** Save every factual claim in `research/facts.md`:

| # | Claim | Source link | Second source | Status |
|---|---|---|---|---|

Open the source and confirm it says so; a search snippet isn't enough. Major claims (deaths, causes, blame, money, records, anything the twist relies on) need two independent sources: two articles repeating one report count as one. Remove whatever you can't verify. Where sources disagree, say so in the script. Take extra care with accusations about living people: state what a court, regulator or named report found, not more.

**Script.** Requirements:
- A strong hook in the first 10 seconds, about 23 words, that the video really pays off.
- A new question or reveal every 60-90 seconds.
- One major twist, set up earlier so it feels earned.
- An ending that answers the opening question.
- An original argument or insight, not a summary. Write it in one sentence first; if anyone who read the main article would already know it, dig further.
- Short spoken sentences. No filler, and no invented quotes, scenes or thoughts.

English ran at about 140 words a minute in testing, so 8-10 minutes is roughly 1,150-1,400 words. One short Hindi test ran at about 115, so plan roughly 900-1,150 and trust the measured length. For Hindi, write in Devanagari and spell numbers out in words, so the voice reads them as you intend.

Show the script with a beat map (time, question or reveal, fact numbers used), the one-sentence argument, and the word count.

**Stop: approve the script.**

## Phase 4: Voice

Make about 20 seconds in 3 voices, and send the files:

```bash
.venv/bin/python "$SKILL"/scripts/samples.py <slug> af_heart am_michael bm_george   # English
.venv/bin/python "$SKILL"/scripts/samples.py <slug> hf_alpha hf_beta hm_omega       # Hindi
```

**Stop: the user chooses a voice.** You can't hear them, so don't claim one sounds best. Then:

```bash
.venv/bin/python "$SKILL"/scripts/narrate.py <slug> --voice <voice>
```

It voices each scene, skips unchanged ones, transcribes them with faster-whisper, compares that with the script, and writes `timeline.json` with every scene's `start` and `duration` and every word's `start` within its scene.

- **Word times.** For English they are Kokoro's own, because Whisper started one sentence 0.28 s early; Whisper is the check. Kokoro gives none for Hindi, so there they come from Whisper and are looser. Check key Hindi cues, and any marked `estimated`, against the audio.
- **Each `CHECK` line** is a mismatch. "1969" against "nineteen sixty-nine" is harmless. A wrong name or word is probably mispronounced: respell it in the scene file (keep the correct spelling for on-screen text) and rerun. In Hindi many are only Whisper's spelling, so ask the user to listen to those words.
- If the total is outside the agreed length, fix the script, not the speaking speed, and show the user what changed.

**Stop: approve the full voiceover.**

## Phase 5: Visuals

**Storyboard first,** in `scripts/<slug>/storyboard.md`, using times from `timeline.json`:

| Time | Spoken line | Visual | Motion | SFX |
|---|---|---|---|---|

- Change the visual every 3-6 seconds: a new shot, a real move or a new element that carries meaning. An 8-minute video needs roughly 100-150 changes, so plan a varied set of layouts and don't use the same one twice in a row.
- Show the thing described: map, document, diagram, scale comparison, timeline. Don't print the narration on screen.
- On-screen text under 7 words, and at least 64 px high on the 1080 px frame so it reads on a phone. Shrink a frame to 400 px wide and look.
- Follow the "different" section of the style guide.

**Build it.** Load the `hyperframes` skill for composition rules, and `references/types/explainer.md` and `references/sound.md` in it. If it isn't available, ask to install it with `npx skills add heygen-com/hyperframes`. For this workflow:

- `cd visuals && npx hyperframes init <slug> --skip-skills --non-interactive`
- Copy `node_modules/gsap/dist/gsap.min.js` and the scene WAVs into `visuals/<slug>/assets/`, and load GSAP from there; the CDN is blocked in some cloud sessions.
- One sub-composition per scene. In `index.html`, mount each at its `start` for its `duration`, with an `<audio>` that has an `id` at the same `start`. Set the root's `data-duration` to the timeline's `total`.
- Inside a scene, time 0 is the scene's start, so word times apply unchanged. Start each reveal on the word that names it.
- HyperFrames' bundled fonts are Latin only. For Hindi, add a Devanagari font file in `assets/fonts/` with `@font-face` (for example from the `@fontsource/noto-sans-devanagari` npm package) and check the letters join correctly.
- HyperFrames collects usage data by default; tell the user, and run `npx hyperframes telemetry disable` if they want it off. Don't send usage notes or read plan-usage data unless they agree.

Run `npx hyperframes check visuals/<slug>` and fix every error, then `npx hyperframes snapshot visuals/<slug>` and look at the frames.

**Render only the first 30 seconds:**

```bash
S=$(ls /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell 2>/dev/null | head -1)
[ -n "$S" ] && export PRODUCER_HEADLESS_SHELL_PATH="$S"   # faster capture where available
time npx hyperframes render visuals/<slug> -o renders/<slug>-preview.mp4 --fps 30 --start 0 --end 30
```

Send it with the storyboard, and estimate the full render from the measured time.

**Stop: wait for approval of the preview.** Then build the remaining scenes.

## Phase 6: Final

**Music and SFX.** Use only tracks whose licence you have read and that allows commercial use on YouTube. Log each in `research/licences.md`: file, title, creator, link, licence, credit required, date checked. "Royalty-free" or "no copyright" in a title isn't a licence, and NC (non-commercial) licences don't qualify. Log images and fonts too. If you can't get suitable music, ask the user for a track instead of making one up.

Start music at `data-volume="0.14"` and measure: it should sit about 18-20 dB below the voice. Compare integrated loudness of each with `ffmpeg -i <file> -af ebur128 -f null -`, allowing for the volume setting. Put an SFX only on something visible.

**Render, then set loudness with FFmpeg.** Run it in the background, one render at a time. Kokoro is quiet (about -22 LUFS), so:

```bash
time npx hyperframes render visuals/<slug> -o renders/<slug>-raw.mp4 --fps 30
ffmpeg -y -i renders/<slug>-raw.mp4 -c:v copy -af loudnorm=I=-15:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k -movflags +faststart renders/<slug>.mp4
```

**Check the final file:**

```bash
.venv/bin/python "$SKILL"/scripts/verify.py <slug>
```

| Problem | How it is checked |
|---|---|
| Sync drift | Speech in the MP4 against the timeline, scene by scene. Also look at frames just before and after 5 cues spread through the video |
| Black or blank frames | Any 1.5 s stretch fails; pictures frozen 6 s or more are listed |
| Clipping | Peak above -0.3 dB fails |
| Wrong duration | Against the timeline. Compare with the agreed length yourself |
| Cut-off text | Not automatic. Run `npx hyperframes check`, then look at the contact sheet and at a frame from every text moment |

Loud music can lower the speech match; if so, listen for whether it also hides the voice. Fix problems, render again and check again. Say it is finished only if the MP4 exists, the check passes and you have looked at the frames.

**Deliver:** the MP4, 3 titles, a description with sources and required credits, chapters (from scene starts, first at 0:00, at least 3, each 10 s or longer), and 2 thumbnail concepts. Titles must be true to the video. Report the render time, what passed, what you fixed and what you couldn't judge, such as how the voice and music sound.

Cloud machines are temporary, so remind the user to download the video. Keep renders out of git, because they get large. If the project's repository is public, warn them before unreleased scripts are pushed.

**Stop: final approval.**
