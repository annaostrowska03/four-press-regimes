"""Precision/recall of headline detection per period.

Usage: python scripts/eval_detection.py data/interim/detections_*.csv [--gt ...]
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.layout.detect import Box  # noqa: E402
from src.layout.evaluate import evaluate_pages  # noqa: E402
from src.periods import ROOT  # noqa: E402


def boxes(df: pd.DataFrame) -> dict:
    out = {}
    for (oid, page), g in df.groupby(["object_id", "page"]):
        out[(oid, int(page))] = [Box(r.x, r.y, r.w, r.h, getattr(r, "score", 1.0))
                                 for r in g.itertuples()]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("predictions", nargs="+")
    ap.add_argument("--gt", default=ROOT / "data/gt/headline_boxes.csv")
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--cover", type=float, default=0.6)
    args = ap.parse_args()

    gold = boxes(pd.read_csv(args.gt))
    period = pd.read_csv(ROOT / "data/raw/harvest.csv").set_index("object_id")["period"]
    rows = []
    for path in args.predictions:
        pred = boxes(pd.read_csv(path))
        name = Path(path).stem.removeprefix("detections_")
        by_period = {}
        for key, g in gold.items():
            by_period.setdefault(period.get(key[0], "unknown"), []).append((pred.get(key, []), g))
        by_period["all"] = [pg for v in list(by_period.values()) for pg in v]
        for per, pages in by_period.items():
            res = evaluate_pages(pages, iou_threshold=args.iou, cover=args.cover)
            row = {"method": name, "period": per, "pages": res["pages"], "n_gold": res["n_gold"]}
            for k, (v, lo, hi) in ((k, v) for k, v in res.items() if isinstance(v, tuple)):
                row[k], row[f"{k}_lo"], row[f"{k}_hi"] = round(v, 3), round(lo, 3), round(hi, 3)
            rows.append(row)
            print(f"{name:18} {per:11} pages={res['pages']:3} "
                  f"IoU P={res['iou_precision'][0]:.2f} R={res['iou_recall'][0]:.2f}  "
                  f"cover P={res['cov_precision'][0]:.2f} R={res['cov_recall'][0]:.2f} "
                  f"[{res['cov_recall'][1]:.2f}, {res['cov_recall'][2]:.2f}]")
    out = ROOT / "data/processed/eval_detection.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
