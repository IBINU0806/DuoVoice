"""Test fixtures for androidTest only. No participant data belongs here."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "mobile/android/app/build/pilot-input"
LOCAL = ROOT / ".local/g1"
OUT.mkdir(exist_ok=True,parents=True)
rows = []
for tag in ("quick120","test600"):
    with (ROOT / f".local/work-data/{tag}.csv").open(encoding="utf-8-sig") as src:
        for row in csv.DictReader(src):
            rows.append([tag,row["id"],row["src"],row["dst"],row["original"]])
assert len(rows)==720
for model in ("tiny","base"):
    path = LOCAL / (model+".json")
    if not path.exists():
        continue
    result = json.loads(path.read_text("utf8"))
    assert result["synthetic"] and len(result["results"])==40
    for row in result["results"]:
        lang=row["lang"]
        rows.append([model,row["id"],lang,dict(vi="en",en="vi",ko="zh",zh="ko")[lang],row["transcript"]])
(OUT / "cases.json").write_text(json.dumps(sorted(rows,key=lambda r:(r[2],r[3],r[0],r[1])),
                                         ensure_ascii=False),"utf8")
print("Instrumentation cases:",len(rows))
if (LOCAL / "synthetic").exists():
    import shutil
    for wav in (LOCAL / "synthetic").glob("WORK-??.wav"):
        shutil.copyfile(wav,OUT/wav.name)
