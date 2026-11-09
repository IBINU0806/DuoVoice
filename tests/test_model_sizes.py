import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.record_model_sizes import collect_sizes, write_outputs


class ModelSizeTests(unittest.TestCase):
    def fixture(self, root):
        project = root / "project"
        install = root / "install"
        output = install / "evidence"
        (project / "models/ct2/phowhisper-small-int8").mkdir(parents=True)
        (project / "models/hf/whisper-small").mkdir(parents=True)
        (project / "models/hf/nllb-200-distilled-600M").mkdir(parents=True)
        (project / "models/tts").mkdir(parents=True)
        install.mkdir()
        output.mkdir()
        (project / "models/ct2/phowhisper-small-int8/model.bin").write_bytes(b"1234")
        (project / "models/ct2/phowhisper-small-int8/config.json").write_text("{}", encoding="utf-8")
        (project / "models/hf/whisper-small/model.safetensors").write_bytes(b"123456")
        (project / "models/hf/whisper-small/tokenizer.json").write_text("{}", encoding="utf-8")
        (project / "models/hf/nllb-200-distilled-600M/model.bin").write_bytes(b"12345678")
        (project / "models/hf/nllb-200-distilled-600M/config.json").write_text("{}", encoding="utf-8")
        for name in ("vi_VN-vais1000-medium", "zh_CN-huayan-medium"):
            (project / "models/tts" / f"{name}.onnx").write_bytes(b"1234567890")
            (project / "models/tts" / f"{name}.onnx.json").write_text("{}", encoding="utf-8")
        (install / "app.py").write_bytes(b"code")
        return project, install, output

    def test_default_groups_count_weight_and_all_resource_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            project, install, output = self.fixture(Path(temp))
            result = collect_sizes(project, install, output)
        groups = result["model_groups"]
        self.assertEqual(groups["vi_asr"]["weight_bytes"], 4)
        self.assertEqual(groups["vi_asr"]["resource_bytes"], 6)
        self.assertEqual(groups["zh_asr"]["weight_bytes"], 6)
        self.assertEqual(groups["nmt"]["weight_bytes"], 8)
        self.assertEqual(groups["tts"]["weight_bytes"], 20)
        self.assertEqual(result["all_model_resources_bytes"], 48)  # 6 + 8 + 10 + 24 logical bytes
        self.assertEqual(result["installation"]["logical_bytes"], 4)

    def test_overlapping_manifest_groups_do_not_double_count_global_resources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project, install, output = self.fixture(root)
            manifest = root / "models.json"
            manifest.write_text(json.dumps([
                {"name":"one", "path":"models/ct2/phowhisper-small-int8/model.bin"},
                {"name":"two", "path":"models/ct2/phowhisper-small-int8/model.bin"},
            ]), encoding="utf-8")
            result = collect_sizes(project, install, output, manifest)
        self.assertEqual(result["model_groups"]["one"]["resource_bytes"], 4)
        self.assertEqual(result["model_groups"]["two"]["resource_bytes"], 4)
        self.assertEqual(result["all_model_resources_bytes"], 4)

    def test_outputs_are_metadata_only_and_include_checksums(self):
        with tempfile.TemporaryDirectory() as temp:
            project, install, output = self.fixture(Path(temp))
            write_outputs(project, install, output)
            inventory = (output / "file_sizes.jsonl").read_text(encoding="utf-8")
            report = (output / "model_sizes_report.md").read_text(encoding="utf-8")
            self.assertIn("mtime_utc", inventory)
            self.assertIn("Model size", report)
            self.assertIn("logical bytes", report)
            self.assertTrue((output / "checksums.sha256").exists())
            self.assertNotIn("excluded.txt", inventory)

    def test_output_dir_rejects_existing_unrelated_files(self):
        with tempfile.TemporaryDirectory() as temp:
            project, install, output = self.fixture(Path(temp))
            (output / "user.txt").write_text("preserve", encoding="utf-8")
            with self.assertRaises(ValueError):
                collect_sizes(project, install, output)
            self.assertEqual((output / "user.txt").read_text(encoding="utf-8"), "preserve")


if __name__ == "__main__":
    unittest.main()
