#!/usr/bin/env bash
# Prepare the current folder as a documentary project. Safe to rerun.
# Installs only into this folder (.venv, node_modules); reports missing system tools.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
missing=()
for t in ffmpeg ffprobe espeak-ng node npm; do command -v "$t" >/dev/null || missing+=("$t"); done
py=""
for p in python3.12 python3.11 python3.10 python3; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,12))'; then py=$p; break; fi
done
[ -n "$py" ] || missing+=("Python 3.12 (Kokoro does not support 3.13+)")
if command -v node >/dev/null; then
  node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=19)?0:1)' || missing+=("Node.js 22.19+")
fi
if [ ${#missing[@]} -gt 0 ]; then printf 'MISSING: %s\n' "${missing[@]}"; exit 1; fi
mkdir -p research scripts audio visuals renders
[ -x .venv/bin/python ] || "$py" -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r "$here/requirements.txt" --extra-index-url https://download.pytorch.org/whl/cpu
[ -f package.json ] || echo '{"private":true}' > package.json
npm install --silent --save-exact hyperframes@0.10.63 gsap@3.15.0
.venv/bin/python -W ignore -c 'import kokoro, faster_whisper, soundfile, en_core_web_sm'
npx --no-install hyperframes --version
echo "READY"
