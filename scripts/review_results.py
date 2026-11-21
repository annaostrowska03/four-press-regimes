"""How good was the automatic headline (detection + OCR), judged by the manual review.

Usage: python scripts/review_results.py REVIEW.xlsx
REVIEW.xlsx is a filled review sheet (make_review_sheet.py): choice = A-H or NO,
corrected_text = the headline typed by the reviewer.

Per period:
- not a headline: choice NO and nothing typed (a false detection);
- A correct: the automatic text was kept as it is;
- other version: the reviewer picked B-H (the boundaries of the headline were wrong);
- typed: the reviewer typed the headline (OCR errors or wrong boundaries);
- for the kept headlines: share identical to the automatic text and the character
  error of the automatic text against the final one (edit distance / length of the final
  text, pooled, 95% bootstrap CI). This is an end-to-end error of detection + OCR,
  not the OCR alone.
Output: reports/review_results.md
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ocr.cer import edit_distance, normalize  # noqa: E402
from src.periods import ROOT  # noqa: E402

VERSIONS = list("BCDEFGH")


def final_text(r) -> str:
    if r["cor"]:
        return r["cor"]
    if r["ch"] in VERSIONS and r.get(r["ch"], ""):
        return r[r["ch"]]
    return r["A"]


def period_stats(d: pd.DataFrame, rng) -> dict:
    d = d.fillna("").copy()
    d["ch"] = d["choice"].str.strip().str.upper()
    d["cor"] = d["corrected_text"].str.strip()
    typed = d["cor"] != ""
    junk = (d["ch"] == "NO") & ~typed
    other = ~typed & d["ch"].isin(VERSIONS)
    a_ok = ~typed & ~junk & ~other
    kept = d[~junk].copy()
    kept["final"] = kept.apply(final_text, axis=1)
    errors = np.array([edit_distance(normalize(f), normalize(a)) for f, a in zip(kept["final"], kept["A"])])
    lengths = np.array([max(len(normalize(f)), 1) for f in kept["final"]])
    boot = [errors[i].sum() / lengths[i].sum() for i in rng.integers(0, len(errors), (1000, len(errors)))]
    return {"rows": len(d), "not a headline": junk.mean(), "A correct": a_ok.mean(),
            "other version": other.mean(), "typed": typed.mean(), "kept identical": (errors == 0).mean(),
            "char error": errors.sum() / lengths.sum(), "ci": np.percentile(boot, [2.5, 97.5])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet", type=Path)
    args = ap.parse_args()
    rng = np.random.default_rng(2026)
    sheets = pd.read_excel(args.sheet, sheet_name=None, dtype=str)
    lines = ["# Manual review of the automatic headlines", "",
             "Share of reviewed rows (selected headlines plus reserve). Character error: automatic "
             "text against the final accepted text, for kept headlines (detection + OCR together).", "",
             "| period | rows | not a headline | A correct | other version (B-H) | typed by hand "
             "| kept identical | character error (95% CI) |", "|---|---|---|---|---|---|---|---|"]
    for name, d in sheets.items():
        if "choice" not in d:
            continue
        s = period_stats(d, rng)
        lines.append(f"| {name} | {s['rows']} | {s['not a headline']:.0%} | {s['A correct']:.0%} "
                     f"| {s['other version']:.0%} | {s['typed']:.0%} | {s['kept identical']:.0%} "
                     f"| {s['char error']:.1%} ({s['ci'][0]:.1%}-{s['ci'][1]:.1%}) |")
    out = ROOT / "reports/review_results.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
