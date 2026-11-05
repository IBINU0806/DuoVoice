"""Serial, cancellable real-device playback with the exact rendered reference."""
from dataclasses import dataclass, field
import queue
import threading
import time

import numpy as np
try:
    import sounddevice as sd
except (ImportError, OSError):
    sd = None

from audio.preprocess import AudioPreprocessor


@dataclass
class PlaybackTicket:
    done: threading.Event = field(default_factory=threading.Event)
    started: threading.Event = field(default_factory=threading.Event)
    error: str | None = None
    cancelled: bool = False


class PlaybackManager:
    def __init__(self, reference_callback, error_callback=None, reference_reset_callback=None):
        self.reference_callback = reference_callback
        self.error_callback = error_callback
        self.reference_reset_callback = reference_reset_callback
        self._reference_lock = threading.Lock()
        self._queue = queue.Queue(maxsize=8)
        self._reference_queue = queue.Queue(maxsize=256)
        self._lock = threading.Lock()
        self._generation = 0
        self._closed = False
        self._playing = threading.Event()
        self._worker = None
        self._reference_worker = None
        self._active_stream = None

    @property
    def is_playing(self):
        return self._playing.is_set()

    def play(self, audio, sample_rate, device=None, on_started=None):
        if sd is None:
            raise RuntimeError("sounddevice is unavailable; no playback was performed")
        wave = np.asarray(audio, np.float32)
        if wave.ndim > 1:
            wave = wave.mean(axis=1)
        if not len(wave) or not np.isfinite(wave).all() or sample_rate <= 0:
            raise ValueError("Invalid playback waveform/sample rate")
        wave = np.clip(wave, -0.95, 0.95)
        ticket = PlaybackTicket()
        with self._lock:
            if self._closed:
                raise RuntimeError("Playback manager is closed")
            if self._worker is None or not self._worker.is_alive():
                self._reference_worker = threading.Thread(target=self._feed_references, daemon=True)
                self._reference_worker.start()
                self._worker = threading.Thread(target=self._run, daemon=True)
                self._worker.start()
            try:
                self._queue.put_nowait((wave.copy(), sample_rate, device, self._generation, ticket, on_started))
            except queue.Full:
                raise RuntimeError("Playback backlog is full; speech was not queued")
        return ticket

    def cancel(self):
        with self._lock:
            self._generation += 1
            stream = self._active_stream
            while True:
                try:
                    item = self._queue.get_nowait()
                    item[4].cancelled = True
                    item[4].done.set()
                    self._queue.task_done()
                except queue.Empty:
                    break
        if stream is not None:
            try:
                stream.abort()
            except Exception:
                # The writer may already have closed the stream concurrently.
                pass
        if self.reference_reset_callback is not None:
            # Serialize reset after any in-flight feed. Old queued generations
            # must not repopulate AEC with audio revoked by this interruption.
            with self._reference_lock:
                self.reference_reset_callback()

    def close(self):
        self.cancel()
        self._closed = True
        if self._worker and self._worker is not threading.current_thread():
            self._worker.join(2)
        if self._reference_worker and self._reference_worker is not threading.current_thread():
            self._reference_worker.join(2)

    def _feed_references(self):
        while not self._closed or not self._reference_queue.empty():
            try:
                wave, rate, timestamp, ticket, generation = self._reference_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                # Resampling and AEC locking never run in the PortAudio callback.
                with self._reference_lock:
                    if generation == self._generation:
                        self.reference_callback(wave, sample_rate=rate, timestamp=timestamp)
            except Exception as exc:
                ticket.error = f"Render reference processing failed: {exc}"
                if self.error_callback:
                    self.error_callback(ticket.error)
            finally:
                self._reference_queue.task_done()

    def _run(self):
        while not self._closed:
            try:
                item = self._queue.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                self._render(*item)
            except Exception as exc:
                self.cancel()
                item[4].error = str(exc)
                if self.error_callback:
                    self.error_callback(str(exc))
            finally:
                if item[3] != self._generation:
                    item[4].cancelled = True
                self._playing.clear()
                item[4].done.set()
                self._queue.task_done()

    def _render(self, wave, sample_rate, device, generation, ticket, on_started):
        if generation != self._generation:
            ticket.cancelled = True
            return
        info = sd.query_devices(device, "output")
        rate = int(info["default_samplerate"])
        channels = min(2, int(info["max_output_channels"]))
        if channels < 1:
            raise RuntimeError("Selected device has no audio output")
        wave = AudioPreprocessor().resample(wave, sample_rate, rate)
        interleaved = np.repeat(wave[:, None], channels, axis=1)
        # Pa_WriteStream performs buffering in native code and releases the GIL.
        # A Python real-time callback was unreliable during concurrent model/DSP work.
        stream = None
        try:
            with sd.OutputStream(samplerate=rate, channels=channels, dtype="float32",
                                 blocksize=0, device=device, latency="high") as stream:
                with self._lock:
                    if generation != self._generation or self._closed:
                        ticket.cancelled = True
                        return
                    self._active_stream = stream
                self._playing.set()
                render_time = stream.time + stream.latency
                scheduled = time.monotonic() + stream.latency
                self._reference_queue.put_nowait((wave.copy(), rate, render_time, ticket, generation))
                # Some Windows drivers do not unblock a long Pa_WriteStream on
                # abort. Bound each native write to 100 ms for interruption.
                window = max(1, int(rate * 0.1))
                for offset in range(0, len(interleaved), window):
                    if generation != self._generation or self._closed:
                        ticket.cancelled = True
                        return
                    try:
                        underflow = stream.write(interleaved[offset:offset + window])
                    except Exception:
                        if generation != self._generation or self._closed:
                            ticket.cancelled = True
                            return
                        raise
                    if generation != self._generation or self._closed:
                        ticket.cancelled = True
                        return
                    if underflow:
                        raise RuntimeError("Native output stream reported output underflow")
                    if not ticket.started.is_set():
                        ticket.started.set()
                        if on_started:
                            # Driver-clock estimate, not acoustic onset.
                            on_started(scheduled)
        finally:
            with self._lock:
                if self._active_stream is stream:
                    self._active_stream = None
