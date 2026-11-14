"""Copy review decisions from przeglad.xlsx back to the candidate files.

Usage: python scripts/apply_review.py [--sheet data/interim/przeglad.xlsx]
zostaw = TAK -> keep=1, NIE -> keep=0; poprawiony_tekst replaces the text and sets keep=1.
Several people can review separate copies: pass each file with --sheet.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.periods import ROOT  # noqa: E402


def decisions(path) -> pd.DataFrame:
    sheets = pd.read_excel(path, sheet_name=None, dtype={"zostaw": str, "poprawiony_tekst": str})
    rows = [df for name, df in sheets.items() if name != "Instrukcja" and "cand_file" in df]
    df = pd.concat(rows, ignore_index=True)
    df["zostaw"] = df["zostaw"].fillna("").str.strip().str.upper()
    df["poprawiony_tekst"] = df["poprawiony_tekst"].fillna("").str.strip()
    return df[(df["zostaw"] != "") | (df["poprawiony_tekst"] != "")]


def apply(dec: pd.DataFrame) -> dict:
    counts = {}
    for name, g in dec.groupby("cand_file"):
        path = ROOT / "data/interim" / name
        cand = pd.read_csv(path, dtype={"keep": str})
        for r in g.itertuples():
            row = int(r.cand_row)
            if r.poprawiony_tekst:
                cand.at[row, "text"] = r.poprawiony_tekst
                cand.at[row, "keep"] = "1"
            elif r.zostaw in ("TAK", "NIE"):
                cand.at[row, "keep"] = "1" if r.zostaw == "TAK" else "0"
        cand.to_csv(path, index=False, encoding="utf-8-sig")
        counts[name] = len(g)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", nargs="+", default=[ROOT / "data/interim/przeglad.xlsx"])
    args = ap.parse_args()
    dec = pd.concat([decisions(p) for p in args.sheet], ignore_index=True)
    print(f"{len(dec)} decisions:", dec["zostaw"].value_counts().to_dict(),
          f"corrected texts: {(dec['poprawiony_tekst'] != '').sum()}")
    for name, n in apply(dec).items():
        print(f"  {name}: {n} rows updated")
    print("next: python scripts/select_headlines.py && python scripts/make_batches.py --allow-review")


if __name__ == "__main__":
    main()
