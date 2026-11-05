"""Validate and identify the complete ONNX artifact, including external weights."""
import hashlib
import json
import math
from pathlib import Path

import onnx


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _tensors(graph):
    yield from graph.initializer
    for sparse in graph.sparse_initializer:
        yield sparse.values
        yield sparse.indices
    for node in graph.node:
        for attribute in node.attribute:
            if attribute.type == onnx.AttributeProto.TENSOR:
                yield attribute.t
            elif attribute.type == onnx.AttributeProto.TENSORS:
                yield from attribute.tensors
            elif attribute.type == onnx.AttributeProto.GRAPH:
                yield from _tensors(attribute.g)
            elif attribute.type == onnx.AttributeProto.GRAPHS:
                for child in attribute.graphs:
                    yield from _tensors(child)


def _specs(values):
    result = {}
    for value in values:
        tensor = value.type.tensor_type
        result[value.name] = {
            "shape": [dim.dim_value if dim.HasField("dim_value") else dim.dim_param or None
                      for dim in tensor.shape.dim],
            "dtype": str(onnx.helper.tensor_dtype_to_np_dtype(tensor.elem_type)),
        }
    return result


def inspect_onnx(path):
    path = Path(path).resolve()
    result = {"path": str(path), "exists": path.is_file(), "valid": False}
    if not path.is_file():
        return {**result, "reason": "missing"}
    try:
        model = onnx.load(path, load_external_data=False)
        files = {}
        for tensor in _tensors(model.graph):
            if tensor.data_location != onnx.TensorProto.EXTERNAL and not tensor.external_data:
                continue
            metadata = {entry.key: entry.value for entry in tensor.external_data}
            location = metadata.get("location", "")
            external = (path.parent / location).resolve()
            if not location or Path(location).is_absolute() or not external.is_relative_to(path.parent):
                raise ValueError("External weights must stay inside the artifact directory")
            if not external.is_file():
                raise ValueError(f"Missing external weights: {location}")
            offset = int(metadata.get("offset", "0"))
            length = int(metadata["length"]) if "length" in metadata else None
            file_size = external.stat().st_size
            if offset < 0 or offset > file_size or (length is not None and
                    (length < 0 or offset + length > file_size)):
                raise ValueError(f"Invalid/truncated external weights: {location}")
            dtype = onnx.TensorProto.DataType.Name(tensor.data_type)
            if dtype == "STRING":
                raise ValueError("External string tensors are not supported")
            # These ONNX types expand to wider NumPy types when decoded.
            if dtype in {"INT4", "UINT4", "FLOAT4E2M1"}:
                bits = 4
            elif dtype.startswith("FLOAT8"):
                bits = 8
            elif dtype == "BFLOAT16":
                bits = 16
            else:
                bits = onnx.helper.tensor_dtype_to_np_dtype(tensor.data_type).itemsize * 8
            expected_bytes = (math.prod(tensor.dims) * bits + 7) // 8
            if (length or file_size - offset) != expected_bytes:
                raise ValueError(f"External weights size differs from tensor {tensor.name}: {location}")
            files[location] = external
        node_types = [node.op_type for node in model.graph.node]
        total = path.stat().st_size + sum(file.stat().st_size for file in files.values())
        result.update(bytes=total, node_count=len(node_types), ops=sorted(set(node_types)),
                      external_files=sorted(files), inputs=_specs(model.graph.input),
                      outputs=_specs(model.graph.output))
        if total < 1_000_000 or len(node_types) < 10 or set(node_types).issubset({"Identity", "Cast", "Constant"}):
            raise ValueError("Rejected tiny/placeholder artifact; this is not a deployment model")
        # Use the file path so the checker can resolve external data and >2 GiB graphs.
        onnx.checker.check_model(str(path))
        hashes = {"model": sha256_file(path), **{f"external:{name}": sha256_file(file) for name, file in sorted(files.items())}}
        result.update(valid=True, file_sha256=hashes,
                      artifact_sha256=hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest())
    except Exception as exc:
        result["reason"] = f"{type(exc).__name__}: {exc}"
    return result


def prepare_upload_artifact(path, work_dir, inspection=None):
    """AI Hub uploads a file alone; external ONNX weights require a bundled directory."""
    path = Path(path).resolve()
    inspection = inspection or inspect_onnx(path)
    if not inspection["valid"]:
        raise ValueError(inspection.get("reason"))
    if not inspection["external_files"]:
        return path
    work_dir = Path(work_dir)
    bundle = work_dir / "model.onnx"
    record_path = work_dir / "upload_manifest.json"
    if bundle.exists():
        record = json.loads(record_path.read_text(encoding="utf-8"))
        current = inspect_onnx(bundle / "model.onnx")
        if record["source_sha256"] != inspection["artifact_sha256"] or not current["valid"] or current["artifact_sha256"] != record["packaged_sha256"]:
            raise ValueError("Existing upload bundle changed; use a new run directory")
        return bundle
    bundle.mkdir(parents=True)
    model = onnx.load(path, load_external_data=True)
    onnx.save_model(model, bundle / "model.onnx", save_as_external_data=True,
                    all_tensors_to_one_file=True, location="weights.data", size_threshold=0, convert_attribute=True)
    packaged = inspect_onnx(bundle / "model.onnx")
    if not packaged["valid"]:
        raise ValueError(f"Invalid upload bundle: {packaged.get('reason')}")
    record_path.write_text(json.dumps({"source_sha256": inspection["artifact_sha256"],
        "packaged_sha256": packaged["artifact_sha256"]}, indent=2), encoding="utf-8")
    return bundle
