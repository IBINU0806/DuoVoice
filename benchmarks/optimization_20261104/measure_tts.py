"""Local profiling harness; real Piper speech, never dataset audio substitution."""
from pathlib import Path
import argparse
import cProfile
import hashlib
import io
import json
import pstats
import statistics
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from audio.preprocess import AudioPreprocessor
from tts.cosyvoice import SpeechTTS, PIPER_MODELS

TEXTS = {
    'vi': ['Dừng máy ngay.', 'Kiểm tra áp suất dầu trước khi khởi động máy.',
           'Tôi muốn giới thiệu với bạn rằng, đây là giáo sư của chúng tôi, và đây là giám đốc của chúng tôi.'],
    'zh': ['立即停机。', '启动机器之前，请检查油压。', '请先关闭电源，然后检查设备和生产线，确认安全之后再重新启动机器。'],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--threads', type=int, default=0, help='0 uses the production session configuration')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    profiler = cProfile.Profile()
    tts = SpeechTTS()
    tts.cache_enabled = False
    rows = []
    for lang, texts in TEXTS.items():
        if args.threads:
            from piper import PiperVoice
            from piper.config import PiperConfig
            import onnxruntime as ort
            options = ort.SessionOptions()
            options.intra_op_num_threads = args.threads
            options.inter_op_num_threads = 1
            options.add_session_config_entry('session.intra_op.allow_spinning', '0')
            options.add_session_config_entry('session.inter_op.allow_spinning', '0')
            before = time.perf_counter()
            tts._voices[lang] = PiperVoice(session=ort.InferenceSession(str(PIPER_MODELS[lang]), sess_options=options,
                providers=['CPUExecutionProvider']), config=PiperConfig.from_dict(json.loads(Path(f'{PIPER_MODELS[lang]}.json').read_text(encoding='utf-8'))))
            session_ms = (time.perf_counter()-before)*1000
        else:
            session_ms = 0
        before = time.perf_counter()
        wave = tts.synthesize(texts[0], lang)
        cold = (time.perf_counter()-before)*1000 + session_ms
        print(f'{lang} cold: {cold:.1f} ms', flush=True)
        for repeat in range(3):
            for text in texts:
                before = time.perf_counter()
                profiler.enable()
                wave = tts.synthesize(text, lang)
                profiler.disable()
                elapsed = (time.perf_counter()-before)*1000
                assert np.isfinite(wave).all() and np.max(np.abs(wave))>1e-6
                rows.append({'lang':lang, 'text':text, 'repeat':repeat, 'ms':elapsed,
                    'samples':len(wave), 'duration_s':len(wave)/24000, 'backend':tts.last_backend})
        print(lang, 'warm mean', round(statistics.mean(r['ms'] for r in rows if r['lang']==lang),2), flush=True)
    stats = io.StringIO()
    pstats.Stats(profiler, stream=stats).sort_stats('cumulative').print_stats(20)
    dsp = AudioPreprocessor()
    frame = np.random.default_rng(7).normal(0,.05,480).astype(np.float32)
    before=time.perf_counter()
    for _ in range(2000):
        dsp.process_for_asr(frame)
    dsp_ms=(time.perf_counter()-before)*1000/2000
    actual_threads = tts._voices['vi'].session.get_session_options().intra_op_num_threads
    result={'threads':actual_threads, 'requested_threads':args.threads or None, 'cache_enabled':False, 'sample_rate':24000,
        'rows':rows, 'dsp_30ms_frame_mean_ms':dsp_ms, 'profile':stats.getvalue(),
        'source_sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['tts/cosyvoice.py','audio/preprocess.py','pipeline.py']}}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(stats.getvalue(), 'DSP frame ms:',round(dsp_ms,4), flush=True)


if __name__=='__main__':
    main()
