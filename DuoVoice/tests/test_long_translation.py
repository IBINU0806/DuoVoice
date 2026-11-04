"""Decoder limits must not silently turn a long instruction into a partial translation."""
from types import SimpleNamespace
import unittest

import torch

from nmt.nllb import NLLBTranslator


class CharacterTokenizer:
    def convert_tokens_to_ids(self, code):
        return 7

    def __call__(self, text, return_tensors, truncation, max_length=None):
        ids = [ord(char) for char in text]
        if truncation:
            ids = ids[:max_length]
        return {"input_ids": torch.tensor([ids]), "attention_mask": torch.ones((1, len(ids)), dtype=torch.int64)}

    def batch_decode(self, output, **kwargs):
        return ["".join(chr(int(token)) for token in output[0] if int(token) >= 32)]


class LongTranslationTests(unittest.TestCase):
    def translator(self):
        translator = NLLBTranslator()
        translator._loaded = True
        translator._tokenizer = CharacterTokenizer()

        def generate(input_ids, max_new_tokens, **kwargs):
            tokens = [0] + input_ids[0].tolist() + [2]
            return torch.tensor([tokens[:max_new_tokens+1]])

        translator._model = SimpleNamespace(generate=generate, generation_config=SimpleNamespace(eos_token_id=2))
        return translator

    def test_long_instruction_keeps_its_final_clause(self):
        text = "Kiểm tra thiết bị. " * 15 + "Không mở nắp máy khi đang chạy."
        self.assertEqual(self.translator().translate(text, "vi", "zh"), text)

    def test_source_over_model_limit_is_not_silently_truncated(self):
        with self.assertRaisesRegex(ValueError, "1024"):
            self.translator().translate("x" * 1100, "vi", "zh")

    def test_unfinished_decoder_output_is_not_returned_as_a_complete_translation(self):
        with self.assertRaisesRegex(RuntimeError, "limit"):
            self.translator().translate("x" * 700, "vi", "zh")
