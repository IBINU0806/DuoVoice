"""Real, resumable AI Hub jobs with immutable inputs and downloaded evidence.

No QDC session/SSH is used. Numerical component parity is not a speech-quality
or complete speech-translation benchmark.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.artifacts import inspect_onnx, sha256_file, prepare_upload_artifact


def canonical_outputs(actual, source_names):
    if set(actual) == set(source_names):
        return actual, {name: name for name in source_names}
    # Workbench defaults to output_0, output_1, ... in model output order.
    # https://workbench.aihub.qualcomm.com/docs/hub/api.html#compile-options
    mapping = {f"output_{index}": name for index, name in enumerate(source_names)}
    if set(actual) != set(mapping):
        raise ValueError("Device outputs do not match source names or documented Workbench default names")
    return {name: actual[key] for key, name in mapping.items()}, mapping


def execution_inputs(entries, *, truncate_int64):
    converted, changed = {}, []
    for name, arrays in entries.items():
        converted[name] = []
        for value in arrays:
            if truncate_int64 and value.dtype == np.int64:
                if value.size and (value.min() < np.iinfo(np.int32).min or value.max() > np.iinfo(np.int32).max):
                    raise OverflowError(f"QNN int32 IO cannot represent input {name}")
                value = value.astype(np.int32)
                if name not in changed:
                    changed.append(name)
            converted[name].append(value)
    return converted, changed


def align_inputs_to_target(entries, model):
    variants = model.input_spec
    if not variants or len(variants) != 1:
        raise ValueError('Expected one compiled input-spec variant')
    specs = next(iter(variants.values()))
    if len(specs) != len(entries) or {spec.name for spec in specs} != set(entries):
        raise ValueError('Compiled input names differ from prepared data')
    ordered = {}
    for spec in specs:
        for value in entries[spec.name]:
            if str(value.dtype) != spec.dtype or value.ndim != len(spec.shape):
                raise ValueError(f'Compiled dtype/rank differs: {spec.name}')
            if any(size >= 0 and size != actual for size, actual in zip(spec.shape, value.shape)):
                raise ValueError(f'Compiled shape differs: {spec.name}')
        ordered[spec.name] = entries[spec.name]
    return ordered


def compare_outputs(reference, actual, tolerance):
    result = {"passed": True, "relative_rmse_limit": tolerance}
    if set(reference) != set(actual):
        return {**result, "passed": False, "reason": "Output names differ",
                "reference_names": list(reference), "actual_names": list(actual)}
    for name, expected_rows in reference.items():
        rows = actual[name]
        if len(rows) != len(expected_rows):
            result.update(passed=False, reason=f"Sample count differs: {name}")
            continue
        metrics = []
        for expected, value in zip(expected_rows, rows):
            expected, value = np.asarray(expected), np.asarray(value)
            if expected.shape != value.shape or not np.isfinite(value).all() or not np.isfinite(expected).all():
                metrics.append({"passed": False, "expected_shape": list(expected.shape),
                                "actual_shape": list(value.shape), "reason": "Shape/nonfinite output"})
                result["passed"] = False
                continue
            delta = value.astype(np.float64) - expected.astype(np.float64)
            relative = float(np.linalg.norm(delta.ravel()) / max(float(np.linalg.norm(expected.ravel())), 1e-12))
            maximum = float(np.max(np.abs(delta), initial=0))
            metrics.append({"passed": relative <= tolerance, "relative_rmse": relative,
                            "max_abs_error": maximum, "mean_abs_error": float(np.mean(np.abs(delta)))})
            result["passed"] &= relative <= tolerance
        result[name] = {"samples": metrics, "max_abs_error": max((m.get("max_abs_error", 0) for m in metrics), default=0)}
    return result


def _data_hash(entries):
    digest = hashlib.sha256()
    for name in sorted(entries):
        for value in entries[name]:
            value = np.asarray(value)
            digest.update(json.dumps([name, str(value.dtype), value.shape]).encode())
            digest.update(value.tobytes(order="C"))
    return digest.hexdigest()


class AIHubWorkflow:
    def __init__(self, client, model, run_dir, *, component="component", precision="fp32",
                 target="qnn_dlc", device="Samsung Galaxy S23", resume=False,
                 retry_failed=False, retry_stages=(), wait_seconds=1800, secrets=(), tolerance=None):
        if precision not in {"fp32", "int8", "int16"} or target not in {"qnn_dlc", "onnx_cpu"}:
            raise ValueError("Unsupported precision/target")
        self.client, self.path, self.directory = client, Path(model).resolve(), Path(run_dir)
        self.inspection = inspect_onnx(self.path)
        if not self.inspection["valid"]:
            raise ValueError(f"Refusing invalid artifact: {self.inspection.get('reason')}")
        matches = client.get_devices(name=device)
        if len(matches) != 1 or "chipset:sm8550" not in matches[0].attributes:
            raise ValueError("Expected one explicitly identified Snapdragon 8 Gen 2 / SM8550 target")
        self.device = matches[0]
        self.precision, self.target = precision, target
        self.wait_seconds, self.retry_failed, self.secrets = wait_seconds, retry_failed, tuple(s for s in secrets if s)
        self.retry_stages = set(retry_stages)
        self.tolerance = tolerance if tolerance is not None else (0.01 if precision == "fp32" else 0.25)
        self.manifest_path = self.directory / "manifest.json"
        try:
            sdk_version = importlib.metadata.version("qai-hub")
        except importlib.metadata.PackageNotFoundError:
            sdk_version = None
        configuration = {"component": component, "artifact_sha256": self.inspection["artifact_sha256"],
                         "precision": precision, "target": target, "device": self.device.name,
                         "device_os": self.device.os, "device_attributes": self.device.attributes,
                         "sdk_version": sdk_version, "relative_rmse_limit": self.tolerance}
        configuration["stage_options"] = {"prepare_onnx": "--target_runtime onnx",
            "compile": "--target_runtime qnn_dlc --truncate_64bit_io" if target == "qnn_dlc" else "--target_runtime onnx --compute_unit cpu",
            "execution": "--compute_unit cpu" if target == "onnx_cpu" else "",
            "weights_dtype": "int8" if precision != "fp32" else None,
            "activations_dtype": precision if precision != "fp32" else None}
        if self.manifest_path.exists():
            if not resume:
                raise ValueError("Run directory already exists; use a new directory or explicit --resume")
            self.report = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            if self.report["configuration"] != configuration:
                raise ValueError("Source/device/precision/options changed; refusing to reuse stale jobs")
        else:
            self.report = {"schema": 1, "configuration": configuration, "artifact": self.inspection,
                           "scope": "real_model_component", "physical_device_e2e": False,
                           "stages": {}, "errors": [], "passed": False}
        self.directory.mkdir(parents=True, exist_ok=True)
        self.report["measurement_notes"] = {
            "precision": "Source/quantization setting; fp32 source may execute with reduced floating-point precision on QNN HTP",
            "profile_inputs": "SDK-generated inputs for separate ProfileJob; held-out real tensors are used for InferenceJob",
            "profile_scope": "Steady-state model microbenchmark, not full pipeline latency; dynamic TTS duration is not controlled by held-out text",
            "profile_time_unit": "microseconds", "profile_memory_unit": "bytes",
            "numerical_gate": "Component tensor comparison; does not establish speech intelligibility or translation quality"}
        self._save()

    def _redact(self, value):
        for secret in self.secrets:
            value = value.replace(secret, "<redacted>")
        return value

    def _save(self):
        self.report["updated_utc"] = datetime.now(timezone.utc).isoformat()
        text = self._redact(json.dumps(self.report, ensure_ascii=False, indent=2))
        temporary = self.manifest_path.with_suffix(".tmp")
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(self.manifest_path)

    def _stage(self, name, submit, download=False):
        previous = self.report["stages"].get(name)
        history = []
        if previous:
            if previous.get("submission_state") == "submitting" and not previous.get("job_id"):
                raise RuntimeError("Interrupted during submission; inspect Workbench before resubmitting")
            if previous.get("status") == "FAILED":
                if not self.retry_failed and name not in self.retry_stages:
                    raise RuntimeError(f"{name} previously failed; use a fresh run or --retry-failed")
                history = previous.get("previous_attempts", []) + [{k: v for k, v in previous.items() if k != "previous_attempts"}]
                previous = None
        if previous and previous.get("job_id"):
            job = self.client.get_job(previous["job_id"])
            row = previous
        else:
            row = {"submission_state": "submitting", "status": "NOT_SUBMITTED", "previous_attempts": history}
            self.report["stages"][name] = row
            self._save()
            job = submit()
            row.update(submission_state="submitted", status="SUBMITTED", job_id=job.job_id, url=job.url)
            self._save()
            print(f"{name}: {job.url}", flush=True)
        deadline = time.monotonic() + self.wait_seconds
        while True:
            status = job.get_status()
            row.update(status=str(status.code), message=self._redact(status.message or ""))
            self._save()
            if status.finished:
                if not status.success:
                    raise RuntimeError(f"{name} failed: {status.message}")
                break
            if time.monotonic() >= deadline:
                raise TimeoutError(f"{name} remains {status.code}; job is recorded and can be resumed")
            time.sleep(5)
        intact = False
        if download and row.get("download_sha256"):
            saved = Path(row["download_path"]).resolve()
            if not saved.is_relative_to(self.directory.resolve()):
                raise ValueError("Downloaded artifact path escapes the run directory")
            intact = saved.is_file() and sha256_file(saved) == row["download_sha256"]
        if download and not intact:
            suffix = ".dlc" if name == "compile" and self.target == "qnn_dlc" else ".onnx"
            destination = self.directory / f"{name}{suffix}"
            downloaded = job.download_target_model(str(destination))
            downloaded = Path(downloaded) if downloaded else destination
            if not downloaded.is_file():
                raise RuntimeError(f"{name} succeeded but target artifact was not downloaded")
            digest = sha256_file(downloaded)
            if row.get("download_sha256") and row["download_sha256"] != digest:
                raise ValueError("Re-downloaded target differs from the recorded immutable artifact")
            row.update(download_path=str(downloaded.resolve()), download_sha256=digest)
            self._save()
        return job

    def run(self, calibration, evaluation, reference, *, calibration_ids=(), evaluation_ids=(), execute=True):
        if set(calibration_ids) & set(evaluation_ids):
            raise ValueError("Calibration and held-out evaluation IDs overlap")
        self._validate_inputs(calibration)
        self._validate_inputs(evaluation)
        identity = {"calibration_sha256": _data_hash(calibration), "evaluation_sha256": _data_hash(evaluation),
                    "reference_sha256": _data_hash(reference), "calibration_ids": list(calibration_ids),
                    "evaluation_ids": list(evaluation_ids), "execute_inference_profile": execute}
        if "data" in self.report and self.report["data"] != identity:
            raise ValueError("Calibration/evaluation/reference inputs changed; refusing stale job reuse")
        self.report.update(data=identity, errors=[], passed=False)
        self._save()
        try:
            upload = prepare_upload_artifact(self.path, self.directory / "upload", self.inspection)
            model = upload
            if self.precision != "fp32":
                static_specs = {name: (tuple(values[0].shape), str(values[0].dtype)) for name, values in calibration.items()}
                source = self._stage("prepare_onnx", lambda: self.client.submit_compile_job(
                    model=upload, device=self.device, input_specs=static_specs,
                    options="--target_runtime onnx", name=self._job_name("static"), retry=False), download=True)
                import qai_hub as hub
                dtype = hub.QuantizeDtype.INT8 if self.precision == "int8" else hub.QuantizeDtype.INT16
                quantized = self._stage("quantize", lambda: self.client.submit_quantize_job(
                    model=source.get_target_model(), calibration_data=calibration, weights_dtype=hub.QuantizeDtype.INT8,
                    activations_dtype=dtype, name=self._job_name("quantize")), download=True)
                model = quantized.get_target_model()
            options = self.report["configuration"]["stage_options"]["compile"]
            specs = {name: (tuple(values[0].shape), str(values[0].dtype)) for name, values in evaluation.items()}
            compiled = self._stage("compile", lambda: self.client.submit_compile_job(model=model,
                device=self.device, input_specs=specs, options=options, name=self._job_name("compile"), retry=False), download=True)
            if execute:
                runtime_options = self.report["configuration"]["stage_options"]["execution"]
                runtime_data, changed = execution_inputs(evaluation, truncate_int64=self.target == "qnn_dlc")
                runtime_data = align_inputs_to_target(runtime_data, compiled.get_target_model())
                self.report["execution_inputs"] = {"sha256": _data_hash(runtime_data), "int64_to_int32": changed,
                                                   "compiled_input_order": list(runtime_data)}
                self._save()
                try:
                    inference = self._stage("inference", lambda: self.client.submit_inference_job(
                        model=compiled.get_target_model(), device=self.device, inputs=runtime_data,
                        options=runtime_options, name=self._job_name("inference"), retry=False))
                    outputs = inference.download_output_data()
                    np.savez_compressed(self.directory / "device_outputs.npz", **{
                        f"{name}__{index}": array for name, arrays in outputs.items() for index, array in enumerate(arrays)})
                    outputs, mapping = canonical_outputs(outputs, list(self.inspection["outputs"]))
                    self.report["output_name_mapping"] = mapping
                    self.report["parity"] = compare_outputs(reference, outputs, self.tolerance)
                    if not self.report["parity"]["passed"]:
                        self.report["errors"].append("Device output failed component numerical parity")
                except Exception as exc:
                    self.report["errors"].append(self._redact(f"{type(exc).__name__}: {exc}"))
                try:
                    profile = self._stage("profile", lambda: self.client.submit_profile_job(
                        model=compiled.get_target_model(), device=self.device, options=runtime_options,
                        name=self._job_name("profile"), retry=False))
                    profile_data = profile.download_profile()
                    (self.directory / "profile.json").write_text(json.dumps(profile_data, indent=2), encoding="utf-8")
                    self.report["profile_summary"] = profile_data.get("execution_summary", {})
                except Exception as exc:
                    self.report["errors"].append(self._redact(f"{type(exc).__name__}: {exc}"))
            self.report["passed"] = not self.report["errors"]
        except Exception as exc:
            self.report["errors"].append(self._redact(f"{type(exc).__name__}: {exc}"))
        self._save()
        print(f"Finished {self.directory}: passed={self.report['passed']}", flush=True)
        return self.report

    def _validate_inputs(self, entries):
        expected = self.inspection["inputs"]
        if set(entries) != set(expected) or not entries:
            raise ValueError("Input names differ from the ONNX model")
        count = len(next(iter(entries.values())))
        if count == 0 or any(len(values) != count for values in entries.values()):
            raise ValueError("Input samples are empty or misaligned")
        for name, values in entries.items():
            for value in values:
                if str(value.dtype) != expected[name]["dtype"] or value.ndim != len(expected[name]["shape"]):
                    raise ValueError(f"Input dtype/rank differs: {name}")
                if any(isinstance(dim, int) and dim != size for dim, size in zip(expected[name]["shape"], value.shape)):
                    raise ValueError(f"Input shape differs: {name}")
                if not np.isfinite(value).all():
                    raise ValueError(f"Nonfinite input: {name}")

    def _job_name(self, stage):
        return f"DuoVoice_REAL_{self.report['configuration']['component']}_{self.precision}_{stage}_{self.directory.name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True, help="Directory prepared by prepare_aihub_data.py")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--component", required=True)
    parser.add_argument("--precision", choices=["fp32", "int8", "int16"], default="fp32")
    parser.add_argument("--target", choices=["qnn_dlc", "onnx_cpu"], default="qnn_dlc")
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--retry-stage", action="append", default=[],
                        choices=["prepare_onnx", "quantize", "compile", "inference", "profile"])
    parser.add_argument("--token-stdin", action="store_true")
    args = parser.parse_args()
    token = sys.stdin.readline().strip() if args.token_stdin else None
    try:
        from qualcomm_auth import create_ai_hub_client
        metadata = json.loads((args.data / "metadata.json").read_text(encoding="utf-8"))
        with np.load(args.data / "inputs.npz", allow_pickle=False) as archive:
            entries = lambda prefix: {name: [archive[f"{prefix}_{i:03d}__{name}"].copy() for i in range(metadata[f"{prefix}_count"])] for name in metadata["input_names"]}
            calibration, evaluation = entries("cal"), entries("eval")
        with np.load(args.data / "reference.npz", allow_pickle=False) as archive:
            reference = {name: [archive[f"{name}__{i}"].copy() for i in range(metadata["eval_count"])] for name in metadata["output_names"]}
        run = AIHubWorkflow(create_ai_hub_client(token), args.model, args.run_dir, component=args.component,
                            precision=args.precision, target=args.target, resume=args.resume,
                            retry_failed=args.retry_failed, retry_stages=args.retry_stage, secrets=(token,))
        if metadata["artifact_sha256"] != run.inspection["artifact_sha256"]:
            raise ValueError("Prepared reference belongs to a different model artifact")
        run.report["data_provenance"] = metadata
        result = run.run(calibration, evaluation, reference, calibration_ids=metadata["calibration_ids"],
                         evaluation_ids=metadata["evaluation_ids"], execute=not args.compile_only)
        raise SystemExit(0 if result["passed"] else 1)
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        print(message.replace(token, "<redacted>") if token else message, flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
