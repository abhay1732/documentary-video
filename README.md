# documentary-video

Folders: `research`, `scripts`, `audio`, `visuals`, `renders`.

## Setup (Ubuntu, Node.js 22.19+, Python 3.12, FFmpeg)

Kokoro does not support Python 3.13. The lock file pins PyTorch 2.9.1 and PyAV 15.1.0 because newer versions broke Kokoro and faster-whisper.

```bash
sudo apt-get install -y espeak-ng ffmpeg
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt --extra-index-url https://download.pytorch.org/whl/cpu
npm ci
```

## Voice to video

```bash
.venv/bin/python scripts/voice.py scripts/test.txt audio/test.wav
.venv/bin/python scripts/words.py audio/test.wav audio/test.words.json
cp audio/test.wav visuals/test/assets/voice.wav
npx hyperframes check visuals/test
npx hyperframes render visuals/test -o renders/test.mp4 --fps 30
```

`voice.py` also saves Kokoro's own word times (`audio/test.kokoro.json`). Prefer those for sync; Whisper started the first sentence up to 0.28 s early.

Finished renders are not stored in git, except the test. Back them up elsewhere.
