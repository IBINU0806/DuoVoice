"""Extract Piper's trained deterministic vocoder, with real upstream latent inputs.

This is vocoder-only evidence. Phonemization, duration prediction and acoustic
generation remain outside this graph; it must not be called full NPU TTS.
"""
import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np
import onnx
from onnx import helper, TensorProto
from onnx.utils import Extractor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.artifacts import inspect_onnx
from runtime.prepare_aihub_data import cpu_session


def export_vocoder(source, output, prepared_data, destination, frames=128):
    if frames < 16:
        raise ValueError("Vocoder window must contain at least 16 frames")
    source, output, prepared_data, destination = map(Path, [source, output, prepared_data, destination])
    if output.exists() or (destination / "metadata.json").exists():
        raise ValueError("Use fresh output paths to preserve export provenance")
    parent = inspect_onnx(source)
    if not parent["valid"]:
        raise ValueError(parent.get("reason"))
    metadata = json.loads((prepared_data / "metadata.json").read_text(encoding="utf-8"))
    if metadata["artifact_sha256"] != parent["artifact_sha256"]:
        raise ValueError("Piper preparation belongs to a different checkpoint")
    model = onnx.load(source)
    conv = next(node for node in model.graph.node if node.name == "/dec/conv_pre/Conv")
    boundary = conv.input[0]
    weight = next(value for value in model.graph.initializer if value.name == conv.input[1])
    channels = weight.dims[1]
    latent_info = helper.make_tensor_value_info(boundary, TensorProto.FLOAT, [1, channels, "frames"])
    model.graph.value_info.append(latent_info)
    sliced = Extractor(model).extract_model([boundary], [model.graph.output[0].name])
    sliced.graph.input[0].name = "latent"
    for node in sliced.graph.node:
        for index, name in enumerate(node.input):
            if name == boundary:
                node.input[index] = "latent"
    del sliced.graph.input[0].type.tensor_type.shape.dim[:]
    for size in [1, channels, frames]:
        sliced.graph.input[0].type.tensor_type.shape.dim.add(dim_value=size)
    for value in sliced.graph.output:
        value.type.tensor_type.ClearField("shape")
    sliced = onnx.shape_inference.infer_shapes(sliced)
    if any(node.op_type in {"RandomNormalLike", "RandomNormal", "NonZero"} for node in sliced.graph.node):
        raise ValueError("Extracted graph still contains stochastic/dynamic acoustic stages")
    output.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(sliced, output)
    inspection = inspect_onnx(output)
    if not inspection["valid"]:
        raise ValueError(inspection.get("reason"))
    # The source model computes the exact trained latent, not random calibration.
    model.graph.output.append(latent_info)
    full = cpu_session(model.SerializeToString())
    decoder = cpu_session(output)
    destination.mkdir(parents=True, exist_ok=True)
    packed, reference, valid_frames, reference_ms = {}, {}, [], []
    with np.load(prepared_data / "inputs.npz", allow_pickle=False) as archive:
        for split in ["cal", "eval"]:
            for index in range(metadata[f"{split}_count"]):
                inputs = {name: archive[f"{split}_{index:03d}__{name}"] for name in metadata["input_names"]}
                latent = full.run([boundary], inputs)[0]
                count = min(frames, latent.shape[-1])
                window = np.zeros((1, channels, frames), np.float32)
                window[:, :, :count] = latent[:, :, :count]
                packed[f"{split}_{index:03d}__latent"] = window
                valid_frames.append({"split": split, "index": index, "valid_frames": count,
                                     "source_frames": latent.shape[-1]})
                if split == "eval":
                    started = time.perf_counter()
                    values = decoder.run(None, {"latent": window})
                    reference_ms.append((time.perf_counter() - started) * 1000)
                    for name, value in zip([v.name for v in decoder.get_outputs()], values):
                        if not np.isfinite(value).all():
                            raise ValueError("Vocoder reference is not finite")
                        reference[f"{name}__{index}"] = value
    np.savez_compressed(destination / "inputs.npz", **packed)
    np.savez_compressed(destination / "reference.npz", **reference)
    info = {**metadata, "component": metadata["component"] + "_vocoder",
            "scope": "trained_vocoder_segment_only", "input_names": ["latent"],
            "output_names": [v.name for v in decoder.get_outputs()],
            "artifact_sha256": inspection["artifact_sha256"],
            "parent_artifact_sha256": parent["artifact_sha256"], "frames": frames,
            "local_reference_ms": reference_ms,
            "windowing": valid_frames, "full_tts_npu": False}
    (destination / "metadata.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    output.with_suffix(".provenance.json").write_text(json.dumps({"scope": info["scope"],
        "parent": parent["artifact_sha256"], "artifact": inspection["artifact_sha256"],
        "input": inspection["inputs"], "output": inspection["outputs"]}, indent=2), encoding="utf-8")
    print(f"Exported trained vocoder: {output}, {inspection['bytes']} bytes, input [1,{channels},{frames}]", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prepared-data", type=Path, required=True)
    parser.add_argument("--data-output", type=Path, required=True)
    args = parser.parse_args()
    export_vocoder(args.source, args.output, args.prepared_data, args.data_output)


if __name__ == "__main__":
    main()
