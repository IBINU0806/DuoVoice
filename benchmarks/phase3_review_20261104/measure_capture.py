from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import statistics
import sys
import time
import tracemalloc

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from asr.phowhisper import StreamingASR

output = Path(sys.argv[1])
if output.exists():
    raise FileExistsError(output)
rows = []
frame = (0.1 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)
silence = np.zeros(480, np.float32)
for seconds in (10, 30):
    for repeat in range(7):
        emitted = []
        asr = StreamingASR()
        asr.on_utterance = lambda wave, reason: emitted.append((len(wave), reason))
        frames = [frame] * round(seconds / .03) + [silence] * 20
        tracemalloc.start()
        with redirect_stdout(io.StringIO()):
            started = time.perf_counter()
            for block in frames:
                asr.process_stream(block)
            elapsed = (time.perf_counter() - started) * 1000
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rows.append({'seconds': seconds, 'repeat': repeat, 'processing_ms': elapsed,
                     'traced_peak_bytes': peak, 'segments': emitted})
result = {'source_sha256': hashlib.sha256((ROOT/'asr/phowhisper.py').read_bytes()).hexdigest(),
          'scope': 'Synthetic capture/endpoint processing only; not ASR/model latency or physical microphone.',
          'note': 'tracemalloc begins after segmenter construction; includes tracing overhead; 7 repetitions per duration.',
          'rows': rows,
          'summary': {str(seconds): {'median_ms': statistics.median(r['processing_ms'] for r in rows if r['seconds']==seconds),
                                    'median_traced_peak_bytes': statistics.median(r['traced_peak_bytes'] for r in rows if r['seconds']==seconds)}
                      for seconds in (10,30)}}
output.write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result['summary']))
