from pathlib import Path
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from nmt.nllb import NLLBTranslator
from tts.cosyvoice import SpeechTTS

HERE=Path(__file__).resolve().parent
path=HERE/'translation_before.json'
if path.exists():raise FileExistsError(path)
example='Chào buổi sáng. Hôm nay chúng ta kiểm tra thiết bị đóng gói ở dây chuyền A trước, rồi mới phân công sản xuất.'
long_zh='早上好。今天我们先检查A生产线的包装设备，然后再安排生产任务。检查之前，请关闭电源，确认所有工作人员已经离开危险区域。操作人员必须检查油压、温度和紧急停止按钮，不要在机器运行时打开防护罩。如果发现异常声音或漏油，请立即停止机器并通知维修人员。检查完成以后，请记录检查时间、设备编号和负责人姓名，最后向班长报告。'
nmt=NLLBTranslator();nmt._ensure_loaded()
generate=nmt._model.generate
calls=[]
def measured_generate(**kwargs):
    result=generate(**kwargs)
    eos=nmt._model.generation_config.eos_token_id
    calls.append({'input_tokens':kwargs['input_ids'].shape[1],'max_new_tokens':kwargs['max_new_tokens'],
                  'output_tokens':result.shape[1],'ended_with_eos':int(result[0,-1]) in (eos if isinstance(eos,list) else [eos])})
    return result
nmt._model.generate=measured_generate
rows=[]
for text,src,tgt in [(example,'vi','zh'),(long_zh,'zh','vi')]:
    start=time.perf_counter();translation=nmt.translate(text,src,tgt);elapsed=(time.perf_counter()-start)*1000
    rows.append({'source':text,'pair':src+'-'+tgt,'translation':translation,'nmt_ms':elapsed,'generation':calls[-1]})
    print(src,tgt,round(elapsed),calls[-1],translation,flush=True)
tts=SpeechTTS();tts.cache_enabled=False
text=rows[0]['translation']
tts.synthesize('语音测试。','zh')
start=time.perf_counter();full=tts.synthesize(text,'zh');full_ms=(time.perf_counter()-start)*1000
start=time.perf_counter();first=next(tts.iter_audio(text,'zh'));first_ms=(time.perf_counter()-start)*1000
path.write_text(json.dumps({'rows':rows,'tts_example':{'text':text,'full_ms':full_ms,'first_sentence_ms':first_ms,
    'full_audio_s':len(full)/24000,'first_audio_s':len(first)/24000,'cache':False}},ensure_ascii=False,indent=2),encoding='utf-8')
print('TTS full',round(full_ms),'ms, first sentence',round(first_ms),'ms',flush=True)
