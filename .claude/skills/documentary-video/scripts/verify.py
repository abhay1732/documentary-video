"""Check a finished documentary MP4 against its timeline.
Usage (project root): verify.py <slug> [file.mp4]. Exits 1 if anything fails."""
import json, pathlib, re, subprocess, sys, warnings
warnings.filterwarnings("ignore")
from narrate import diffs, norm

if len(sys.argv) < 2: sys.exit(__doc__)
slug = sys.argv[1]; mp4 = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else f"renders/{slug}.mp4")
tl = json.loads(pathlib.Path("audio", slug, "timeline.json").read_text())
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
r = ff("-i", str(mp4), "-vn", "-af", "volumedetect,silencedetect=n=-50dB:d=2", "-f", "null", "-").stderr
peak = float(re.search(r"max_volume: (\S+)", r)[1])
report(-20 < peak <= 0, f"peak sound level {peak} dB")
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
report(not all(blank), "picture is not entirely blank")

from faster_whisper import WhisperModel
heard = " ".join(s.text.strip() for s in WhisperModel("base.en", device="cpu", compute_type="int8").transcribe(str(mp4))[0])
script = " ".join(s["text"] for s in tl["scenes"]); d = diffs(script, heard)
wrong = min(1, sum(max(len(norm(a)), len(norm(b))) for a, b in d) / max(1, len(norm(script))))
report(wrong < 0.15, f"speech matches the script ({100 * (1 - wrong):.0f}%)")
for a, b in d: print(f"  CHECK script '{a or '-'}' heard '{b or '-'}'")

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
