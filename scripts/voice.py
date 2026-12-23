"""Kokoro voiceover: voice.py <text file> <out.wav> [voice]
Also writes <out>.kokoro.json: Kokoro's own word start times."""
import sys, time, json, os, numpy as np, soundfile as sf
from kokoro import KPipeline
src, out = sys.argv[1:3]; voice = sys.argv[3] if len(sys.argv) > 3 else "af_heart"
t = time.time(); p = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M"); load = time.time() - t
t = time.time(); chunks, words, off = [], [], 0.0
for r in p(open(src).read().strip(), voice=voice):
    words += [{"word": k.text, "start": round(off + float(k.start_ts), 3)} for k in r.tokens or []
              if k.start_ts is not None and any(c.isalnum() for c in k.text)]
    a = r.audio.numpy(); chunks.append(a); off += len(a) / 24000
a = np.concatenate(chunks); sf.write(out, a, 24000)
json.dump(words, open(os.path.splitext(out)[0] + ".kokoro.json", "w"), indent=1)
print(f"audio {len(a)/24000:.2f}s | {len(words)} words | load {load:.1f}s | synth {time.time()-t:.1f}s")
