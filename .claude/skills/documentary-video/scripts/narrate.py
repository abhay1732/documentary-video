"""Voice every scene of a documentary and write its timeline.
Usage (project root): narrate.py <slug> [--voice af_heart] [--gap 0.4]
English voices start with a or b, Hindi with h (hf_alpha, hf_beta, hm_omega, hm_psi)."""
import argparse, difflib, hashlib, json, pathlib, sys, unicodedata, warnings
warnings.filterwarnings("ignore")
LANG = {"a": "en", "b": "en", "h": "hi", "e": "es", "f": "fr", "i": "it", "p": "pt"}

def norm(s):
    """Lower-case words. Keeps combining marks, so Hindi vowel signs survive."""
    s = unicodedata.normalize("NFC", s).lower().replace("'", "").replace("\u2019", "")
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in s).split()

def diffs(a, b):
    a, b = norm(a), norm(b)
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    return [(" ".join(a[i:j]), " ".join(b[k:l])) for t, i, j, k, l in ops
            if t != "equal" and "".join(a[i:j]) != "".join(b[k:l])]

def load_whisper(lang):
    from faster_whisper import WhisperModel
    return WhisperModel("base.en" if lang == "en" else "small", device="cpu", compute_type="int8")

def listen(model, path, lang):
    segs, _ = model.transcribe(str(path), language=lang, word_timestamps=True)
    return [[w.word.strip(), round(float(w.start), 3)] for s in segs for w in s.words]

def match(a, b):
    """Pairs of indexes where word lists a and b agree."""
    j = lambda x: "".join(norm(x))
    m = difflib.SequenceMatcher(None, [j(x) for x in a], [j(x) for x in b], autojunk=False)
    return [(i + n, k + n) for i, k, size in m.get_matching_blocks() for n in range(size)]

def align(text, heard, seconds, onset):
    """Times for script words when Kokoro gives none: Whisper's where the words pair up, else spread between."""
    words = [w for w in text.split() if norm(w)]
    j = lambda x: "".join(norm(x))
    t = {}
    for op, a, b, c, d in difflib.SequenceMatcher(None, [j(w) for w in words], [j(h[0]) for h in heard], autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and b - a == d - c):  # same count: misspelt, not misplaced
            t.update({a + n: max(onset, heard[c + n][1]) for n in range(b - a)})
    if words: t[0] = round(onset, 3)  # Whisper tends to start the first word too early
    known = [(-1, onset)] + sorted(t.items()) + [(len(words), seconds)]
    out = []
    for i, w in enumerate(words):
        if i in t: out.append({"word": w, "start": t[i]}); continue
        lo = max(p for p in known if p[0] < i); hi = min(p for p in known if p[0] > i)
        out.append({"word": w, "start": round(lo[1] + (hi[1] - lo[1]) * (i - lo[0]) / (hi[0] - lo[0]), 3), "estimated": True})
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug"); ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--gap", type=float, default=0.4, help="seconds of quiet after each scene")
    o = ap.parse_args(); lang = LANG.get(o.voice[0]) or sys.exit(f"Unsupported voice {o.voice}")
    files = sorted(pathlib.Path("scripts", o.slug).glob("*.txt"))
    if not files: sys.exit(f"No scene files in scripts/{o.slug}/ (expected 01-name.txt, ...)")
    out = pathlib.Path("audio", o.slug); out.mkdir(parents=True, exist_ok=True)
    pipe = whisper = None; scenes = []; start = 0.0; flagged = guessed = 0
    for f in files:
        text = f.read_text(encoding="utf-8").strip()
        if not text: sys.exit(f"{f} is empty")
        wav, meta = out / f"{f.stem}.wav", out / f"{f.stem}.json"
        key = hashlib.sha256(f"v3\n{o.voice}\n{text}".encode()).hexdigest()
        d = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() and wav.exists() else {}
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
            audio = np.concatenate(chunks); sf.write(wav, audio, 24000)
            onset = float(np.argmax(np.abs(audio) > 0.01)) / 24000
            whisper = whisper or load_whisper(lang)
            heard = listen(whisper, wav, lang)
            d = {"key": key, "seconds": round(off, 3), "words": words or align(text, heard, off, onset), "heard": heard}
            meta.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        dur = round(d["seconds"] + o.gap, 3)
        scenes.append({"id": f.stem, "start": round(start, 3), "duration": dur, "audio": str(wav),
                       "audio_seconds": d["seconds"], "text": text, "words": d["words"], "heard": d["heard"]})
        print(f"{f.stem}: start {start:.2f}s, {dur:.2f}s, {len(d['words'])} words{'' if fresh else ' (unchanged)'}")
        for a, b in diffs(text, " ".join(h[0] for h in d["heard"])):
            flagged += 1; print(f"  CHECK script '{a or '-'}' heard '{b or '-'}'")
        guessed += sum("estimated" in w for w in d["words"])
        start += dur
    n = sum(len(norm(s["text"])) for s in scenes)
    (out / "timeline.json").write_text(json.dumps({"slug": o.slug, "voice": o.voice, "lang": lang, "total": round(start, 3), "scenes": scenes}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"TOTAL {start:.1f}s ({int(start // 60)}:{int(start % 60):02d}), {n} words, {n / start * 60:.0f} words/min, {flagged} to check -> {out}/timeline.json")
    if guessed: print(f"NOTE {guessed} of {n} word times are estimates (marked in timeline.json): check those cues against the audio")

if __name__ == "__main__":
    main()
