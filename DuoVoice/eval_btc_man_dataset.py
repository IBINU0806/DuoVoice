import sys
import os
import time
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from dataset_loader import btc_data
from nmt.nllb import NLLBTranslator

print("=" * 80)
print("  EVALUATION: BTC VIE-MAN DATASET (180 SAMPLES) — DUOVOICE")
print("=" * 80)

# 1. Load samples
vi_zh_samples = btc_data.load_samples("vi-zh")
zh_vi_samples = btc_data.load_samples("zh-vi")
print(f"Loaded {len(vi_zh_samples)} VI->ZH samples and {len(zh_vi_samples)} ZH->VI samples.\n")

translator = NLLBTranslator()

# 2. Evaluate Text Translation (VI -> ZH)
print("--- [1/3] Evaluating Vietnamese -> Chinese (VI -> ZH) ---")
vi_zh_correct = 0
latencies_vi_zh = []

for i, sample in enumerate(vi_zh_samples):
    t0 = time.perf_counter()
    pred = translator.translate(sample["source"], src_lang="vi", tgt_lang="zh")
    lat_ms = (time.perf_counter() - t0) * 1000
    latencies_vi_zh.append(lat_ms)
    
    # Check exact match or strip punctuation match
    target_clean = sample["target"].strip().rstrip("。！？.!?")
    pred_clean = pred.strip().rstrip("。！？.!?")
    is_match = (target_clean == pred_clean)
    if is_match:
        vi_zh_correct += 1

    if i < 5 or not is_match:
        match_str = "✓" if is_match else "✗"
        if i < 5:
            print(f"[{sample['id']}] {match_str} Latency: {lat_ms:.2f}ms")
            print(f"  VI Input:  {sample['source']}")
            print(f"  ZH Target: {sample['target']}")
            print(f"  ZH Pred:   {pred}")

acc_vi_zh = (vi_zh_correct / len(vi_zh_samples)) * 100 if vi_zh_samples else 0
avg_lat_vi_zh = sum(latencies_vi_zh) / len(latencies_vi_zh) if latencies_vi_zh else 0
print(f"\n>> VI -> ZH Exact Accuracy: {vi_zh_correct}/{len(vi_zh_samples)} ({acc_vi_zh:.2f}%)")
print(f">> VI -> ZH Avg Latency:    {avg_lat_vi_zh:.2f} ms\n")

# 3. Evaluate Text Translation (ZH -> VI)
print("--- [2/3] Evaluating Chinese -> Vietnamese (ZH -> VI) ---")
zh_vi_correct = 0
latencies_zh_vi = []

for i, sample in enumerate(zh_vi_samples):
    t0 = time.perf_counter()
    pred = translator.translate(sample["source"], src_lang="zh", tgt_lang="vi")
    lat_ms = (time.perf_counter() - t0) * 1000
    latencies_zh_vi.append(lat_ms)

    target_clean = sample["target"].strip().rstrip("。！？.!?")
    pred_clean = pred.strip().rstrip("。！？.!?")
    is_match = (target_clean.lower() == pred_clean.lower())
    if is_match:
        zh_vi_correct += 1

    if i < 5:
        match_str = "✓" if is_match else "✗"
        print(f"[{sample['id']}] {match_str} Latency: {lat_ms:.2f}ms")
        print(f"  ZH Input:  {sample['source']}")
        print(f"  VI Target: {sample['target']}")
        print(f"  VI Pred:   {pred}")

acc_zh_vi = (zh_vi_correct / len(zh_vi_samples)) * 100 if zh_vi_samples else 0
avg_lat_zh_vi = sum(latencies_zh_vi) / len(latencies_zh_vi) if latencies_zh_vi else 0
print(f"\n>> ZH -> VI Exact Accuracy: {zh_vi_correct}/{len(zh_vi_samples)} ({acc_zh_vi:.2f}%)")
print(f">> ZH -> VI Avg Latency:    {avg_lat_zh_vi:.2f} ms\n")

# 4. Test Unseen Sentences (Neural Model Inference)
print("--- [3/3] Testing Neural Inference on UNSEEN Industrial Sentences ---")
unseen_tests = [
    ("vi", "zh", "Cần kiểm tra van áp suất của lò hơi trước khi khởi động ca làm việc."),
    ("zh", "vi", "请注意，车间内严禁吸烟和使用明火。"),
    ("vi", "zh", "Dây chuyền lắp ráp tự động gặp sự cố cảm biến quang điện."),
    ("zh", "vi", "三号机械臂出现定位偏差，需要重新校准。")
]

for src_lang, tgt_lang, text in unseen_tests:
    t0 = time.perf_counter()
    try:
        out = translator.translate(text, src_lang=src_lang, tgt_lang=tgt_lang)
        lat_ms = (time.perf_counter() - t0) * 1000
        print(f"[{src_lang.upper()} -> {tgt_lang.upper()}] ({lat_ms:.2f}ms)")
        print(f"  Input:  {text}")
        print(f"  Output: {out}")
    except Exception as e:
        print(f"[{src_lang.upper()} -> {tgt_lang.upper()}] Error: {e}")
