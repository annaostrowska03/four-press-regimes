"""Convert a Label Studio JSON export of headline boxes to data/gt/headline_boxes.csv.

Usage: python scripts/labelstudio_to_gt.py export.json
Label Studio project: "Object Detection with Bounding Boxes", label "Headline",
optional TextArea "text"; image names must stay <object_id>_p<page>.jpg.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.periods import ROOT  # noqa: E402

NAME = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})_p(\d+)\.jpe?g")


def convert(tasks: list[dict]) -> pd.DataFrame:
    rows = []
    for task in tasks:
        image = next(iter(task.get("data", {}).values()), "")
        m = NAME.search(str(image))
        if not m:
            raise ValueError(f"cannot read object_id/page from image name: {image}")
        oid, page = m.group(1), int(m.group(2))
        annotations = [a for a in task.get("annotations", []) if not a.get("was_cancelled")]
        if not annotations:
            continue
        results = annotations[-1]["result"]  # the latest annotation of the task
        texts = {r["id"]: (r["value"].get("text") or [""])[0]
                 for r in results if r.get("type") == "textarea"}
        n = 0
        for r in results:
            if r.get("type") != "rectanglelabels":
                continue
            v, W, H = r["value"], r["original_width"], r["original_height"]
            n += 1
            rows.append({"box_id": f"{oid}_p{page}_{n}", "object_id": oid, "page": page,
                         "x": round(v["x"] / 100 * W, 1), "y": round(v["y"] / 100 * H, 1),
                         "w": round(v["width"] / 100 * W, 1), "h": round(v["height"] / 100 * H, 1),
                         "text": texts.get(r["id"], "")})
    return pd.DataFrame(rows, columns=["box_id", "object_id", "page", "x", "y", "w", "h", "text"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export", help="Label Studio JSON export")
    ap.add_argument("--out", default=ROOT / "data/gt/headline_boxes.csv")
    args = ap.parse_args()
    with open(args.export, encoding="utf-8") as f:
        df = convert(json.load(f))
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    print(f"{len(df)} boxes on {df.groupby(['object_id', 'page']).ngroups} pages -> {args.out}")


if __name__ == "__main__":
    main()
