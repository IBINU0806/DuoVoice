# config.py
import os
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
HF_LOCAL_FILES_ONLY = True       # Models are preloaded; never wait for Hub retries during inference.
ASR_BACKEND = "faster-whisper"  # More stable P95 than Transformers in the 10-WAV A/B test.
ASR_CT2_MODEL_PATH = MODELS_DIR / "ct2" / "phowhisper-small-int8"
HF_WHISPER_SMALL_LOCAL_PATH = MODELS_DIR / "hf" / "whisper-small"
HF_NLLB_LOCAL_PATH = MODELS_DIR / "hf" / "nllb-200-distilled-600M"
PIPER_MODELS_DIR = MODELS_DIR / "tts"
ASR_USE_DOMAIN_PROMPT = False

# ── Audio Config ─────────────────────────────────────────────────────────────
SAMPLE_RATE = 16000
CHUNK_DURATION_MS = 30           # 30ms chunks (480 samples at 16kHz)
VAD_AGGRESSIVENESS = 2

# ── Buffer Overflow Protection ───────────────────────────────────────────────
MAX_AUDIO_QUEUE_SIZE = 100        # Bound stale capture backlog to ~3s at 30ms
MAX_ASR_BUFFER_SECONDS = 30.0     # Max ASR buffer before trimming (30s = Whisper's native window)
MAX_ASR_BUFFER_SAMPLES = int(SAMPLE_RATE * MAX_ASR_BUFFER_SECONDS)  # 480000 samples

# ── End-of-utterance (endpoint) detection & Adaptive VAD ─────────────────────
ASR_VAD_ADAPTIVE = True          # Enable continuous dynamic noise-floor calibration
ASR_VAD_BASE_RMS_THRESHOLD = 0.0030  # Sensitive enough for ordinary laptop/headset microphones
ASR_VAD_HYSTERESIS_RATIO = 0.60  # Ratio for speech continuation threshold (prevents cutting soft endings)
ASR_SPEECH_FRAME_MS = 120       # RMS window length for per-frame voice activity
ASR_ENDPOINT_SILENCE_MS = 450   # Lower perceived latency while retaining a natural phrase boundary
ASR_ENDPOINT_PADDING_MS = 120   # Keep a short tail so final consonants are not clipped
ASR_MIN_SPEECH_SECONDS = 0.35   # Reject clicks while accepting short factory commands
ASR_PREROLL_MS = 360            # Preserve initial consonants without excessive leading silence
ASR_ENABLE_INTERIM = False      # CPU interim decoding competes with final decoding
ASR_INTERIM_INTERVAL_SEC = 1.50
ASR_MIN_INTERIM_SPEECH_SEC = 0.65 # Minimum speech before first interim translation pass

# Utterance energy threshold gates (rejects noise floor before Whisper decoding)
ASR_MIN_UTTERANCE_RMS = 0.0025
ASR_MIN_UTTERANCE_PEAK = 0.015

# ── Domain Prompts for Context Conditioning (Biases ASR against homophone confusion) ──
ASR_INITIAL_PROMPT_VI = (
    "Tôi, bạn, chúng tôi, tiếng Việt, tiếng Trung, làm việc, công xưởng, nhà máy, "
    "máy móc, thiết bị, dây chuyền, sản xuất, vận hành, kiểm tra, bảo trì, an toàn, "
    "dừng khẩn cấp, hộ chiếu, chung cư, máy hàn, máy dập, áp suất dầu, hôm nay."
)
ASR_INITIAL_PROMPT_ZH = (
    "我，你，我们，中文，越南语，工作，车间，工厂，机器，设备，生产线，运行，维护，检查，安全，紧急停止，三年，三天，今天。"
)

# ── Anti-Hallucination Filter ────────────────────────────────────────────────
AH_MIN_TEXT_LENGTH = 2            # Minimum characters for valid ASR output (supports Chinese 2-char words: 你好, 谢谢)
AH_MAX_REPETITION_RATIO = 0.45    # Max ratio of most frequent char (catches "a a a a")
AH_MIN_ALPHA_RATIO = 0.3          # Min ratio of alphabetic/alphanumeric chars (catches "???? 123")
AH_MAX_REPEATED_PHRASE_LENGTH = 4 # Max length of consecutively repeated chars
AH_DEDUP_WINDOW = 5               # Remember last N transcriptions to suppress dupes
AH_MAX_WORD_REPETITION_RATIO = 0.4  # Reject if one word is >40% of tokens (catches "Xin chào Xin chào …")
AH_MIN_WORDS_FOR_REP_CHECK = 5      # Only run word-repetition check when >= this many words

