"""Score the APK text regression and unseen draft set separately. No user data."""
import argparse
import csv
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata
import zipfile

ROOT = Path(__file__).resolve().parents[2]
LANGS = ("vi", "en", "ko", "zh")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def references():
    refs = {("test600",r["id"],r["src"],r["dst"]):(r["original"],r["reference"],r["scene"])
            for r in read(ROOT/".local/work-data/test600.csv")}
    for row in read(ROOT/"mobile/data/holdout-v1.csv"):
        src = row["source"]
        for dst in LANGS:
            if dst!=src:
                key = ("holdout",row["id"],src,dst)
                if key in refs:
                    raise ValueError(f"Duplicate reference ID {key}")
                refs[key] = (row[src],row[dst],row["critical"])
    return refs


def numbers(text):
    return re.findall("[0-9]+",unicodedata.normalize("NFKC",text))


def compile_rows(trials):
    refs=references()
    output=[]
    for tag,key,src,dst,origin,translation,alert in trials:
        source,expected,notes=refs.pop((tag,key,src,dst))
        if origin not in ("work","model","preset") or not translation.strip() or type(alert)!=bool:
            raise ValueError(f"Invalid result for {key}, {src} to {dst}")
        output.append(dict(suite=tag,id=key,src=src,dst=dst,source=source,expected=expected,
                           translation=translation,engine=origin,check=notes,
                           digit_change=numbers(source)!=numbers(translation),alert=alert,
                           meaning_score="",critical_error="",reviewer_code="",review_note=""))
    if refs:
        raise ValueError(f"Missing {len(refs)} translations")
    counts=Counter((r["suite"],r["src"],r["dst"]) for r in output)
    expected_counts={(tag,src,dst):n for tag,n in (("test600",50),("holdout",6))
                     for src in LANGS for dst in LANGS if src!=dst}
    if counts!=expected_counts:
        raise ValueError("Unbalanced or unexpected directions")
    return output


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report",type=Path)
    ap.add_argument("out",type=Path,help="Folder for generated QA snapshots, not manual edits")
    args=ap.parse_args()
    rows=compile_rows(json.loads(args.report.read_text(encoding="utf-8-sig"))["trials"])
    args.out.mkdir(parents=True,exist_ok=True)
    names=[]
    for suite in ("test600","holdout"):
        group=[r for r in rows if r["suite"]==suite]
        print(suite, len(group), "translations")
        for origin in ("work","model","preset"):
            cases=[r for r in group if r["engine"]==origin]
            if cases:
                print(origin,len(cases),"digit changes",sum(r["digit_change"] for r in cases),
                      "alerts",sum(r["alert"] for r in cases))
        path=args.out/(suite+"-snapshot.csv")
        names.append(path)
        with path.open("w",encoding="utf-8-sig",newline="") as file:
            writer=csv.DictWriter(file,fieldnames=list(group[0]))
            writer.writeheader()
            writer.writerows(sorted(group,key=lambda r:(not r["alert"],r["src"],r["dst"],r["id"])))
    with zipfile.ZipFile(args.out/"OneVoice-review.zip","w",compression=zipfile.ZIP_DEFLATED) as archive:
        for path in names:
            archive.write(path,path.name)


if __name__=="__main__":
    main()
