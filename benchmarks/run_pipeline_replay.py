"""Replay real WAVs through the actual live capture/segmentation/inference pipeline.

Default mode generates speech WAVs without using the physical speaker. This is
not an acoustic duplex test, a Qualcomm benchmark, or a translation-quality score.
"""
import argparse
from datetime import datetime, timezone
import importlib.metadata
import hashlib
import json
from pathlib import Path
import platform
import statistics
import sys
import time

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import OneVoicePipeline
from dataset_loader import btc_data


def source_snapshot():
    files = ["pipeline.py", "asr/phowhisper.py", "asr/whisper.py", "nmt/nllb.py",
             "tts/cosyvoice.py", "audio/aec.py", "audio/playback.py", "config.py"]
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in files}


def wait_idle(pipeline, timeout=120):
    deadline = time.monotonic() + timeout
    while pipeline.audio_queue.unfinished_tasks or pipeline.utterance_queue.unfinished_tasks:
        if time.monotonic() > deadline:
            raise TimeoutError("The real pipeline did not finish its queued work")
        time.sleep(0.05)


def run(pairs, limit, output, playback=False, realtime=True):
    if limit < 1:
        raise ValueError("limit must be positive")
    output = Path(output)
    source_versions = source_snapshot()
    output.parent.mkdir(parents=True, exist_ok=True)
    audio_dir = output.parent / f"{output.stem}_audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    pipeline = OneVoicePipeline(playback_enabled=playback)
    failures = []
    pipeline.on_status = lambda status: (print(status, flush=True), failures.append(status) if status.startswith(("error:", "overload:")) else None)
    started = time.monotonic()
    warmup_ms = None
    inputs = []

    def save_audio(audio):
        index = len(pipeline.results)
        path = audio_dir / f"{index:03d}.wav"
        try:
            sf.write(path, audio, 24000)
            pipeline.results[-1]["output_wav"] = str(path.resolve())
        except Exception as exc:
            failures.append(f"Could not save generated speech WAV: {exc}")

    pipeline.on_audio_output = save_audio
    try:
        if not pipeline.wait_until_ready(180):
            raise TimeoutError("Model warm-up timed out")
        warmup_ms = (time.monotonic() - started) * 1000
        pipeline.tts.tts.cache_enabled = False
        pipeline.start_pipeline()
        for pair in pairs:
            src, tgt = pair.split("-")
            pipeline.set_language_pair(src, tgt)
            samples = [s for s in btc_data.load_samples(pair) if s.get("source_audio")][:limit]
            if not samples:
                raise RuntimeError(f"No real WAV samples for {pair}")
            for sample in samples:
                audio, rate = sf.read(sample["source_audio"], dtype="float32")
                audio = pipeline.preprocessor.resample(audio, rate, 16000)
                if audio.ndim > 1:
                    audio = audio.mean(axis=1)
                # The silence is only an endpoint delimiter, never an ASR prediction.
                stream = np.concatenate([audio, np.zeros(16000, np.float32)])
                before = len(pipeline.results)
                wall_start = time.monotonic()
                for offset in range(0, len(stream), 480):
                    if realtime:
                        remaining = wall_start + offset / 16000 - time.monotonic()
                        if remaining > 0:
                            time.sleep(remaining)
                    frame = stream[offset:offset + 480]
                    # Fast replay uses backpressure explicitly; microphone capture cannot.
                    if not realtime:
                        while pipeline.audio_queue.full():
                            time.sleep(0.005)
                    if not pipeline.put_audio_frame(frame):
                        raise RuntimeError("Input frame rejected")
                wait_idle(pipeline)
                generated = len(pipeline.results) - before
                inputs.append({"id": sample["id"], "pair": pair, "source_audio": sample["source_audio"],
                               "duration_s": len(audio) / 16000, "generated_segments": generated,
                               "reference_source": sample["source"], "reference_target": sample["target"]})
                if generated < 1:
                    failures.append(f"No translated speech generated for {pair}/{sample['id']}")
                print(f"{pair}/{sample['id']}: {generated} real translated speech segment(s)", flush=True)
        if playback:
            deadline = time.monotonic() + 120
            while pipeline.playback.is_playing or pipeline.playback._queue.unfinished_tasks:
                if time.monotonic() > deadline:
                    raise TimeoutError("Physical playback did not finish")
                time.sleep(0.05)
    except Exception as exc:
        failures.append(f"{type(exc).__name__}: {exc}")
    finally:
        pipeline.close()
    latencies = [r["speech_end_to_waveform_ms"] for r in pipeline.results]
    if source_versions != source_snapshot():
        failures.append("Runtime source changed during measurement; repeat this run")
    if playback and any(not row["playback_started"] for row in pipeline.results):
        failures.append("Not all generated speech reached the native output stream")
    report = {"schema": 1, "created_at_utc": datetime.now(timezone.utc).isoformat(),
              "runtime": {"python": sys.version, "platform": platform.platform(),
                          "source_sha256": source_versions,
                          "packages": {name: importlib.metadata.version(name) for name in
                                       ["torch", "transformers", "faster-whisper", "piper-tts", "onnxruntime"]}},
              "real_models": True, "tts_cache_enabled": False, "physical_playback_requested": playback,
              "physical_microphone": False, "physical_qdc_device": False,
              "acoustic_full_duplex_verified": False, "realtime_input_pacing": realtime,
              "warmup_ms": warmup_ms, "input_frames_dropped": pipeline._queue_drops,
              "utterances_rejected": pipeline._utterance_drops,
              "mean_speech_end_to_waveform_ms": statistics.mean(latencies) if latencies else None,
              "failures": failures, "passed": bool(inputs) and bool(pipeline.results) and not failures,
              "inputs": inputs, "results": pipeline.results,
              "measurement_note": "WAV replay through live software pipeline. Includes endpoint/queue waits only with realtime pacing; speaker DAC scheduling is not acoustic onset. No quality or Snapdragon E2E claim."}
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {output}; passed={report['passed']}", flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", choices=["vi-zh", "zh-vi", "both"], default="both")
    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--playback", action="store_true")
    parser.add_argument("--fast", action="store_true", help="No realtime pacing; latency is not post-speech latency")
    parser.add_argument("--output", type=Path, default=ROOT / "benchmarks" / "pipeline_verified.json")
    args = parser.parse_args()
    pairs = ["vi-zh", "zh-vi"] if args.pair == "both" else [args.pair]
    report = run(pairs, args.limit, args.output, args.playback, not args.fast)
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
