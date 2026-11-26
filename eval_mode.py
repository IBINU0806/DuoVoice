"""OVAC Windows CLI for the submitted DuoVoice utterance pipeline."""
import argparse
import contextlib
import csv
import ctypes
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import re
import shutil
import sys
import threading
import time
import traceback
import wave
from datetime import datetime


HEADER = ["id", "status", "output_text", "message", "duration_ms"]
PAIRS = {"vi2zh": ("vi", "zh"), "zh2vi": ("zh", "vi")}
TEAM = "C.T.L.B.T"


def single_line(value):
    return " ".join(str(value).split())


def read_manifest(inputs):
    path = inputs / "manifest.csv"
    rows = []
    seen = set()
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != ["id", "audio", "direction"]:
            raise ValueError("Expected manifest header id,audio,direction")
        for sentence, audio, direction in reader:
            if (not re.fullmatch(r"[A-Za-z0-9_]+", sentence) or Path(sentence).is_reserved()
                    or sentence.lower() in seen):
                raise ValueError(f"Invalid or duplicate Windows sentence ID: {sentence}")
            source = (inputs / audio).resolve()
            if Path(audio).anchor or not source.is_relative_to(inputs):
                raise ValueError(f"Audio path outside input: {audio}")
            seen.add(sentence.lower())
            rows.append((sentence, source, direction))
    return rows, hashlib.sha256(path.read_bytes()).hexdigest()


@contextlib.contextmanager
def exclusive_output(output):
    # A named kernel mutex vanishes on process exit, including forced termination.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    key = hashlib.sha256(str(output).casefold().encode()).hexdigest()
    handle = kernel.CreateMutexW(None, False, "Local\\DuoVoiceEval_" + key)
    occupied = ctypes.get_last_error() == 183
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if occupied:
            raise RuntimeError("Another evaluation is using this output directory")
        kernel.SetThreadExecutionState(0x80000003)  # continuous, display and system required
        yield
    finally:
        kernel.SetThreadExecutionState(0x80000000)
        kernel.CloseHandle(ctypes.c_void_p(handle))


def durable(stream):
    stream.flush()
    os.fsync(stream.fileno())


def write_marker(path, value):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(value + "\n")
        durable(stream)
    tmp.replace(path)


def prepare_output(output, rows, digest):
    output.mkdir(parents=True, exist_ok=True)
    started = output / "STARTED"
    result = output / "result.csv"
    if not started.exists():
        for child in output.iterdir():
            if not child.resolve().is_relative_to(output) or child.is_junction() or child.is_symlink():
                raise ValueError(f"Refusing linked output entry: {child}")
        for child in output.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        (output / "audio").mkdir()
        (output / "log.txt").touch()
        with result.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerow(HEADER)
            durable(stream)
        write_marker(started, json.dumps({"manifest_sha256": digest, "time": time.time()}))
    meta = json.loads(started.read_text(encoding="utf-8"))
    if digest != meta["manifest_sha256"]:
        raise ValueError("Manifest changed. Use a fresh output directory.")
    # LF cannot occur inside a cell. Recover a final torn append after power loss.
    data = result.read_bytes()
    if not data.endswith(b"\n"):
        with result.open("r+b") as stream:
            stream.truncate(data.rfind(b"\n") + 1)
            durable(stream)
    with result.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != HEADER:
            raise ValueError("Invalid result.csv header on resume")
        previous = list(reader)
    if [r["id"] for r in previous] != [r[0] for r in rows[:len(previous)]]:
        raise ValueError("Existing results do not match manifest order")
    for row in previous:
        if row["status"] == "ok" and not (output / "audio" / (row["id"] + ".wav")).is_file():
            raise ValueError(f"Missing committed WAV for {row['id']}")
    return previous, meta["time"]


