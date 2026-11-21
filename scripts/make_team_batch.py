"""One annotation batch for the team: the periods the class did not label, plus controls.

Usage: python scripts/make_team_batch.py --class-key ../klucz.csv [--prl 250 --post1989 250 --control 100]
"""
import argparse
import random
from pathlib import Path

import pandas as pd

from src.annotation.batches import annotation_sheet
from src.annotation.documents import write_docx, write_txt
from src.annotation.sheet import write_sheet
from src.periods import ROOT, load_config

PEOPLE = ["ania", "janek", "gabi"]


def sample_period(df: pd.DataFrame, period: str, n: int, seed: int) -> pd.DataFrame:
    part = df[df["period"] == period]
    groups = list(part.groupby("extraction"))
    per = [n // len(groups) + (i < n % len(groups)) for i in range(len(groups))]
    out = [g.sample(min(k, len(g)), random_state=seed) for (_, g), k in zip(groups, per)]
    return pd.concat(out)


def controls(class_key: Path, labels: Path, n: int, seed: int) -> pd.DataFrame:
    key = pd.read_csv(class_key)
    lab = pd.read_csv(labels)
    lab = lab[(lab["nieczytelne"] == 0) & lab["clickbait"].notna()]
    share = lab.groupby("item_id")["clickbait"].agg(n="size", share="mean")
    key = key.merge(share, left_on="id_naglowka", right_index=True)
    key = key[(key["n"] >= 7) & (key["share"] != 0.5)]
    key["majority"] = (key["share"] > 0.5).map({True: "TAK", False: "NIE"})
    per = n // 4
    out = [g.sample(min(per, len(g)), random_state=seed)
           for _, g in key.groupby(["period", "majority"])]
    out = pd.concat(out)
    return out.rename(columns={"id_naglowka": "class_id", "share": "class_tak_share"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--class-key", type=Path, required=True, help="key of the batches sent to the class")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/batches_filled/labels_long.csv")
    ap.add_argument("--prl", type=int, default=250)
    ap.add_argument("--post1989", type=int, default=250)
    ap.add_argument("--control", type=int, default=100)
    ap.add_argument("--seed", type=int, default=22112026)
    ap.add_argument("--out", type=Path, default=ROOT / "data/batches_team")
    args = ap.parse_args()
    cfg = load_config("annotation.yaml")

    head = pd.read_csv(ROOT / "data/processed/headlines.csv")
    new = pd.concat([sample_period(head, "prl", args.prl, args.seed),
                     sample_period(head, "post1989", args.post1989, args.seed)])
    new = new.assign(control=False, class_id="", class_tak_share=float("nan"), corpus_id=new["id"])
    ctrl = controls(args.class_key, args.labels, args.control, args.seed)
    ctrl = ctrl.assign(control=True, corpus_id=ctrl.get("id_korpusu", ""))
    cols = ["text", "period", "newspaper", "date", "source", "license", "extraction",
            "control", "class_id", "class_tak_share", "corpus_id"]
    items = pd.concat([new[cols], ctrl[cols]], ignore_index=True)
    items = items.sample(frac=1, random_state=args.seed).reset_index(drop=True)
    items.insert(0, "item_id", [f"t{i:03d}" for i in range(1, len(items) + 1)])

    args.out.mkdir(parents=True, exist_ok=True)
    items.to_csv(args.out / "klucz_zespol.csv", index=False, encoding="utf-8-sig")
    batch = items[["item_id", "text"]].rename(columns={"text": "headline"})
    for no, person in enumerate(PEOPLE, 1):
        order = batch.sample(frac=1, random_state=random.Random(f"{args.seed}-{person}").randint(0, 10**9))
        order = order.reset_index(drop=True)
        name = f"paczka_zespol_{person}"
        write_sheet(args.out / f"{name}.xlsx", no, annotation_sheet(order, cfg["labels"], cfg["flags"]),
                    cfg["labels"], cfg["flags"])
        write_docx(args.out / f"{name}.docx", no, order)
        write_txt(args.out / f"{name}.txt", no, order)
    print(f"{len(items)} headlines:", items.groupby(["period", "control"]).size().to_dict())
    print("post1989 by source:", items[items["period"] == "post1989"]["extraction"].value_counts().to_dict())
    print("->", args.out)


if __name__ == "__main__":
    main()
