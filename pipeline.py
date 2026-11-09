"""Local speech translation: independent capture, inference and playback workers.

Whisper is endpointed utterance ASR, not a native token-streaming model. Audio is
captured continuously while earlier utterances are decoded/synthesized/played.
"""
from dataclasses import dataclass
from concurrent.futures import CancelledError
import queue
import threading
import time
from typing import Optional

import numpy as np

from config import cfg, MAX_AUDIO_QUEUE_SIZE
from audio.preprocess import AudioPreprocessor
from audio.dual_mic import DualMEMSBeamformer
from audio.aec import AcousticEchoCanceller
from audio.playback import PlaybackManager
from asr.phowhisper import StreamingASR, AntiHallucinationFilter
from asr.whisper import WhisperASR
from nmt.nllb import StreamingNMT
from tts.cosyvoice import StreamingTTS, speech_segments


@dataclass(frozen=True)
class Utterance:
    audio: np.ndarray
    pair: tuple[str, str]
    generation: int
    conversation: int
    speech_ended_at: float
    queued_at: float
    auto_detect_language: bool = False


class OneVoicePipeline:
    def __init__(self, prewarm=True, playback_enabled=True):
        self.playback_enabled = playback_enabled
        self.on_transcription = self.on_translation = self.on_latency = None
        self.on_status = self.on_interim_transcription = self.on_interim_translation = None
        self.on_audio_level = self.on_voice_state = self.on_audio_output = None
        self.on_result = None
        self.on_language_detected = None
        self.on_trace = None
        self.speaker_device: Optional[int] = None
        self.preprocessor = AudioPreprocessor()
        self.beamformer = DualMEMSBeamformer()
        self.aec = AcousticEchoCanceller(delay_ms=cfg.aec_delay_ms)
        self.asr_vi = WhisperASR(model_id="vinai/PhoWhisper-small", language="vi")
        self.asr_zh = WhisperASR(model_id="openai/whisper-small", language="zh")
        self._pair = tuple(cfg.active_lang_pair)
        self._capture_pair = self._pair
        self._auto_detect_language = bool(getattr(cfg, "auto_detect_language", False))
        self._capture_auto_detect_language = self._auto_detect_language
        self.asr = StreamingASR(asr_engine=self.asr_vi if self._pair[0] == "vi" else self.asr_zh)
        self.asr.on_utterance = self._queue_segment
        self.asr.on_audio_level = self._handle_audio_level
        self.asr.on_state_change = self._handle_voice_state
        self.nmt, self.tts = StreamingNMT(), StreamingTTS()
        self.playback = PlaybackManager(self.aec.feed_playback_reference, self._playback_error,
                                        self.aec.clear_playback_reference)
        self.audio_queue = queue.Queue(maxsize=MAX_AUDIO_QUEUE_SIZE)
        self.utterance_queue = queue.Queue(maxsize=cfg.max_pending_utterances)
        self._capture_lock = threading.RLock()
        self._lifecycle_lock = threading.RLock()
        self._conversation_lock = threading.Lock()
        self._nmt_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._capture_gap = threading.Event()
        self._capture_sequence = self._processed_sequence = 0
        self._ready_event = threading.Event()
        self._initialization_done = threading.Event()
        self._load_error = None
        self._generation = self._conversation = self._segment_conversation = 0
        self._last_capture_at = self._last_speech_at = time.monotonic()
        self._queue_drops = self._utterance_drops = self._cancelled = 0
        self.results = []
        self.worker_thread = self.inference_thread = None
        self.is_running = False
        if prewarm:
            self._warmup_thread = threading.Thread(target=self._prewarm_models, daemon=True)
            self._warmup_thread.start()

    def _emit(self, name, *args):
        callback = getattr(self, name, None)
        if callback:
            try:
                callback(*args)
            except Exception as exc:
                print(f"[Pipeline] {name} callback failed: {exc}")

    def _trace(self, event, job=None, **data):
        # Capture at the producer; observers must enqueue rather than write files here.
        if self.on_trace is None:
            return
        marker = {"event": event, "perf_counter_ns": time.perf_counter_ns(),
                  "monotonic_s": time.monotonic(), "wall_time_ns": time.time_ns()}
        if job is not None:
            marker.update(job_key=f"{id(job)}:{job.queued_at:.9f}", job_pair=job.pair,
                          speech_ended_at_monotonic_s=job.speech_ended_at,
                          queued_at_monotonic_s=job.queued_at,
                          auto_detect_language=job.auto_detect_language)
        marker.update(data)
        self._emit("on_trace", marker)

    def _prewarm_models(self):
        self._ready_event.clear()
        self._load_error = None
        self._initialization_done.clear()
        try:
            # Non-silent input exercises model generation instead of the silence gate.
            warm_audio = (0.1 * np.sin(2 * np.pi * 220 * np.arange(16000) / 16000)).astype(np.float32)
            for lang, engine in (("vi", self.asr_vi), ("zh", self.asr_zh)):
                self._emit("on_status", f"initializing: {lang} ASR model")
                engine._ensure_loaded()
                engine.transcribe(warm_audio, sample_rate=16000, language=lang)
            self._emit("on_status", "initializing: NLLB translation model")
            self.nmt.translate("model warmup request", "vi", "zh")
            self.nmt.translate("模型预热请求", "zh", "vi")
            cache_enabled = self.tts.tts.cache_enabled
            self.tts.tts.cache_enabled = False
            try:
                for lang, text in (("vi", "Kiểm tra giọng nói."), ("zh", "语音测试。")):
                    self._emit("on_status", f"initializing: {lang} TTS voice")
                    self.tts.synthesize_stream(text, lang=lang)
            finally:
                self.tts.tts.cache_enabled = cache_enabled
            self._ready_event.set()
            self._emit("on_status", "ready")
        except Exception as exc:
            self._load_error = exc
            self._emit("on_status", f"error: Model initialization failed: {exc}")
        finally:
            self._initialization_done.set()

    @property
    def is_ready(self):
        return self._ready_event.is_set() and self._load_error is None

    def wait_until_ready(self, timeout=None):
        if self.is_ready:
            return True
        if not self._initialization_done.wait(timeout):
            return False
        if self._load_error:
            raise RuntimeError(f"Model initialization failed: {self._load_error}") from self._load_error
        return self.is_ready

    def set_language_pair(self, src_lang, tgt_lang):
        if (src_lang, tgt_lang) not in {("vi", "zh"), ("zh", "vi")}:
            raise ValueError("Live ASR/TTS supports vi-zh and zh-vi only")
        # Existing audio/jobs retain their own pair; switching cannot relabel them.
        with self._capture_lock:
            self._pair = (src_lang, tgt_lang)
            cfg.src_lang, cfg.tgt_lang = src_lang, tgt_lang
            cfg.active_lang_pair = self._pair
            self.asr.asr = self.asr_vi if src_lang == "vi" else self.asr_zh

    @property
    def auto_detect_language(self):
        return self._auto_detect_language

    def set_auto_detect_language(self, enabled):
        with self._capture_lock:
            self._auto_detect_language = bool(enabled)

    def transcribe_audio(self, audio, sample_rate=16000, pair=None):
        pair = pair or self._pair
        engine = self.asr_vi if pair[0] == "vi" else self.asr_zh
        return engine.transcribe(audio, sample_rate=sample_rate, language=pair[0])

    def start_pipeline(self):
        with self._lifecycle_lock:
            if self.is_running:
                return
            if any(t and t.is_alive() for t in (self.worker_thread, self.inference_thread)):
                raise RuntimeError("Previous inference is still stopping; wait before restarting")
            if not self.is_ready:
                raise RuntimeError(f"Models are not ready: {self._load_error or 'initializing'}")
            self._clear_queue(self.audio_queue)
            self._clear_queue(self.utterance_queue)
            self.asr.reset()
            self.aec.reset()
            self._capture_gap.clear()
            self._stop_event = threading.Event()
            self._generation += 1
            self.is_running = True
            self.worker_thread = threading.Thread(target=self._pipeline_worker, daemon=True)
            self.inference_thread = threading.Thread(target=self._inference_worker, daemon=True)
            self.worker_thread.start()
            self.inference_thread.start()

    def stop_pipeline(self, timeout=5):
        with self._lifecycle_lock:
            self.is_running = False
            self._stop_event.set()
            with self._conversation_lock:
                self._conversation += 1
            self.playback.cancel()
            deadline = time.monotonic() + timeout
            for thread in (self.worker_thread, self.inference_thread):
                if thread and thread is not threading.current_thread():
                    thread.join(max(0, deadline - time.monotonic()))
            stopped = not any(t and t.is_alive() for t in (self.worker_thread, self.inference_thread))
            if stopped:
                self._clear_queue(self.audio_queue)
                self._clear_queue(self.utterance_queue)
                self.asr.reset()
            else:
                self._emit("on_status", "stopping: Waiting for native model inference to finish")
            return stopped

    def close(self):
        self.stop_pipeline()
        self.playback.close()

    @staticmethod
    def _clear_queue(target):
        while True:
            try:
                target.get_nowait()
                target.task_done()
            except queue.Empty:
                return

    def put_audio_frame(self, audio_frame, stream_time=None):
        if not self.is_running:
            return False
        packet = (np.asarray(audio_frame, np.float32).copy(), self._pair,
                  time.monotonic(), stream_time, self._generation, self._capture_sequence,
                  self._auto_detect_language)
        try:
            self.audio_queue.put_nowait(packet)
            return True
        except queue.Full:
            self._queue_drops += 1
            self._capture_sequence += 1
            self._emit("on_status", f"overload: {self._queue_drops} microphone frames dropped")
            return False

    def _pipeline_worker(self):
        while not self._stop_event.is_set():
            try:
                audio, pair, captured_at, stream_time, generation, sequence, automatic = self.audio_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                if generation == self._generation:
                    self._process_chunk(audio, pair, captured_at, stream_time, sequence, automatic)
            except Exception as exc:
                self._emit("on_status", f"error: Capture processing failed: {exc}")
            finally:
                self.audio_queue.task_done()

    def _process_chunk(self, audio_frame, pair=None, captured_at=None, stream_time=None, sequence=None,
                       auto_detect_language=None):
        with self._capture_lock:
            pair = pair or self._pair
            automatic = self._auto_detect_language if auto_detect_language is None else auto_detect_language
            if sequence is not None and sequence != self._processed_sequence:
                self.asr.reset_buffer()
                self._processed_sequence = sequence
            if pair != self._capture_pair or automatic != self._capture_auto_detect_language:
                # Flush the old language segment before changing its interpretation.
                if len(self.asr.buffer):
                    self.asr._transcribe("language-change")
                self.asr.reset_buffer()
                self._capture_pair = pair
                self._capture_auto_detect_language = automatic
            self._last_capture_at = captured_at or time.monotonic()
            frame = np.asarray(audio_frame, np.float32)
            if cfg.enable_beamforming and frame.ndim > 1 and frame.shape[1] >= 2:
                # Preserve real channels; never invent a noise-reference channel.
                clean = self.beamformer.process(frame[:, 0], frame[:, 1])
            else:
                clean = frame.mean(axis=1) if frame.ndim > 1 else frame
            if cfg.enable_aec:
                clean, _ = self.aec.cancel(clean, timestamp=stream_time)
            clean = self.preprocessor.process_for_asr(clean)
            self.asr.process_stream(clean)
        return False

    def _handle_audio_level(self, rms, peak, is_speech, status):
        if is_speech:
            self._last_speech_at = self._last_capture_at
        self._emit("on_audio_level", rms, peak, is_speech, status)

    def _handle_voice_state(self, state):
        if state == "speech_start":
            if cfg.enable_barge_in:
                self.interrupt_playback()
            self._segment_conversation = self._conversation
        self._emit("on_voice_state", state)

    def interrupt_playback(self):
        with self._conversation_lock:
            self._conversation += 1
            self.playback.cancel()
        self._emit("on_status", "interrupted: Playback and previous response cancelled")

    @property
    def response_context(self):
        return self._generation, self._conversation

    def _queue_segment(self, audio, reason):
        return self.submit_utterance(audio, self._capture_pair, self._last_speech_at,
                                     self._segment_conversation,
                                     auto_detect_language=self._capture_auto_detect_language)

    def submit_utterance(self, audio, pair=None, speech_ended_at=None, conversation=None,
                         auto_detect_language=None):
        if not self.is_running:
            raise RuntimeError("Start the pipeline before submitting an utterance")
        job = Utterance(np.asarray(audio, np.float32).copy(), pair or self._pair,
                        self._generation, self._conversation if conversation is None else conversation,
                        speech_ended_at or time.monotonic(), time.monotonic(),
                        (self._auto_detect_language and pair is None) if auto_detect_language is None
                        else bool(auto_detect_language))
        self._trace("utterance_submit", job)
        try:
            self.utterance_queue.put_nowait(job)
            self._trace("utterance_accepted", job)
            return True
        except queue.Full:
            self._utterance_drops += 1
            self._trace("utterance_rejected", job)
            self._emit("on_status", f"overload: {self._utterance_drops} complete utterances rejected; inference cannot keep up")
            return False

    def _valid(self, job):
        return (not self._stop_event.is_set() and job.generation == self._generation
                and job.conversation == self._conversation)

    def _inference_worker(self):
        while not self._stop_event.is_set():
            try:
                job = self.utterance_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                if self._valid(job):
                    self._translate_utterance(job)
                    if not self._valid(job):
                        self._trace("inference_cancelled", job)
                else:
                    self._cancelled += 1
                    self._trace("inference_cancelled", job)
            except CancelledError:
                self._cancelled += 1
                self._trace("inference_cancelled", job)
            except Exception as exc:
                self._trace("inference_error", job, error=f"{type(exc).__name__}: {exc}")
                self._emit("on_status", f"error: Inference failed: {exc}")
            finally:
                self.utterance_queue.task_done()

    def _translate_utterance(self, job):
        src, tgt = job.pair
        started = time.monotonic()
        self._trace("inference_start", job)
        # Windows monotonic can tick every 15.6 ms; stage timings need finer precision.
        stage = time.perf_counter()
        confidence, detection_ms = None, 0.0
        self._trace("asr_start", job)
        if job.auto_detect_language:
            self._trace("language_detection_start", job)
            src, confidence = self.asr_zh.detect_language(job.audio)
            detection_ms = (time.perf_counter() - stage) * 1000
            self._trace("language_detection_end", job, detected_language=src, confidence=confidence)
            if not self._valid(job):
                return
            if src not in {"vi", "zh"}:
                raise RuntimeError("Could not confidently recognize Vietnamese or Chinese; please speak a complete phrase")
            tgt = "zh" if src == "vi" else "vi"
        transcript = self.transcribe_audio(job.audio, pair=(src, tgt))
        asr_ms = (time.perf_counter() - stage) * 1000
        self._trace("asr_end", job, asr_ms=asr_ms)
        # Validate each utterance independently; legitimate repeated commands are allowed.
        transcript = AntiHallucinationFilter().validate(transcript)
        if not transcript:
            raise RuntimeError("ASR returned empty or rejected text")
        if not self._valid(job):
            return
        self._emit("on_language_detected", src, tgt)
        self._emit("on_transcription", transcript, asr_ms)
        stage = time.perf_counter()
        self._trace("translation_start", job)
        translated = self.nmt.translate(transcript, src_lang=src, tgt_lang=tgt)
        nmt_ms = (time.perf_counter() - stage) * 1000
        self._trace("translation_end", job, nmt_ms=nmt_ms)
        if not translated:
            raise RuntimeError("NMT returned an empty translation")
        if not self._valid(job):
            return
        self._emit("on_translation", transcript, translated, nmt_ms)
        record = {"pair": f"{src}-{tgt}", "transcript": transcript, "translation": translated,
                  "auto_detect_language": job.auto_detect_language,
                  "language_confidence": confidence, "language_detection_ms": detection_ms,
                  "asr_ms": asr_ms, "nmt_ms": nmt_ms,
                  "queue_wait_ms": (started - job.queued_at) * 1000,
                  "asr_backend": (self.asr_vi if src == "vi" else self.asr_zh)._backend,
                  "nmt_backend": self.nmt.last_backend, "tts_backend": self.tts.tts.last_backend,
                  "physical_device_e2e": False, "playback_enabled": self.playback_enabled,
                  "playback_started": False}
        audio, speech = self.synthesize_speech(translated, tgt, record=record, job=job)
        if audio is None or not len(audio) or not np.isfinite(audio).all():
            raise RuntimeError("TTS did not produce a valid speech waveform")
        if not self._valid(job):
            return
        total_ms = (time.monotonic() - job.speech_ended_at) * 1000
        record.update(speech)
        record["speech_end_to_waveform_ms"] = total_ms
        self.results.append(record)
        self._trace("waveform_ready", job, record=record, audio=audio)
        self._emit("on_result", record)
        self._emit("on_latency", asr_ms, nmt_ms, speech["tts_ms"], total_ms)
        if speech["playback_streamed"]:
            self._emit("on_audio_output", audio)
        else:
            self._play_audio(audio, record=record, job=job)
        self._trace("inference_end", job, record=record)

    def synthesize_speech(self, text, lang, record=None, job=None, expected_context=None):
        """Play each phrase when ready; retain one complete WAV for export/replay."""
        generation, conversation = expected_context if expected_context is not None else self.response_context

        def check_cancelled():
            if ((generation, conversation) != self.response_context
                    or (job is not None and not self._valid(job))):
                raise CancelledError("Speech response cancelled")

        check_cancelled()
        cache_enabled = self.tts.tts.cache_enabled
        start = time.perf_counter()
        self._trace("tts_start", job)
        if len(speech_segments(text, lang)) <= 1:
            self._trace("tts_chunk_start", job, chunk_index=0)
            audio = self.tts.synthesize_stream(text, lang=lang)
            self._trace("tts_chunk_end", job, chunk_index=0, first_waveform=True)
            check_cancelled()
            elapsed = (time.perf_counter() - start) * 1000
            self._trace("tts_end", job, tts_ms=elapsed)
            return audio, {"tts_ms": elapsed, "tts_wall_ms": elapsed, "tts_first_chunk_ms": elapsed,
                           "tts_chunk_count": 1, "playback_streamed": False,
                           "tts_backend": self.tts.tts.last_backend,
                           "tts_chunk_backends": [self.tts.tts.last_backend], "tts_cache_enabled": cache_enabled}
        chunks, backends = [], []
        compute_ms, first_ms = 0.0, None
        previous = None
        chunk_index = 0
        stream = iter(self.tts.iter_audio(text, lang=lang))

        try:
            while True:
                check_cancelled()
                stage = time.perf_counter()
                self._trace("tts_chunk_start", job, chunk_index=chunk_index)
                try:
                    chunk = next(stream)
                except StopIteration:
                    self._trace("tts_chunk_end", job, chunk_index=chunk_index,
                                first_waveform=False, exhausted=True)
                    break
                compute_ms += (time.perf_counter() - stage) * 1000
                self._trace("tts_chunk_end", job, chunk_index=chunk_index,
                            first_waveform=first_ms is None)
                chunk_index += 1
                check_cancelled()
                if first_ms is None:
                    first_ms = (time.perf_counter() - start) * 1000
                chunks.append(chunk)
                backends.append(self.tts.tts.last_backend)
                if self.playback_enabled:
                    # Keep at most one future phrase queued; never overflow the playback queue.
                    while previous is not None and not previous.started.wait(0.02):
                        check_cancelled()
                        if previous.done.is_set():
                            if previous.error:
                                raise RuntimeError(previous.error)
                            raise CancelledError("Queued speech was cancelled")
                    check_cancelled()
                    previous = self._play_audio(chunk, record=record, job=job, emit_output=False,
                                                expected_context=(generation, conversation))
        except Exception:
            if previous is not None:
                with self._conversation_lock:
                    # Late native synthesis must not revoke a newer response.
                    if (generation, conversation) == (self._generation, self._conversation):
                        self.playback.cancel()
            raise
        audio = np.concatenate(chunks)
        self._trace("tts_end", job, tts_ms=compute_ms)
        return audio, {"tts_ms": compute_ms,
            "tts_wall_ms": (time.perf_counter() - start) * 1000, "tts_first_chunk_ms": first_ms,
            "tts_chunk_count": len(chunks), "playback_streamed": self.playback_enabled,
            "tts_chunk_backends": backends, "tts_backend": backends[0] if len(set(backends)) == 1 else "mixed",
            "tts_cache_enabled": cache_enabled}

    def _playback_error(self, message):
        self._emit("on_status", f"error: Playback failed: {message}")

    def _play_audio(self, audio, sample_rate=24000, record=None, job=None, emit_output=True, expected_context=None):
        with self._conversation_lock:
            if expected_context is not None and expected_context != (self._generation, self._conversation):
                raise CancelledError("Speech response cancelled before playback")
            if job and not self._valid(job):
                return None
            def started(at):
                if record is not None and not record["playback_started"]:
                    record["playback_started"] = True
                    record["playback_timing"] = "driver_clock_and_latency_estimate"
                    record["speech_end_to_playback_ms"] = (at - job.speech_ended_at) * 1000
                    self._trace("playback_start", job, record=record,
                                driver_estimated_start_monotonic_s=at)
            ticket = (self.playback.play(audio, sample_rate, self.speaker_device, on_started=started)
                      if self.playback_enabled else None)
        if ticket is not None:
            self._trace("playback_queued", job, record=record, ticket=ticket)
        if emit_output:
            self._emit("on_audio_output", audio)
        return ticket
