"""Voice every scene of a documentary and write its timeline.
Usage (project root): narrate.py <slug> [--voice af_heart] [--gap 0.4] [--no-check]"""
import argparse, difflib, hashlib, json, pathlib, re, sys, warnings
warnings.filterwarnings("ignore")

def norm(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("'", "").replace("\u2019", ""))

def diffs(a, b):
    a, b = norm(a), norm(b)
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    return [(" ".join(a[i:j]), " ".join(b[k:l])) for t, i, j, k, l in ops
            if t != "equal" and "".join(a[i:j]) != "".join(b[k:l])]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug"); ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--gap", type=float, default=0.4, help="seconds of quiet after each scene")
    ap.add_argument("--no-check", action="store_true", help="skip the Whisper check")
    o = ap.parse_args()
    files = sorted(pathlib.Path("scripts", o.slug).glob("*.txt"))
    if not files: sys.exit(f"No scene files in scripts/{o.slug}/ (expected 01-name.txt, ...)")
    out = pathlib.Path("audio", o.slug); out.mkdir(parents=True, exist_ok=True)
    pipe = whisper = None; scenes = []; start = 0.0; flagged = 0
    for f in files:
        text = f.read_text(encoding="utf-8").strip()
        if not text: sys.exit(f"{f} is empty")
        wav, meta = out / f"{f.stem}.wav", out / f"{f.stem}.json"
        key = hashlib.sha256(f"{o.voice}\n{text}".encode()).hexdigest()
        d = json.loads(meta.read_text()) if meta.exists() and wav.exists() else {}
        fresh = d.get("key") != key
        if fresh:
            import numpy as np, soundfile as sf
            if pipe is None:
                from kokoro import KPipeline
                pipe = KPipeline(lang_code=o.voice[0], repo_id="hexgrad/Kokoro-82M")
            chunks, words, off = [], [], 0.0
            for r in pipe(text, voice=o.voice):
                words += [{"word": t.text, "start": round(off + float(t.start_ts), 3)} for t in r.tokens or []
                          if t.start_ts is not None and any(c.isalnum() for c in t.text)]
                a = r.audio.numpy(); chunks.append(a); off += len(a) / 24000
            sf.write(wav, np.concatenate(chunks), 24000)
            d = {"key": key, "seconds": round(off, 3), "words": words}
        if not o.no_check and "heard" not in d:
            if whisper is None:
                from faster_whisper import WhisperModel
                whisper = WhisperModel("base.en", device="cpu", compute_type="int8")
            d["heard"] = " ".join(s.text.strip() for s in whisper.transcribe(str(wav))[0])
        meta.write_text(json.dumps(d, indent=1))
        dur = round(d["seconds"] + o.gap, 3)
        scenes.append({"id": f.stem, "start": round(start, 3), "duration": dur, "audio": str(wav),
                       "audio_seconds": d["seconds"], "text": text, "words": d["words"]})
        print(f"{f.stem}: start {start:.2f}s, {dur:.2f}s, {len(d['words'])} words{'' if fresh else ' (unchanged)'}")
        for a, b in diffs(text, d.get("heard", text)):
            flagged += 1; print(f"  CHECK script '{a or '-'}' heard '{b or '-'}'")
        start += dur
    n = sum(len(norm(s["text"])) for s in scenes)
    (out / "timeline.json").write_text(json.dumps({"slug": o.slug, "voice": o.voice, "total": round(start, 3), "scenes": scenes}, indent=1))
    print(f"TOTAL {start:.1f}s, {n} words, {n / start * 60:.0f} words/min, {flagged} to check -> {out}/timeline.json")

if __name__ == "__main__":
    main()
