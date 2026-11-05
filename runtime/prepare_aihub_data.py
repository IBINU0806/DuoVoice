"""Prepare real, disjoint calibration/evaluation tensors and ONNX CPU references."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

import numpy as np
import onnxruntime as ort
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.artifacts import inspect_onnx, sha256_file
from runtime.qualcomm_piper_tts import make_inputs
from dataset_loader import btc_data


def cpu_session(model):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return ort.InferenceSession(model if isinstance(model, bytes) else str(model), sess_options=options,
                                providers=["CPUExecutionProvider"])


def prepare(component, model, destination, calibration_count=8, evaluation_count=2):
    if calibration_count < 1 or evaluation_count < 1:
        raise ValueError("Calibration/evaluation counts must be positive")
    destination = Path(destination)
    if (destination / "metadata.json").exists():
        raise ValueError("Prepared data already exists; use a new directory to preserve provenance")
    inspection = inspect_onnx(model)
    if not inspection["valid"]:
        raise ValueError(inspection.get("reason"))
    samples = btc_data.load_samples("vi-zh")
    if len(samples) < calibration_count + evaluation_count:
        raise ValueError("Not enough disjoint real dataset samples")
    heldout = samples[:evaluation_count]
    calibration_rows = samples[evaluation_count:evaluation_count + calibration_count]
    rows = [("eval", sample) for sample in heldout] + [("cal", sample) for sample in calibration_rows]
    entries, identifiers, provenance = {"cal": [], "eval": []}, {"cal": [], "eval": []}, []
    if component == "asr_encoder":
        from transformers import WhisperFeatureExtractor
        from config import HF_ASR_MODEL_ID
        extractor = WhisperFeatureExtractor.from_pretrained(HF_ASR_MODEL_ID, local_files_only=True)
        for split, sample in rows:
            path = Path(sample["source_audio"])
            audio, rate = sf.read(path, dtype="float32")
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            from audio.preprocess import AudioPreprocessor
            audio = AudioPreprocessor().resample(audio, rate, 16000)
            value = extractor(audio, sampling_rate=16000, return_tensors="np")["input_features"].astype(np.float32)
            entries[split].append({"input_features": value})
            identifiers[split].append(f"vi/{sample['id']}")
            provenance.append({"id": sample["id"], "split": split, "audio": str(path), "sha256": sha256_file(path)})
    elif component == "nmt_encoder":
        from transformers import AutoTokenizer
        from config import HF_NMT_MODEL_ID, FLORES_CODES
        tokenizer = AutoTokenizer.from_pretrained(HF_NMT_MODEL_ID, local_files_only=True)
        width = inspection["inputs"]["input_ids"]["shape"][1]
        for split, sample in rows:
            for language, field in [("vi", "source"), ("zh", "target")]:
                tokenizer.src_lang = FLORES_CODES[language]
                encoded = tokenizer(sample[field], padding="max_length", max_length=width, truncation=False, return_tensors="np")
                if encoded["input_ids"].shape != (1, width):
                    raise ValueError(f"{language}/{sample['id']} exceeds encoder context {width}; no truncation was performed")
                entries[split].append({name: encoded[name].astype(np.int64) for name in ["input_ids", "attention_mask"]})
                identifiers[split].append(f"{language}/{sample['id']}")
                provenance.append({"id": sample["id"], "split": split, "language": language, "text": sample[field]})
    elif component in {"piper_vi", "piper_zh"}:
        from piper import PiperVoice
        voice = PiperVoice.load(model)
        language = "vi" if component == "piper_vi" else "zh"
        field = "source" if language == "vi" else "target"
        for split, sample in rows:
            entries[split].append(make_inputs(voice, sample[field], input_length=512, deterministic=True))
            identifiers[split].append(f"{language}/{sample['id']}")
            provenance.append({"id": sample["id"], "split": split, "language": language, "text": sample[field]})
        del voice
    else:
        raise ValueError(f"Unknown component: {component}")
    if set(identifiers["cal"]) & set(identifiers["eval"]):
        raise ValueError("Data split overlap")
    destination.mkdir(parents=True, exist_ok=True)
    session = cpu_session(model)
    output_names = [value.name for value in session.get_outputs()]
    reference = {}
    timings = []
    for index, inputs in enumerate(entries["eval"]):
        started = time.perf_counter()
        outputs = session.run(output_names, inputs)
        timings.append((time.perf_counter() - started) * 1000)
        for name, value in zip(output_names, outputs):
            if not np.isfinite(value).all():
                raise RuntimeError("Local reference produced nonfinite output")
            reference[f"{name}__{index}"] = value
        if component.startswith("piper"):
            config = json.loads(Path(f"{model}.json").read_text(encoding="utf-8"))
            sf.write(destination / f"reference_{index:03d}.wav", outputs[0].reshape(-1), config["audio"]["sample_rate"])
    packed = {f"{split}_{index:03d}__{name}": array for split, values in entries.items()
              for index, value in enumerate(values) for name, array in value.items()}
    np.savez_compressed(destination / "inputs.npz", **packed)
    np.savez_compressed(destination / "reference.npz", **reference)
    metadata = {"schema": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
                "component": component, "artifact_sha256": inspection["artifact_sha256"],
                "input_names": list(entries["eval"][0]), "output_names": output_names,
                "cal_count": len(entries["cal"]), "eval_count": len(entries["eval"]),
                "calibration_ids": identifiers["cal"], "evaluation_ids": identifiers["eval"],
                "provenance": provenance, "local_reference_ms": timings,
                "reference_provider": "CPUExecutionProvider", "pilot_calibration": True,
                "deterministic_tts_test_scales": [0, 1, 0] if component.startswith("piper") else None,
                "scope": "encoder_only" if component.endswith("encoder") else "full_tts_waveform"}
    (destination / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Prepared {component}: {metadata['cal_count']} calibration, {metadata['eval_count']} held-out evaluations at {destination}", flush=True)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", choices=["asr_encoder", "nmt_encoder", "piper_vi", "piper_zh"], required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--calibration-count", type=int, default=8)
    parser.add_argument("--evaluation-count", type=int, default=2)
    args = parser.parse_args()
    prepare(args.component, args.model, args.output, args.calibration_count, args.evaluation_count)


if __name__ == "__main__":
    main()
