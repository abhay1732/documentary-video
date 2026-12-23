"""Check a finished documentary MP4 against its timeline.
Usage (project root): verify.py <slug> [file.mp4]. Exits 1 if anything fails."""
import json, pathlib, re, statistics, subprocess, sys, warnings
warnings.filterwarnings("ignore")
from narrate import diffs, listen, load_whisper, match, norm

if len(sys.argv) < 2: sys.exit(__doc__)
slug = sys.argv[1]; mp4 = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else f"renders/{slug}.mp4")
tl = json.loads(pathlib.Path("audio", slug, "timeline.json").read_text(encoding="utf-8"))
if not mp4.exists(): sys.exit(f"FAIL {mp4} does not exist")
bad = 0
def report(ok, msg):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", msg)
def ff(*a):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *a], capture_output=True, text=True)

p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)], capture_output=True, text=True).stdout or "{}")
st = {s["codec_type"]: s for s in p.get("streams", [])}
report("video" in st and "audio" in st, f"has picture and sound ({', '.join(st) or 'unreadable'})")
if bad: sys.exit(1)
v = st["video"]; dur = float(p["format"]["duration"])
print(f"     {v['width']}x{v['height']}, {v['r_frame_rate']} fps, {dur:.2f}s, {mp4.stat().st_size / 1e6:.1f} MB")
report(abs(dur - tl["total"]) < 0.2, f"length {dur:.2f}s, timeline {tl['total']:.2f}s")
r = ff("-v", "error", "-i", str(mp4), "-f", "null", "-")
report(r.returncode == 0 and not r.stderr.strip(), "decodes from start to end " + r.stderr.strip()[:200])
r = ff("-i", str(mp4), "-vn", "-af", "volumedetect,silencedetect=n=-50dB:d=2,ebur128", "-f", "null", "-").stderr
peak = float(re.search(r"max_volume: (\S+)", r)[1])
report(-20 < peak < -0.3, f"peak sound level {peak} dB (louder than -0.3 risks clipping, quieter than -20 is too soft)")
print(f"     loudness {re.findall(r'I: +(\S+) LUFS', r)[-1]} LUFS (YouTube turns down anything above about -14)")
for m in re.finditer(r"silence_end: (\S+) \| silence_duration: (\S+)", r):
    print(f"LOOK silent for {float(m[2]):.1f}s up to {float(m[1]):.1f}s: intended?")

# Nearly uniform frames, whatever the background colour: 2 per second, small and grey.
W, H = 160, 90
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps=2,scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
blank = [max(f) - min(f) < 12 for f in (raw[i:i + W * H] for i in range(0, len(raw) - W * H + 1, W * H))]
i = 0
while i < len(blank):
    j = i
    while j < len(blank) and blank[j]: j += 1
    if j - i >= 3: report(False, f"blank picture from about {i / 2:.1f}s to {j / 2:.1f}s")
    i = max(j, i + 1)
r = ff("-i", str(mp4), "-an", "-vf", "fps=5,scale=320:-2,freezedetect=n=0.0005:d=6", "-f", "null", "-").stderr
for m in re.finditer(r"freeze_start: (\S+)", r):
    print(f"LOOK picture does not change for 6s or more from {float(m[1]):.1f}s")
report(not all(blank), "picture is not entirely blank")

lang = tl.get("lang", "en"); heard = listen(load_whisper(lang), mp4, lang)
# Whisper's own mistakes cancel out by comparing with what it heard in the clean voice files.
want = [(w, s["start"] + t, s["id"]) for s in tl["scenes"] for w, t in s["heard"]]
expected = " ".join(w for w, _, _ in want); spoken = " ".join(w for w, _ in heard); d = diffs(expected, spoken)
wrong = min(1, sum(max(len(norm(a)), len(norm(b))) for a, b in d) / max(1, len(norm(expected))))
report(wrong < 0.15, f"speech matches the voice files ({100 * (1 - wrong):.0f}%)")
for a, b in d[:20]: print(f"  CHECK voice file '{a or '-'}' in video '{b or '-'}'")
off = {}
for i, k in match([w for w, _, _ in want], [w for w, _ in heard]): off.setdefault(want[i][2], []).append(heard[k][1] - want[i][1])
off = {k: statistics.median(v) for k, v in off.items()}; worst = max(off, key=lambda k: abs(off[k]), default=None)
report(bool(off) and abs(off[worst]) <= 0.15, f"voice in sync with the timeline (worst scene {worst}: {off[worst]:+.2f}s)" if off else "sync could not be measured")

# One frame per scene, late enough for its reveals to be on screen.
sc = tl["scenes"]; cols = min(4, len(sc)); rows = -(-len(sc) // cols); sheet = mp4.with_name(f"{mp4.stem}-sheet.png")
args, lab = [], ""
for n, s in enumerate(sc):
    args += ["-ss", f"{s['start'] + s['audio_seconds'] * 0.9:.2f}", "-i", str(mp4)]
    lab += f"[{n}:v]trim=end_frame=1,setpts={n}/TB/30,scale=480:-2,setsar=1[f{n}];"
lab += "".join(f"[f{n}]" for n in range(len(sc))) + f"concat=n={len(sc)}:v=1:a=0,tile={cols}x{rows}[o]"
r = ff("-v", "error", "-y", *args, "-filter_complex", lab, "-map", "[o]", "-frames:v", "1", str(sheet))
report(r.returncode == 0 and sheet.exists(), f"contact sheet {sheet} {r.stderr.strip()[:200]}")
print("RESULT", "FAILED" if bad else "PASSED (now look at the contact sheet)"); sys.exit(bool(bad))
