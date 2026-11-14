"""Build and run notebooks/poc_demo.ipynb (the proof of concept shown in the mid-term video).

Usage: python scripts/make_poc_notebook.py
Needs local data: data/raw/alto/ (public domain) and, for the corpus cells,
data/processed/headlines.csv.
"""
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]

CELLS = [
    ("md", """# Four press regimes - proof of concept

From a random date to an annotation sheet, on real data:

1. random dates in four periods
2. one front page: ALTO OCR -> headline candidates
3. text quality: spelling normalization and OCR confidence
4. the annotation corpus: 500 headlines per period
5. annotation batches and agreement (Krippendorff's alpha, Fleiss' kappa)
6. a first, preliminary measurement: surface clickbait cues per period"""),
    ("code", """import sys, zipfile
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
import pandas as pd
from IPython.display import Image, display
pd.set_option("display.max_colwidth", 90)"""),
    ("md", "## 1. Random dates in the four regimes"),
    ("code", """from src.periods import PERIODS, random_dates
pd.DataFrame({p: [d.isoformat() for d in random_dates(p, 5, seed=1)] for p in PERIODS})"""),
    ("md", """## 2. One front page: headline candidates from the library OCR (ALTO)
*Nowy Kurier Warszawski*, 7 December 1940 (Polona, public domain). Lines set clearly larger
than the page's median line become headline candidates; a subtitle below continues the headline."""),
    ("code", """from src.harvest.alto import line_headline_candidates, parse_lines
oid = "1cd2b7cc-5523-4421-9814-79952b4b155d"
xml = zipfile.ZipFile(ROOT / f"data/raw/alto/{oid}.zip").read("pages/page0.xml")
cands = line_headline_candidates(parse_lines(xml))
pd.DataFrame([(round(b.size), b.text) for b in cands[:12]], columns=["line height", "candidate"])"""),
    ("code", """viz = ROOT / f"data/interim/viz/alto_line/{oid}_p0.jpg"
display(Image(str(viz), width=650)) if viz.exists() else print("run scripts/detect_headlines.py --method alto --level line --viz")"""),
    ("md", "## 3. Text quality: spelling normalization and confidence"),
    ("code", """from src.headlines.normalize import normalize_text
from src.ocr.confidence import text_confidence
examples = ["KURJER WARSZAWSKI", "Djabeł w historji Rosyi", "Materjały z nad morza",
            "Zwykłe raidy bombowe na Londyn", "Mniegmw. oset norodoife", "Marszałek Badoglio ustąpił"]
pd.DataFrame({"headline": examples,
              "modern spelling": [normalize_text(t) for t in examples],
              "confidence": [text_confidence(t) for t in examples]})"""),
    ("md", "## 4. The annotation corpus"),
    ("code", """h = pd.read_csv(ROOT / "data/processed/headlines.csv")
summary = h.groupby(["period", "extraction"]).agg(headlines=("text", "size"),
                                                   first=("date", "min"), last=("date", "max"))
summary"""),
    ("md", "Examples below are from the public-domain periods only (1918-45); later texts are not published."),
    ("code", """pd_rows = h[h.period.isin(["interwar", "occupation"])]
pd_rows.groupby("period").sample(3, random_state=3)[["period", "newspaper", "date", "text"]]"""),
    ("md", """## 5. Annotation batches and agreement
60 batches x 100 headlines, 25 per period; batches 1-3, 4-6, ... share their headlines,
so every headline gets 3 labels. Below: the sheet a student fills, and the agreement code
run on **simulated** labels (the real labels come from the class on 18 November)."""),
    ("code", """from src.annotation.batches import BatchPlan, annotation_sheet, make_batches
plan = BatchPlan(n_students=60, per_hour=100, k=3, anchor_share=0, gold_share=0)
batches, key = make_batches(h, plan, seed=18112026)
print("headlines per period in batch 1:", key[key.annotators.str.split().map(lambda a: "1" in a)].period.value_counts().to_dict())
public = set(pd_rows.text)
sheet = annotation_sheet(batches[1], ["clickbait"], ["nieczytelne"])
sheet[sheet.naglowek.isin(public)].head()  # what a student fills (public-domain rows shown)"""),
    ("code", """import numpy as np
from src.annotation.agreement import alpha_per_label, kappa_per_label
rng = np.random.default_rng(0)
truth = {i: rng.random() < 0.15 for i in key.item_id}          # simulated: 15% clickbait
rows = []
for b in range(1, 13):                                            # 12 students = 4 full groups
    for i in batches[b].item_id:
        label = truth[i] ^ (rng.random() < 0.1)                   # 10% disagreement noise
        rows.append({"annotator": b, "item_id": i, "clickbait": "TAK" if label else "NIE"})
sim = pd.DataFrame(rows)
print("Krippendorff alpha:", round(alpha_per_label(sim, ["clickbait"])["clickbait"], 3))
print("Fleiss kappa:     ", round(kappa_per_label(sim, ["clickbait"])["clickbait"], 3))"""),
    ("md", """## 6. Preliminary measurement: surface clickbait cues
Keyword heuristics, **not** human labels: question marks, exclamation marks, forward-reference
openers (To, Tak, Oto, Dlaczego, ...) and reader address. 95% bootstrap confidence intervals."""),
    ("code", """cues = pd.read_csv(ROOT / "reports/figures/cue_rates.csv")
cues.assign(rate=(cues.rate * 100).round(1), ci=lambda d: [f"[{l*100:.1f}, {u*100:.1f}]" for l, u in zip(d.lo, d.hi)]
           ).pivot(index="cue", columns="period", values="rate")[["interwar", "occupation", "prl", "post1989"]]"""),
    ("code", """display(Image(str(ROOT / "reports/figures/fig5_cues.png"), width=800))"""),
]


def main():
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell(src) if kind == "md" else nbformat.v4.new_code_cell(src)
                for kind, src in CELLS]
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    out = ROOT / "notebooks/poc_demo.ipynb"
    NotebookClient(nb, timeout=300, kernel_name="python3",
                   resources={"metadata": {"path": str(ROOT / "notebooks")}}).execute()
    nbformat.write(nb, out)
    print("->", out)


if __name__ == "__main__":
    main()
