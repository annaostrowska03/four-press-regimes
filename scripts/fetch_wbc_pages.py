"""Front-page images of the WBC (PRL) issues used in review, for the review sheet only.

Usage: python scripts/fetch_wbc_pages.py
"""
import argparse
import tempfile
from pathlib import Path

import pandas as pd

from src.harvest.wbc import download
from src.periods import ROOT

ZOOM = 1.5


def needed_editions() -> list[str]:
    files = [ROOT / "data/processed/headlines.csv", ROOT / "data/interim/reserve.csv"]
    rows = pd.concat([pd.read_csv(f) for f in files if f.exists()], ignore_index=True)
    rows = rows[rows["cand_file"] == "pdf_candidates.csv"]
    cand = pd.read_csv(ROOT / "data/interim/pdf_candidates.csv")
    return sorted(cand.loc[rows["cand_row"].astype(int), "edition"].astype(str).unique())


def main():
    import fitz  # PyMuPDF

    meta = pd.read_csv(ROOT / "data/raw/wbc_harvest.csv").astype({"edition": str}).set_index("edition")
    out = ROOT / "data/raw/wbc_pages"
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.gettempdir()) / "four_press_regimes_page.pdf"
    todo = [e for e in needed_editions() if not (out / f"{e}.jpg").exists()]
    print(f"{len(todo)} pages to render")
    for i, edition in enumerate(todo, 1):
        try:
            download(meta.loc[edition, "pdf"], tmp)
            with fitz.open(tmp) as doc:
                doc[0].get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM)).save(out / f"{edition}.jpg")
            print(f"{i}/{len(todo)} {edition}")
        except Exception as e:
            print(f"{edition}: {type(e).__name__} {str(e)[:80]}")
        finally:
            if tmp.exists():
                tmp.unlink()


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
