"""Real speech backends: local Piper/SAPI, optional Edge TTS.

The historical module/class names are retained for callers. This implementation
does not load CosyVoice weights or implement voice cloning. No procedural speech,
random vocoder, simulated BLE transmission or legacy unverified WAV cache is used.
"""
import asyncio
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading

import numpy as np
import soundfile as sf

from config import MODELS_DIR, CACHE_DIR, TTS_ALLOW_ONLINE_FALLBACK, TTS_ONLINE_TIMEOUT_SECONDS
from audio.preprocess import AudioPreprocessor

TTS_CACHE_DIR = CACHE_DIR / "speech_v2"
PIPER_MODELS = {"vi": MODELS_DIR / "tts" / "vi_VN-vais1000-medium.onnx",
                "zh": MODELS_DIR / "tts" / "zh_CN-huayan-medium.onnx"}


def speech_segments(text, lang="zh"):
    """Keep punctuation and decimals while bounding the work before the first audio."""
    limit = 160 if lang == "vi" else 80
    parts = []
    # Closing quotes belong to their sentence; periods inside names are not endpoints.
    boundary = r'''(?:[。！？!?;；，：]+|[,:](?!\d)|\.(?=\s|$|[”’"'»）)\]】」』]))[”’"'»）)\]】」』]*\s*'''
    ends = [0, *(match.end() for match in re.finditer(boundary, text)), len(text)]
    for start, end in zip(ends, ends[1:]):
        sentence = text[start:end]
        sentence = sentence.strip()
        while len(sentence) > limit:
            end = sentence.rfind(" ", 0, limit + 1)
            if end < limit // 2:
                end = limit
            if not any(char.isalnum() for char in sentence[end:]):
                # Leave a spoken character with the closing punctuation, not a silent phrase.
                end = max((i for i, char in enumerate(sentence[:end]) if char.isalnum()), default=0)
                if not end:
                    end = len(sentence)
            # Do not split a decimal/number at an arbitrary character boundary.
            for number in re.finditer(r"\d+(?:[.,:]\d+)*", sentence):
                if number.start() < end < number.end():
                    end = number.start() or number.end()
                    break
            if not any(char.isalnum() for char in sentence[end:]):
                end = len(sentence)
            parts.append(sentence[:end].strip())
            sentence = sentence[end:].strip()
        if sentence:
            parts.append(sentence)
    spoken_parts, pending = [], ""
    for part in parts:
        if any(char.isalnum() for char in part):
            spoken_parts.append(pending + part)
            pending = ""
        elif spoken_parts:
            spoken_parts[-1] += part
        else:
            pending += part
    return spoken_parts