# ── Common hallucinated phrases from silence ────────────────────────────────
# Small on-device ASR models on CPU often emit fabricated phrases from silence/ambient hiss.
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
    "điểm tại tò mò điện thoại.",
    "điểm tại tò mò điện thoại",
    "tò mò điện thoại.",
    "tò mò điện thoại",
    "cảm ơn các bạn đã theo dõi.",
    "cảm ơn các bạn đã theo dõi",
    "cảm ơn bạn đã theo dõi.",
    "cảm ơn bạn đã theo dõi",
    "cảm ơn các bạn đã xem video.",
    "cảm ơn các bạn đã xem video",
    "cảm ơn các bạn đã lắng nghe.",
    "cảm ơn các bạn đã lắng nghe",
    "hãy like và đăng ký.",
    "hãy like và đăng ký",
    "hãy like và subscribe.",
    "hãy like và subscribe",
    "hãy đăng ký kênh.",
    "hãy đăng ký kênh",
    "chúc các bạn một ngày tốt lành.",
    "chúc các bạn một ngày tốt lành",
    "hẹn gặp lại các bạn.",
    "hẹn gặp lại các bạn",
    "xin chào và hẹn gặp lại.",
    "xin chào và hẹn gặp lại",
    "duovoice", "duovoice:", "duovoice.",
    "谢谢大家收看", "谢谢大家收看。",
    "请订阅我的频道", "请订阅我的频道。",
    "欢迎下次收看", "欢迎下次收看。",
    "点赞关注", "点赞关注。",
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
# Greedy decoding keeps CPU latency bounded; validate wider beams on real recordings.
ASR_NUM_BEAMS = 1
ASR_MAX_NEW_TOKENS = 444       # Whisper's 448 decoder positions minus its standard 4-token prefix.
TORCH_NUM_THREADS = 8          # multi-threaded CPU acceleration (optimized for modern multi-core CPUs)

# Streaming segmentation (consumed by StreamingASR in asr/phowhisper.py).
# Endpoint detection (see above) replaces the old fixed-interval trigger: the
# stream buffers audio until the speaker finishes (trailing silence), then
# transcribes once. Hard cap = MAX_ASR_BUFFER_SECONDS (30s) — if someone talks
# non-stop that long without pausing, the buffer flushes to bound latency.

# NLLB (NMT) generation (consumed by nmt/nllb.py).
NMT_MAX_NEW_TOKENS = 512       # EOS stops short translations; long instructions must retain their final clauses.
NMT_INPUT_MAX_TOKENS = 1024    # Reject oversized source input explicitly instead of dropping its tail.
NMT_NUM_BEAMS = 1              # Greedy decoding; translation quality needs separate evaluation.
NMT_DYNAMIC_INT8 = False       # PyTorch dynamic INT8 has a high startup cost on desktop CPUs
NMT_CPU_THREADS = min(8, os.cpu_count() or 1)  # Shared Torch pool, balanced with Chinese ASR/capture on the tested CPU.

# Windows has no built-in Vietnamese voice on this machine, so use Edge TTS when needed.
TTS_ALLOW_ONLINE_FALLBACK = os.environ.get("DUOVOICE_ALLOW_ONLINE_TTS", "0") == "1"
TTS_ONLINE_TIMEOUT_SECONDS = 12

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
    auto_detect_language: bool = False  # GUI/CLI opt in; explicit dataset/replay pairs remain fixed.
    preload_on_start: bool = True
    use_qnn: bool = False
    mic_device: int | None = None          # None=system default; set to device index to override
    enable_vad: bool = False             # OFF by default: Silero ONNX model needed (energy fallback unreliable)
    enable_deepfilternet: bool = False   # OFF by default: DeepFilterNet2 ONNX model needed
    target_platform: str = "PC Demo (Windows)"
    max_pending_utterances: int = 16
    enable_aec: bool = True
    enable_beamforming: bool = False  # Requires independently captured/calibrated MEMS channels.
    aec_delay_ms: float = 0.0  # Calibrate the actual speaker-to-microphone delay.
    enable_barge_in: bool = False  # Enable only after acoustic echo/barge-in validation.

    audio: AudioConfig = field(default_factory=AudioConfig)
    fallback: FallbackConfig = field(default_factory=FallbackConfig)

    # Derived
    src_lang: str = field(init=False)
    tgt_lang: str = field(init=False)

    def __post_init__(self):
        self.src_lang, self.tgt_lang = self.active_lang_pair

cfg = PipelineConfig()
