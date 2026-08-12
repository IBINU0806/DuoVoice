# pipeline.py (OneVoice — Real Inference)
import numpy as np
import threading
import queue
import time

import sounddevice as sd
from config import cfg, MAX_AUDIO_QUEUE_SIZE

# Import 5 core stages
from audio.preprocess import AudioPreprocessor
from audio.vad import VoiceActivityDetector
from audio.deepfilternet import HybridNoiseSuppressor
from asr.moonshine import StreamingASR
from asr.whisper import WhisperASR
from config import ASR_ENGINE as _ASR_ENGINE, HF_ASR_MODEL_ID as _ASR_MODEL_ID
from nmt.nllb import StreamingNMT
from tts.cosyvoice import StreamingTTS

from cache_manager import CacheManager


class OneVoicePipeline:
    """
    Real-time speech-to-speech translation pipeline:
    PC MIC → VAD → Noise Suppression → Moonshine ASR (vi) → NLLB NMT (vi→zh) → Edge-TTS (zh) → Speaker.
    """

    def __init__(self):
        print("\n=== OneVoice Real-Time Speech Translator ===")
        print(f"  Language pair: {cfg.src_lang} → {cfg.tgt_lang}")
        print(f"  Audio: {cfg.audio.sample_rate} Hz, {cfg.audio.chunk_duration_ms} ms chunks\n")

        # Preprocessing + VAD
        self.preprocessor = AudioPreprocessor()
        self.vad = VoiceActivityDetector()
        self.noise_suppressor = HybridNoiseSuppressor()

        # AI stages (lazy-loaded on first use)
        print("[Pipeline] Initializing AI models (first run will download from HuggingFace) …")
        print(f"  ASR engine: {_ASR_ENGINE}")
        if _ASR_ENGINE == "whisper":
            self.asr = StreamingASR(asr_engine=WhisperASR(model_id="openai/whisper-small", language="vi"))
        else:
            # Moonshine — pass model_id from config for Vietnamese support
            from asr.moonshine import MoonshineASR
            self.asr = StreamingASR(asr_engine=MoonshineASR(model_id=_ASR_MODEL_ID))
        self.nmt = StreamingNMT()
        self.tts = StreamingTTS()

        # Cache
        self.cache_enabled = cfg.cache_enabled
        self.cache_manager = CacheManager() if self.cache_enabled else None

        # Queues (bounded to prevent input overflow)
        self.audio_queue = queue.Queue(maxsize=MAX_AUDIO_QUEUE_SIZE)
        self.is_running = False
        self._queue_drops = 0  # Counter for diagnostic

    def start_pipeline(self):
        self.is_running = True
        self.worker_thread = threading.Thread(target=self._pipeline_worker, daemon=True)
        self.worker_thread.start()

    def stop_pipeline(self):
        self.is_running = False
        # Print ASR diagnostics
        stats = self.asr.get_stats()
        print(f"[Pipeline] ASR stats: buffer={stats['buffer_duration_sec']:.1f}s, "
              f"overflow_drops={stats['overflow_drops']}, "
              f"hallucination_drops={stats['hallucination_drops']}")

    def put_audio_frame(self, audio_frame: np.ndarray):
        """Receive raw audio chunk from microphone (single-channel float32).

        Non-blocking: drops frames when the queue is full to prevent
        input buffer overflow. The worker keeps up under normal load;
        drops only happen during transient CPU spikes.
        """
        if self.is_running:
            try:
                self.audio_queue.put_nowait(audio_frame)
            except queue.Full:
                self._queue_drops += 1
                if self._queue_drops % 50 == 1:
                    print(f"[Pipeline] ⚠ Audio queue full ({MAX_AUDIO_QUEUE_SIZE} chunks) — "
                          f"dropped {self._queue_drops} frames so far")

    def _pipeline_worker(self):
        """Main processing loop — congestion-aware for CPU inference.
        
        Strategy: accumulate audio into ASR buffer at full speed
        (drain queue → feed all chunks). When ASR triggers transcription:
          1. Run ASR + NMT + TTS (blocking, ~1s on CPU)
          2. Drain the stale queue that accumulated during #1
          3. Reset ASR buffer and start fresh with latest audio
        """
        while self.is_running:
            try:
                # ── Phase 1: Accumulate audio ──
                audio_frame = self.audio_queue.get(timeout=0.05)  # ~1.5 chunks worth
                result = self._process_chunk(audio_frame)

                # While waiting for ASR to trigger, drain and accumulate
                # all incoming chunks at full speed
                while not self.audio_queue.empty():
                    try:
                        chunk = self.audio_queue.get_nowait()
                        result = self._process_chunk(chunk)
                        if result:
                            # ASR triggered mid-drain — process immediately,
                            # then drain remaining stale chunks
                            self._drain_queue()
                            break
                    except queue.Empty:
                        break

                # ── Phase 2: If ASR triggered, drain accumulated stale audio ──
                if result:
                    # Drain audio that piled up during NMT+TTS (not needed now — _process_chunk handles it)
                    self._drain_queue()
                    # Small settle time for audio system, then reset ASR for next utterance
                    time.sleep(0.1)
                    self.asr.reset_buffer()

            except queue.Empty:
                continue
            except Exception as e:
                print(f"[Pipeline] Error: {e}")
                import traceback
                traceback.print_exc()

    def _process_chunk(self, audio_frame: np.ndarray) -> bool:
        """Process one audio chunk through the full pipeline.
        Returns True if ASR produced a transcription.

        IMPORTANT: After ASR produces text, we drain the audio queue BEFORE
        running NMT+TTS. This prevents the queue from overflowing while the
        slow network-based Edge-TTS call runs (can take 1-2 seconds).
        """
        start_time = time.time()

        # ── STAGE 1: Preprocess for ASR (HPF + pre-emphasis, no DRC) ──
        clean = self.preprocessor.process_for_asr(audio_frame)

        # ── STAGE 2: VAD (Silero ONNX only) ──
        if cfg.enable_vad and self.vad.session is not None:
            if not self.vad.process(clean, clean * 0.1):
                return False

        # ── STAGE 3: Noise Suppression ──
        if cfg.enable_deepfilternet:
            enhanced = self.noise_suppressor.process(clean, clean * 0.1)
        else:
            enhanced = clean

        # ── STAGE 4: ASR ──
        partial_text = self.asr.process_stream(enhanced)
        if not partial_text:
            return False

        print(f"\n[ASR] Vietnamese: {partial_text}")

        # ═══ DRAIN STALE AUDIO BEFORE SLOW NMT+TTS ═══
        # ASR transcription took ~200ms on CPU — during that time the mic
        # pushed ~6 chunks into the queue. Drain them now so NMT+TTS
        # (potentially 1-2s for Edge-TTS network call) starts with a fresh queue.
        self._drain_queue()

        # ── STAGE 5: NMT ──
        translated_text = self.nmt.translate(partial_text)
        if not translated_text:
            print("[NMT] Translation returned empty.")
            self.asr.reset_buffer()
            return True

        print(f"[NMT] Chinese:    {translated_text}")

        # ── STAGE 6: TTS + Playback ──
        out_audio = self.tts.synthesize_stream(translated_text)

        latency_ms = (time.time() - start_time) * 1000
        print(f"[Pipeline] Total latency: {latency_ms:.0f} ms")

        if out_audio is not None and len(out_audio) > 0:
            self._play_audio(out_audio)
        else:
            print("[Pipeline] TTS produced no audio — text-only output.")
            print(f"  → {translated_text}")

        self.asr.reset_buffer()
        return True

    def _drain_queue(self):
        """Drain all stale chunks from audio queue accumulated during slow inference."""
        drained = 0
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
                drained += 1
            except queue.Empty:
                break
        if drained > 0:
            print(f"[Pipeline] Drained {drained} stale chunks from queue.")

    def _play_audio(self, audio: np.ndarray):
        """Play audio waveform on a background thread — non-blocking for pipeline."""
        try:
            sample_rate = 24000
            duration = len(audio) / sample_rate
            print(f"[Pipeline] 🔊 Playing {duration:.1f}s audio ({len(audio)} samples) at {sample_rate}Hz…")

            def _play():
                try:
                    sd.play(audio, samplerate=sample_rate, blocking=True)
                except Exception as e:
                    print(f"[Pipeline] Playback error: {e}")

            t = threading.Thread(target=_play, daemon=True)
            t.start()
            # Don't wait — let the pipeline continue processing
            print(f"[Pipeline] ✓ Playback started (non-blocking, {duration:.1f}s).")
        except Exception as e:
            print(f"[Pipeline] Playback error: {e}")
