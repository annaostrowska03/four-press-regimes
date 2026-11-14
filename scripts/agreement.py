"""Krippendorff's alpha per device for filled batches (pilot or class session).

Usage:  python scripts/agreement.py data/batches_filled/
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.annotation.agreement import alpha_per_label, missing_labels, read_sheets  # noqa: E402
from src.periods import load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder with filled batch_XX.csv/xlsx files")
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
    for label, alpha in alpha_per_label(long, labels).items():
        print(f"  {label:15} alpha = {alpha:.3f}")


if __name__ == "__main__":
    main()
