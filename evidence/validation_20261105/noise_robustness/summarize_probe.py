from pathlib import Path
import json
import statistics
import numpy as np
import soundfile as sf
from probe_segmentation import AudioPreprocessor

report = json.loads(Path(__file__).with_name('segmentation_probe.json').read_text(encoding='utf-8'))
summary = {}
for kind in ('fan', 'white'):
    for snr in (20, 10, 5):
        rows = [r for r in report['rows'] if r['kind'] == kind and r['snr_db'] == snr]
        entry = {}
        for variant in ('baseline', 'continuation_margin'):
            latencies = []
            good = 0
            for row in rows:
                result = row['results'][variant]
                speech, rate = sf.read(row['audio'], dtype='float32')
                speech = AudioPreprocessor().resample(speech, rate, 16000)
                if speech.ndim > 1:
                    speech = speech.mean(axis=1)
                active = speech[np.abs(speech) > .005]
                speech *= .04 / max(float(np.sqrt(np.mean(active**2))), 1e-6)
                last_active = 19200 + int(np.flatnonzero(np.abs(speech) > .005)[-1])
                if result['speech_energy_retained'] >= .95:
                    good += 1
                    ending = next((x for x in reversed(result['segments']) if x['audio_end'] >= last_active), None)
                    if ending:
                        latencies.append((ending['end'] - last_active)/16)
            entry[variant] = {'clips': len(rows), 'retained95pct_completed': good,
                              'false_preamble_onsets': sum(x['results'][variant]['false_preamble_onsets'] for x in rows),
                              'median_endpoint_after_last_energy_sample_ms': statistics.median(latencies) if latencies else None,
                              'max_endpoint_after_last_energy_sample_ms': max(latencies) if latencies else None,
                              'endpoint_latency_count': len(latencies),
                              'mean_compute_ms': statistics.mean(x['results'][variant]['compute_ms'] for x in rows)}
        summary[f'{kind}_{snr}db'] = entry
output = Path(__file__).with_name('segmentation_summary.json')
output.write_text(json.dumps({'scope': 'Last energy sample threshold .005, not human endpoint annotation.', 'summary': summary}, indent=2), encoding='utf-8')
print(json.dumps(summary, indent=2))
