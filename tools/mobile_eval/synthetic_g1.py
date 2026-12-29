"""PC-only screen with synthetic voices. This is not a human evaluation."""
from pathlib import Path
import csv
import ctypes as ct
import json
import sys
import time
import unicodedata as ud

import numpy as np
import psutil
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / ".local/g1"
sys.path.insert(0, str(OUT / "packages"))
LANG = dict(vi="vi", en="en-us", ko="ko", zh="cmn")
AUDIO = OUT / "synthetic"


def synth(rows):
    import espeakng_loader as es
    dll = es.load_library()
    rate = dll.espeak_Initialize(2, 0, str(Path(es.get_data_path()).parent).encode(), 0)
    if rate <= 0:
        raise RuntimeError("eSpeak initialization failed")
    samples = []

    @ct.CFUNCTYPE(ct.c_int, ct.POINTER(ct.c_short), ct.c_int, ct.c_void_p)
    def receive(wav, count, events):
        if wav and count:
            samples.append(ct.string_at(wav, count * 2))
        return 0

    dll.espeak_SetSynthCallback(receive)
    dll.espeak_SetParameter(1, 145, 0)
    AUDIO.mkdir(exist_ok=True, parents=True)
    for key, lang, text in rows:
        if dll.espeak_SetVoiceByName(LANG[lang].encode()):
            raise ValueError(lang)
        samples.clear()
        data = text.encode("utf8")
        status = dll.espeak_Synth(data, ct.c_size_t(len(data)+1), 0, 1, 0, 1, None, None)
        if status or not samples:
            raise ValueError((lang, status))
        wav = np.frombuffer(b"".join(samples), dtype="<i2").astype(np.float32) / 32768
        audio = resample_poly(wav, 16000, rate)
        if not np.isfinite(audio).all() or np.max(abs(audio)) < .002:
            raise ValueError(key)
        sf.write(AUDIO / (key+".wav"), np.clip(audio,-1,0.9999), 16000, subtype="PCM_16")
    dll.espeak_Terminate()
    print("eSpeak",rate,len(rows),flush=True)


def units(text, lang):
    normalized = ''.join(c if c.isalnum() else ' ' for c in ud.normalize("NFC",text).lower())
    if lang in ("zh","ko"):
        return list("".join(normalized.split()))
    return normalized.split()


def distance(a, b):
    prev = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j]+1, row[-1]+1, prev[j-1]+(x!=y)))
        prev = row
    return prev[-1]


def run(name, rows):
    from faster_whisper import WhisperModel
    start = time.perf_counter()
    model = WhisperModel(str(OUT / ("asr-"+name)), device="cpu", compute_type="int8",
                         local_files_only=True, cpu_threads=4)
    load = round(1000*(time.perf_counter()-start))
    results = []
    for key, lang, ref in rows:
        x, rate = sf.read(AUDIO / (key+".wav"),dtype="float32")
        assert rate==16000
        start = time.perf_counter()
        seq, _ = model.transcribe(x, language=lang, beam_size=1, temperature=0,
                                  condition_on_previous_text=False, without_timestamps=True)
        hyp = " ".join(t.text.strip() for t in seq).strip()
        ms = round(1000*(time.perf_counter()-start))
        a, b = units(ref,lang), units(hyp,lang)
        results.append(dict(id=key, lang=lang, reference=ref, transcript=hyp, errors=distance(a,b),
                            units=len(a), duration_ms=round(1000*len(x)/rate), latency_ms=ms))
    mem = psutil.Process().memory_info()
    report = dict(model=name,load_ms=load,peak_process_mb=round(getattr(mem,"peak_wset",mem.rss)/2**20),
                  synthetic=True, machine="Windows CPU INT8", results=results)
    (OUT / (name+".json")).write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
    print(name,load,report["peak_process_mb"])
    for lang in LANG:
        group = [r for r in results if r["lang"]==lang]
        print(lang,sum(r["errors"] for r in group),sum(r["units"] for r in group),
              np.median([r["latency_ms"] for r in group]))


if __name__=="__main__":
    with (ROOT / ".local/work-data/quick40.csv").open(encoding="utf-8-sig") as f:
        rows=[(r["id"],r["source"],r[r["source"]]) for r in csv.DictReader(f)]
    assert len(rows)==40 and all(sum(r[1]==k for r in rows)==10 for k in LANG)
    if sys.argv[1]=="synth":
        synth(rows)
    elif sys.argv[1] in ("tiny","base"):
        run(sys.argv[1], rows)
    else:
        raise SystemExit("synth | tiny | base")
