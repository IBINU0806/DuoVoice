"""
Fallback Audio Output — text-to-speaker fallback if TTS model load fails.
Uses lightweight system TTS (pyttsx3) or direct text relay.
Also includes SafetyAndFallbackManager for hardware health monitoring.
"""

import io
import threading
import warnings
from pathlib import Path
from typing import Optional, Union

try:
    import pyttsx3
    _HAS_PYTTSX3 = True
except ImportError:
    _HAS_PYTTSX3 = False
    warnings.warn("pyttsx3 not installed; TTS fallback will use text-only relay.")

from config import FALLBACK_SPEECH_RATE


class FallbackTTS:
    """
    Fail-safe audio output layer.
    
    Strategy:
      1. Try lightweight on-device TTS (pyttsx3 / espeak / sapi5).
      2. If that fails, emit text via stdout/notification for speaker-read.
    """

    def __init__(self):
        self._engine: Optional[object] = None
        self._lock = threading.Lock()
        self._init_engine()

    def _init_engine(self):
        if not _HAS_PYTTSX3:
            return
        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", FALLBACK_SPEECH_RATE)
            self._engine.setProperty("volume", 0.9)
        except Exception as exc:
            warnings.warn(f"Fallback TTS engine init failed: {exc}")
            self._engine = None

    def speak(self, text: str, lang_hint: Optional[str] = None) -> bool:
        """
        Attempt to vocalize text. Returns True if audio was produced.
        """
        if not text:
            return False

        # Strategy 1: pyttsx3
        if self._engine is not None:
            try:
                with self._lock:
                    # Adjust voice if lang_hint provided (best effort)
                    if lang_hint:
                        self._select_voice(lang_hint)
                    self._engine.say(text)
                    self._engine.runAndWait()
                return True
            except Exception as exc:
                warnings.warn(f"Fallback TTS speak failed: {exc}")
                self._engine = None  # Mark broken, don't retry

        # Strategy 2: text relay (console / UI log)
        self._text_relay(text)
        return False

    def _select_voice(self, lang_hint: str):
        """Best-effort voice selection by language hint."""
        if self._engine is None:
            return
        voices = self._engine.getProperty("voices")
        target = lang_hint.lower()
        for v in voices:
            if target in v.id.lower() or (hasattr(v, "languages") and any(target in l.lower() for l in v.languages)):
                self._engine.setProperty("voice", v.id)
                return

    def _text_relay(self, text: str):
        """Last resort: output text so user or external speaker can read."""
        print(f"\n[FALLBACK SPEAKER] {text.encode('ascii', errors='replace').decode('ascii')}\n")

    def synthesize_to_bytes(self, text: str, lang_hint: Optional[str] = None) -> Optional[bytes]:
        """
        Attempt to synthesize to in-memory WAV bytes.
        Returns None if engine unavailable.
        """
        if self._engine is None or not _HAS_PYTTSX3:
            return None
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp_path = tmp.name
            self._engine.save_to_file(text, tmp_path)
            self._engine.runAndWait()
            with open(tmp_path, "rb") as f:
                data = f.read()
            Path(tmp_path).unlink(missing_ok=True)
            return data
        except Exception:
            return None


class SafetyAndFallbackManager:
    """
    Monitors hardware health (battery, temperature) and environmental SNR thresholds.
    Triggers safety mitigations (Eco Mode, Thermal Throttling, Noise suspension).
    """

    def __init__(self):
        self.eco_mode = False
        self.throttled = False
        self.temp_limit = 60.0
        self.battery_limit = 20.0

    def monitor_battery(self, battery_level: float) -> bool:
        """Checks battery and activates Eco Mode if below threshold."""
        if battery_level < self.battery_limit:
            if not self.eco_mode:
                print(f"\n[Safety WARNING] Battery low ({battery_level:.1f}% < {self.battery_limit}%). Activating Eco Mode (using lighter ASR/TTS settings).\n")
                self.eco_mode = True
            return True
        else:
            self.eco_mode = False
            return False

    def monitor_temperature(self, temp: float) -> float:
        """Checks temperature and returns a cooling sleep penalty if hot."""
        if temp > self.temp_limit:
            if not self.throttled:
                print(f"\n[Safety WARNING] Temperature high ({temp:.1f}C > {self.temp_limit}C). Throttling NPU execution and applying cooling delay.\n")
                self.throttled = True
            # Return cooling sleep penalty in seconds
            return 0.2
        else:
            self.throttled = False
            return 0.0
