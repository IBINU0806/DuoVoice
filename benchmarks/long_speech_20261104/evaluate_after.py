from pathlib import Path
import json
import sys
import time

import numpy as np
import soundfile as sf

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from asr.whisper import WhisperASR
from audio.preprocess import AudioPreprocessor
from dataset_loader import btc_data
from nmt.nllb import NLLBTranslator
from pipeline import OneVoicePipeline, Utterance
from benchmarks.run_audio_e2e_benchmark import edit_distance,normalize_words

HERE=Path(__file__).resolve().parent
output=HERE/'after.json'
if output.exists():raise FileExistsError(output)
before=json.loads((HERE/'asr_sweep.json').read_text(encoding='utf-8'))
baseline=[r for r in before['rows'] if r['beams']==1 and not r['prompt']]
samples={s['id']:s for s in btc_data.load_samples('vi-zh')}
asr=WhisperASR();asr._ensure_loaded()
rows=[]
for row in baseline:
    source=HERE/'user_sentence_piper_vi.wav' if row['synthetic'] else samples[row['id']]['source_audio']
    wave,rate=sf.read(source,dtype='float32')
    p=AudioPreprocessor();wave=p.resample(wave,rate,16000)
    if wave.ndim>1:wave=wave.mean(axis=1)
    clean=np.concatenate([p.process_for_asr(wave[i:i+480]) for i in range(0,len(wave),480)])
    start=time.perf_counter();text=asr.transcribe(clean,16000,'vi');elapsed=(time.perf_counter()-start)*1000
    words=normalize_words(row['reference']);errors=edit_distance(words,normalize_words(text))
    rows.append({'id':row['id'],'synthetic':row['synthetic'],'reference':row['reference'],
                 'transcript':text,'errors':errors,'words':len(words),'ms':elapsed})
    print('ASR',row['id'],'errors',errors,'/',len(words),text,flush=True)
nmt=NLLBTranslator();nmt._ensure_loaded()
translation_before=json.loads((HERE/'translation_before.json').read_text(encoding='utf-8'))
translations=[]
for row in translation_before['rows']:
    src,tgt=row['pair'].split('-');start=time.perf_counter()
    text=nmt.translate(row['source'],src,tgt)
    translations.append({'pair':row['pair'],'source':row['source'],'translation':text,
                         'ms':(time.perf_counter()-start)*1000})
pipeline=OneVoicePipeline(prewarm=False,playback_enabled=True)
pipeline.is_running=True
pipeline.tts.tts.cache_enabled=False
pipeline.tts.synthesize_stream('语音测试。','zh')
errors=[];pipeline.on_status=lambda value:errors.append(value) if value.startswith('error:') else None
wave=np.ones(240,np.float32)*.1
now=time.monotonic();job=Utterance(wave,('vi','zh'),0,0,now,now)
record={'playback_started':False}
try:
    audio,metrics=pipeline.synthesize_speech(translations[0]['translation'],'zh',record,job)
    sf.write(HERE/'user_example_translation_after.wav',audio,24000)
    deadline=time.monotonic()+90
    while pipeline.playback.is_playing or pipeline.playback._queue.unfinished_tasks:
        if time.monotonic()>deadline:raise TimeoutError('Native playback timeout')
        time.sleep(.02)
    assert record['playback_started'] and not errors,(record,errors)
finally:
    pipeline.close()
result={'asr':rows,'translations':translations,'tts':metrics,'native':record,
        'errors':errors,'note':'User sentence input synthesized with Piper; not a live-microphone accuracy claim. Native timing origin is TTS call, not VAD speech end.'}
output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('TTS',metrics,'native',record,flush=True)
