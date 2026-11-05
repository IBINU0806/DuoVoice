from pathlib import Path
import json
import sys
import time
from unittest.mock import patch

import numpy as np
import soundfile as sf

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from asr.whisper import WhisperASR
from audio.preprocess import AudioPreprocessor
from dataset_loader import btc_data
from tts.cosyvoice import SpeechTTS
from benchmarks.run_audio_e2e_benchmark import edit_distance, normalize_words

HERE=Path(__file__).resolve().parent
output=HERE/'asr_sweep.json'
if output.exists():raise FileExistsError(output)
sentence='Chào buổi sáng. Hôm nay chúng ta kiểm tra thiết bị đóng gói ở dây chuyền A trước, rồi mới phân công sản xuất.'
tts=SpeechTTS();tts.cache_enabled=False
wave=tts.synthesize(sentence,'vi');sf.write(HERE/'user_sentence_piper_vi.wav',wave,24000)
candidates=[]
for sample in btc_data.load_samples('vi-zh'):
    if not sample.get('source_audio') or sample['id']=='VM-0383':continue
    try:info=sf.info(sample['source_audio'])
    except RuntimeError:continue
    if 5<info.duration<28:candidates.append((info.duration,sample))
chosen=[s for _,s in sorted(candidates,key=lambda x:x[0],reverse=True)[:3]]
chosen+=[s for _,s in sorted(candidates,key=lambda x:x[0])[:2]]
cases=[('provided_synthetic',sentence,wave,24000)]
for sample in chosen:
    audio,rate=sf.read(sample['source_audio'],dtype='float32')
    cases.append((sample['id'],sample['source'],audio,rate))
prepared=[]
for identifier,reference,audio,rate in cases:
    p=AudioPreprocessor();audio=p.resample(audio,rate,16000)
    if audio.ndim>1:audio=audio.mean(axis=1)
    audio=np.concatenate([p.process_for_asr(audio[i:i+480]) for i in range(0,len(audio),480)])
    prepared.append((identifier,reference,audio))
asr=WhisperASR();asr._ensure_loaded()
rows=[]
for beams,prompt in [(1,False),(3,False),(5,False),(3,True)]:
    asr.num_beams=beams
    for identifier,reference,audio in prepared:
        start=time.perf_counter()
        with patch('asr.whisper.ASR_USE_DOMAIN_PROMPT',prompt):
            text=asr.transcribe(audio,16000,'vi')
        elapsed=(time.perf_counter()-start)*1000
        words=normalize_words(reference); errors=edit_distance(words,normalize_words(text))
        rows.append({'id':identifier,'synthetic':identifier=='provided_synthetic','beams':beams,
                     'prompt':prompt,'reference':reference,'transcript':text,'ms':elapsed,
                     'duration_s':len(audio)/16000,'errors':errors,'words':len(words)})
        print(beams,prompt,identifier,round(elapsed),'errors',errors,'/',len(words),text,flush=True)
        output.write_text(json.dumps({'rows':rows,'note':'Provided sentence uses synthetic Piper input; other cases are existing real BTC WAVs, not live microphone.'},ensure_ascii=False,indent=2),encoding='utf-8')
