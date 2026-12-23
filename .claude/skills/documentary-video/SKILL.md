---
name: documentary-video
description: Make a narrated documentary or explainer video, from a topic or a finished script to a checked MP4, with sourced research, Kokoro voiceover, word-synced HyperFrames animation and a verified render. Use it whenever the user asks for a documentary, a narrated video, a history, science or biography video, or "a video about X", and when they want to continue, re-voice, re-time, re-render or check one already here, even if they don't say "documentary".
---

# Documentary video

Topic or script in, checked MP4 out. Pick a short slug (`moon-landing`) and use it everywhere:

| Stage | Files |
|---|---|
| Research | `research/<slug>/sources.md` |
| Script | `scripts/<slug>/01-name.txt`, `02-name.txt`, ... one file per scene, spoken words only |
| Voice and timing | `audio/<slug>/*.wav` and `timeline.json` (generated) |
| Visuals | `visuals/<slug>/` (HyperFrames project) |
| Output | `renders/<slug>.mp4` |

Run commands from the project root. Below, `$SKILL` means this skill's own folder; set it to the real path first.

If `.venv` or `node_modules` is missing (a new project, or a wiped cloud machine), run `bash "$SKILL/scripts/setup.sh"`. Tell the user first: it downloads about 2 GB into the project. If it lists missing system tools, ask before installing them, from official sources. Keep its pinned versions: newer PyTorch and PyAV broke Kokoro and faster-whisper. Setup has been tested on Ubuntu only.

The voice and speech models come from huggingface.co on first use. In a cloud session, that host and download.pytorch.org may need allowing in the network settings.

Resuming? See which files exist and start at the first missing stage.

## 1. Research

Skip this if the user supplied a script, but still flag claims in it that look wrong.

Write each fact you plan to use in `sources.md` with its URL, and mark it confirmed, disputed or unverified. Get key claims from two independent sources, primary where possible. A documentary is presented as true, so leave out what you can't source, and never invent quotes, dates, figures or footage.

For YouTube, use yt-dlp for public metadata and captions only (`--skip-download`). If YouTube asks to confirm you're not a bot, which is usual on cloud machines, say so and use other sources; don't use cookies to get past it.

Record source and licence for every image, clip and music track. Use public-domain, licensed or user-supplied media.

## 2. Script

Plan about 140 words per minute as a first guess, then trust the measured length from stage 3. One idea per scene, short sentences, concrete openings. Write for the ear: spell out unusual abbreviations and symbols.

**Stop and show the user the script and total word count.** Wait for approval, because every later stage is built on it. Skip the stop only if they supplied the script or asked for no stops.

## 3. Voice and timing

```bash
.venv/bin/python "$SKILL"/scripts/narrate.py <slug> [--voice af_heart] [--gap 0.4]
```

It voices each scene, skips scenes whose text and voice are unchanged, checks the speech with Whisper, and writes `timeline.json`: every scene's `start` and `duration`, and every word's `start` within its scene.

- **Use the word times in `timeline.json` for all sync.** They come from Kokoro and match the audio. Whisper started one opening sentence 0.28 s early, so here it only checks.
- Read every `CHECK` line. A number written differently ("1969" and "nineteen sixty-nine") is harmless; a wrong word means a mispronounced name. Fix it by respelling the word in the scene file and rerunning.
- If the user supplies a recorded voice, there are no Kokoro times: use `words.py <in.wav> <out.json>` from this skill's scripts and compare the first word of each sentence with the audio.

You can't hear the result. Ask the user to listen to one scene before you build a long video.

## 4. Visuals

Load the `hyperframes` skill for the composition rules, and `references/types/explainer.md` in it for ideas. If it isn't available, ask to install it with `npx skills add heygen-com/hyperframes`. What is specific to this workflow:

- Create the project with `cd visuals && npx hyperframes init <slug> --skip-skills --non-interactive`.
- Copy `node_modules/gsap/dist/gsap.min.js` and the scene WAVs into `visuals/<slug>/assets/`, and load GSAP from there. The default CDN link is blocked in some cloud sessions.
- Make one sub-composition per scene. In `index.html`, mount each at its `start` with its `duration`, and add one `<audio>` with an `id` per scene at the same `start`. Set the root's `data-duration` to the timeline's `total`.
- Inside a scene, time 0 is the scene's start, so word times apply unchanged. Start each reveal on the word that names it.
- Show the thing being described (a map, document, photo, diagram). Repeating the narration as on-screen text is weak.
- HyperFrames collects usage data by default; tell the user, and run `npx hyperframes telemetry disable` if they want it off. Don't send HyperFrames usage notes or read plan-usage data unless the user agrees.

Then check it, and look at the frames yourself:

```bash
npx hyperframes check visuals/<slug>
npx hyperframes snapshot visuals/<slug>
```

Fix every error and weigh each warning. For anything over about a minute, show the user the frames and get their OK before the full render.

## 5. Render

If a headless-shell Chrome exists, use it: a 60-second sample took 61 s instead of 87 s.

```bash
S=$(ls /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell 2>/dev/null | head -1)
[ -n "$S" ] && export PRODUCER_HEADLESS_SHELL_PATH="$S"
time npx hyperframes render visuals/<slug> -o renders/<slug>.mp4 --fps 30
```

For a long video, first time one typical scene with `--start` and `--end`, then estimate from that. Footage and effects are much slower than text. Run long renders in the background, one at a time.

## 6. Verify

```bash
.venv/bin/python "$SKILL"/scripts/verify.py <slug>
```

It checks size, length, full decode, sound level, silent gaps and blank stretches, compares the MP4's speech with the script, and writes one frame per scene to `renders/<slug>-sheet.png`. Open that sheet and look at it: a script can't tell that a map is wrong or text is cut off.

Say the video works only if the MP4 exists, this passes and you have looked at the frames. Report what passed, what failed, the render time and what you couldn't judge, such as how the voice sounds.

Keep renders out of git, because they get large. Cloud machines are temporary. Send the user the MP4 and remind them to keep a copy. Commit or push only when they ask; if the repository is public, say so first.