def export_pcm(speech, rate):
    import numpy as np
    import torch
    from scipy.signal import resample_poly
    from torchaudio.functional import loudness

    # BS.1770 uses 400 ms measurement blocks. Padding is for metering only.
    measured = np.pad(speech, (0, max(0, round(0.4 * rate) - len(speech))))
    level = loudness(torch.from_numpy(measured)[None, :], rate).item()
    peak = max(np.max(np.abs(speech)), np.max(np.abs(resample_poly(speech, 4, 1))))
    ceiling = 10 ** (-1.05 / 20) / peak
    gain = min(10 ** ((-23 - level) / 20), ceiling) if np.isfinite(level) else ceiling
    return np.rint(speech * (32768 * gain)).astype("<i2")


def translate_file(pipeline, source, pair, destination):
    import numpy as np
    from asr.phowhisper import StreamingASR
    from audio.preprocess import AudioPreprocessor
    from pipeline import Utterance

    with wave.open(str(source), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError("Expected mono PCM16 WAV at 16000 Hz")
        frames = wav.getnframes()
        pcm = wav.readframes(frames)
        if len(pcm) != frames * 2:
            raise ValueError("Truncated WAV data")
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    # Each file is an independent capture. Keep the demo's actual frontend and VAD.
    pipeline.set_language_pair(*pair)
    pipeline.preprocessor = AudioPreprocessor()
    pipeline.aec.reset()
    pipeline.asr = StreamingASR(asr_engine=pipeline.asr_vi if pair[0] == "vi" else pipeline.asr_zh)
    segments = []
    pipeline.asr.on_utterance = lambda samples, reason: segments.append(samples)
    for offset in range(0, len(audio), 480):
        pipeline._process_chunk(audio[offset:offset + 480], pair=pair, auto_detect_language=False)
    # Simulate the quiet microphone after the last sample, using the demo endpoint.
    for _ in range(1 + pipeline.asr._endpoint_silence_samples // 480):
        pipeline._process_chunk(np.zeros(480, np.float32), pair=pair, auto_detect_language=False)
    if not segments:
        return "empty", "", "No speech passed the demo endpoint detector"
    chunks, translations = [], []
    pipeline.on_audio_output = chunks.append
    for samples in segments:
        now = time.monotonic()
        pipeline.results.clear()
        job = Utterance(samples, pair, *pipeline.response_context, now, now, False)
        pipeline._translate_utterance(job)
        translations.append(pipeline.results[-1]["translation"])
    speech = np.concatenate(chunks)
    peak = np.max(np.abs(speech))
    if not np.isfinite(speech).all() or peak <= 0:
        return "empty", "", "No finite non-silent waveform"
    samples = export_pcm(speech, pipeline.tts.tts.sample_rate)
    with destination.open("wb") as stream:
        with wave.open(stream, "wb") as wav:
            wav.setparams((1, 2, pipeline.tts.tts.sample_rate, 0, "NONE", ""))
            wav.writeframes(samples.tobytes())
        durable(stream)
    return "ok", " ".join(translations), ""


def model_worker(pipe):
    def exit_with_parent():
        mp.parent_process().join()
        os._exit(1)
    threading.Thread(target=exit_with_parent, daemon=True).start()
    try:
        from pipeline import OneVoicePipeline
        pipeline = OneVoicePipeline(playback_enabled=False)
        pipeline.wait_until_ready()
        pipe.send(("ready", ""))
        while True:
            source, pair, temp_wav = pipe.recv()
            start = time.perf_counter()
            try:
                status, text, message = translate_file(pipeline, source, pair, temp_wav)
            except EOFError:
                status, text, message = "error", "", "Unexpected end of input WAV"
            except Exception as exc:
                status, text, message = "error", "", f"{type(exc).__name__}: {exc}"
            pipe.send((status, text, message, round(1000 * (time.perf_counter() - start))))
    except EOFError:
        pass
    except Exception:
        pipe.send(("fatal", traceback.format_exc()))
    finally:
        pipe.close()


class Worker:
    def __init__(self):
        self.pipe, child = mp.Pipe()
        self.process = mp.Process(target=model_worker, args=(child,), daemon=True)
        self.process.start()
        child.close()
        try:
            if not self.pipe.poll(300):
                raise TimeoutError("Model initialization exceeded five minutes")
            state, detail = self.pipe.recv()
            if state != "ready":
                raise RuntimeError(detail)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.pipe.close()
        if self.process.is_alive():
            self.process.terminate()
        self.process.join()


def run(inputs, output):
    app = Path(__file__).resolve().parent
    if (inputs.is_relative_to(output) or output.is_relative_to(inputs)
            or app.is_relative_to(output) or Path.cwd().is_relative_to(output)
            or (output.is_relative_to(app) and output.relative_to(app).parts[0] in
                {"python", "models", "audio", "asr", "nmt", "tts", "ui", "cache", "runtime", "docs"})):
        raise ValueError("Choose a dedicated output directory separate from input and application files")
    rows, digest = read_manifest(inputs)
    with exclusive_output(output):
        previous, started = prepare_output(output, rows, digest)
        if (output / "DONE").exists() and len(previous) == len(rows):
            print(f"{len(rows)}/{len(rows)} complete", flush=True)
            return
        worker = None
        ok = sum(row["status"] == "ok" for row in previous)
        with (output / "log.txt").open("a", encoding="utf-8", newline="\n", buffering=1) as log, \
             (output / "result.csv").open("a", encoding="utf-8", newline="") as result:
            def record(sentence, operation):
                stamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
                print(stamp, sentence, single_line(operation), file=log, flush=True)
            writer = csv.writer(result, lineterminator="\n")
            record("-", f"start/resume completed={len(previous)} total={len(rows)}")
            try:
                for index, (sentence, source, direction) in enumerate(rows[len(previous):], len(previous) + 1):
                    print(f"{index}/{len(rows)} {sentence} {direction}", flush=True)
                    final = output / "audio" / (sentence + ".wav")
                    temp = final.with_suffix(".tmp")
                    final.unlink(missing_ok=True)  # orphan after rename but before CSV commit
                    temp.unlink(missing_ok=True)
                    status, text, message, duration = "unsupported", "", f"Unsupported direction {direction}", 0
                    if direction in PAIRS:
                        if worker is None:
                            record(sentence, "load models")
                            worker = Worker()
                        record(sentence, "read WAV / translate / write WAV")
                        start = time.perf_counter()
                        try:
                            worker.pipe.send((source, PAIRS[direction], temp))
                            if not worker.pipe.poll(60):
                                raise TimeoutError("Sentence exceeded 60 seconds")
                            status, text, message, duration = worker.pipe.recv()
                            if duration > 60000:
                                raise TimeoutError("Sentence exceeded 60 seconds")
                        except (TimeoutError, EOFError, BrokenPipeError, OSError) as exc:
                            duration = round(1000 * (time.perf_counter() - start))
                            status = "timeout" if isinstance(exc, TimeoutError) else "error"
                            text, message = "", f"{type(exc).__name__}: {exc}"
                            worker.close()
                            worker = None
                        if status == "ok":
                            temp.replace(final)
                            ok += 1
                        else:
                            temp.unlink(missing_ok=True)
                    writer.writerow((sentence, status, single_line(text), single_line(message)[:200], duration))
                    durable(result)
                    record(sentence, f"{status} {duration} ms {message}")
            except BaseException as exc:
                record("-", f"interrupted: {exc}")
                raise
            finally:
                if worker:
                    worker.close()
            elapsed = time.time() - started
            summary = f"team={TEAM} total={len(rows)} ok={ok} elapsed_s={elapsed:.2f}"
            record("-", summary)
            write_marker(output / "DONE", summary)
            print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        run(args.input.resolve(), args.output.resolve())
    except Exception as error:
        print(f"Eval failed: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
