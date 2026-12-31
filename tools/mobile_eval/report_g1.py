"""Validate the G1 fixtures and write local worksheets for bilingual reviewers."""
import csv
import json
import math
import re
import subprocess
from collections import Counter
from itertools import permutations
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from metrics_g1 import distance, units

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".local/g1"
DATA = ROOT / ".local/work-data"
LANGS = ("vi", "en", "ko", "zh")
MODELS = ("tiny", "base")
TARGET = dict(vi="en", en="vi", ko="zh", zh="ko")


def read(name):
    return json.loads((LOCAL / (name+".json")).read_text("utf-8-sig"))


def rows(name):
    with (DATA / (name+".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, data):
    with (LOCAL / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def latency(items):
    values = sorted(items)
    return " / ".join(str(values[math.ceil(len(values)*q)-1]) for q in (.50,.95))


def translations(report):
    refs = {(name, r["id"], r["src"], r["dst"]):r
            for name in ("quick120", "test600") for r in rows(name)}
    inputs = {(a,b,c,d):s for a,b,c,d,s in json.loads(
        (ROOT/"mobile/android/app/build/pilot-input/cases.json").read_text("utf8")) if a!="holdout"}
    output = [row for row in read("offline-latest")["results"] if row[0]!="holdout"]
    require(len(inputs)==len(output)==800 and {tuple(r[:4]) for r in output}==set(inputs),
            "Missing or duplicate translation IDs")
    table = []
    for tag, key, src, dst, text, ms, err in output:
        k = (tag,key,src,dst)
        if tag in MODELS:
            continue
        row = refs[k]
        require(row["original"]==inputs[k], f"Stale input {k}")
        diff = re.findall(r"\d+",inputs[k])!=re.findall(r"\d+",text)
        table.append(dict(dataset=tag,id=key,src=src,dst=dst,scene=row["scene"],original=inputs[k],
                          reference=row["reference"],output=text,ms=ms,error=err,digits_changed=diff))
    # Use exactly the JS guard used in the APK, without sending the text over a network.
    js = """const {reviewFlags}=require('./mobile/web/protocol');
    const rows=JSON.parse(require('fs').readFileSync(0,'utf8'));
    process.stdout.write(JSON.stringify(rows.map(r=>reviewFlags(r.original,r.src,r.output,r.dst))));"""
    flags = json.loads(subprocess.check_output(["node","-e",js],cwd=ROOT,input=json.dumps(table).encode()))
    for item, flag in zip(table, flags):
        item.update(flags=" ".join(flag),meaning="",units_ok="",polarity_ok="",reviewer="",note="")
    write("translations.csv",table)
    for tag in ("quick120","test600"):
        group = [r for r in table if r["dataset"]==tag]
        count = sum(bool(r["output"].strip()) and not r["error"] for r in group)
        report.append(f"- {tag} · {count}/{len(group)} có chữ, {sum(r['digits_changed'] for r in group)} khác chuỗi số, "
                      f"{sum(bool(r['flags']) for r in group)} cảnh báo khi áp quy tắc của app.")
    report.extend(["","| Chiều | Khác chuỗi số / 50 | Có cảnh báo / 50 | p50 / p95 (ms) |",
                   "| --- | ---: | ---: | ---: |"])
    for src,dst in permutations(LANGS,2):
        part = [r for r in table if (r["src"],r["dst"])==(src,dst)]
        require(Counter(r["dataset"] for r in part)=={"quick120":10,"test600":50}, "Unbalanced direction")
        test = [r for r in part if r["dataset"]=="test600"]
        report.append(f"| {src} → {dst} | {sum(r['digits_changed'] for r in test)} | "
                      f"{sum(bool(r['flags']) for r in test)} | {latency(r['ms'] for r in test)} |")
    return {tuple(r[:4]): r[4:] for r in output}, inputs


def speech(report, output, inputs):
    refs = {r["id"]:r for r in rows("quick40")}
    require(Counter(r["source"] for r in refs.values())==dict.fromkeys(LANGS,10),"Expected 10 prompts/language")
    table = []
    report.extend(["","## Giọng tổng hợp","",
                   "| Nền tảng | Model | vi | en | ko | zh | ASR p50 / p95 (ms) | Bộ nhớ (MiB) |",
                   "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    loads = []
    for model in MODELS:
        pc, android = read(model), read("android-"+model)
        require(pc["synthetic"] and android["phase"]==model,"Unexpected speech data")
        for platform, data in [("Windows",pc["results"]),("Android",android["speech"])]:
            require(len(data)==40 and {r["id"] for r in data}==set(refs),"Missing or duplicated audio")
            windows = platform=="Windows"
            group = []
            for r in data:
                key = r["id"]
                src = refs[key]["source"]
                dst = TARGET[src]
                ref = refs[key][src]
                k = (model,key,src,dst)
                if windows:
                    require(r["lang"]==src and r["reference"]==ref and inputs[k]==r["transcript"],"Stale PC fixtures")
                    heard, ms = r["transcript"],r["latency_ms"]
                    translated, mt, error = output[k]
                else:
                    require((r["src"],r["dst"])==(src,dst),"Wrong direction")
                    heard, ms = r["heard"],r["asr_ms"]
                    translated, mt, error = r["translation"],r["mt_ms"],""
                a,b = units(ref,src), units(heard,src)
                group.append(dict(platform=platform,model=model,id=key,src=src,dst=dst,original=ref,heard=heard,
                                  errors=distance(a,b),units=len(a),expected=refs[key][dst],translation=translated,
                                  error=error,asr_ms=ms,mt_ms=mt,synth_ms=r.get("synth_ms",""),
                                  tts_bytes=r.get("tts_bytes",""),pss_kb=r.get("pss_kb","")))
            table.extend(group)
            rates=[]
            for lang in LANGS:
                part=[r for r in group if r["src"]==lang]
                rates.append("{:.1%}".format(sum(r["errors"] for r in part)/sum(r["units"] for r in part)))
            mem=pc["peak_process_mb"] if windows else round(max(r["pss_kb"] for r in group)/1024)
            report.append(f"| {platform} | {model} | {' | '.join(rates)} | {latency(r['asr_ms'] for r in group)} | {mem} |")
            if windows:
                loads.append(f"- {platform} {model} · nạp {pc['load_ms']} ms, "
                             f"{sum(bool(r['translation']) for r in group)}/40 bản chép lời dịch được trên Android.")
            else:
                setup="/".join(str(android["load_"+k]) for k in LANGS)
                total=latency(r["asr_ms"]+r["mt_ms"]+r["synth_ms"] for r in group)
                ok=sum(bool(r["heard"] and r["translation"] and r["tts_bytes"]>44) for r in group)
                loads.append(f"- {platform} {model} · nạp {setup} ms (vi/en/ko/zh), {ok}/40 có đầu ra WAV, "
                             f"dịch {latency(r['mt_ms'] for r in group)} ms, tạo WAV {latency(r['synth_ms'] for r in group)} ms, "
                             f"tổng {total} ms (p50 / p95).")
    write("speech.csv",table)
    report.extend(["",*loads])


def main():
    ui=read("ui-latest")
    require(ui["packs"]=="12" and ui["flagged"]==ui["loops"]=="true" and ui["missingGmsFallback"],"Incomplete UI run")
    report=["# Số đo G1 · Android API "+str(ui["sdk"])+" và Windows","",
            "## Dịch văn bản ngoại tuyến","",
            "Kết quả thô ML Kit, bỏ qua câu mẫu và quy tắc trong app. Bảng chỉ tính test600. "
            "So sánh các nhóm chữ số theo thứ tự. Khác định dạng cũng có thể bị đánh dấu. "
            "Không có cảnh báo vẫn có thể sai nghĩa. p50 và p95 lấy theo thứ hạng làm tròn lên.",""]
    speech(report,*translations(report))
    report.extend(["","Tỷ lệ lỗi là tổng khoảng cách chỉnh sửa chia tổng đơn vị gốc, 10 câu mỗi tiếng. "
                   "Tách theo khoảng trắng cho vi/en và theo ký tự cho ko/zh. Có thể vượt 100% do chèn thêm. "
                   "Windows đo đỉnh bộ nhớ tiến trình, Android lấy PSS lớn nhất trong các mẫu sau mỗi lượt. "
                   "Độ trễ tổng không tính nạp model, thu mic hoặc thời gian phát ra loa. "
                   "Không dùng giọng tổng hợp để suy ra chất lượng ở xưởng."])
    (LOCAL/"METRICS.md").write_text("\n".join(report)+"\n","utf8")
    with ZipFile(ROOT/".local/OneVoice-G1-results.zip","w",ZIP_DEFLATED) as z:
        for name in ("METRICS.md","translations.csv","speech.csv","ui-latest.json"):
            z.write(LOCAL/name,name)
    print("\n".join(report))


if __name__=="__main__":
    main()
