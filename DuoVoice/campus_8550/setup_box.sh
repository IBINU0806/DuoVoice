#!/usr/bin/env bash
set -euo pipefail
if [[ "$(uname -s)" != Linux || "$(uname -m)" != aarch64 ]]; then
    echo 'This setup requires Linux ARM64 (aarch64).' >&2
    exit 1
fi
PACK="$(cd -- "$(dirname -- "$0")" && pwd)"
PYTHON="${1:-python3}"
if [[ -x "$PACK/.venv/bin/python" ]]; then PYTHON="$PACK/.venv/bin/python"; fi
PROFILE="$($PYTHON -c 'import sys; print("cp%d%d" % sys.version_info[:2])')"
if [[ "$PROFILE" != cp310 && "$PROFILE" != cp312 ]]; then
    echo 'Prepared wheels support Python 3.10 or 3.12. Use an existing matching interpreter; do not replace system Python.' >&2
    exit 1
fi
WHEELS="$PACK/dependencies/$PROFILE"
test -f "$WHEELS/requirements.lock.txt"
"$PYTHON" "$PACK/source/DuoVoice/campus_8550/campus.py" verify --pack "$PACK"
mkdir -p "$PACK/.native"
for package in "$PACK"/bootstrap/debs/*.deb; do
    [[ -f "$package" ]] || continue
    dpkg-deb -x "$package" "$PACK/.native"
done
export LD_LIBRARY_PATH="$PACK/.native/usr/lib/aarch64-linux-gnu:${LD_LIBRARY_PATH:-}"
export DUOVOICE_PORTAUDIO_LIBRARY="$PACK/.native/usr/lib/aarch64-linux-gnu/libportaudio.so.2"
if [[ ! -f /usr/share/alsa/alsa.conf ]]; then
    export ALSA_CONFIG_PATH="$PACK/.native/usr/share/alsa/alsa.conf"
    export ALSA_CONFIG_DIR="$PACK/.native/usr/share/alsa"
fi
export PYTHONPATH="$PACK/bootstrap:$PACK/source/DuoVoice:${PYTHONPATH:-}"
if ldd "$DUOVOICE_PORTAUDIO_LIBRARY" | grep 'not found'; then
    echo 'Private PortAudio dependency missing; keep this output for campus technical support.' >&2
    exit 1
fi
if [[ ! -x "$PACK/.venv/bin/python" ]]; then
    "$PYTHON" "$PACK/bootstrap/virtualenv.pyz" --no-download --no-periodic-update --app-data "$PACK/.native/virtualenv-cache" "$PACK/.venv"
fi
"$PACK/.venv/bin/python" -m pip install --no-index --find-links "$WHEELS" --require-hashes -r "$WHEELS/requirements.lock.txt"
"$PACK/.venv/bin/python" -m pip check
"$PACK/.venv/bin/python" -c 'import torch, torchaudio, transformers, ctranslate2, onnxruntime, piper, scipy, soundfile, sounddevice; print("ARM64 imports OK; CPU inference still needs smoke test")'
echo "Environment installed. Run campus.py probe, component CPU and pipeline CPU next."
