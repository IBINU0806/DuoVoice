"""Conversation controls exercise real Tk widgets without loading models/devices."""
import tkinter as tk
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from config import cfg
from pipeline import OneVoicePipeline
from ui.app_gui import DuoVoiceGUI


class ConversationGUITests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk desktop runtime unavailable: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        with patch.object(OneVoicePipeline, "_prewarm_models"), patch.object(
            DuoVoiceGUI, "_populate_audio_devices"
        ):
            self.gui = DuoVoiceGUI(self.root)
        self.addCleanup(self.gui.pipeline.close)
        self.addCleanup(self.restore_pair, cfg.active_lang_pair)

    @staticmethod
    def restore_pair(pair):
        cfg.active_lang_pair = pair
        cfg.src_lang, cfg.tgt_lang = pair

    def test_live_conversation_starts_with_language_detection_enabled(self):
        self.assertTrue(getattr(self.gui.pipeline, "auto_detect_language", False))

    def test_auto_toggle_restores_manual_direction_without_relabeling_presets(self):
        self.assertTrue(hasattr(self.gui, "auto_language_var"), "Live mode needs an automatic language control")
        self.gui.combo_pair.set("Chinese ➔ Vietnamese")
        self.gui._on_pair_changed()
        self.gui.auto_language_var.set(False)
        self.gui._on_auto_language_changed()
        self.assertFalse(self.gui.pipeline.auto_detect_language)
        self.assertEqual(self.gui.pipeline._pair, ("zh", "vi"))
        self.gui.auto_language_var.set(True)
        self.gui._on_auto_language_changed()
        self.gui._show_detected_language("vi", "zh")
        self.assertTrue(self.gui.pipeline.auto_detect_language)
        self.assertEqual((self.gui.current_src, self.gui.current_tgt), ("zh", "vi"))
        self.assertIn("Việt → Trung", self.gui.lbl_direction.cget("text"))

    def test_conversation_is_the_initial_tab_and_quick_tests_remain_accessible(self):
        notebooks = [child for child in self.root.winfo_children() if child.winfo_class() == "TNotebook"]
        self.assertEqual(len(notebooks), 1)
        notebook = notebooks[0]
        self.assertEqual(notebook.tab(notebook.select(), "text"), "Hội thoại trực tiếp")
        self.assertEqual(notebook.tab(1, "text"), "Thử câu & dữ liệu")
        self.assertTrue(str(self.gui.combo_presets).startswith(notebook.tabs()[1]))

    def test_recognized_language_labels_follow_each_utterance(self):
        self.assertTrue(hasattr(self.gui, "_show_detected_language"), "Live labels need the detected language")
        self.gui._handle_detected_language("zh", "vi")
        self.gui._handle_asr("你好", 120)
        self.gui._handle_nmt("你好", "Xin chào", 50)
        self.root.update()
        text = self.gui.txt_stream.get("1.0", "end")
        self.assertIn("中文 (Mandarin) (Source)", text)
        self.assertIn("Tiếng Việt (Đã dịch)", text)
        self.assertIn("你好", self.gui.lbl_interim_src.cget("text"))
        self.assertIn("Xin chào", self.gui.lbl_interim_tgt.cget("text"))

    def test_manual_mode_change_keeps_inflight_translation_language(self):
        self.gui._handle_detected_language("zh", "vi")
        self.gui._handle_asr("你好", 100)
        self.gui.auto_language_var.set(False)
        self.gui._on_auto_language_changed()
        self.gui._handle_nmt("你好", "Xin chào", 100)
        self.root.update()
        text = self.gui.txt_stream.get("1.0", "end")
        self.assertIn("Tiếng Việt (Đã dịch)", text)
        self.assertIn("Bản dịch · VI", self.gui.lbl_interim_tgt.cget("text"))

    def test_minimum_window_keeps_device_and_utility_controls_visible(self):
        self.root.geometry("920x700")
        self.root.deiconify()
        self.root.update()
        for widget in (self.gui.combo_mic, self.gui.combo_speaker, self.gui.btn_test_speaker,
                       self.gui.btn_toggle, self.gui.btn_export, self.gui.txt_stream):
            with self.subTest(widget=str(widget)):
                self.assertTrue(widget.winfo_ismapped())
                right = widget.winfo_rootx() - self.root.winfo_rootx() + widget.winfo_width()
                bottom = widget.winfo_rooty() - self.root.winfo_rooty() + widget.winfo_height()
                self.assertLessEqual(right, 920)
                self.assertLessEqual(bottom, 700)
                if isinstance(widget, tk.Button):
                    self.assertGreaterEqual(widget.winfo_width(), widget.winfo_reqwidth())

    def test_stopping_a_disconnected_microphone_still_closes_its_stream(self):
        closed = []

        def stop():
            raise OSError("microphone disconnected")

        self.gui._stream = SimpleNamespace(stop=stop, close=lambda: closed.append(True))
        self.gui._stop_mic_stream()
        self.assertEqual(closed, [True])
        self.assertIsNone(self.gui._stream)

    def test_long_turn_keeps_history_visible_and_full_text_available(self):
        self.root.geometry("920x700")
        self.root.deiconify()
        source = "Kiểm tra thiết bị sản xuất trước khi khởi động. " * 12
        translated = "请在启动之前检查生产设备。" * 20
        self.gui._handle_asr(source, 100)
        self.gui._handle_nmt(source, translated, 100)
        self.root.update()
        self.assertTrue(self.gui.txt_stream.winfo_ismapped())
        self.assertGreaterEqual(self.gui.txt_stream.winfo_height(), 50)
        self.assertIn(source, self.gui.txt_stream.get("1.0", "end"))
        self.assertIn(translated, self.gui.txt_stream.get("1.0", "end"))

    def test_failed_microphone_start_is_closed_before_fallback(self):
        events = []

        def start():
            raise OSError("low latency unavailable")

        first = SimpleNamespace(start=start, stop=lambda: None, close=lambda: events.append("first closed"))
        second = SimpleNamespace(start=lambda: events.append("fallback started"), stop=lambda: None,
                                 close=lambda: events.append("second closed"))
        streams = iter((first, second))
        device = SimpleNamespace(InputStream=lambda **kwargs: next(streams))
        with patch.dict(sys.modules, {"sounddevice": device}):
            self.assertTrue(self.gui._start_mic_stream())
        self.assertEqual(events, ["first closed", "fallback started"])
        self.gui._stop_mic_stream()
        self.assertEqual(events[-1], "second closed")
