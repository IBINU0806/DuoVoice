"""Speech must retain phrasing and reach playback without hard-clipped peaks."""
import unittest

import numpy as np

from tts.cosyvoice import SpeechTTS, speech_segments


class SpeechQualityTests(unittest.TestCase):
    def test_full_scale_speech_is_attenuated_without_flattening_peaks(self):
        original = np.array([-1.0, -0.98, 0.0, 0.98, 1.0], np.float32)
        before = original.copy()
        audio = SpeechTTS._validate(original)
        np.testing.assert_allclose(audio, [-0.95, -0.931, 0.0, 0.931, 0.95])
        np.testing.assert_array_equal(original, before)

    def test_quiet_speech_is_not_amplified(self):
        original = np.array([-0.1, 0.0, 0.2], np.float32)
        np.testing.assert_array_equal(SpeechTTS._validate(original), original)

    def test_closing_quote_stays_with_its_sentence(self):
        self.assertEqual(
            speech_segments('Dừng máy! “Không được khởi động.”', 'vi'),
            ['Dừng máy!', '“Không được khởi động.”'],
        )

    def test_technical_names_keep_internal_periods(self):
        self.assertEqual(
            speech_segments('Máy PLC.S7 ở TP.HCM. Kiểm tra áp suất 12.5 bar.', 'vi'),
            ['Máy PLC.S7 ở TP.HCM.', 'Kiểm tra áp suất 12.5 bar.'],
        )

    def test_chinese_quotes_do_not_produce_punctuation_only_audio(self):
        self.assertEqual(
            speech_segments('他说：“停止机器！”然后检查。', 'zh'),
            ['他说：', '“停止机器！”', '然后检查。'],
        )

    def test_hard_limit_keeps_speech_with_trailing_punctuation(self):
        for text in ('甲' * 80 + '。', '甲' * 79 + '！”', '甲' * 76 + '12.5。'):
            with self.subTest(text=text):
                parts = speech_segments(text, 'zh')
                self.assertEqual(''.join(parts), text)
                self.assertTrue(all(any(char.isalnum() for char in part) for part in parts))
                self.assertTrue(all(len(part) <= 80 for part in parts))
                if '12.5' in text:
                    self.assertIn('12.5。', parts)

    def test_cjk_closing_quotes_stay_with_the_sentence(self):
        self.assertEqual(speech_segments('「请等等。」『好的！』', 'zh'), ['「请等等。」', '『好的！』'])

    def test_punctuation_alone_does_not_become_a_speech_phrase(self):
        self.assertEqual(speech_segments('……！？”', 'zh'), [])

    def test_leading_punctuation_is_preserved_with_speech(self):
        self.assertEqual(speech_segments('……！你好。', 'zh'), ['……！你好。'])


if __name__ == '__main__':
    unittest.main()
