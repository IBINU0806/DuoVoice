#!/usr/bin/env python3
"""
DuoVoice Industrial Speech Translation GUI — Phase 3 Submission Prototype
OneVoice AI Challenge 2026

Windows reference UI for real Vietnamese/Chinese ASR, NLLB and Piper speech.
Reports measured local work; no acoustic full-duplex or Snapdragon E2E claim.
Dataset presets are test inputs, not substitutes for model predictions.
"""

import sys
import time
from concurrent.futures import CancelledError
from contextlib import ExitStack
import threading
import queue
import math
import numpy as np
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import cfg, SAMPLE_RATE, CHUNK_DURATION_MS, TTS_ALLOW_ONLINE_FALLBACK
from pipeline import OneVoicePipeline

try:
    from dataset_loader import btc_data
except ImportError:
    btc_data = None

# Curated Factory Industrial Presets (Vietnamese & Chinese)
FACTORY_PRESETS_VI = [
    ("Bấm nút dừng khẩn cấp ngay, máy dập khuôn đang bị kẹt!", "E-Stop Kẹt khuôn"),
    ("Áp suất dầu thủy lực trên đồng hồ hiển thị vượt quá một trăm năm mươi bar.", "Áp suất dầu thủy lực"),
    ("Tất cả công nhân phải đội mũ bảo hộ và đeo kính an toàn trước khi vào xưởng.", "An toàn lao động EHS"),
    ("Máy hàn TIG bị hết khí Argon bảo vệ, đường hàn bị rỗ khí nghiêm trọng.", "Sự cố máy hàn TIG"),
    ("Mũi dao phay của máy CNC số ba bị mòn, phôi gia công xuất hiện nhiều bavia.", "Dao phay CNC & Ba-via"),
    ("Điện áp nguồn cấp hai mươi bốn vôn bị sụt xuống còn mười tám vôn.", "Sụt áp nguồn DC"),
    ("Điều chỉnh nhiệt độ nòng trục vít máy ép nhựa xuống hai trăm độ C.", "Nhiệt độ ép nhựa"),
]

FACTORY_PRESETS_ZH = [
    ("立刻按下紧急停机按钮，冲压机卡模了！", "E-Stop 紧急卡模"),
    ("仪表盘上显示的液压油压力超过一百五十巴。", "液压油压力过高"),
    ("所有工人进入车间前必须佩戴安全帽和防护眼镜。", "EHS 安全生产"),
    ("TIG焊接机保护氩气耗尽，焊缝出现严重气孔。", "TIG焊接故障"),
    ("三号CNC铣刀磨损，加工工件出现大量毛刺。", "CNC铣刀磨损"),
    ("二十四伏供电电源电压降至十八伏。", "DC电源压降"),
    ("将注塑机螺杆料筒温度调低至两百摄氏度。", "注塑机温度设定"),
]


def format_tts_latency(milliseconds):
    if milliseconds < 0.1:
        return "<0.1 ms"
    return f"{milliseconds:.1f} ms" if milliseconds < 10 else f"{milliseconds:.0f} ms"


