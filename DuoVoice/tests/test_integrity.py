import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from language_manager import LanguageManager
from runtime.export_qnn import QNNModelExporter


class ArtifactIntegrityTests(unittest.TestCase):
    def test_missing_language_assets_are_not_created_as_dummy_models(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = LanguageManager(model_dir=root)
            with self.assertRaises(RuntimeError):
                manager.setup({("vi", "zh")})
            self.assertEqual(list(root.rglob("*")), [])

    def test_exporter_never_invents_profile_numbers_when_hub_is_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.onnx"
            source.write_bytes(b"not an ONNX model")
            exporter = QNNModelExporter.__new__(QNNModelExporter)
            exporter.hub_available = False
            exporter.api_token = None
            with self.assertRaises((RuntimeError, ValueError)):
                exporter.quantize_and_compile(source, "bad", run_profile=True)
            self.assertFalse((Path(directory) / "bad_qnn_manifest.json").exists())

    def test_ble_without_physical_transport_never_reports_sent(self):
        import numpy as np
        from tts.ble_audio import BoneConductionOutputManager
        self.assertFalse(BoneConductionOutputManager().transmit_audio(np.ones(240, np.float32)))

    def test_untrained_vocoder_cannot_generate_fake_speech(self):
        from tts.hifigan import HiFiGANVocoder
        with self.assertRaises((FileNotFoundError, NotImplementedError)):
            HiFiGANVocoder()


if __name__ == "__main__":
    unittest.main()
