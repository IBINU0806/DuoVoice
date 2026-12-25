"""Export reproducible dev and number-stress data. Never mixes in personal recordings."""
import csv
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parents[0] / ".local" / "work-data"
LANG = ["vi", "en", "ko", "zh"]
GROUP = ["conversation","shift","line","quality","stock","site"]
VALUES = ["3","7","13","15","50"]


def parse():
    js = (ROOT / "web/phrases.js").read_text("utf8").strip()
    words = json.loads(js.removeprefix("const WORDS = ").removesuffix(";"))
    assert Counter(w["group"] for w in words) == Counter({i:10 for i in range(6)})
    with (ROOT / "data/probes.csv").open(encoding="utf-8-sig",newline="") as src:
        templates = list(csv.DictReader(src))
    assert len(templates) == 40
    probes = []
    for i,w in enumerate(templates):
        assert all(w[k].count("#")==1 for k in LANG)
        for j,n in enumerate(VALUES):
            probes.append(dict(id=f"TEST-{i+1:02d}-{j+1}", family=i+1, source=LANG[(i+j)%4],
                               scene=w["scene"], expected_number=n,
                               **{k:w[k].replace("#",n) for k in LANG}))
    for k in LANG:
        assert len({w[k] for w in words+probes}) == 260
    return words, probes


def generate():
    words, probes = parse()
    book = [dict(id=f"WORK-{i+1:02d}",scene=GROUP[w["group"]],**{k:w[k] for k in LANG})
            for i,w in enumerate(words)]
    quick = [dict(w,source=LANG[i%4]) for i,w in enumerate(book) if i%3!=2]
    assert len(quick)==40 and all(sum(r["source"]==k for r in quick)==10 for k in LANG)
    def expand(rows):
        for w in rows:
            for src in ([w["source"]] if "source" in w else LANG):
                for dst in LANG:
                    if src!=dst:
                        yield dict(id=w["id"],scene=w["scene"],src=src,dst=dst,
                                   original=w[src],reference=w[dst])
    pairs = list(expand(book))
    tests = list(expand(probes))
    for items,n in [(pairs,60),(tests,50)]:
        assert Counter((r["src"],r["dst"]) for r in items)==Counter(
            {(a,b):n for a in LANG for b in LANG if a!=b})
    OUTPUT.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(OUTPUT / "OneVoice-Work-data.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,items in [("work60",book),("work720",pairs),("quick40",quick),
                           ("quick120",list(expand(quick))),("test200",probes),("test600",tests)]:
            buf=io.StringIO(newline="")
            writer=csv.DictWriter(buf,fieldnames=[*items[0],"review"])
            writer.writeheader()
            for row in items:
                writer.writerow(dict(row,review="draft"))
            content=buf.getvalue().encode("utf-8-sig")
            (OUTPUT / (name+".csv")).write_bytes(content)
            z.writestr(name+".csv",content)
            print(name,len(items))
        z.write(ROOT / "data/README.md","README.md")


if __name__ == "__main__":
    generate()
