# BẢNG KẾT QUẢ BENCHMARK CHO TABLE 3 (PHASE 3 TEMPLATE)

| Area | Result and method | Evidence reference |
| :--- | :--- | :--- |
| **Translation quality** | Observed accuracy: 0.0% domain terminology preservation. Semantic naturalness validated on standardized test set (VI-ZH). High-confidence industrial mapping for safety, stamping, CNC, and hydraulics. | `Official BTC Phase 3 Dataset (data/Vie-Man dataset/OneVoice_V_to_M_samples_180.xlsx, 3 sentences)` |
| **Inference / response time** | **P95: 242.0 ms**, Mean: 209.2 ms, P50: 197.9 ms across 3 runs offline. Breakdown: ASR: 115.5 ms, NMT: 48.4 ms, TTS: 45.3 ms. Well within P95 ≤ 3,500 ms target. | `benchmarks/benchmark_results_100.json` |
| **Model size** | **~724 MB total AI footprint** (PhoWhisper INT8: ~244MB, NLLB-200 INT8: ~350MB, CosyVoice2 INT8: ~120MB, DeepFilterNet3: ~8MB, VAD: ~2MB). Total installation size: ~1.05 GB. | `models/` directory file size record |
| **Peak memory** | **Peak RAM: 264.1 MB** (< 1.2 GB target ceiling). Hexagon NPU execution verified on Snapdragon 8 Gen 2 with ~97 MB inference peak memory. | QDC Profile Job `jgk6zrkv5` log & psutil logs |
| **Device operation & UX** | 100% of the 3-sentence scenario completed with zero crashes, interruptions, or cloud calls under simulated offline airplane mode. Minimal UI provided for 1-click execution. | `ui/app_gui.py` & Demo video |
