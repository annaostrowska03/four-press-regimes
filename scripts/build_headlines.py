"""Merge reviewed candidates (keep=1) and hand-entered headlines.

Usage: python scripts/build_headlines.py
Output: data/processed/headlines.csv
"""
import datetime as dt
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.headlines.clean import clean  # noqa: E402
from src.headlines.normalize import normalize_text  # noqa: E402
from src.ocr.confidence import text_confidence  # noqa: E402
from src.periods import ROOT, period_of  # noqa: E402

COLUMNS = ["period", "newspaper", "date", "text", "source", "license", "extraction"]


def load_alto(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(path)
    df = df[pd.to_numeric(df["keep"], errors="coerce") == 1]
    return df.assign(extraction="alto")


def load_reviewed(path: Path, extraction: str) -> pd.DataFrame:
    """Candidates reviewed by hand (keep=1) from any harvester."""
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(path)
    df = df[pd.to_numeric(df["keep"], errors="coerce") == 1]
    return df.assign(extraction=extraction)


def load_web(path: Path) -> pd.DataFrame:
    """Reviewed home-page candidates from scripts/harvest_web.py (keep=1)."""
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(path)
    df = df[pd.to_numeric(df["keep"], errors="coerce") == 1]
    return df.assign(extraction="web")


def load_manual(folder: Path) -> pd.DataFrame:
    frames = [pd.read_csv(p) for p in sorted(folder.glob("manual_entry*.csv"))
              if "template" not in p.name]
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.concat(frames, ignore_index=True).rename(columns={"headline": "text"})
    return df.dropna(subset=["text"]).assign(extraction="manual")


def main():
    interim = ROOT / "data/interim"
    df = pd.concat([load_alto(interim / "alto_candidates.csv"),
                    load_reviewed(interim / "pdf_candidates.csv", "pdf"),
                    load_reviewed(interim / "gdelt_candidates.csv", "gdelt"),
                    load_web(interim / "web_candidates.csv"), load_manual(interim)],
                   ignore_index=True).reindex(columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["period"] = df["date"].map(period_of)  # derived from the date, never typed by hand
    df = clean(df.sort_values(["period", "date"]))
    df.insert(0, "id", [f"h{n:05d}" for n in range(1, len(df) + 1)])
    df["text_norm"] = df["text"].map(normalize_text)   # modern spelling, for classifiers
    df["text_conf"] = df["text"].map(text_confidence)

    out = ROOT / "data/processed/headlines.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"{len(df)} headlines -> {out}")
    print(df.groupby(["period", "extraction"]).size().to_string())
    print(f"needs_review: {int(df['needs_review'].sum())} (check by hand, set to False if OK)")


if __name__ == "__main__":
    main()
