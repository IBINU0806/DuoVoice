"""Deployment checks exercise real ONNX metadata without loading model weights."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import onnx
from onnx import TensorProto

from runtime.artifacts import inspect_onnx
from runtime import export_real_models
from tests.test_aihub_artifacts import model_fixture


class DeploymentValidationTests(unittest.TestCase):
    def external_fixture(self, root, payload, *, length=None, offset=0,
                         dtype=TensorProto.FLOAT, dimensions=(1,)):
        path = root / "model.onnx"
        (root / "weights.bin").write_bytes(payload)
        model_fixture(path, "weights.bin")
        model = onnx.load(path, load_external_data=False)
        tensor = model.graph.initializer[1]
        tensor.data_type = dtype
        del tensor.dims[:]
        tensor.dims.extend(dimensions)
        del tensor.external_data[:]
        fields = {"location": "weights.bin", "offset": str(offset)}
        if length is not None:
            fields["length"] = str(length)
        for key, value in fields.items():
            tensor.external_data.add(key=key, value=value)
        # The external initializer need not participate in this validator fixture.
        model.graph.node[-1].input[1] = "weight"
        path.write_bytes(model.SerializeToString())
        return path

    def test_external_payload_must_match_tensor_size_even_without_length(self):
        for payload, length in [(b"0", 1), (b"0", None), (b"0" * 8, None), (b"0" * 8, 8)]:
            with self.subTest(length=length, size=len(payload)), tempfile.TemporaryDirectory() as directory:
                path = self.external_fixture(Path(directory), payload, length=length)
                self.assertFalse(inspect_onnx(path)["valid"])

    def test_external_offset_and_scalar_use_the_complete_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.external_fixture(Path(directory), b"prefix00" + b"0000", offset=8, dimensions=())
            result = inspect_onnx(path)
            self.assertTrue(result["valid"], result.get("reason"))

    def test_external_low_precision_uses_stored_bytes_including_packed_nibbles(self):
        for dtype, dimensions, payload in [
            (TensorProto.BFLOAT16, (1,), b"00"),
            (TensorProto.FLOAT8E4M3FN, (1,), b"0"),
            (TensorProto.INT4, (3,), b"00"),
            (TensorProto.FLOAT4E2M1, (3,), b"00"),
        ]:
            with self.subTest(dtype=dtype), tempfile.TemporaryDirectory() as directory:
                path = self.external_fixture(Path(directory), payload, length=len(payload),
                                             dtype=dtype, dimensions=dimensions)
                result = inspect_onnx(path)
                self.assertTrue(result["valid"], result.get("reason"))

    def test_export_validation_returns_failure_for_invalid_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "phowhisper_small_encoder_fp32.onnx"
            path.write_text("not ONNX", encoding="utf-8")
            with patch("sys.argv", ["export_real_models.py", "--check-existing", "--output-dir", directory]), \
                 patch.object(export_real_models.Path, "rglob", return_value=[]), \
                 contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as failure:
                    export_real_models.main()
            self.assertNotEqual(failure.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
