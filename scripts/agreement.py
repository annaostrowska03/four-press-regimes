"""Agreement (Krippendorff's alpha, Fleiss' kappa) for filled batches, overall and per period.

Usage:  python scripts/agreement.py data/batches_filled/ [--key data/batches/klucz.csv]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402

from src.annotation.agreement import (alpha_per_label, kappa_per_label,  # noqa: E402
                                      missing_labels, read_sheets)
from src.periods import load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder with filled paczka_XXX.xlsx files")
    ap.add_argument("--key", help="klucz.csv: adds agreement per period")
    args = ap.parse_args()

    labels = load_config("annotation.yaml")["labels"]
    long = read_sheets(args.folder)
    print(f"{long['annotator'].nunique()} annotators, {long['item_id'].nunique()} items")
    no_consent = long.loc[long["consent"].astype(str).str.upper() != "TAK", "annotator"].unique()
    if len(no_consent):
        print(f"  without consent (TAK): {', '.join(sorted(no_consent))} - do not publish their labels")
    missing = missing_labels(long, labels)
    if missing.sum():
        print("  empty label cells (not counted):",
              ", ".join(f"{a}: {n}" for a, n in missing.items() if n))
    groups = [("all", long)]
    if args.key:
        period = pd.read_csv(args.key).set_index("id_naglowka")["period"]
        long["period"] = long["item_id"].map(period)
        groups += list(long.groupby("period"))
    for name, g in groups:
        alpha, kappa = alpha_per_label(g, labels), kappa_per_label(g, labels)
        for label in labels:
            print(f"  {name:11} {label:12} alpha = {alpha[label]:.3f}  Fleiss kappa = {kappa[label]:.3f}"
                  f"  (items: {g['item_id'].nunique()})")


if __name__ == "__main__":
    main()
