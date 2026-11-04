"""Balanced local CPU sweep, preserving all model predictions for comparison."""
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

import soundfile as sf
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from asr.whisper import WhisperASR
from nmt.nllb import NLLBTranslator
from dataset_loader import btc_data

output = Path(sys.argv[1])
if output.exists():
    raise FileExistsError(output)
sources = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
           for name in ('asr/whisper.py', 'nmt/nllb.py', 'config.py')}
asr = WhisperASR(model_id='openai/whisper-small', language='zh')
asr._ensure_loaded()
sample = next(s for s in btc_data.load_samples('zh-vi') if s['id']=='VM-0237')
wave, rate = sf.read(sample['source_audio'], dtype='float32')
nmt = NLLBTranslator()
nmt._ensure_loaded()
cases = [
    ('nmt_vi_zh', lambda: nmt.translate('Chào buổi sáng. Hôm nay chúng ta kiểm tra thiết bị đóng gói ở dây chuyền A trước, rồi mới phân công sản xuất.', 'vi', 'zh')),
    ('nmt_zh_vi', lambda: nmt.translate(sample['source'], 'zh', 'vi')),
    ('asr_zh', lambda: asr.transcribe(wave, rate, 'zh')),
]
rows = []
for thread_count in (16, 8, 4):
    torch.set_num_threads(thread_count)
    for name, run in cases:
        run()
for round_index, order in enumerate(((16,8,4), (4,16,8), (8,4,16))):
    for thread_count in order:
        torch.set_num_threads(thread_count)
        for name, run in cases:
            start = time.perf_counter()
            prediction = run()
            elapsed = (time.perf_counter()-start)*1000
            row = {'round': round_index, 'threads': thread_count, 'case': name,
                   'ms': elapsed, 'prediction': prediction}
            rows.append(row)
            print(name, thread_count, round(elapsed), flush=True)
            output.write_text(json.dumps({'rows':rows},ensure_ascii=False,indent=2),encoding='utf8')
summary = {name: {str(n): statistics.median(r['ms'] for r in rows if r['case']==name and r['threads']==n)
                  for n in (4,8,16)} for name,_ in cases}
same = {name: len({r['prediction'] for r in rows if r['case']==name})==1 for name,_ in cases}
result = {'source_sha256': sources, 'rows': rows, 'median_ms': summary,
          'identical_predictions_in_all_runs': same, 'asr_sample_id':sample['id'],
          'note':'Real local CPU models; 3 measured rounds per setting, order rotated, one warmup per case/setting. Small workload only, not full-corpus quality evaluation or physical offline proof.'}
output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'median_ms':summary,'same_predictions':same}),flush=True)
