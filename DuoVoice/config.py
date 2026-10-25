# config.py
import sys
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
CACHE_DIR = PROJECT_ROOT / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ── HuggingFace model IDs ────────────────────────────────────────────────────
# ASR engine. Only "whisper" (PhoWhisper) is supported now; Moonshine removed.
ASR_ENGINE = "whisper"
HF_ASR_MODEL_ID = "vinai/PhoWhisper-small"  # Vietnamese Whisper-small (VinAI, 244M params, ~970MB fp32)
HF_NMT_MODEL_ID = "facebook/nllb-200-distilled-600M"

# ── Audio Config ─────────────────────────────────────────────────────────────
SAMPLE_RATE = 16000
CHUNK_DURATION_MS = 30           # 30ms chunks (480 samples at 16kHz)
VAD_AGGRESSIVENESS = 2

# ── Buffer Overflow Protection ───────────────────────────────────────────────
MAX_AUDIO_QUEUE_SIZE = 1024       # Max pending audio chunks in pipeline queue (~30s at 30ms)
MAX_ASR_BUFFER_SECONDS = 30.0     # Max ASR buffer before trimming (30s = Whisper's native window)
MAX_ASR_BUFFER_SAMPLES = int(SAMPLE_RATE * MAX_ASR_BUFFER_SECONDS)  # 480000 samples

# ── End-of-utterance (endpoint) detection ────────────────────────────────────
# PhoWhisper-small runs at ~1x real-time on CPU, so it can't be re-run on a
# fixed interval without cutting the speaker off mid-sentence. Instead we detect
# speech vs silence per short frame, then transcribe the WHOLE utterance once it
# is followed by a silence gap. This yields cleaner Vietnamese + no interruption.
ASR_VAD_RMS_THRESHOLD = 0.0005   # Lowered threshold: sensitive to normal speaking voices
ASR_SPEECH_FRAME_MS = 120       # RMS window length for per-frame voice activity
ASR_ENDPOINT_SILENCE_MS = 800   # trailing silence that marks end of utterance (800ms prevents cutting off speech)
ASR_MIN_SPEECH_SECONDS = 0.35   # drop utterances shorter than this (clicks/noise)

# ── Anti-Hallucination Filter ────────────────────────────────────────────────
AH_MIN_TEXT_LENGTH = 2            # Minimum characters for valid ASR output (supports Chinese 2-char words: 你好, 谢谢)
AH_MAX_REPETITION_RATIO = 0.45    # Max ratio of most frequent char (catches "a a a a")
AH_MIN_ALPHA_RATIO = 0.3          # Min ratio of alphabetic/alphanumeric chars (catches "???? 123")
AH_MAX_REPEATED_PHRASE_LENGTH = 4 # Max length of consecutively repeated chars
AH_DEDUP_WINDOW = 5               # Remember last N transcriptions to suppress dupes
AH_MAX_WORD_REPETITION_RATIO = 0.4  # Reject if one word is >40% of tokens (catches "Xin chào Xin chào …")
AH_MIN_WORDS_FOR_REP_CHECK = 5      # Only run word-repetition check when >= this many words

# ── Common hallucinated phrases from silence ────────────────────────────────
# Small on-device ASR models on CPU often emit short words from silence.
# Blacklist them so they never reach the NMT stage.
AH_BLACKLIST = frozenset({
    "you", "You", "YOU",
    "the", "The", "THE",
    "a", "A", "I", "i",
    "ok", "OK", "Ok",
    "hi", "Hi", "HI",
    "oh", "Oh", "OH",
    "um", "Um", "UM",
    "uh", "Uh", "UH",
    "no", "No", "NO",
})

# ── Performance Targets ──────────────────────────────────────────────────────
TARGET_REPEAT_LATENCY_MS = 100
TARGET_FIRST_TRANSLATION_MS = 500
FALLBACK_SPEECH_RATE = 180

# ── ASR / NMT Inference Tuning ───────────────────────────────────────────────
# Compute device. "auto" => CUDA when available, else CPU.
# This machine is CPU-only (torch 2.11.0+cpu), so everything runs on CPU.
TORCH_DEVICE = "auto"

