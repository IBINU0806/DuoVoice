import unittest
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch


class DecoderContractTests(unittest.TestCase):
    def test_nmt_uses_cloud_hidden_states_and_correct_target_language(self):
        from runtime.evaluate_aihub_encoder import decode
        calls = []
        def generate(**kwargs):
            calls.append(kwargs)
            return torch.tensor([[2, 42, 2]])
        model = SimpleNamespace(generate=generate, generation_config=SimpleNamespace(eos_token_id=2))
        tokenizer = SimpleNamespace(convert_tokens_to_ids=lambda code: {'vie_Latn': 42, 'zho_Hans': 43}[code],
                                    batch_decode=lambda tokens, **kwargs: ['decoded'])
        hidden = np.ones((1, 128, 1024), np.float32)
        result = decode(model, tokenizer, hidden, 'nmt_encoder', source_language='zh',
                        attention_mask=np.ones((1, 128), np.int64))
        np.testing.assert_array_equal(calls[0]['encoder_outputs'].last_hidden_state.numpy(), hidden)
        self.assertEqual(calls[0]['forced_bos_token_id'], 42)
        self.assertNotIn('input_ids', calls[0])
        self.assertEqual(result['text'], 'decoded')
        self.assertTrue(result['ended_with_eos'])

    def test_invalid_hidden_states_never_reach_decoder(self):
        from runtime.evaluate_aihub_encoder import decode
        with self.assertRaises(ValueError):
            decode(None, None, np.array([np.nan]), 'asr_encoder')

    def test_whisper_requests_raw_sequences_so_eos_is_not_stripped(self):
        from runtime.evaluate_aihub_encoder import decode
        def generate(**kwargs):
            if kwargs.get('return_dict_in_generate'):
                return SimpleNamespace(sequences=torch.tensor([[42, 2]]))
            return torch.tensor([[42]])
        model = SimpleNamespace(generate=generate, generation_config=SimpleNamespace(eos_token_id=2))
        tokenizer = SimpleNamespace(batch_decode=lambda *args, **kwargs: ['speech'])
        result = decode(model, tokenizer, np.ones((1, 1500, 768), np.float32), 'asr_encoder')
        self.assertTrue(result['ended_with_eos'])

    def test_nmt_body_diagnostic_uses_original_attention_mask(self):
        from runtime.evaluate_aihub_encoder import decode
        calls = []
        def generate(**kwargs):
            calls.append(kwargs)
            return torch.tensor([[2, 42, 2]])
        model = SimpleNamespace(generate=generate, generation_config=SimpleNamespace(eos_token_id=2))
        tokenizer = SimpleNamespace(convert_tokens_to_ids=lambda code: 42,
                                    batch_decode=lambda *args, **kwargs: ['translation'])
        mask = np.ones((1, 128), np.int64)
        result = decode(model, tokenizer, np.ones((1, 128, 1024), np.float32),
                        'nmt_encoder_body', source_language='zh', attention_mask=mask)
        self.assertEqual(result['text'], 'translation')
        np.testing.assert_array_equal(calls[0]['attention_mask'].numpy(), mask)

    def test_reordered_ids_cannot_attach_hidden_states_to_different_samples(self):
        from runtime.evaluate_aihub_encoder import evaluate
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {'configuration': {'component': 'asr_encoder', 'artifact_sha256': 'same'},
                        'data': {'evaluation_ids': ['vi/first', 'vi/second']},
                        'stages': {'inference': {'status': 'SUCCESS'}}}
            metadata = {'component': 'asr_encoder', 'artifact_sha256': 'same', 'eval_count': 2,
                        'evaluation_ids': ['vi/second', 'vi/first']}
            (root / 'manifest.json').write_text(json.dumps(manifest))
            (root / 'metadata.json').write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError, 'IDs/component'):
                evaluate(root, root)


if __name__ == '__main__':
    unittest.main()
