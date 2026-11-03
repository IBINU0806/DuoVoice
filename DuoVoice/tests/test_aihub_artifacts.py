"""Artifact-boundary regressions; no cloud submission or secret configuration."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

from runtime.export_real_models import inspect_onnx
from runtime.qualcomm_piper_tts import make_inputs


def model_fixture(path, location=None, malformed=False):
    weight = numpy_helper.from_array(np.zeros(300000, np.float32), name="weight")
    tensors = [weight]
    if location:
        external = TensorProto(name="external", data_type=TensorProto.FLOAT, dims=[1])
        external.data_location = TensorProto.EXTERNAL
        for key, value in {"location": location, "offset": "0", "length": "4"}.items():
            external.external_data.add(key=key, value=value)
        tensors.append(external)
    nodes = [helper.make_node("Add", ["x" if i == 0 else f"v{i-1}",
             "external" if location and i == 11 else "weight"], [f"v{i}"]) for i in range(12)]
    if malformed:
        nodes[-1].input[0] = "undefined_tensor"
    graph = helper.make_graph(nodes, "artifact_fixture",
        [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 300000])],
        [helper.make_tensor_value_info("v11", TensorProto.FLOAT, [1, 300000])], tensors)
    path.write_bytes(helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)]).SerializeToString())


class ArtifactBoundaryTests(unittest.TestCase):
    def test_missing_external_weights_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.onnx"
            model_fixture(path, "missing.bin")
            self.assertFalse(inspect_onnx(path)["valid"])

    def test_external_weights_cannot_escape_artifact_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "private.bin").write_bytes(b"0000")
            (root / "artifact").mkdir()
            path = root / "artifact/model.onnx"
            model_fixture(path, "../private.bin")
            self.assertFalse(inspect_onnx(path)["valid"])

    def test_truncated_external_weights_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.onnx"
            (path.parent / "weights.bin").write_bytes(b"0")
            model_fixture(path, "weights.bin")
            self.assertFalse(inspect_onnx(path)["valid"])

    def test_structurally_invalid_large_graph_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.onnx"
            model_fixture(path, malformed=True)
            self.assertFalse(inspect_onnx(path)["valid"])

    def test_valid_external_weight_change_changes_artifact_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.onnx"
            weights = path.parent / "weights.bin"
            weights.write_bytes(np.array([1], np.float32).tobytes())
            model_fixture(path, "weights.bin")
            first = inspect_onnx(path)
            self.assertTrue(first["valid"])
            weights.write_bytes(np.array([2], np.float32).tobytes())
            second = inspect_onnx(path)
            self.assertNotEqual(first.get("artifact_sha256"), second.get("artifact_sha256"))

    def test_piper_input_overflow_is_reported_instead_of_truncating_text(self):
        voice = SimpleNamespace(phonemize=lambda text: [["x"]], phonemes_to_ids=lambda sentence: list(range(129)))
        with self.assertRaises(ValueError):
            make_inputs(voice, "a sentence longer than this input bucket")

    def test_external_filename_model_cannot_overwrite_graph_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "graph.onnx"
            (path.parent / "model").write_bytes(np.array([1], np.float32).tobytes())
            model_fixture(path, "model")
            first = inspect_onnx(path)
            graph = onnx.load(path, load_external_data=False)
            graph.doc_string = "changed graph"
            path.write_bytes(graph.SerializeToString())
            self.assertNotEqual(first["artifact_sha256"], inspect_onnx(path)["artifact_sha256"])

    def test_upload_package_contains_weights_but_no_unrelated_files(self):
        from runtime.artifacts import prepare_upload_artifact
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "graph.onnx"
            (root / "weights.bin").write_bytes(np.array([3], np.float32).tobytes())
            (root / "unrelated.key").write_text("unrelated test fixture")
            model_fixture(path, "weights.bin")
            bundle = prepare_upload_artifact(path, root / "upload")
            self.assertTrue(bundle.is_dir())
            self.assertEqual({p.name for p in bundle.iterdir()}, {"model.onnx", "weights.data"})
            restored = onnx.load(bundle / "model.onnx")
            self.assertEqual(float(numpy_helper.to_array(restored.graph.initializer[1])[0]), 3)


if __name__ == "__main__":
    unittest.main()