# PhoWhisper-small generation (consumed by asr/whisper.py).
# Accuracy-first (no longer CPU-optimized): beam search + a high token ceiling so
# long utterances are never truncated mid-sentence.
ASR_NUM_BEAMS = 1              # greedy search for fast CPU / Edge execution (< 1s)
ASR_MAX_NEW_TOKENS = 64        # 64 tokens = ~40 words (ample for factory commands), prevents slow CPU decode
TORCH_NUM_THREADS = 8          # multi-threaded CPU acceleration (optimized for modern multi-core CPUs)
 
# Streaming segmentation (consumed by StreamingASR in asr/phowhisper.py).
# Endpoint detection (see above) replaces the old fixed-interval trigger: the
# stream buffers audio until the speaker finishes (trailing silence), then
# transcribes once. Hard cap = MAX_ASR_BUFFER_SECONDS (10s) — if someone talks
# non-stop that long without pausing, the buffer flushes to bound latency.

# NLLB (NMT) generation (consumed by nmt/nllb.py).
NMT_MAX_NEW_TOKENS = 64        # fast token generation on CPU
NMT_NUM_BEAMS = 1              # greedy — translation is not the accuracy bottleneck

# ── Model Paths (for model_manager.py ONNX/QNN edge runtime) ────────────────
# NOTE: these are the *ONNX quantization* targets for mobile/edge deployment.
# The PC path (this demo) uses HuggingFace transformers + HF_*_MODEL_ID directly,
# so these .onnx paths are currently UNUSED at runtime.
ASR_MODEL_PATH = MODELS_DIR / "asr" / "phowhisper_small_int8.onnx"
NMT_MODEL_PATH = MODELS_DIR / "nmt" / "nllb_quantized.onnx"
TTS_MODEL_PATH = MODELS_DIR / "tts" / "cosyvoice_int8.onnx"
VAD_MODEL_PATH = MODELS_DIR / "vad" / "silero_vad.onnx"
DFN_MODEL_PATH = MODELS_DIR / "audio" / "deepfilternet2.onnx"

# ── Runtime Backends ─────────────────────────────────────────────────────────
from dataclasses import dataclass as _dc

@_dc(frozen=True)
class _Runtime:
    name: str
    providers: tuple

ONNX_RUNTIME = _Runtime("ONNX", ("CPUExecutionProvider",))
QNN_RUNTIME  = _Runtime("QNN",  ("QNNExecutionProvider", "CPUExecutionProvider"))

# ── Cache ────────────────────────────────────────────────────────────────────
CACHE_MAX_ENTRIES = 10_000
CACHE_TTL_SECONDS = 3600 * 24
CACHE_DB_PATH = CACHE_DIR / "phrase_cache.db"

# ── Language codes ───────────────────────────────────────────────────────────
FLORES_CODES: Dict[str, str] = {
    "en": "eng_Latn",
    "vi": "vie_Latn",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "zh": "zho_Hans",
    "fr": "fra_Latn",
    "de": "deu_Latn",
    "es": "spa_Latn",
}

# Supported language pairs aligned with BTC Phase 3 datasets
DEFAULT_LANGUAGE_PAIRS = [
    ("vi", "zh"), ("zh", "vi"),
    ("vi", "en"), ("en", "vi"),
    ("vi", "ko"), ("ko", "vi"),
    ("en", "zh")
]

@dataclass
class AudioConfig:
    sample_rate: int = SAMPLE_RATE
    chunk_duration_ms: int = CHUNK_DURATION_MS

@dataclass
class FallbackConfig:
    min_snr_db: float = 0.0

@dataclass
class PipelineConfig:
    active_lang_pair: Tuple[str, str] = ("vi", "zh")
    preload_on_start: bool = True
    use_qnn: bool = False
    mic_device: int | None = None          # None=system default; set to device index to override
    enable_vad: bool = False             # OFF by default: Silero ONNX model needed (energy fallback unreliable)
    enable_deepfilternet: bool = False   # OFF by default: DeepFilterNet2 ONNX model needed
    cache_enabled: bool = True
    target_platform: str = "PC Demo (Windows)"

    audio: AudioConfig = field(default_factory=AudioConfig)
    fallback: FallbackConfig = field(default_factory=FallbackConfig)

    # Derived
    src_lang: str = field(init=False)
    tgt_lang: str = field(init=False)

    def __post_init__(self):
        self.src_lang, self.tgt_lang = self.active_lang_pair

cfg = PipelineConfig()