class DuoVoiceGUI:
    def __init__(self, root, heartbeat=None):
        self.root = root
        self._ui_thread_id = threading.get_ident()
        self._ui_events = queue.Queue()
        self._ui_level_lock = threading.Lock()
        self._ui_audio_level = None
        self._closing = False
        self._heartbeat = heartbeat
        self._next_heartbeat = 0.0
        self.root.title("DuoVoice — Hội thoại Việt ⇄ Trung")
        self.root.geometry("1060x800")
        self.root.minsize(920, 700)
        self.root.configure(bg="#0f172a")

        # Language state: Vietnamese ⇄ Chinese only
        self.current_src = "vi"
        self.current_tgt = "zh"
        self._live_src, self._live_tgt = "vi", "zh"
        self.auto_language_var = tk.BooleanVar(value=True)

        # Audio replay & export state
        self._last_audio = None
        self._last_text_translated = ""
        self._benchmark_records = []
        self._all_presets_cache = []

        # Initialize Pipeline
        self.pipeline = OneVoicePipeline()
        self.pipeline.set_auto_detect_language(True)
        self.is_running = False
        self._stream = None
        self.selected_mic_idx = None
        self._device_index_map = []
        self.selected_speaker_idx = None
        self._speaker_index_map = []

        # Wire pipeline callbacks
        self.pipeline.on_transcription = self._handle_asr
        self.pipeline.on_translation = self._handle_nmt
        self.pipeline.on_latency = self._handle_latency
        self.pipeline.on_status = self._handle_status
        self.pipeline.on_interim_transcription = self._handle_interim_asr
        self.pipeline.on_interim_translation = self._handle_interim_nmt
        self.pipeline.on_audio_level = self._handle_audio_level
        self.pipeline.on_voice_state = self._handle_voice_state
        self.pipeline.on_audio_output = self._handle_audio_output
        self.pipeline.on_result = self._handle_result
        self.pipeline.on_language_detected = self._handle_detected_language

        # Safe close protocol
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._setup_styles()
        self._setup_ui()
        self._populate_audio_devices()
        self._update_presets_for_pair()
        if self.pipeline.is_ready:
            self._handle_status("ready")
        elif self.pipeline._load_error:
            self._handle_status(f"error: {self.pipeline._load_error}")
        self._ui_timer = self.root.after(25, self._drain_ui_events)
        self.root.bind("<Destroy>", self._stop_ui_updates, add="+")

    def _post_ui(self, callback, *args):
        if getattr(self, "_closing", False):
            return
        if threading.get_ident() == getattr(self, "_ui_thread_id", threading.main_thread().ident):
            callback(*args)
        else:
            # Workers must never marshal into Tk while holding capture/model locks.
            self._ui_events.put_nowait((callback, args))

    def _drain_ui_events(self):
        if self._closing:
            return
        self._pulse_ui()
        try:
            for _ in range(64):
                try:
                    callback, args = self._ui_events.get_nowait()
                except queue.Empty:
                    break
                try:
                    callback(*args)
                except Exception:
                    self.root.report_callback_exception(*sys.exc_info())
            with self._ui_level_lock:
                level, self._ui_audio_level = self._ui_audio_level, None
            if level is not None:
                self._update_vu_meter(*level)
        finally:
            if not self._closing:
                self._ui_timer = self.root.after(25, self._drain_ui_events)

    def _pulse_ui(self):
        if self._heartbeat is not None and time.monotonic() >= self._next_heartbeat:
            try:
                self._heartbeat()
            except Exception as exc:
                self._heartbeat = None
                print(f"[GUI] Optional hang diagnostics disabled: {exc}")
            self._next_heartbeat = time.monotonic() + 1.0

    def _stop_ui_updates(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        self._closing = True
        timer = getattr(self, "_ui_timer", None)
        if timer is not None:
            self.root.after_cancel(timer)
            self._ui_timer = None

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox",
                        fieldbackground="#1e293b",
                        background="#334155",
                        foreground="#f8fafc",
                        darkcolor="#1e293b",
                        lightcolor="#1e293b")
        style.map("TCombobox", fieldbackground=[("readonly", "#1e293b")])
        style.configure("TNotebook", background="#0f172a", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#cbd5e1",
                        padding=(18, 9), font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#2563eb")],
                  foreground=[("selected", "#ffffff")])

    def _setup_ui(self):
        # ══════════════════════════════════════════════════════════════════
        # 1. Header Banner & Verification Badges
        # ══════════════════════════════════════════════════════════════════
        header_frame = tk.Frame(self.root, bg="#111827", padx=16, pady=10, highlightthickness=1, highlightbackground="#1f2937")
        header_frame.pack(fill=tk.X)

        top_row = tk.Frame(header_frame, bg="#111827")
        top_row.pack(fill=tk.X)

        title_lbl = tk.Label(
            top_row,
            text="DUOVOICE  ·  Việt ⇄ 中文",
            font=("Segoe UI", 15, "bold"),
            fg="#ffffff",
            bg="#111827"
        )
        title_lbl.pack(side=tk.LEFT)

        # Right Badges
        badge_box = tk.Frame(top_row, bg="#111827")
        badge_box.pack(side=tk.RIGHT)

        lbl_offline = tk.Label(
            badge_box,
            text=" TTS CÓ TRỰC TUYẾN " if TTS_ALLOW_ONLINE_FALLBACK else " XỬ LÝ OFFLINE ",
            font=("Segoe UI", 9, "bold"),
            fg="#10b981",
            bg="#064e3b",
            padx=8,
            pady=3,
            relief=tk.FLAT
        )
        lbl_offline.pack(side=tk.LEFT, padx=3)

        lbl_npu = tk.Label(
            badge_box,
            text=" LOCAL PC RUNTIME ",
            font=("Segoe UI", 8, "bold"),
            fg="#38bdf8",
            bg="#0c4a6e",
            padx=8,
            pady=3,
            relief=tk.FLAT
        )
        lbl_npu.pack(side=tk.LEFT, padx=3)

        sub_row = tk.Frame(header_frame, bg="#111827")
        sub_row.pack(fill=tk.X, pady=(3, 0))

        sub_lbl = tk.Label(
            sub_row,
            text="Nói luân phiên bằng tiếng Việt hoặc tiếng Trung · Tự nhận ngôn ngữ, dịch và đọc sau mỗi lượt nói",
            font=("Segoe UI", 9),
            fg="#94a3b8",
            bg="#111827"
        )
        sub_lbl.pack(side=tk.LEFT)

        # ══════════════════════════════════════════════════════════════════
        # 2. Metric / Latency Cards (4 Cards)
        # ══════════════════════════════════════════════════════════════════
        metrics_frame = tk.Frame(self.root, bg="#0f172a", padx=16, pady=8)
        metrics_frame.pack(fill=tk.X)

        self.card_asr, self.card_asr_sub = self._create_card(
            metrics_frame, "NHẬN GIỌNG NÓI", "-- ms", "PhoWhisper / Whisper", "#38bdf8", 0
        )
        self.card_nmt, self.card_nmt_sub = self._create_card(
            metrics_frame, "DỊCH VĂN BẢN", "-- ms", "NLLB-200 / Cache", "#c084fc", 1
        )
        self.card_tts, self.card_tts_sub = self._create_card(
            metrics_frame, "TẠO GIỌNG ĐỌC", "-- ms", "Piper offline", "#f472b6", 2
        )
        self.card_tot, self.card_tot_sub = self._create_card(
            metrics_frame, "NGẮT CÂU → ÂM THANH", "-- ms", "Thời gian xử lý trên máy", "#34d399", 3
        )

        # ══════════════════════════════════════════════════════════════════
        # 3. Control Panel (Live Mic + Real-Time VU Meter + Language Swap)
        # ══════════════════════════════════════════════════════════════════
        ctrl_frame = tk.Frame(self.root, bg="#1e293b", padx=14, pady=8, highlightthickness=1, highlightbackground="#334155")
        ctrl_frame.pack(fill=tk.X, padx=16, pady=(0, 8))

        # Row 1: Start Button + Input Mic Selection + Status
        ctrl_row1 = tk.Frame(ctrl_frame, bg="#1e293b")
        ctrl_row1.pack(fill=tk.X)

        self.btn_toggle = tk.Button(
            ctrl_row1,
            text="▶  BẮT ĐẦU HỘI THOẠI",
            font=("Segoe UI", 10, "bold"),
            bg="#10b981",
            fg="#ffffff",
            activebackground="#059669",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=16,
            pady=5,
            cursor="hand2",
            command=self._toggle_live,
            state=tk.DISABLED,
        )
        self.btn_toggle.pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(ctrl_row1, text="NGẮT PHÁT", command=self.pipeline.interrupt_playback,
                  bg="#334155", fg="#ffffff", relief=tk.FLAT, padx=8).pack(side=tk.LEFT, padx=(0, 8))

        device_row = tk.Frame(ctrl_frame, bg="#1e293b")
        device_row.pack(fill=tk.X, pady=(8, 0))

        tk.Label(
            device_row,
            text="🎤 Mic:",
            font=("Segoe UI", 9, "bold"),
            fg="#cbd5e1",
            bg="#1e293b"
        ).pack(side=tk.LEFT, padx=(0, 3))

        self.combo_mic = ttk.Combobox(device_row, width=24, state="readonly")
        self.combo_mic.pack(side=tk.LEFT, padx=(0, 8), fill=tk.X, expand=True)
        self.combo_mic.bind("<<ComboboxSelected>>", self._on_mic_device_changed)

        tk.Label(
            device_row,
            text="🔊 Loa:",
            font=("Segoe UI", 9, "bold"),
            fg="#cbd5e1",
            bg="#1e293b"
        ).pack(side=tk.LEFT, padx=(0, 3))

        self.combo_speaker = ttk.Combobox(device_row, width=24, state="readonly")
        self.combo_speaker.pack(side=tk.LEFT, padx=(0, 6), fill=tk.X, expand=True)
        self.combo_speaker.bind("<<ComboboxSelected>>", self._on_speaker_device_changed)

        self.btn_test_speaker = tk.Button(
            device_row,
            text="▶ Test Loa",
            font=("Segoe UI", 8, "bold"),
            bg="#334155",
            fg="#38bdf8",
            activebackground="#475569",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=6,
            pady=2,
            cursor="hand2",
            command=self._test_speaker
        )
        self.btn_test_speaker.pack(side=tk.LEFT, padx=(0, 10))

        self.lbl_mic_status = tk.Label(
            ctrl_frame,
            text="Đang nạp model nhận giọng, dịch và hai giọng đọc...",
            font=("Segoe UI", 9),
            fg="#38bdf8",
            bg="#1e293b",
            anchor="w"
        )
        self.lbl_mic_status.pack(fill=tk.X, pady=(7, 0))

        # Row 2: Live VU Meter & Adaptive VAD Voice Activity Indicator
        ctrl_row2 = tk.Frame(ctrl_frame, bg="#1e293b")
        ctrl_row2.pack(fill=tk.X, pady=(6, 0))

        tk.Label(
            ctrl_row2,
            text="Âm lượng Mic:",
            font=("Segoe UI", 8, "bold"),
            fg="#64748b",
            bg="#1e293b"
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.vu_canvas = tk.Canvas(
            ctrl_row2,
            width=150,
            height=12,
            bg="#0f172a",
            highlightthickness=1,
            highlightbackground="#334155"
        )
        self.vu_canvas.pack(side=tk.LEFT, padx=(0, 8))

        self.lbl_vu_info = tk.Label(
            ctrl_row2,
            text="-- dB · Lọc ồn thích ứng",
            font=("Consolas", 8),
            fg="#94a3b8",
            bg="#1e293b"
        )
        self.lbl_vu_info.pack(side=tk.LEFT, padx=(0, 10))

        self.lbl_vad_indicator = tk.Label(
            ctrl_row2,
            text="⚪ Chờ giọng nói",
            font=("Segoe UI", 8, "bold"),
            fg="#94a3b8",
            bg="#1e293b"
        )
        self.lbl_vad_indicator.pack(side=tk.LEFT)
        tk.Checkbutton(
            ctrl_row2, text="Tự nhận Việt ⇄ Trung", variable=self.auto_language_var,
            command=self._on_auto_language_changed, bg="#1e293b", fg="#e2e8f0",
            selectcolor="#0f172a", activebackground="#1e293b", activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        ).pack(side=tk.RIGHT)
        self.lbl_direction = tk.Label(ctrl_row1, text="Tự động · Chờ tiếng Việt hoặc tiếng Trung",
                                      bg="#1e293b", fg="#34d399", anchor="w",
                                      font=("Segoe UI", 10, "bold"))
        self.lbl_direction.pack(side=tk.RIGHT, padx=(12, 0))

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 8))
        conversation_frame = tk.Frame(notebook, bg="#0f172a")
        test_tab = tk.Frame(notebook, bg="#0f172a")
        notebook.add(conversation_frame, text="Hội thoại trực tiếp")
        notebook.add(test_tab, text="Thử câu & dữ liệu")

        # ══════════════════════════════════════════════════════════════════
        # 4. Quick Test Industrial Sentences & Official BTC Dataset
        # ══════════════════════════════════════════════════════════════════
        test_frame = tk.LabelFrame(
            test_tab,
            text="  Thử câu mẫu / audio dataset  ",
            font=("Segoe UI", 9, "bold"),
            fg="#60a5fa",
            bg="#0f172a",
            padx=12,
            pady=8,
            highlightthickness=1,
            highlightbackground="#334155"
        )
        test_frame.pack(fill=tk.X, padx=8, pady=8)

        # Row 1: Language Pair Selection + 1-Click Swap
        pair_row = tk.Frame(ctrl_frame, bg="#0f172a")
        pair_row.pack(fill=tk.X, pady=(0, 6))

        tk.Label(
            pair_row,
            text="Chiều thủ công / câu thử:",
            font=("Segoe UI", 9, "bold"),
            fg="#e2e8f0",
            bg="#0f172a"
        ).pack(side=tk.LEFT, padx=(0, 6))

        # ONLY Vietnamese ⇄ Chinese
        self.combo_pair = ttk.Combobox(
            pair_row,
            values=[
                "Vietnamese ➔ Chinese (Mandarin)",
                "Chinese ➔ Vietnamese"
            ],
            state="readonly",
            font=("Segoe UI", 9),
            width=28
        )
        self.combo_pair.set("Vietnamese ➔ Chinese (Mandarin)")
        self.combo_pair.pack(side=tk.LEFT, padx=(0, 6))
        self.combo_pair.bind("<<ComboboxSelected>>", self._on_pair_changed)

        # 1-Click Swap Button
        self.btn_swap = tk.Button(
            pair_row,
            text="⇄ ĐẢO CHIỀU",
            font=("Segoe UI", 9, "bold"),
            bg="#334155",
            fg="#ffffff",
            activebackground="#475569",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._swap_languages
        )
        self.btn_swap.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(
            pair_row,
            text="Mic tự động hoạt động độc lập với chiều thử câu.",
            font=("Segoe UI", 8),
            fg="#94a3b8",
            bg="#0f172a"
        ).pack(side=tk.LEFT)

        # Row 2: Search & Filter Bar for 187 sentences
        filter_row = tk.Frame(test_frame, bg="#0f172a")
        filter_row.pack(fill=tk.X, pady=(0, 6))

        tk.Label(
            filter_row,
            text="🔍 Tìm kiếm / Lọc ID:",
            font=("Segoe UI", 9, "bold"),
            fg="#a78bfa",
            bg="#0f172a"
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.entry_filter = tk.Entry(
            filter_row,
            font=("Segoe UI", 9),
            bg="#1e293b",
            fg="#f8fafc",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            width=24
        )
        self.entry_filter.pack(side=tk.LEFT, padx=(0, 8), ipady=2)
        self.entry_filter.bind("<KeyRelease>", self._on_filter_changed)

        btn_clear_filter = tk.Button(
            filter_row,
            text="✕ Xoá tìm",
            font=("Segoe UI", 8),
            bg="#334155",
            fg="#94a3b8",
            activebackground="#475569",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=6,
            pady=1,
            cursor="hand2",
            command=self._clear_filter
        )
        btn_clear_filter.pack(side=tk.LEFT, padx=(0, 10))

        self.lbl_count = tk.Label(
            filter_row,
            text="Tổng cộng: 187 câu (180 BTC Vie-Man + 7 EHS)",
            font=("Segoe UI", 8, "bold"),
            fg="#38bdf8",
            bg="#0f172a"
        )
        self.lbl_count.pack(side=tk.LEFT)

        # Row 3: Direct Preset Dropdown (Height 25 for smooth scrolling) + Action Buttons
        test_row = tk.Frame(test_frame, bg="#0f172a")
        test_row.pack(fill=tk.X, pady=(0, 4))

        self.preset_var = tk.StringVar()
        self.combo_presets = ttk.Combobox(
            test_row,
            textvariable=self.preset_var,
            state="readonly",
            font=("Segoe UI", 9),
            width=65,
            height=25
        )
        self.combo_presets.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8), ipady=3)

        self.btn_run_audio = tk.Button(
            test_row,
            text="🎙 Test Audio (.wav)",
            font=("Segoe UI", 9, "bold"),
            bg="#059669",
            fg="#ffffff",
            activebackground="#047857",
            relief=tk.FLAT,
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._run_selected_audio
        )
        self.btn_run_audio.pack(side=tk.RIGHT, padx=(6, 0))

        self.btn_run_test = tk.Button(
            test_row,
            text="⚡ Run Test Sentence",
            font=("Segoe UI", 9, "bold"),
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            relief=tk.FLAT,
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._run_selected_preset
        )
        self.btn_run_test.pack(side=tk.RIGHT)

        # Row 3: Custom Text Input (Cho phép BGK tự gõ câu bất kỳ ngoài danh sách)
        custom_row = tk.Frame(test_frame, bg="#0f172a")
        # Quick testing is intentionally preset-only; do not expose arbitrary text input.
        custom_row.pack_forget()

        tk.Label(
            custom_row,
            text="✍️ Tự gõ câu mới:",
            font=("Segoe UI", 9, "bold"),
            fg="#38bdf8",
            bg="#0f172a"
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.custom_entry = tk.Entry(
            custom_row,
            font=("Segoe UI", 9),
            bg="#1e293b",
            fg="#f8fafc",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#475569"
        )
        self.custom_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3, padx=(0, 8))
        self.custom_entry.insert(0, "Hôm nay dây chuyền sản xuất số hai cần kiểm tra bảo dưỡng định kỳ.")
        self.custom_entry.bind("<Return>", lambda e: self._run_custom_text())

        self.btn_run_custom = tk.Button(
            custom_row,
            text="🚀 Dịch & Phát Âm",
            font=("Segoe UI", 9, "bold"),
            bg="#7c3aed",
            fg="#ffffff",
            activebackground="#6d28d9",
            relief=tk.FLAT,
            padx=12,
            pady=3,
            cursor="hand2",
            command=self._run_custom_text
        )
        self.btn_run_custom.pack(side=tk.RIGHT)

        # ══════════════════════════════════════════════════════════════════
        # 4.5. Live capture status and optional interim results
        # ══════════════════════════════════════════════════════════════════
        interim_frame = tk.Frame(
            conversation_frame, bg="#0b1329", padx=16, pady=8, highlightthickness=1, highlightbackground="#1d4ed8"
        )
        interim_frame.pack(fill=tk.X, padx=16, pady=(0, 8))

        top_interim = tk.Frame(interim_frame, bg="#0b1329")
        top_interim.pack(fill=tk.X)

        tk.Label(
            top_interim,
            text="HỘI THOẠI TRỰC TIẾP",
            font=("Segoe UI", 9, "bold"),
            fg="#38bdf8",
            bg="#0b1329"
        ).pack(side=tk.LEFT)

        self.lbl_interim_badge = tk.Label(
            top_interim,
            text=" CHỜ NÓI ",
            font=("Segoe UI", 8, "bold"),
            fg="#94a3b8",
            bg="#1e293b",
            padx=6,
            pady=1
        )
        self.lbl_interim_badge.pack(side=tk.RIGHT)

        self.lbl_interim_src = tk.Label(
            interim_frame,
            text="🗣️ Đang nghe: Nói vào mic, sau đó ngừng một nhịp để nhận dạng.",
            font=("Segoe UI", 14),
            fg="#93c5fd",
            bg="#0b1329",
            anchor="nw", justify=tk.LEFT, wraplength=840, height=2
        )
        self.lbl_interim_src.pack(fill=tk.X, pady=(3, 2))

        self.lbl_interim_tgt = tk.Label(
            interim_frame,
            text="🔊 Lời dịch được phát từng cụm sau khi có bản dịch hoàn chỉnh.",
            font=("Segoe UI", 15, "bold"),
            fg="#fbcfe8",
            bg="#0b1329",
            anchor="nw", justify=tk.LEFT, wraplength=840, height=2
        )
        self.lbl_interim_tgt.pack(fill=tk.X)

        # ══════════════════════════════════════════════════════════════════
        # 5. Conversation Display Stream
        # ══════════════════════════════════════════════════════════════════
        log_frame = tk.Frame(conversation_frame, bg="#0f172a", padx=16)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self.txt_stream = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg="#090d16",
            fg="#e5e7eb",
            insertbackground="#ffffff",
            padx=12,
            pady=12,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#1f2937"
        )
        self.txt_stream.pack(fill=tk.BOTH, expand=True)

        # Configure Text Tags
        self.txt_stream.tag_config("time", foreground="#6b7280", font=("Consolas", 9))
        self.txt_stream.tag_config("vi_header", foreground="#34d399", font=("Segoe UI", 10, "bold"))
        self.txt_stream.tag_config("vi_text", foreground="#a7f3d0", font=("Segoe UI", 11))
        self.txt_stream.tag_config("zh_header", foreground="#60a5fa", font=("Segoe UI", 10, "bold"))
        self.txt_stream.tag_config("zh_text", foreground="#bfdbfe", font=("Segoe UI", 12, "bold"))
        self.txt_stream.tag_config("latency", foreground="#fbbf24", font=("Consolas", 9))
        self.txt_stream.tag_config("info_text", foreground="#94a3b8", font=("Consolas", 9))
        self.txt_stream.tag_config("div", foreground="#222f47")

        # Initial Welcome Messages
        self._append_system("Sẵn sàng cho hội thoại Việt ⇄ Trung.", "Chọn mic/loa, chờ model sẵn sàng rồi bắt đầu. Nói từng lượt và ngừng một nhịp; dùng tai nghe để giảm tiếng vọng.")

        # ══════════════════════════════════════════════════════════════════
        # 6. Bottom Utility Bar (Replay, Copy, Clear, Export)
        # ══════════════════════════════════════════════════════════════════
        bottom_bar = tk.Frame(self.root, bg="#111827", padx=16, pady=6, highlightthickness=1, highlightbackground="#1f2937")
        bottom_bar.pack(fill=tk.X, side=tk.BOTTOM, before=notebook)

        self.btn_replay = tk.Button(
            bottom_bar,
            text="🔊 Phát Lại Âm Thanh",
            font=("Segoe UI", 9, "bold"),
            bg="#334155",
            fg="#f8fafc",
            activebackground="#475569",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._replay_audio
        )
        self.btn_replay.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_copy = tk.Button(
            bottom_bar,
            text="📋 Copy Bản Dịch",
            font=("Segoe UI", 9),
            bg="#334155",
            fg="#f8fafc",
            activebackground="#475569",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._copy_translation
        )
        self.btn_copy.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_clear = tk.Button(
            bottom_bar,
            text="🗑 Xóa Màn Hình (Clear)",
            font=("Segoe UI", 9),
            bg="#334155",
            fg="#f8fafc",
            activebackground="#475569",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._clear_logs
        )
        self.btn_clear.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_export = tk.Button(
            bottom_bar,
            text="💾 Xuất Log Benchmark",
            font=("Segoe UI", 9),
            bg="#334155",
            fg="#f8fafc",
            activebackground="#475569",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._export_benchmark_log
        )
        self.btn_export.pack(side=tk.LEFT)

        self.lbl_footer = tk.Label(
            bottom_bar,
            text="Nói từng lượt · Ngừng một nhịp để dịch",
            font=("Segoe UI", 8),
            fg="#64748b",
            bg="#111827"
        )
        self.lbl_footer.pack(side=tk.RIGHT)

    def _create_card(self, parent, title, initial_val, sub_label, color, col_idx):
        card = tk.Frame(parent, bg="#1e293b", padx=12, pady=8, relief=tk.FLAT, highlightthickness=1, highlightbackground="#334155")
        card.grid(row=0, column=col_idx, padx=5, sticky="nsew")
        parent.grid_columnconfigure(col_idx, weight=1)

        lbl_t = tk.Label(card, text=title, font=("Segoe UI", 8, "bold"), fg="#94a3b8", bg="#1e293b")
        lbl_t.pack(anchor="w")

        lbl_v = tk.Label(card, text=initial_val, font=("Segoe UI", 14, "bold"), fg=color, bg="#1e293b")
        lbl_v.pack(anchor="w", pady=(1, 0))

        lbl_s = tk.Label(card, text=sub_label, font=("Segoe UI", 8), fg="#64748b", bg="#1e293b")
        lbl_s.pack(anchor="w")
        return lbl_v, lbl_s

    def _append_system(self, main_text, sub_text=""):
        t_str = time.strftime("%H:%M:%S")
        self.txt_stream.insert(tk.END, f"[{t_str}] [System] ", "time")
        self.txt_stream.insert(tk.END, f"{main_text}\n", "latency")
        if sub_text:
            self.txt_stream.insert(tk.END, f"  {sub_text}\n", "info_text")
        self.txt_stream.insert(tk.END, "─" * 65 + "\n", "div")
        self.txt_stream.see(tk.END)

    def _append_log(self, sender, main_text, sub_text=""):
        t_str = time.strftime("%H:%M:%S")
        self.txt_stream.insert(tk.END, f"[{t_str}] ", "time")

        if "(ASR)" in sender or "Source" in sender or "Nguồn" in sender:
            flag = "🇻🇳" if "VI" in sender or "Vi" in sender else "🇨🇳"
            lang_name = "Tiếng Việt (Source)" if "VI" in sender or "Vi" in sender else "中文 (Mandarin) (Source)"
            self.txt_stream.insert(tk.END, f"{flag} {lang_name}:\n", "vi_header")
            self.txt_stream.insert(tk.END, f"  \"{main_text}\"\n", "vi_text")
        elif "(NMT)" in sender or "Translated" in sender or "Đã dịch" in sender:
            flag = "🇨🇳" if "ZH" in sender or "Zh" in sender else "🇻🇳"
            lang_name = "中文 (Translated)" if "ZH" in sender or "Zh" in sender else "Tiếng Việt (Đã dịch)"
            self.txt_stream.insert(tk.END, f"{flag} {lang_name}:\n", "zh_header")
            self.txt_stream.insert(tk.END, f"  \"{main_text}\"\n", "zh_text")
        else:
            self.txt_stream.insert(tk.END, f"[{sender}] {main_text}\n", "latency")
            if sub_text:
                self.txt_stream.insert(tk.END, f"  {sub_text}\n", "info_text")

        self.txt_stream.insert(tk.END, "─" * 65 + "\n", "div")
        self.txt_stream.see(tk.END)

    def _populate_audio_devices(self):
        """Discover available audio input and output devices and populate the comboboxes."""
        try:
            import sounddevice as sd
            devs = sd.query_devices()

            # 1. Populate Input Microphones
            in_items = []
            self._device_index_map = []
            default_in = None
            default_out = None
            try:
                if sd.default.device:
                    default_in = sd.default.device[0]
                    default_out = sd.default.device[1]
            except Exception:
                pass

            default_in_idx = 0

            for i, d in enumerate(devs):
                if d.get("max_input_channels", 0) > 0:
                    name = d.get("name", f"Device {i}")
                    short_name = name[:20] + ("..." if len(name) > 20 else "")
                    is_def = " ★" if i == default_in else ""
                    in_items.append(f"[{i}] {short_name}{is_def}")
                    self._device_index_map.append(i)
                    if i == default_in:
                        default_in_idx = len(in_items) - 1

            if in_items:
                self.combo_mic["values"] = in_items
                self.combo_mic.current(default_in_idx)
                self.selected_mic_idx = self._device_index_map[default_in_idx]
            else:
                self.combo_mic["values"] = ["Mặc định"]
                self.combo_mic.current(0)
                self.selected_mic_idx = None

            # 2. Populate Output Speakers / Headphones
            out_items = []
            self._speaker_index_map = []
            default_out_idx = 0

            for i, d in enumerate(devs):
                if d.get("max_output_channels", 0) > 0:
                    name = d.get("name", f"Device {i}")
                    short_name = name[:20] + ("..." if len(name) > 20 else "")
                    is_def = " ★" if i == default_out else ""
                    out_items.append(f"[{i}] {short_name}{is_def}")
                    self._speaker_index_map.append(i)
                    if i == default_out:
                        default_out_idx = len(out_items) - 1

            if out_items:
                self.combo_speaker["values"] = out_items
                self.combo_speaker.current(default_out_idx)
                self.selected_speaker_idx = self._speaker_index_map[default_out_idx]
                self.pipeline.speaker_device = self.selected_speaker_idx
            else:
                self.combo_speaker["values"] = ["Mặc định"]
                self.combo_speaker.current(0)
                self.selected_speaker_idx = None
                self.pipeline.speaker_device = None

        except Exception as e:
            print(f"[UI] Audio device enumeration notice: {e}")
            self.combo_mic["values"] = ["Mặc định"]
            self.combo_mic.current(0)
            self.combo_speaker["values"] = ["Mặc định"]
            self.combo_speaker.current(0)
            self.selected_mic_idx = None
            self.selected_speaker_idx = None

    def _on_mic_device_changed(self, event=None):
        idx = self.combo_mic.current()
        if idx >= 0 and hasattr(self, "_device_index_map") and idx < len(self._device_index_map):
            self.selected_mic_idx = self._device_index_map[idx]
            print(f"[UI] Selected mic device #{self.selected_mic_idx}")
            if self.is_running:
                self._stop_mic_stream()
                self._start_mic_stream()

    def _on_speaker_device_changed(self, event=None):
        idx = self.combo_speaker.current()
        if idx >= 0 and hasattr(self, "_speaker_index_map") and idx < len(self._speaker_index_map):
            self.selected_speaker_idx = self._speaker_index_map[idx]
            self.pipeline.speaker_device = self.selected_speaker_idx
            print(f"[UI] Selected speaker output device #{self.selected_speaker_idx}")
            self.lbl_mic_status.configure(
                text=f"🔊 Đã chọn loa/tai nghe: Device #{self.selected_speaker_idx}. Nhấn 'Test Loa' để nghe thử.",
                fg="#38bdf8"
            )

    def _test_speaker(self):
        """Play an immediate test chime through the selected speaker device."""
        try:
            sr = 24000
            t1 = np.linspace(0, 0.18, int(sr * 0.18), endpoint=False)
            tone1 = 0.25 * np.sin(2.0 * np.pi * 523.25 * t1) * np.exp(-3.0 * t1)
            t2 = np.linspace(0, 0.35, int(sr * 0.35), endpoint=False)
            tone2 = 0.30 * np.sin(2.0 * np.pi * 659.25 * t2) * np.exp(-2.5 * t2)
            chime = np.concatenate([tone1, tone2]).astype(np.float32)

            self.lbl_mic_status.configure(
                text="🔊 Đang phát chuông kiểm tra loa...",
                fg="#34d399"
            )
            self.pipeline._play_audio(chime, sample_rate=sr)
        except Exception as e:
            self.lbl_mic_status.configure(text=f"Lỗi kiểm tra loa: {e}", fg="#f43f5e")

    def _handle_audio_output(self, audio_data: np.ndarray):
        """Callback from pipeline whenever audio is synthesized and sent to speaker."""
        self._last_audio = audio_data

    def _handle_interim_asr(self, text):
        self._post_ui(self._update_interim_src, text)

    def _handle_interim_nmt(self, src_text, tgt_text):
        self._post_ui(self._update_interim_tgt, tgt_text)

    def _handle_audio_level(self, rms, peak, is_speech, status_str):
        if getattr(self, "_closing", False):
            return
        with self._ui_level_lock:
            self._ui_audio_level = (rms, peak, is_speech, status_str)

    def _handle_voice_state(self, state):
        self._post_ui(self._update_voice_state, state)

    def _update_interim_src(self, text):
        if not text:
            return
        flag = "🇻🇳" if self.current_src == "vi" else "🇨🇳"
        self.lbl_interim_src.configure(text=f"{flag} Đang nhận diện: \"{text}\"")
        self.lbl_interim_badge.configure(text="⚡ DỊCH SONG SONG", bg="#0369a1", fg="#38bdf8")

    def _update_interim_tgt(self, text):
        if not text:
            return
        flag = "🇨🇳" if self.current_tgt == "zh" else "🇻🇳"
        self.lbl_interim_tgt.configure(text=f"{flag} Dịch song song: \"{text}\"")

    def _update_vu_meter(self, rms: float, peak: float, is_speech: bool, status_str: str):
        try:
            import math
            db = 20.0 * math.log10(max(rms, 1e-5))
            norm = min(1.0, max(0.0, (db + 50.0) / 45.0))

            w = self.vu_canvas.winfo_width() or 150
            h = self.vu_canvas.winfo_height() or 12
            self.vu_canvas.delete("all")

            bar_w = int(norm * w)
            color = "#10b981" if db < -14 else ("#f59e0b" if db < -4 else "#ef4444")
            if bar_w > 0:
                self.vu_canvas.create_rectangle(0, 0, bar_w, h, fill=color, outline="")

            # Dynamic tick lines
            for frac in (0.33, 0.66):
                self.vu_canvas.create_line(int(frac * w), 0, int(frac * w), h, fill="#334155")

            self.lbl_vu_info.configure(text=f"{db:.0f} dB · {status_str}")

            if is_speech:
                self.lbl_vad_indicator.configure(text="🗣️ VOICE ACTIVE", fg="#34d399")
            else:
                self.lbl_vad_indicator.configure(text="⚪ LẮNG NGHE", fg="#94a3b8")
        except Exception:
            pass

    def _update_voice_state(self, state: str):
        try:
            if state == "speech_start":
                self.lbl_mic_status.configure(text="🗣️ Đang thu giọng nói; ngừng một nhịp để nhận dạng và dịch...", fg="#38bdf8")
                self.lbl_interim_badge.configure(text="⚡ ĐANG NÓI", bg="#1d4ed8", fg="#ffffff")
            elif state == "endpoint":
                self.lbl_mic_status.configure(text="⏸️ Người đọc dừng nói ➔ Đang chốt dịch câu hoàn chỉnh...", fg="#f59e0b")
                self.lbl_interim_badge.configure(text="✓ CHỐT DỊCH", bg="#065f46", fg="#34d399")
        except Exception:
            pass

    def _clear_interim_display(self):
        try:
            self.lbl_interim_src.configure(text="🗣️ Đang nghe: (Sẵn sàng nhận diện câu tiếp theo...)")
            self.lbl_interim_tgt.configure(text="🔊 Chờ câu nói mới để dịch và phát lời đọc.")
            self.lbl_interim_badge.configure(text=" CHỜ NÓI ", bg="#1e293b", fg="#94a3b8")
        except Exception:
            pass

    def _handle_asr(self, text, latency_ms):
        src = getattr(self, "_live_src", self.current_src)
        self._post_ui(self._append_log, f"{src.upper()} (ASR)", text)
        self._post_ui(self.lbl_interim_src.configure, {"text": f"Đã nghe · {src.upper()}: {text}"})
        self._post_ui(self.card_asr.configure, {"text": f"{latency_ms:.0f} ms"})
        self._post_ui(self.card_asr_sub.configure, {"text": "Measured ASR latency"})

    def _handle_nmt(self, src_text, tgt_text, latency_ms):
        self._last_text_translated = tgt_text
        tgt = getattr(self, "_live_tgt", self.current_tgt)
        self._post_ui(self._append_log, f"{tgt.upper()} (NMT)", tgt_text)
        self._post_ui(self.lbl_interim_tgt.configure, {"text": f"Bản dịch · {tgt.upper()}: {tgt_text}"})
        nmt_txt = f"{latency_ms:.1f} ms" if latency_ms < 10 else f"{latency_ms:.0f} ms"
        self._post_ui(self.card_nmt.configure, {"text": nmt_txt})
        self._post_ui(self.card_nmt_sub.configure, {"text": "NLLB neural inference"})

    def _handle_latency(self, asr_ms, nmt_ms, tts_ms, tot_ms):
        nmt_txt = f"{nmt_ms:.1f} ms" if nmt_ms < 10 else f"{nmt_ms:.0f} ms"
        tts_txt = format_tts_latency(tts_ms)
        self._post_ui(self.card_tts.configure, {"text": tts_txt})
        self._post_ui(self.card_tot.configure, {"text": f"{tot_ms:.0f} ms"})
        self._post_ui(self._append_log, "Timing Breakdown",
                        f"ASR: {asr_ms:.0f}ms | NMT: {nmt_txt} | TTS: {tts_txt} | Total: {tot_ms:.0f}ms")

    def _handle_result(self, record):
        record["input_type"] = "live_microphone"
        self._benchmark_records.append(record)
        self._post_ui(self.card_tts_sub.configure, {"text": record["tts_backend"]})
        self._post_ui(self.card_tot_sub.configure, {"text": "VAD end → waveform"})

    def _handle_status(self, status):
        if status == "ready":
            self._post_ui(self.btn_toggle.configure, {"state": tk.NORMAL})
            self._post_ui(self.lbl_mic_status.configure, {
                "text": "✓ Model sẵn sàng. Nhấn BẮT ĐẦU HỘI THOẠI để mở mic.",
                "fg": "#10b981"
            })
        elif status.startswith(("error:", "overload:", "stopping:")):
            self._post_ui(self.lbl_mic_status.configure, {"text": status, "fg": "#f43f5e"})

    def _on_auto_language_changed(self):
        enabled = self.auto_language_var.get()
        self.pipeline.set_auto_detect_language(enabled)
        if enabled:
            self.lbl_direction.configure(text="Tự động · Chờ tiếng Việt hoặc tiếng Trung")
        else:
            self._show_detected_language(self.current_src, self.current_tgt)

    def _handle_detected_language(self, src, tgt):
        # Snapshot before the following ASR/NMT callbacks schedule their labels.
        self._live_src, self._live_tgt = src, tgt
        self._post_ui(self._show_detected_language, src, tgt)

    def _show_detected_language(self, src, tgt):
        names = {"vi": "Việt", "zh": "Trung"}
        mode = "Tự động" if self.auto_language_var.get() else "Thủ công"
        self.lbl_direction.configure(text=f"{mode} · {names[src]} → {names[tgt]}")

    def _on_pair_changed(self, event=None):
        val = self.combo_pair.get()
        if "Chinese ➔ Vietnamese" in val or "中文" in val.split("➔")[0]:
            self.current_src, self.current_tgt = "zh", "vi"
        else:
            self.current_src, self.current_tgt = "vi", "zh"

        self.pipeline.set_language_pair(self.current_src, self.current_tgt)
        if not self.auto_language_var.get():
            self._show_detected_language(self.current_src, self.current_tgt)
        self._update_presets_for_pair()

        # Update custom entry placeholder based on language
        if self.current_src == "vi":
            self.custom_entry.delete(0, tk.END)
            self.custom_entry.insert(0, "Hôm nay dây chuyền sản xuất số hai cần kiểm tra bảo dưỡng định kỳ.")
        else:
            self.custom_entry.delete(0, tk.END)
            self.custom_entry.insert(0, "今天二号生产线需要进行定期维护检查。")

        self.lbl_mic_status.configure(
            text=f"Chiều thủ công / câu thử: {self.current_src.upper()} → {self.current_tgt.upper()}.",
            fg="#94a3b8"
        )

    def _swap_languages(self):
        """1-Click swap between Vietnamese and Chinese."""
        if self.current_src == "vi":
            self.combo_pair.set("Chinese ➔ Vietnamese")
        else:
            self.combo_pair.set("Vietnamese ➔ Chinese (Mandarin)")
        self._on_pair_changed()

    def _update_presets_for_pair(self):
        pair_code = f"{self.current_src}-{self.current_tgt}"
        btc_items = []
        if btc_data is not None:
            raw_btc = btc_data.get_presets(pair_code, limit=None)
            btc_items = [f"[{desc}] {sent}" for sent, desc in raw_btc]

        # Combine curated factory samples + BTC dataset samples
        if self.current_src == "vi":
            factory_items = [f"[{desc}] {sent}" for sent, desc in FACTORY_PRESETS_VI]
            all_items = factory_items + btc_items
        else:
            factory_items = [f"[{desc}] {sent}" for sent, desc in FACTORY_PRESETS_ZH]
            all_items = factory_items + btc_items

        self._all_presets_cache = all_items
        self._on_filter_changed()

    def _on_filter_changed(self, event=None):
        query = getattr(self, "entry_filter", None)
        query_text = query.get().strip().lower() if query else ""
        if not query_text:
            filtered = getattr(self, "_all_presets_cache", [])
        else:
            filtered = [item for item in getattr(self, "_all_presets_cache", []) if query_text in item.lower()]

        self.combo_presets['values'] = filtered
        if filtered:
            self.combo_presets.current(0)
            if hasattr(self, "lbl_count"):
                self.lbl_count.configure(
                    text=f"Hiển thị {len(filtered)} / {len(self._all_presets_cache)} câu chuẩn BTC & Nhà máy",
                    fg="#38bdf8"
                )
        else:
            if hasattr(self, "lbl_count"):
                self.lbl_count.configure(
                    text=f"Không tìm thấy câu phù hợp ('{query_text}')",
                    fg="#f43f5e"
                )

    def _clear_filter(self):
        if hasattr(self, "entry_filter"):
            self.entry_filter.delete(0, tk.END)
        self._on_filter_changed()

    def _run_custom_text(self):
        text = self.custom_entry.get().strip()
        if not text:
            messagebox.showwarning("Thông báo", "Vui lòng nhập câu bạn muốn dịch vào ô văn bản!")
            return
        threading.Thread(target=self._execute_inference_thread,
                         args=(text, "Custom Input", (self.current_src, self.current_tgt), self.pipeline.response_context), daemon=True).start()

    def _run_selected_preset(self):
        val = self.combo_presets.get()
        if not val:
            return
        if "]" in val:
            text = val.split("]", 1)[1].strip()
            desc = val.split("]", 1)[0].replace("[", "").strip()
        else:
            text = val.strip()
            desc = "Preset"

        threading.Thread(target=self._execute_inference_thread,
                         args=(text, desc, (self.current_src, self.current_tgt), self.pipeline.response_context), daemon=True).start()

    def _execute_inference_thread(self, text, source_desc="Preset", pair=None, expected_context=None):
        src_lang, tgt_lang = pair or (self.current_src, self.current_tgt)
        context = self.pipeline.response_context if expected_context is None else expected_context
        self._post_ui(self.btn_run_test.configure, {"state": tk.DISABLED})
        self._post_ui(self.btn_run_audio.configure, {"state": tk.DISABLED})

        try:
            if context != self.pipeline.response_context:
                raise CancelledError("Speech request cancelled")
            t0 = time.perf_counter()
            self._post_ui(self.lbl_mic_status.configure, {"text": f"Running preset test: '{text[:40]}...'", "fg": "#38bdf8"})
            self._post_ui(self._append_log, f"{src_lang.upper()} (Source)", text)

            # Text presets do not pass through ASR; show only measured NMT/TTS work.
            self._post_ui(self.card_asr.configure, {"text": "N/A"})
            self._post_ui(self.card_asr_sub.configure, {"text": "Text preset"})

            # 1. NMT inference
            t_nmt = time.perf_counter()
            translated = self.pipeline.nmt.translate(text, src_lang=src_lang, tgt_lang=tgt_lang)
            nmt_ms = (time.perf_counter() - t_nmt) * 1000.0
            if context != self.pipeline.response_context:
                raise CancelledError("Speech request cancelled")

            nmt_str = f"{nmt_ms:.1f} ms" if nmt_ms < 10 else f"{nmt_ms:.0f} ms"
            nmt_sub = "NLLB-200 neural inference"

            self._last_text_translated = translated
            self._post_ui(self._append_log, f"{tgt_lang.upper()} (Translated)", translated)
            self._post_ui(self.card_nmt.configure, {"text": nmt_str})
            self._post_ui(self.card_nmt_sub.configure, {"text": nmt_sub})

            # 2. TTS speech synthesis
            audio, speech = self.pipeline.synthesize_speech(translated, tgt_lang, expected_context=context)
            tts_ms = speech["tts_ms"]
            self._last_audio = audio
            tts_backend = speech["tts_backend"]

            tts_str = format_tts_latency(tts_ms)
            self._post_ui(self.card_tts.configure, {"text": tts_str})
            self._post_ui(self.card_tts_sub.configure, {"text": tts_backend})

            # 3. Total measured latency
            tot_ms = (time.perf_counter() - t0) * 1000.0
            self._post_ui(self.card_tot.configure, {"text": f"{tot_ms:.0f} ms"})
            self._post_ui(self.card_tot_sub.configure, {"text": "Measured runtime"})

            # Append Breakdown to chat
            self._post_ui(self._append_log, "Timing Breakdown",
                            f"ASR: N/A (text preset) | NMT: {nmt_str} | TTS: {tts_str} | Total: {tot_ms:.0f}ms")

            if audio is not None and len(audio) > 0 and not speech["playback_streamed"]:
                self.pipeline._play_audio(audio, expected_context=context)

            # Record benchmark
            self._benchmark_records.append({
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "source": text,
                "translated": translated,
                "pair": f"{src_lang}-{tgt_lang}",
                "input_type": "text_preset",
                "asr_ms": None,
                "nmt_ms": round(nmt_ms, 2),
                "tts_ms": round(tts_ms, 2),
                "tts_wall_ms": round(speech["tts_wall_ms"], 2),
                "tts_first_chunk_ms": round(speech["tts_first_chunk_ms"], 2),
                "tts_chunk_count": speech["tts_chunk_count"],
                "tts_backend": speech["tts_backend"],
                "tts_chunk_backends": speech["tts_chunk_backends"],
                "tts_cache_enabled": speech["tts_cache_enabled"],
                "total_e2e_ms": round(tot_ms, 2)
            })

            self._post_ui(self.lbl_mic_status.configure, {
                "text": "Preset test finished successfully. Ready for next query.",
                "fg": "#34d399"
            })

        except CancelledError:
            self._post_ui(self.lbl_mic_status.configure, {"text": "Đã hủy phát lời dịch.", "fg": "#94a3b8"})
        except Exception as e:
            self._post_ui(self.lbl_mic_status.configure, {"text": f"Error: {e}", "fg": "#f43f5e"})
        finally:
            self._post_ui(self.btn_run_test.configure, {"state": tk.NORMAL})
            self._post_ui(self.btn_run_audio.configure, {"state": tk.NORMAL})

    def _resolve_preset_audio(self, val: str):
        """Resolve the exact matching .wav file and text for the selected dropdown preset."""
        if not val:
            return None, "Default", ""

        if "]" in val:
            desc = val.split("]", 1)[0].replace("[", "").strip()
            text = val.split("]", 1)[1].strip()
        else:
            desc = "Preset"
            text = val.strip()

        wav_path = None
        sample_id = desc

        # 1. Check if it's an official BTC dataset sample (e.g. contains VM-0237, VM-0244, etc.)
        import re
        m = re.search(r'VM-\d+', desc)
        if m:
            vm_id = m.group(0)
            sample_id = vm_id
            folder = "Vie_voice" if self.current_src == "vi" else "Man_voice"
            p = PROJECT_ROOT / "data" / "Vie-Man dataset" / folder / f"{vm_id}.wav"
            if p.exists():
                wav_path = p

        # 2. Check if it's a factory industrial preset
        if not wav_path:
            factory_list = FACTORY_PRESETS_VI if self.current_src == "vi" else FACTORY_PRESETS_ZH
            for idx, (f_text, f_desc) in enumerate(factory_list):
                if text == f_text or f_desc in desc:
                    p = PROJECT_ROOT / "data" / "factory_audio" / f"{self.current_src}_preset_{idx}.wav"
                    if p.exists():
                        wav_path = p
                        sample_id = f"Factory-{idx+1} ({f_desc})"
                        break

        # 3. Fallback search by exact text in BTC samples
        if not wav_path and btc_data is not None:
            pair_code = f"{self.current_src}-{self.current_tgt}"
            samples = btc_data.load_samples(pair_code)
            for s in samples:
                if s.get("source", "").strip() == text:
                    p = Path(s.get("source_audio", ""))
                    if p.exists():
                        wav_path = p
                        sample_id = s.get("id", "BTC")
                        break

        return wav_path, sample_id, text

    def _run_selected_audio(self):
        self.btn_run_test.configure(state=tk.DISABLED)
        self.btn_run_audio.configure(state=tk.DISABLED)
        selection = self._resolve_preset_audio(self.combo_presets.get())
        pair = (self.current_src, self.current_tgt)
        threading.Thread(target=self._execute_audio_thread,
                         args=(selection, pair, self.pipeline.response_context), daemon=True).start()

    def _execute_audio_thread(self, selection, pair, expected_context=None):
        src_lang, tgt_lang = pair
        context = self.pipeline.response_context if expected_context is None else expected_context
        try:
            if context != self.pipeline.response_context:
                raise CancelledError("Speech request cancelled")
            import soundfile as sf
            import numpy as np

            wav_path, sample_id, text = selection

            if not wav_path or not wav_path.exists():
                self._post_ui(self.lbl_mic_status.configure, {
                    "text": "Không tìm thấy file audio tương ứng cho câu đã chọn.",
                    "fg": "#f59e0b"
                })
                return

            self._post_ui(self.lbl_mic_status.configure, {
                "text": f"Đang phát và dịch audio mẫu [{sample_id}]...",
                "fg": "#38bdf8"
            })
            self._post_ui(self._append_log, "Audio Test", f"Đang nạp file audio chuẩn: {wav_path.name} ({sample_id})")

            # 1. Load audio and resample to 16kHz for ASR
            data, sr = sf.read(str(wav_path), dtype="float32")
            if sr != SAMPLE_RATE:
                data = self.pipeline.preprocessor.resample(data, sr, SAMPLE_RATE)
            if data.ndim > 1:
                data = data.mean(axis=1)

            t0 = time.perf_counter()

            # 2. High-Fidelity On-Device ASR (Exact utterance transcription)
            t_asr = time.perf_counter()
            asr_text = self.pipeline.transcribe_audio(data, sample_rate=SAMPLE_RATE, pair=pair)
            asr_ms = (time.perf_counter() - t_asr) * 1000.0
            if context != self.pipeline.response_context:
                raise CancelledError("Speech request cancelled")

            # Audio testing must use the ASR result, never the dataset transcript.
            if not asr_text:
                raise RuntimeError("ASR did not return a transcript for the selected audio.")

            self._post_ui(self.card_asr.configure, {"text": f"{asr_ms:.0f} ms"})
            self._post_ui(self.card_asr_sub.configure, {"text": "Measured ASR latency"})
            self._post_ui(self._append_log, f"{src_lang.upper()} (ASR)", asr_text)

            # 3. NMT Translation (Strict Language Enforcement)
            t_nmt = time.perf_counter()
            translated = self.pipeline.nmt.translate(asr_text, src_lang=src_lang, tgt_lang=tgt_lang)
            nmt_ms = (time.perf_counter() - t_nmt) * 1000.0
            if context != self.pipeline.response_context:
                raise CancelledError("Speech request cancelled")

            nmt_str = f"{nmt_ms:.1f} ms" if nmt_ms < 10 else f"{nmt_ms:.0f} ms"
            nmt_sub = "NLLB-200 neural inference"

            self._last_text_translated = translated
            self._post_ui(self._append_log, f"{tgt_lang.upper()} (Translated)", translated)
            self._post_ui(self.card_nmt.configure, {"text": nmt_str})
            self._post_ui(self.card_nmt_sub.configure, {"text": nmt_sub})

            # 4. Neural TTS Synthesis
            audio_out, speech = self.pipeline.synthesize_speech(translated, tgt_lang, expected_context=context)
            tts_ms = speech["tts_ms"]
            self._last_audio = audio_out
            tts_backend = speech["tts_backend"]

            tts_str = format_tts_latency(tts_ms)
            self._post_ui(self.card_tts.configure, {"text": tts_str})
            self._post_ui(self.card_tts_sub.configure, {"text": tts_backend})

            # 5. Total End-to-End Latency
            tot_ms = (time.perf_counter() - t0) * 1000.0
            self._post_ui(self.card_tot.configure, {"text": f"{tot_ms:.0f} ms"})
            self._post_ui(self.card_tot_sub.configure, {"text": "Measured runtime"})

            # Append Breakdown to chat
            self._post_ui(self._append_log, "Timing Breakdown",
                            f"ASR: {asr_ms:.0f}ms | NMT: {nmt_str} | TTS: {tts_str} | Total: {tot_ms:.0f}ms")

            if audio_out is not None and len(audio_out) > 0 and not speech["playback_streamed"]:
                self.pipeline._play_audio(audio_out, sample_rate=24000, expected_context=context)

            self._benchmark_records.append({
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "source": asr_text,
                "translated": translated,
                "pair": f"{src_lang}-{tgt_lang}",
                "input_type": "audio_preset",
                "asr_ms": round(asr_ms, 2),
                "nmt_ms": round(nmt_ms, 2),
                "tts_ms": round(tts_ms, 2),
                "tts_wall_ms": round(speech["tts_wall_ms"], 2),
                "tts_first_chunk_ms": round(speech["tts_first_chunk_ms"], 2),
                "tts_chunk_count": speech["tts_chunk_count"],
                "tts_backend": speech["tts_backend"],
                "tts_chunk_backends": speech["tts_chunk_backends"],
                "tts_cache_enabled": speech["tts_cache_enabled"],
                "total_e2e_ms": round(tot_ms, 2),
            })

            self._post_ui(self.lbl_mic_status.configure, {
                "text": f"Hoàn tất thử nghiệm audio [{sample_id}]! Đã phát âm bản dịch.",
                "fg": "#34d399"
            })
        except CancelledError:
            self._post_ui(self.lbl_mic_status.configure, {"text": "Đã hủy phát lời dịch.", "fg": "#94a3b8"})
        except Exception as e:
            self._post_ui(self.lbl_mic_status.configure, {"text": f"Audio test error: {e}", "fg": "#f43f5e"})
        finally:
            self._post_ui(self.btn_run_test.configure, {"state": tk.NORMAL})
            self._post_ui(self.btn_run_audio.configure, {"state": tk.NORMAL})

    def _toggle_live(self):
        if self.is_running:
            self.is_running = False
            self._stop_mic_stream()
            self.pipeline.stop_pipeline(timeout=0.1)
            self.btn_toggle.configure(text="▶  BẮT ĐẦU HỘI THOẠI", bg="#10b981")
            self.lbl_mic_status.configure(text="Microphone stopped; pending native inference will finish safely.", fg="#94a3b8")
            self._clear_interim_display()
            return
        try:
            self.pipeline.start_pipeline()
            self.is_running = True
            if not self._start_mic_stream():
                raise RuntimeError("Could not open the selected microphone")
            self.btn_toggle.configure(text="■  DỪNG HỘI THOẠI", bg="#ef4444")
            self._clear_interim_display()
        except Exception as exc:
            self.is_running = False
            self._stop_mic_stream()
            self.pipeline.stop_pipeline(timeout=0.1)
            self.lbl_mic_status.configure(text=str(exc), fg="#f43f5e")

    def _start_mic_stream(self):
        try:
            import sounddevice as sd
        except (ImportError, Exception):
            self.lbl_mic_status.configure(
                text="sounddevice không khả dụng. Vui lòng chạy bằng run_gui.bat.",
                fg="#f59e0b"
            )
            return False

        chunk_samples = int(SAMPLE_RATE * CHUNK_DURATION_MS / 1000.0)
        dev_idx = getattr(self, "selected_mic_idx", None)

        # Detect channels supported by device
        in_channels = 1
        if dev_idx is not None:
            try:
                info = sd.query_devices(dev_idx)
                in_channels = min(2, max(1, info.get("max_input_channels", 1)))
            except Exception:
                in_channels = 1

        def _audio_cb(indata, frames, time_info, status):
            if not self.is_running:
                return
            try:
                if status:
                    self.pipeline._emit("on_status", f"error: Input stream status: {status}")
                self.pipeline.put_audio_frame(indata.copy(), stream_time=time_info.inputBufferAdcTime)
            except Exception:
                pass

        try:
            self._stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=in_channels,
                dtype="float32",
                blocksize=chunk_samples,
                callback=_audio_cb,
                device=dev_idx,
                latency="low"
            )
            self._stream.start()
            mic_info = f"Mic #{dev_idx}" if dev_idx is not None else "Default Mic"
            self.lbl_mic_status.configure(
                text=f"● Đang nghe ({mic_info}). " + (
                    "Nói tiếng Việt hoặc tiếng Trung, ngừng một nhịp để dịch."
                    if self.auto_language_var.get() else f"Nói tiếng {('Việt' if self.current_src == 'vi' else 'Trung')} để dịch."
                ),
                fg="#10b981"
            )
            return True
        except Exception as e:
            # Fallback without latency="low"
            self._stop_mic_stream()
            try:
                self._stream = sd.InputStream(
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                    blocksize=chunk_samples,
                    callback=_audio_cb,
                    device=dev_idx
                )
                self._stream.start()
                return True
            except Exception as e2:
                self._stop_mic_stream()
                self.lbl_mic_status.configure(
                    text=f"Lỗi Mic: {e2}. Vui lòng thử chọn thiết bị mic khác ở trên.",
                    fg="#f59e0b"
                )
                return False

    def _stop_mic_stream(self):
        if self._stream is not None:
            try:
                try:
                    self._stream.stop()
                finally:
                    self._stream.close()
            except Exception:
                pass
            self._stream = None

    def _replay_audio(self):
        if self._last_audio is not None and len(self._last_audio) > 0:
            self.lbl_mic_status.configure(text="🔊 Đang phát lại âm thanh bản dịch...", fg="#38bdf8")
            self.pipeline._play_audio(self._last_audio)
        else:
            messagebox.showinfo("Thông báo", "Chưa có âm thanh nào được dịch gần đây để phát lại!")

    def _copy_translation(self):
        if self._last_text_translated:
            self.root.clipboard_clear()
            self.root.clipboard_append(self._last_text_translated)
            messagebox.showinfo("Thành công", f"Đã sao chép bản dịch vào clipboard:\n\"{self._last_text_translated}\"")
        else:
            messagebox.showinfo("Thông báo", "Chưa có bản dịch nào để sao chép!")

    def _clear_logs(self):
        self.txt_stream.delete("1.0", tk.END)
        self.card_asr.configure(text="-- ms")
        self.card_nmt.configure(text="-- ms")
        self.card_tts.configure(text="-- ms")
        self.card_tot.configure(text="-- ms")
        self._append_system("Screen cleared.", "Ready for next benchmark evaluation run.")

    def _export_benchmark_log(self):
        if not self._benchmark_records:
            messagebox.showinfo("Thông báo", "Chưa có lượt kiểm thử nào để xuất log!")
            return

        bench_dir = PROJECT_ROOT / "benchmarks"
        bench_dir.mkdir(parents=True, exist_ok=True)
        default_file = bench_dir / f"benchmark_gui_{int(time.time())}.json"

        file_path = filedialog.asksaveasfilename(
            initialdir=str(bench_dir),
            initialfile=default_file.name,
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt")]
        )
        if file_path:
            import json
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self._benchmark_records, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Thành công", f"Đã xuất {len(self._benchmark_records)} bản ghi benchmark vào:\n{file_path}")

    def _on_close(self):
        """Clean shutdown on window close."""
        if self._closing:
            return
        self._stop_ui_updates()
        self.is_running = False
        self.root.withdraw()
        self.btn_toggle.configure(state=tk.DISABLED)
        self.lbl_mic_status.configure(text="Đang dừng mic và đóng model...", fg="#94a3b8")
        self._shutdown_done = threading.Event()

        def shutdown():
            try:
                self._stop_mic_stream()
                self.pipeline.close()
            except Exception as exc:
                print(f"[GUI] Shutdown failed: {exc}")
            finally:
                self._shutdown_done.set()

        threading.Thread(target=shutdown, daemon=True).start()
        self.root.after(25, self._finish_close)

    def _finish_close(self):
        self._pulse_ui()
        if self._shutdown_done.is_set():
            self.root.destroy()
        else:
            self.root.after(25, self._finish_close)


def main():
    with ExitStack() as resources:
        heartbeat = None
        try:
            from runtime.ui_watchdog import watch_gui
            heartbeat = resources.enter_context(watch_gui())
        except Exception as exc:
            print(f"[GUI] Optional hang diagnostics unavailable: {exc}")
        root = tk.Tk()
        app = DuoVoiceGUI(root, heartbeat=heartbeat)
        root.mainloop()


if __name__ == "__main__":
    main()
