#!/usr/bin/env python3
"""
OneVoice — Real-Time Speech Translation Demo
PC Microphone → VAD → Noise Suppression → PhoWhisper/Whisper ASR (Vietnamese/Chinese)
→ NLLB NMT (vi↔zh) → local Piper TTS → Speaker Output

Usage:
    python app.py                     # Use system default microphone
    python app.py --mic-device 21     # Use specific device (e.g., #21 for Microphone Array 3 @ 16kHz)
    python app.py --list-devices      # List all audio devices and exit
    python app.py --pair zh-vi         # Translate Chinese speech into Vietnamese
    python app.py --pair auto          # Detect Vietnamese/Chinese per utterance (default)

Press Ctrl+C to exit.
"""
import time
import numpy as np
import threading
import sys
import argparse

try:
    import sounddevice as sd
    HAS_SOUNDDEVICE = True
except (ImportError, Exception):
    sd = None
    HAS_SOUNDDEVICE = False

from pipeline import OneVoicePipeline
from config import cfg, SAMPLE_RATE, CHUNK_DURATION_MS


class OneVoiceApp:
    """Main application — orchestrates microphone capture and pipeline."""

    def __init__(self, mic_device: int | None = None):
        print("=" * 56)
        print("  ONEVOICE — Real-Time Speech Translation")
        direction = "VI ⇄ ZH (AUTO)" if cfg.auto_detect_language else f"{cfg.src_lang.upper()} → {cfg.tgt_lang.upper()}"
        print(f"  {direction}  |  {cfg.target_platform}")
        print("=" * 56)

        self.mic_device = mic_device if mic_device is not None else cfg.mic_device
        self.pipeline = OneVoicePipeline()
        self.is_running = False

        # Wire streaming interim callbacks
        self.pipeline.on_interim_transcription = lambda text: print(f"\r[Streaming ASR] 🗣️  {text}...", end="", flush=True)
        self.pipeline.on_interim_translation = lambda s, t: print(f"\r[Streaming NMT] ⚡  {t}...", end="", flush=True)

        # Audio stream handle
        self._stream = None

    def start(self) -> int:
        """Run microphone capture; return a failure status after cleanup on errors."""
        self.is_running = True
        try:
            if not HAS_SOUNDDEVICE or sd is None:
                raise RuntimeError("sounddevice is unavailable; use run_cli.bat with the configured environment")
            print("[OneVoice] Waiting for ASR/NMT warm-up before opening the microphone...")
            self.pipeline.wait_until_ready()
            self.pipeline.start_pipeline()

            # List available audio devices
            self._list_devices()

            # Calculate chunk size
            chunk_samples = int(SAMPLE_RATE * CHUNK_DURATION_MS / 1000.0)  # 480 samples @ 16kHz, 30ms

            print(f"\n[Microphone] Opening stream: {SAMPLE_RATE} Hz, {CHUNK_DURATION_MS} ms chunks, mono")
            source_language = ("Vietnamese or Chinese" if self.pipeline.auto_detect_language
                               else {"vi": "Vietnamese", "zh": "Chinese"}[cfg.src_lang])
            print(f"[Microphone] Speak {source_language} into your mic. Press Ctrl+C to exit.\n")

            # Diagnostic: track callback health
            self._cb_healthy = False
            self._cb_start_time = time.time()

            # Running mic-level average for the "too quiet" warning
            self._level_sum = 0.0
            self._level_count = 0
            self._level_warned = False

            in_channels = 1
            if self.mic_device is not None:
                try:
                    info = sd.query_devices(self.mic_device)
                    in_channels = min(2, max(1, info.get("max_input_channels", 1)))
                except Exception:
                    in_channels = 1

            self._stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=in_channels,
                dtype="float32",
                blocksize=chunk_samples,
                callback=self._audio_callback,
                device=self.mic_device,
                latency="low",  # Windows WASAPI needs explicit latency hint
            )
            self._stream.start()
            print("[Microphone] Stream started — waiting for audio data...\n")

            # Keep main thread alive with health check
            while self.is_running:
                time.sleep(0.1)
                # Warn if no callback within 3 seconds of stream start
                if not self._cb_healthy and (time.time() - self._cb_start_time) > 3.0:
                    print("[Microphone] ⚠ WARNING: No audio callback after 3s!\n"
                          "  → Check: is the correct mic selected? Is it muted in Windows?\n"
                          "  → Try: python app.py --list-devices to find your actual mic\n"
                          "  → Try: python app.py --mic-device <number> for a different device\n")
                    self._cb_start_time = float('inf')  # only warn once

                # Warn if mic level is too low (wrong device / low gain)
                if (not self._level_warned and self._level_count > 50
                        and (time.time() - self._cb_start_time) > 5.0):
                    avg = self._level_sum / max(1, self._level_count)
                    if avg < 0.01:
                        self._level_warned = True
                        print("\n[Microphone] ⚠ WARNING: Mic level is very low "
                              f"(avg {avg:.4f}, want ≥ 0.01).\n"
                              "  → Likely the wrong input device or low gain.\n"
                              "  → Try: python app.py --list-devices, then --mic-device <n>\n"
                              "  → Windows: Settings → System → Sound → Input → pick your mic & raise volume\n")

        except KeyboardInterrupt:
            print("\n[OneVoice] Shutting down …")
        except Exception as e:
            print(f"\n[OneVoice] Fatal error: {e}")
            import traceback
            traceback.print_exc()
            return 1
        finally:
            self.stop()
        return 0

    def stop(self):
        """Clean shutdown."""
        self.is_running = False
        if self._stream is not None:
            try:
                try:
                    self._stream.stop()
                finally:
                    self._stream.close()
            except Exception:
                pass
            self._stream = None
        self.pipeline.close()
        print("[OneVoice] Stopped.")

    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status):
        """sounddevice callback — called every 30 ms with a new audio chunk."""
        if status:
            print(f"[Microphone] Warning: {status}")

        # First callback confirmation (proves audio pipeline is alive)
        if not hasattr(self, '_cb_count'):
            self._cb_count = 0
            self._cb_first = True
        if self._cb_count == 0 and getattr(self, '_cb_first', False):
            self._cb_first = False
            self._cb_healthy = True
            print("[Microphone] ✓ First audio callback received — mic is live!\n")

        if not self.is_running:
            return

        # indata shape: (frames, channels) — downmix to mono float32
        if indata.ndim > 1 and indata.shape[1] > 1:
            audio_chunk = indata.mean(axis=1).astype(np.float32)
        elif indata.ndim > 1:
            audio_chunk = indata[:, 0].copy().astype(np.float32)
        else:
            audio_chunk = indata.copy().astype(np.float32)

        self._cb_count += 1

        # Running level average (cheap — chunk is only ~480 samples)
        rms = float(np.sqrt(np.mean(audio_chunk**2)))
        self._level_sum += rms
        self._level_count += 1

        # Quick level peek every ~1s (every 30th callback)
        if self._cb_count % 30 == 0:
            bar = '#' * min(40, int(rms * 2000))
            print(f"\r[Mic] level: {rms:.4f} |{bar:<40}|  (device default)  ", end='', flush=True)

        self.pipeline.put_audio_frame(indata.copy(), stream_time=time_info.inputBufferAdcTime)

    def _list_devices(self):
        """Print available audio input devices."""
        try:
            devices = sd.query_devices()
            print("\n[Microphone] Available input devices:")
            for i, dev in enumerate(devices):
                if dev["max_input_channels"] > 0:
                    print(f"  [{i}] {dev['name']} (in: {dev['max_input_channels']}, "
                          f"default_sr: {int(dev['default_samplerate'])} Hz)")
            if self.mic_device is not None:
                dev_info = sd.query_devices(device=self.mic_device)
                print(f"  → Using device [{self.mic_device}]: {dev_info['name']}\n")
            else:
                default_in = sd.query_devices(kind="input")
                print(f"  → Using system default: {default_in['name']}\n")
        except Exception:
            print("[Microphone] Could not query devices.\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="OneVoice — Real-Time Speech Translation (VI ↔ ZH)"
    )
    parser.add_argument(
        "--mic-device", type=int, default=None,
        help="Microphone device index (use --list-devices to see available devices). "
             "Defaults to system default if not specified."
    )
    parser.add_argument(
        "--list-devices", action="store_true",
        help="List all audio input devices and exit."
    )
    parser.add_argument("--pair", choices=["auto", "vi-zh", "zh-vi"], default="auto",
                        help="Detect Vietnamese/Chinese per utterance, or force a direction (default: auto).")
    parser.add_argument("--barge-in", action="store_true", help="Experimental cancel-on-speech; calibrate AEC first")
    parser.add_argument("--aec-delay-ms", type=float, default=0.0, help="Measured speaker-to-microphone reference delay")
    parser.add_argument("--dual-mic", action="store_true", help="Use calibrated independent microphone channels for beamforming")
    args = parser.parse_args(argv)
    if args.aec_delay_ms < 0:
        parser.error("--aec-delay-ms cannot be negative")
    cfg.enable_barge_in = args.barge_in
    cfg.aec_delay_ms = args.aec_delay_ms
    cfg.enable_beamforming = args.dual_mic
    cfg.auto_detect_language = args.pair == "auto"
    if not cfg.auto_detect_language:
        cfg.src_lang, cfg.tgt_lang = args.pair.split("-")
        cfg.active_lang_pair = (cfg.src_lang, cfg.tgt_lang)

    if not HAS_SOUNDDEVICE or sd is None:
        print("[Microphone] Error: sounddevice is unavailable; use run_cli.bat with the configured environment.")
        return 1

    if args.list_devices:
        devices = sd.query_devices()
        print("Available audio input devices:")
        for i, dev in enumerate(devices):
            if dev["max_input_channels"] > 0:
                print(f"  [{i}] {dev['name']} (in: {dev['max_input_channels']}, "
                      f"default_sr: {int(dev['default_samplerate'])} Hz)")
        default_in = sd.query_devices(kind="input")
        print(f"\nSystem default input: [{sd.default.device[0]}] {default_in['name']}")
        return 0

    app = OneVoiceApp(mic_device=args.mic_device)
    return app.start()


if __name__ == "__main__":
    sys.exit(main())
