#!/usr/bin/env bash
set -euo pipefail
PACK="$(cd -- "$(dirname -- "$0")" && pwd)"
ACTION="${1:-prepare}"
if [[ $# -gt 0 ]]; then shift; fi
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 DUOVOICE_ALLOW_ONLINE_TTS=0
export CUDA_VISIBLE_DEVICES=''
export LD_LIBRARY_PATH="$PACK/.native/usr/lib/aarch64-linux-gnu:${LD_LIBRARY_PATH:-}"
export DUOVOICE_PORTAUDIO_LIBRARY="$PACK/.native/usr/lib/aarch64-linux-gnu/libportaudio.so.2"
if [[ ! -f /usr/share/alsa/alsa.conf ]]; then
    export ALSA_CONFIG_PATH="$PACK/.native/usr/share/alsa/alsa.conf"
    export ALSA_CONFIG_DIR="$PACK/.native/usr/share/alsa"
fi
export PYTHONPATH="$PACK/bootstrap:$PACK/source/DuoVoice:${PYTHONPATH:-}"
cd "$PACK"
if [[ "$ACTION" == prepare ]]; then
    PYTHON=python3
    if command -v python3.12 >/dev/null 2>&1; then PYTHON=python3.12; fi
    bash "$PACK/setup_box.sh" "$PYTHON"
    STAMP="$(date +%Y%m%d_%H%M%S)"
    "$PACK/.venv/bin/python" "$PACK/source/DuoVoice/campus_8550/campus.py" probe --validate-dsp --output "$PACK/results/preflight_$STAMP.json"
    "$PACK/.venv/bin/python" -c 'import sounddevice as sd; print(sd.query_devices())'
    echo 'Prepared. Start an uncut recording, disconnect BOX Ethernet/Wi-Fi, retain USB ADB, then choose Benchmark.'
    exit 0
fi
test -x "$PACK/.venv/bin/python"
if [[ "$ACTION" == components ]]; then
    exec "$PACK/.venv/bin/python" "$PACK/source/DuoVoice/campus_8550/native_benchmark.py" --pack "$PACK" "$@"
fi
if [[ "$ACTION" == benchmark ]]; then
    exec "$PACK/.venv/bin/python" "$PACK/source/DuoVoice/campus_8550/evidence.py" benchmark --pack "$PACK" "$@"
fi
exec "$PACK/.venv/bin/python" "$PACK/source/DuoVoice/campus_8550/evidence.py" "$ACTION" "$@"
