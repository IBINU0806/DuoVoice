# config.py
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent
MODELS_DIR = PROJECT_ROOT / "models"
CACHE_DIR = PROJECT_ROOT / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ── HuggingFace model IDs ────────────────────────────────────────────────────
# ASR engine: "whisper" or "moonshine"
ASR_ENGINE = "moonshine"
HF_ASR_MODEL_ID = "moonshine-ai/moonshine-tiny-vi"  # Vietnamese Moonshine (tiny, 27M params per system design)
HF_NMT_MODEL_ID = "facebook/nllb-200-distilled-600M"

# ── Audio Config ─────────────────────────────────────────────────────────────
SAMPLE_RATE = 16000
CHUNK_DURATION_MS = 30           # 30ms chunks (480 samples at 16kHz)
VAD_AGGRESSIVENESS = 2

# ── Buffer Overflow Protection ───────────────────────────────────────────────
MAX_AUDIO_QUEUE_SIZE = 256        # Max pending audio chunks in pipeline queue (7.68s at 30ms)
MAX_ASR_BUFFER_SECONDS = 10.0     # Max ASR buffer duration before trimming oldest
MAX_ASR_BUFFER_SAMPLES = int(SAMPLE_RATE * MAX_ASR_BUFFER_SECONDS)  # 160000 samples

# ── Anti-Hallucination Filter ────────────────────────────────────────────────
AH_MIN_TEXT_LENGTH = 4            # Minimum characters for valid ASR output (increased from 2)
AH_MAX_REPETITION_RATIO = 0.45    # Max ratio of most frequent char (catches "a a a a")
AH_MIN_ALPHA_RATIO = 0.3          # Min ratio of alphabetic chars (catches "???? 123")
AH_MAX_REPEATED_PHRASE_LENGTH = 4 # Max length of consecutively repeated chars
AH_DEDUP_WINDOW = 5               # Remember last N transcriptions to suppress dupes

# ── Common hallucinated phrases from silence ────────────────────────────────
# Moonshine-tiny on CPU often outputs short English words from silence.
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
    "đi", "đi",  # common Vietnamese noise artifact
})

# ── Performance Targets ──────────────────────────────────────────────────────
TARGET_REPEAT_LATENCY_MS = 100
TARGET_FIRST_TRANSLATION_MS = 500
FALLBACK_SPEECH_RATE = 180

# ── Model Paths (for model_manager.py ONNX/QNN runtime) ──────────────────────
ASR_MODEL_PATH = MODELS_DIR / "asr" / "moonshine_tiny_int8.onnx"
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

# Legacy alias — used by language_manager.py
DEFAULT_LANGUAGE_PAIRS = [("vi", "zh"), ("vi", "en"), ("en", "zh")]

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
