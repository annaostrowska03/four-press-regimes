"""Copy review decisions from review sheets back to the candidate files.

Usage: python scripts/apply_review.py [--sheet data/interim/review.xlsx ...]
keep = YES -> keep=1, NO -> keep=0; corrected_text replaces the text and sets keep=1.
Several people can review separate copies: pass each file with --sheet.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.periods import ROOT  # noqa: E402

YES, NO = {"YES", "Y", "TAK", "T", "1"}, {"NO", "N", "NIE", "0"}


def decisions(path) -> pd.DataFrame:
    sheets = pd.read_excel(path, sheet_name=None, dtype={"keep": str, "corrected_text": str})
    rows = [df for df in sheets.values() if "cand_file" in df]
    df = pd.concat(rows, ignore_index=True)
    df["keep"] = df["keep"].fillna("").str.strip().str.upper()
    df["corrected_text"] = df["corrected_text"].fillna("").str.strip()
    return df[(df["keep"] != "") | (df["corrected_text"] != "")]


def apply(dec: pd.DataFrame) -> dict:
    counts = {}
    for name, g in dec.groupby("cand_file"):
        path = ROOT / "data/interim" / name
        cand = pd.read_csv(path, dtype={"keep": str})
        for r in g.itertuples():
            row = int(r.cand_row)
            if r.corrected_text:
                cand.at[row, "text"] = r.corrected_text
                cand.at[row, "keep"] = "1"
            elif r.keep in YES | NO:
                cand.at[row, "keep"] = "1" if r.keep in YES else "0"
        cand.to_csv(path, index=False, encoding="utf-8-sig")
        counts[name] = len(g)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", nargs="+", default=[ROOT / "data/interim/review.xlsx"])
    args = ap.parse_args()
    dec = pd.concat([decisions(p) for p in args.sheet], ignore_index=True)
    print(f"{len(dec)} decisions:", dec["keep"].value_counts().to_dict(),
          f"corrected texts: {(dec['corrected_text'] != '').sum()}")
    for name, n in apply(dec).items():
        print(f"  {name}: {n} rows updated")
    print("next: python scripts/select_headlines.py && python scripts/make_batches.py --allow-review")


if __name__ == "__main__":
    main()