class SpeechTTS:
    sample_rate = 24000
    voice_cloning_supported = False

    def __init__(self, session=None, model_path=None):
        if session is not None or model_path is not None:
            raise ValueError("Generic/CosyVoice ONNX synthesis is not implemented; configure real Piper voice files")
        self._voices = {}
        self._lock = threading.RLock()
        self.cache_enabled = True
        self.last_backend = "not_run"
        self.last_source_backend = None
        self.is_offline = True

    @staticmethod
    def _validate(audio):
        audio = np.asarray(audio, np.float32)
        if audio.ndim != 1 or not len(audio) or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 1e-6:
            raise RuntimeError("Speech backend returned an empty, silent or invalid waveform")
        # Match playback headroom without hard-clipping Piper's full-scale peaks.
        peak = np.max(np.abs(audio))
        if peak > 0.95:
            audio = audio * (0.95 / peak)
        return audio

    def _piper(self, text, lang):
        path = PIPER_MODELS[lang]
        if not path.is_file():
            return None
        from piper import PiperVoice
        if lang not in self._voices:
            from piper.config import PiperConfig
            import onnxruntime as ort
            options = ort.SessionOptions()
            options.intra_op_num_threads = 4
            options.inter_op_num_threads = 1
            options.add_session_config_entry("session.intra_op.allow_spinning", "0")
            options.add_session_config_entry("session.inter_op.allow_spinning", "0")
            self._voices[lang] = PiperVoice(
                session=ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"]),
                config=PiperConfig.from_dict(json.loads(Path(f"{path}.json").read_text(encoding="utf-8"))),
            )
        chunks = list(self._voices[lang].synthesize(text))
        if not chunks:
            raise RuntimeError("Piper returned no audio chunks")
        audio = np.concatenate([chunk.audio_float_array for chunk in chunks])
        return AudioPreprocessor().resample(audio, chunks[0].sample_rate, self.sample_rate)

    def _sapi(self, text, lang):
        if sys.platform != "win32":
            return None
        # Bound native COM synthesis in its own process; it cannot strand the worker.
        with tempfile.TemporaryDirectory(prefix="duovoice_sapi_") as directory:
            path = Path(directory) / "speech.wav"
            result = subprocess.run(
                [sys.executable, "-m", "tts.cosyvoice", "--sapi-worker", lang, str(path)],
                input=text, text=True, encoding="utf-8", capture_output=True, timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                cwd=str(Path(__file__).resolve().parents[1]),
            )
            if result.returncode != 0 or not path.is_file():
                return None
            audio, rate = sf.read(path, dtype="float32")
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            return AudioPreprocessor().resample(audio, rate, self.sample_rate)

    def _edge(self, text, lang):
        import edge_tts

        async def generate():
            voice = {"vi": "vi-VN-HoaiMyNeural", "zh": "zh-CN-XiaoxiaoNeural"}[lang]
            data = io.BytesIO()
            async for chunk in edge_tts.Communicate(text, voice).stream():
                if chunk["type"] == "audio":
                    data.write(chunk["data"])
            data.seek(0)
            audio, rate = sf.read(data, dtype="float32")
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            return AudioPreprocessor().resample(audio, rate, self.sample_rate)

        return asyncio.run(asyncio.wait_for(generate(), TTS_ONLINE_TIMEOUT_SECONDS))

    def synthesize(self, text, lang="zh", speaker_id="factory_male", route_to_bone_conduction=False):
        if speaker_id != "factory_male":
            raise NotImplementedError("Voice cloning/speaker conditioning is not implemented")
        if route_to_bone_conduction:
            raise NotImplementedError("No physical BLE audio transport is integrated")
        if lang not in PIPER_MODELS:
            raise ValueError(f"Speech output supports vi and zh, received {lang}")
        if not text or not text.strip():
            raise ValueError("Cannot synthesize empty text")
        text = text.strip()
        key = hashlib.sha256(f"speech-v2:{lang}:{text}".encode()).hexdigest()
        wav_path, meta_path = TTS_CACHE_DIR / f"{key}.wav", TTS_CACHE_DIR / f"{key}.json"
        with self._lock:
            if self.cache_enabled and wav_path.is_file() and meta_path.is_file():
                try:
                    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
                    if metadata.get("schema") == 2 and metadata.get("backend") in {
                        "piper_vi_offline", "piper_zh_offline", "sapi5_offline", "edge_tts_online"
                    }:
                        audio, rate = sf.read(wav_path, dtype="float32")
                        audio = self._validate(AudioPreprocessor().resample(audio, rate, self.sample_rate))
                        self.last_backend = "wav_cache"
                        self.last_source_backend = metadata["backend"]
                        self.is_offline = True
                        return audio
                except (ValueError, OSError, RuntimeError):
                    pass
            errors = []
            candidates = [(f"piper_{lang}_offline", self._piper), ("sapi5_offline", self._sapi)]
            if TTS_ALLOW_ONLINE_FALLBACK:
                candidates.append(("edge_tts_online", self._edge))
            for backend, generate in candidates:
                try:
                    audio = generate(text, lang)
                    if audio is None:
                        errors.append(f"{backend}: voice unavailable")
                        continue
                    audio = self._validate(audio)
                except Exception as exc:
                    errors.append(f"{backend}: {exc}")
                    continue
                self.last_backend = self.last_source_backend = backend
                self.is_offline = backend != "edge_tts_online"
                if self.cache_enabled:
                    try:
                        TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                        sf.write(wav_path, audio, self.sample_rate)
                        meta_path.write_text(json.dumps({"schema": 2, "backend": backend, "sample_rate": self.sample_rate}), encoding="utf-8")
                    except OSError as exc:
                        print(f"[TTS] Cache write failed: {exc}")
                return audio
            self.last_backend = "unavailable"
            raise RuntimeError("No speech backend succeeded: " + "; ".join(errors))

    def iter_audio(self, text, lang="zh"):
        """Sentence-chunked synthesis, not token-level or voice-cloning inference."""
        parts = speech_segments(text, lang)
        if not parts:
            raise ValueError("Cannot synthesize empty text")
        for part in parts:
            yield self.synthesize(part, lang=lang)

    def synthesize_stream(self, text, lang="zh", speaker_id="factory_male"):
        return self.synthesize(text, lang, speaker_id)


# Compatibility names do not imply the CosyVoice neural architecture is loaded.
CosyVoiceTTS = SpeechTTS


class StreamingTTS:
    def __init__(self, session=None, model_path=None):
        self.tts = SpeechTTS(session, model_path)

    def synthesize_stream(self, text, lang="zh"):
        chunks = list(self.iter_audio(text, lang))
        return chunks[0] if len(chunks) == 1 else np.concatenate(chunks)

    def iter_audio(self, text, lang="zh"):
        yield from self.tts.iter_audio(text, lang)


def _sapi_worker(lang, output):
    import pyttsx3
    sys.stdin.reconfigure(encoding="utf-8")
    engine = pyttsx3.init()
    locale = {"vi": "vi-vn", "zh": "zh-cn"}[lang]
    matching = [v for v in engine.getProperty("voices") if locale in v.id.lower()
                or (lang == "zh" and "huihui" in v.name.lower())]
    if not matching:
        return 2
    engine.setProperty("voice", matching[0].id)
    engine.setProperty("rate", 175)
    engine.save_to_file(sys.stdin.read(), output)
    engine.runAndWait()
    return 0


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "--sapi-worker":
    sys.exit(_sapi_worker(sys.argv[2], sys.argv[3]))
