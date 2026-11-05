"""Three quiet real-device playback cancellation trials; no mocks or model loads."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from audio.aec import AcousticEchoCanceller
from audio.playback import PlaybackManager, sd


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run():
    output = Path(__file__).resolve().parent
    report_path = output / "native_interrupt.json"
    if report_path.exists():
        raise FileExistsError(f"Refusing to overwrite {report_path}")
    source = ROOT / "benchmarks" / "pipeline_final_bounded_verified_audio" / "001.wav"
    source_wave, source_rate = sf.read(source, dtype="float32")
    if source_wave.ndim > 1:
        source_wave = source_wave.mean(axis=1)
    source_peak = float(np.max(np.abs(source_wave), initial=0.0))
    if source_peak <= 0:
        raise ValueError("Source WAV is silent")
    quiet = source_wave * min(0.08 / source_peak, 1.0)
    repeats = int(np.ceil(20 * source_rate / len(quiet)))
    waveform = np.tile(quiet, repeats)[:20 * source_rate].astype(np.float32, copy=False)

    aec = AcousticEchoCanceller()
    callback_errors = []
    manager = PlaybackManager(
        reference_callback=aec.feed_playback_reference,
        error_callback=callback_errors.append,
        reference_reset_callback=aec.clear_playback_reference,
    )
    try:
        try:
            default_output = sd.query_devices(None, "output") if sd is not None else None
            default_error = None
        except Exception as exc:
            default_output = None
            default_error = f"{type(exc).__name__}: {exc}"
        trials = []
        for index in range(1, 4):
            started_utc = datetime.now(timezone.utc).isoformat()
            trial = {
                "trial": index,
                "started_at_utc": started_utc,
                "source_wav": str(source),
                "source_wav_sha256": sha256(source),
                "source_sample_rate": int(source_rate),
                "played_sample_rate": int(source_rate),
                "played_duration_s": len(waveform) / source_rate,
                "played_peak_amplitude": float(np.max(np.abs(waveform), initial=0.0)),
                "ticket_started": False,
                "ticket_done": False,
                "cancelled": False,
                "error": None,
                "cancel_to_writer_done_ns": None,
                "cancel_to_writer_done_ms": None,
                "aec_reference_entries_after_reset": None,
            }
            ticket = None
            try:
                ticket = manager.play(waveform, source_rate, device=None)
                trial["ticket_started"] = ticket.started.wait(20.0)
                cancel_ns = time.perf_counter_ns()
                manager.cancel()
                done = ticket.done.wait(5.0)
                done_ns = time.perf_counter_ns() if done else None
                trial.update({
                    "ticket_done": bool(done),
                    "cancelled": bool(ticket.cancelled),
                    "error": ticket.error,
                    "cancel_to_writer_done_ns": done_ns - cancel_ns if done_ns is not None else None,
                    "cancel_to_writer_done_ms": (done_ns - cancel_ns) / 1e6 if done_ns is not None else None,
                })
            except Exception as exc:
                trial["error"] = f"{type(exc).__name__}: {exc}"
                if ticket is not None:
                    cancel_ns = time.perf_counter_ns()
                    manager.cancel()
                    if ticket.done.wait(5.0):
                        done_ns = time.perf_counter_ns()
                        trial["ticket_done"] = True
                        trial["cancelled"] = bool(ticket.cancelled)
                        trial["cancel_to_writer_done_ns"] = done_ns - cancel_ns
                        trial["cancel_to_writer_done_ms"] = (done_ns - cancel_ns) / 1e6
            with aec._lock:
                trial["aec_reference_entries_after_reset"] = len(aec._references)
            trial["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
            trials.append(trial)

        modules = ("audio/playback.py", "audio/aec.py", "audio/preprocess.py")
        report = {
            "schema": 1,
            "started_at_utc": trials[0]["started_at_utc"],
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "host": platform.platform(),
            "python": sys.version,
            "host_concurrency_context": "Parent reported cloud preparation running concurrently; no CPU isolation or load control applied.",
            "device_selection": "Actual sounddevice default output (device=None); no mock or fallback.",
            "default_output_metadata": default_output,
            "default_output_query_error": default_error,
            "sounddevice_available": sd is not None,
            "runtime_module_sha256": {name: sha256(ROOT / name) for name in modules},
            "source_wav": str(source),
            "source_wav_sha256": sha256(source),
            "waveform_peak_amplitude": float(np.max(np.abs(waveform), initial=0.0)),
            "aec_feed_callback_errors": callback_errors,
            "trials": trials,
            "acoustic_stop_measured": False,
            "quality_score_measured": False,
        }
        report["passed_real_device_gates"] = bool(trials) and all(
            trial["ticket_started"]
            and trial["ticket_done"]
            and trial["cancelled"]
            and trial["error"] is None
            and trial["aec_reference_entries_after_reset"] == 0
            for trial in trials
        )
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2), flush=True)
        return report["passed_real_device_gates"]
    finally:
        manager.close()


if __name__ == "__main__":
    if not run():
        raise SystemExit("One or more real-device cancellation gates failed; see native_interrupt.json")
