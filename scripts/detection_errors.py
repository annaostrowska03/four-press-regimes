"""Error analysis of the automatic headline (detection + OCR), from a filled review sheet.

Usage: python scripts/detection_errors.py REVIEW.xlsx [--examples 4]
"""
import argparse
from pathlib import Path

import pandas as pd

from src.ocr.cer import cer
from src.periods import ROOT

TYPES = {
    "junk": "not a headline (notice, advert, masthead, article text)",
    "subtitle": "title needed its subtitle (version B)",
    "cut": "headline cut short; smaller lines below belong to it (C, F)",
    "block": "only the whole OCR block was right (D)",
    "kicker": "kicker line above the title was missing (E)",
    "split": "headline split into separate OCR blocks (G)",
    "ocr": "right boundaries, OCR errors fixed by hand (typed, CER < 0.3)",
    "retyped": "typed by hand, boundaries and text wrong (typed, CER >= 0.3)",
    "web_title": "link text cut or with labels; article title used (B-D, web)",
}
PUBLIC = {"1918-39", "1939-45"}  # only public-domain text is quoted


def error_type(r) -> str | None:
    web = r["cand_file"] in ("gdelt_candidates.csv", "web_candidates.csv")
    if r["cor"]:
        return "ocr" if cer(r["cor"], r["A"]) < 0.3 else "retyped"
    ch = r["ch"]
    if ch == "NO":
        return "junk"
    if web and ch in {"B", "C", "D", "E"}:
        return "web_title"
    return {"B": "subtitle", "C": "cut", "F": "cut", "D": "block", "E": "kicker", "G": "split"}.get(ch)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet", type=Path)
    ap.add_argument("--examples", type=int, default=4)
    args = ap.parse_args()

    rows = []
    for name, d in pd.read_excel(args.sheet, sheet_name=None, dtype=str).items():
        if "choice" not in d:
            continue
        d = d.fillna("").assign(period=name)
        d["ch"] = d["choice"].str.strip().str.upper()
        d["cor"] = d["corrected_text"].str.strip()
        d["type"] = d.apply(error_type, axis=1)
        d["final"] = [r["cor"] or (r[r["ch"]] if r["ch"] in list("BCDEFG") else "") for _, r in d.iterrows()]
        rows.append(d)
    df = pd.concat(rows, ignore_index=True)

    counts = df.pivot_table(index="type", columns="period", values="A", aggfunc="size", fill_value=0)
    totals = df.groupby("period").size()
    periods = [p for p in ["1918-39", "1939-45", "1945-89", "1989-now"] if p in counts.columns]
    lines = ["# Error analysis of the automatic headlines", "",
             f"From the manual review of {len(df)} rows. A row with an error is one where the reviewer "
             "rejected the automatic text (A) or replaced it. Share of all reviewed rows in brackets.", "",
             "| error type | " + " | ".join(periods) + " |", "|---|" + "---|" * len(periods)]
    for t, label in TYPES.items():
        if t not in counts.index:
            continue
        cells = [f"{counts.at[t, p]} ({counts.at[t, p] / totals[p]:.0%})" for p in periods]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    ok = df["type"].isna().groupby(df["period"]).sum()
    lines += ["| **automatic text kept as it is** | " + " | ".join(
        f"{ok[p]} ({ok[p] / totals[p]:.0%})" for p in periods) + " |", ""]

    lines += ["## Examples (public-domain periods only)", ""]
    n = 0
    for t, label in TYPES.items():
        sub = df[(df["type"] == t) & df["period"].isin(PUBLIC)]
        if sub.empty:
            continue
        lines += [f"**{label}**", ""]
        for _, r in sub.sample(min(args.examples, len(sub)), random_state=1).iterrows():
            final = f" → „{r['final']}”" if r["final"] else ""
            lines.append(f"- {r['period']}: „{r['A']}”{final}")
            n += 1
        lines.append("")
    lines.insert(4, f"{n} examples below.")
    out = ROOT / "reports/detection_errors.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:16]))
    print("->", out)


if __name__ == "__main__":
    main()
