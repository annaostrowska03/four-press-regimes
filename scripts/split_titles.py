"""Split scanned headline candidates into title and subtitle (by line height).

Usage: python scripts/split_titles.py
Adds the columns main_title and subtitle to data/interim/alto_candidates.csv and
data/interim/pdf_candidates.csv. The detector often joins a title with the smaller
subtitle (deck) below it; web headlines have no subtitle, so the title alone is the
comparable unit. select_headlines.py uses main_title when it is set.
For the PDF candidates it also stores size_ratio (line height / page median) and
rel_width (share of the page width): small and narrow candidates are mostly body text.
"""
import json
import statistics
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.harvest.alto import Block, Line, line_headline_candidates, merge_adjacent, parse_lines  # noqa: E402
from src.headlines.variants import lines_in, split_title  # noqa: E402
from src.periods import ROOT  # noqa: E402


def alto():
    path = ROOT / "data/interim/alto_candidates.csv"
    cand = pd.read_csv(path, dtype={"keep": str})
    titles, subs = [], []
    for (oid, page), g in cand.groupby(["object_id", "page"], sort=False):
        with zipfile.ZipFile(ROOT / "data/raw/alto" / f"{oid}.zip") as z:
            lines = parse_lines(z.read(f"pages/page{page}.xml"))
        for i, r in g.iterrows():
            x, y, w, h = (float(v) for v in str(r["bbox"]).split(","))
            t, s = split_title(lines_in(Block("", 0, x, y, w, h), lines))
            titles.append((i, t))
            subs.append((i, s))
    cand["main_title"] = pd.Series(dict(titles))
    cand["subtitle"] = pd.Series(dict(subs))
    cand.to_csv(path, index=False, encoding="utf-8-sig")
    return cand


def pdf():
    path = ROOT / "data/interim/pdf_candidates.csv"
    cand = pd.read_csv(path, dtype={"keep": str})
    cand["main_title"], cand["subtitle"] = "", ""
    cand["size_ratio"], cand["rel_width"] = 0.0, 0.0
    for ed, g in cand.groupby("edition", sort=False):
        lines_path = ROOT / f"data/raw/wbc/{ed}.json"
        if not lines_path.exists():
            continue
        lines = [Line(**d) for d in json.loads(lines_path.read_text(encoding="utf-8"))]
        found = {b.text: b for b in merge_adjacent(line_headline_candidates(lines))}
        body = statistics.median(ln.height for ln in lines)
        page_w = max(ln.hpos + ln.width for ln in lines)
        for i, r in g.iterrows():
            box = found.get(str(r["text"]))
            if box is not None:
                cand.at[i, "main_title"], cand.at[i, "subtitle"] = split_title(lines_in(box, lines))
                cand.at[i, "size_ratio"] = round(box.size / body, 2)
                cand.at[i, "rel_width"] = round(box.width / page_w, 3)
    cand.to_csv(path, index=False, encoding="utf-8-sig")
    return cand


def main():
    for name, df in (("alto", alto()), ("pdf", pdf())):
        has_sub = (df["subtitle"].fillna("") != "").sum()
        print(f"{name}: {len(df)} candidates, {has_sub} split into title + subtitle")


if __name__ == "__main__":
    main()
