import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import torch


class EncoderExportTests(unittest.TestCase):
    def test_nmt_export_uses_eager_attention_to_avoid_sdpa_isnan_on_qnn(self):
        from runtime.export_real_models import export_nmt_encoder
        model = SimpleNamespace(get_encoder=lambda: torch.nn.Identity())
        with tempfile.TemporaryDirectory() as directory, \
             patch('transformers.AutoModelForSeq2SeqLM.from_pretrained', return_value=model) as load, \
             patch('torch.onnx.export'):
            export_nmt_encoder(Path(directory) / 'encoder.onnx', 128)
            self.assertEqual(load.call_args.kwargs.get('attn_implementation'), 'eager')


if __name__ == '__main__':
    unittest.main()
