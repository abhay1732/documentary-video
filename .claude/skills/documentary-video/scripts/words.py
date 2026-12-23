"""Word timings: words.py <in.wav> <out.json> [model]"""
import sys, time, json
from faster_whisper import WhisperModel
src, out = sys.argv[1:3]
t = time.time(); m = WhisperModel(sys.argv[3] if len(sys.argv) > 3 else "base.en", device="cpu", compute_type="int8"); load = time.time() - t
t = time.time(); segs, _ = m.transcribe(src, word_timestamps=True)
w = [{"word": x.word.strip(), "start": round(float(x.start), 3), "end": round(float(x.end), 3)} for s in segs for x in s.words]
json.dump(w, open(out, "w"), indent=1)
print(f"{len(w)} words | load {load:.1f}s | align {time.time()-t:.1f}s"); print(" ".join(f"{x['word']}@{x['start']}" for x in w))
