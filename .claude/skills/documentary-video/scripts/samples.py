"""Voice samples of about 20 seconds from the start of the script.
Usage (project root): samples.py <slug> <voice> <voice> <voice>"""
import pathlib, re, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, soundfile as sf
from kokoro import KPipeline

if len(sys.argv) < 3: sys.exit(__doc__)
slug, voices = sys.argv[1], sys.argv[2:]
text = " ".join(f.read_text(encoding="utf-8").strip() for f in sorted(pathlib.Path("scripts", slug).glob("*.txt")))
if not text: sys.exit(f"No scene files in scripts/{slug}/")
sentences = re.split(r"(?<=[.!?\u0964])\s+", text)
out = pathlib.Path("audio", slug, "samples"); out.mkdir(parents=True, exist_ok=True); pipes = {}
for v in voices:
    p = pipes.setdefault(v[0], None) or KPipeline(lang_code=v[0], repo_id="hexgrad/Kokoro-82M"); pipes[v[0]] = p
    parts, n = [], 0
    for s in sentences:
        for r in p(s, voice=v): parts.append(r.audio.numpy()); n += len(parts[-1])
        if n >= 18 * 24000: break
    sf.write(out / f"{v}.wav", np.concatenate(parts), 24000); print(f"{out}/{v}.wav {n / 24000:.1f}s")
