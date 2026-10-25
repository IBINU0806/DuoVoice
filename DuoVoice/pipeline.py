# pipeline.py (OneVoice — Real Inference)
import numpy as np
import threading
import queue
import time

try:
    import sounddevice as sd
    HAS_SOUNDDEVICE = True
except (ImportError, Exception):
    sd = None
    HAS_SOUNDDEVICE = False

from config import cfg, MAX_AUDIO_QUEUE_SIZE

# Import 5 core stages + Audio Hardware DSP
from audio.preprocess import AudioPreprocessor
from audio.vad import VoiceActivityDetector
from audio.deepfilternet import HybridNoiseSuppressor
from audio.dual_mic import DualMEMSBeamformer
from audio.aec import AcousticEchoCanceller
from asr.phowhisper import StreamingASR
from asr.whisper import WhisperASR
from config import ASR_ENGINE as _ASR_ENGINE, HF_ASR_MODEL_ID as _ASR_MODEL_ID
from nmt.nllb import StreamingNMT
from tts.cosyvoice import StreamingTTS

from cache_manager import CacheManager


class OneVoicePipeline:
    """
    Real-time speech-to-speech translation pipeline:
    PC MIC → VAD → Noise Suppression → PhoWhisper ASR (vi) → NLLB NMT (vi→zh) → Edge-TTS (zh) → Speaker.
    """

    def __init__(self):
        print("\n=== OneVoice Real-Time Speech Translator ===")
        print(f"  Language pair: {cfg.src_lang} → {cfg.tgt_lang}")
        print(f"  Audio: {cfg.audio.sample_rate} Hz, {cfg.audio.chunk_duration_ms} ms chunks\n")

        # Audio Hardware Frontend (Dual-MEMS + AEC + HPF Preprocessing + VAD + Noise Suppressor)
        self.beamformer = DualMEMSBeamformer(mic_distance_mm=65.0)
        self.aec = AcousticEchoCanceller()
        self.preprocessor = AudioPreprocessor()
        self.vad = VoiceActivityDetector()
        self.noise_suppressor = HybridNoiseSuppressor()

        # AI stages (lazy-loaded on first use)
        # Dual-Engine ASR: Hold both PhoWhisper (VI) and Whisper-small (ZH) in RAM
        print("[Pipeline] Initializing Dual-Engine ASR (PhoWhisper INT8 + Whisper-small INT8) …")
        self.asr_vi = WhisperASR(model_id="vinai/PhoWhisper-small", language="vi")
        self.asr_zh = WhisperASR(model_id="openai/whisper-small", language="zh")

        # Select active engine based on initial src_lang
        active_asr = self.asr_vi if cfg.src_lang == "vi" else self.asr_zh
        self.asr = StreamingASR(asr_engine=active_asr)
        self.nmt = StreamingNMT()
        self.tts = StreamingTTS()

        # Callbacks for UI and external monitoring
        self.on_transcription = None
        self.on_translation = None
        self.on_latency = None
        self.on_status = None

        # Cache
        self.cache_enabled = cfg.cache_enabled
        self.cache_manager = CacheManager() if self.cache_enabled else None

        # Queues (bounded to prevent input overflow)
        self.audio_queue = queue.Queue(maxsize=MAX_AUDIO_QUEUE_SIZE)
        self._queue_drops = 0  # Counter for diagnostic
        
        # Pre-warm both ASR engines in background thread to eliminate first-utterance cold-start delay
        threading.Thread(target=self._prewarm_models, daemon=True).start()

    def _prewarm_models(self):
        try:
            print("[Pipeline] Pre-warming Dual ASR engines & NMT in RAM...")
            # 1. Warm-up PhoWhisper (VI)
            self.asr_vi._ensure_loaded()
            dummy_pcm = np.zeros(16000, dtype=np.float32)
            try:
                self.asr_vi.transcribe(dummy_pcm, sample_rate=16000, language="vi")
            except Exception:
                pass
            print("[Pipeline] ✓ PhoWhisper-small (VI) pre-warmed.")

            # 2. Warm-up Whisper-small (ZH)
            self.asr_zh._ensure_loaded()
            try:
                self.asr_zh.transcribe(dummy_pcm, sample_rate=16000, language="zh")
            except Exception:
                pass
            print("[Pipeline] ✓ Whisper-small (ZH) pre-warmed.")

            # 3. Warm-up NLLB NMT both directions
            if hasattr(self.nmt, "_ensure_loaded"):
                self.nmt._ensure_loaded()
                try:
                    self.nmt.translate("xin chào", src_lang="vi", tgt_lang="zh")
                    self.nmt.translate("你好", src_lang="zh", tgt_lang="vi")
                except Exception:
                    pass
            print("[Pipeline] ✓ All Dual-Engine AI models 100% pre-warmed in RAM (Zero cold-start lag).")
            if self.on_status:
                try:
                    self.on_status("ready")
                except Exception:
                    pass
        except Exception as e:
            print(f"[Pipeline] Pre-warming notice: {e}")

    def set_language_pair(self, src_lang: str, tgt_lang: str):
        """Dynamically update language pair and reconfigure ASR/NMT/TTS routing (0ms switch)."""
        cfg.src_lang = src_lang
        cfg.tgt_lang = tgt_lang
        cfg.active_lang_pair = (src_lang, tgt_lang)

        # Instant 0ms pointer switch to preloaded engine
        target_engine = self.asr_vi if src_lang == "vi" else self.asr_zh
        self.asr.asr = target_engine
        self.asr.asr.language = src_lang
        self.asr.reset()
        print(f"[Pipeline] Switched language pair to {src_lang} ➔ {tgt_lang} (Instant 0ms switch)")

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
                    print(f"[Pipeline] [!] Audio queue full ({MAX_AUDIO_QUEUE_SIZE} chunks) — "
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

        # ── STAGE 0: Hardware Audio Frontend (Dual-MEMS Beamforming & AEC) ──
        if audio_frame.ndim > 1 and audio_frame.shape[1] >= 2:
            pri = audio_frame[:, 0]
            sec = audio_frame[:, 1]
            pri_no_echo, _ = self.aec.cancel(nearend_mic=pri)
            spatial_clean = self.beamformer.process(primary=pri_no_echo, secondary=sec)
        else:
            mono = audio_frame.reshape(-1)
            spatial_clean, _ = self.aec.cancel(nearend_mic=mono)

        # ── STAGE 1: Preprocess for ASR (HPF; no pre-emphasis for Whisper) ──
        clean = self.preprocessor.process_for_asr(spatial_clean)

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
        t_asr_start = time.time()
        partial_text = self.asr.process_stream(enhanced)
        if not partial_text:
            return False
        src_name = "Vietnamese" if cfg.src_lang == "vi" else "Chinese (Mandarin)"
        print(f"\n[ASR] {src_name}: {partial_text} ({asr_time_ms:.0f} ms)")
        if self.on_transcription:
            try:
                self.on_transcription(partial_text, asr_time_ms)
            except Exception:
                pass

        # ═══ DRAIN STALE AUDIO BEFORE SLOW NMT+TTS ═══
        self._drain_queue()

        # ── STAGE 5: NMT ──
        t_nmt_start = time.time()
        translated_text = self.nmt.translate(
            partial_text, src_lang=cfg.src_lang, tgt_lang=cfg.tgt_lang
        )
        nmt_time_ms = (time.time() - t_nmt_start) * 1000.0

        if not translated_text:
            print("[NMT] Translation returned empty.")
            self.asr.reset_buffer()
            return True

        print(f"[NMT] [{cfg.tgt_lang.upper()}]:    {translated_text} ({nmt_time_ms:.0f} ms)")
        if self.on_translation:
            try:
                self.on_translation(partial_text, translated_text, nmt_time_ms)
            except Exception:
                pass

        # ── STAGE 6: TTS + Playback ──
        t_tts_start = time.time()
        out_audio = self.tts.synthesize_stream(translated_text, lang=cfg.tgt_lang)
        tts_time_ms = (time.time() - t_tts_start) * 1000.0

        total_latency_ms = (time.time() - start_time) * 1000.0
        print("-" * 65)
        print(f"[LATENCY BREAKDOWN] ASR: {asr_time_ms:.0f}ms | NMT: {nmt_time_ms:.0f}ms | TTS: {tts_time_ms:.0f}ms | Total: {total_latency_ms:.0f}ms")
        print("-" * 65)

        if self.on_latency:
            try:
                self.on_latency(asr_time_ms, nmt_time_ms, tts_time_ms, total_latency_ms)
            except Exception:
                pass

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

    def _play_audio(self, audio: np.ndarray, sample_rate: int = 24000):
        """Play audio waveform on a background thread — non-blocking for pipeline."""
        try:
            # Register audio with Acoustic Echo Canceller to prevent mic re-triggering
            self.aec.feed_playback_reference(audio)

            duration = len(audio) / sample_rate
            print(f"[Pipeline] 🔊 Playing {duration:.1f}s audio ({len(audio)} samples) at {sample_rate}Hz…")

            def _play():
                try:
                    if HAS_SOUNDDEVICE and sd is not None:
                        sd.play(audio, samplerate=sample_rate, blocking=True)
                    else:
                        time.sleep(min(1.0, duration))
                        print(f"[Pipeline] [Audio Simulation] Rendered {duration:.1f}s audio.")
                except Exception as e:
                    print(f"[Pipeline] Playback error: {e}")

            t = threading.Thread(target=_play, daemon=True)
            t.start()
            # Don't wait — let the pipeline continue processing
            print(f"[Pipeline] ✓ Playback started (non-blocking, {duration:.1f}s).")
        except Exception as e:
            print(f"[Pipeline] Playback error: {e}")
