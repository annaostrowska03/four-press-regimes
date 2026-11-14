"""Annotation batches: each group of k batches shares the same headlines.

Batches are handed out in order (1, 2, 3, ...). Newspaper and date are hidden;
the key file maps the ids back.
"""
import math
import random
from dataclasses import dataclass

import pandas as pd


@dataclass
class BatchPlan:
    n_students: int
    per_hour: int
    k: int
    anchor_share: float
    gold_share: float

    @property
    def n_anchor(self) -> int:
        return round(self.per_hour * self.anchor_share)

    @property
    def n_gold(self) -> int:
        return round(self.per_hour * self.gold_share)

    @property
    def regular_per_batch(self) -> int:
        return self.per_hour - self.n_anchor - self.n_gold

    @property
    def n_regular(self) -> int:
        """Distinct regular headlines: one set per group of k batches."""
        return self.n_groups * self.regular_per_batch

    @property
    def n_groups(self) -> int:
        return math.ceil(self.n_students / self.k)

    @property
    def n_required(self) -> int:
        return self.n_anchor + self.n_gold + self.n_regular

    @classmethod
    def from_config(cls, cfg: dict) -> "BatchPlan":
        return cls(cfg["n_students"], cfg["per_hour"], cfg["k"],
                   cfg["anchor_share"], cfg["gold_share"])


def _balanced_sample(df: pd.DataFrame, n: int, rng: random.Random) -> pd.DataFrame:
    """n rows spread as evenly as possible over periods, interleaved by period."""
    groups = {p: g.sample(frac=1, random_state=rng.randrange(2**32)).to_dict("records")
              for p, g in df.groupby("period", sort=True)}
    picked = []
    while len(picked) < n and any(groups.values()):
        for p in sorted(groups):
            if groups[p] and len(picked) < n:
                picked.append(groups[p].pop())
    return pd.DataFrame(picked, columns=df.columns)


def make_batches(headlines: pd.DataFrame, plan: BatchPlan, seed: int = 0):
    """Return (batches, key).

    batches: {batch_no: DataFrame[item_id, headline]} in random order.
    key: one row per used item with item_id, role (anchor/gold/regular), group,
         the source columns and the batches it is in.
    """
    if plan.k > plan.n_students:
        raise ValueError("k cannot exceed the number of annotators")
    if len(headlines) < plan.n_required:
        raise ValueError(f"need {plan.n_required} headlines, have {len(headlines)}")
    rng = random.Random(seed)

    # Fixed, period-interleaved order of the whole pool; batches take a prefix of it,
    # so adding batches does not change the earlier ones.
    pool = _balanced_sample(headlines, len(headlines), rng)
    ids = list(range(1, len(pool) + 1))
    rng.shuffle(ids)
    pool["item_id"] = [f"i{n:05d}" for n in ids]  # opaque: no period or year

    n_shared = plan.n_anchor + plan.n_gold
    chosen = pool.iloc[:plan.n_required].copy()
    chosen["role"] = (["anchor"] * plan.n_anchor + ["gold"] * plan.n_gold
                      + ["regular"] * plan.n_regular)
    group = [None] * n_shared + [i // plan.regular_per_batch for i in range(plan.n_regular)]
    chosen["group"] = group

    everyone = list(range(1, plan.n_students + 1))

    def members(g):
        return [b for b in everyone if (b - 1) // plan.k == g]

    chosen["annotators"] = [everyone if g is None else members(g) for g in group]

    batches = {}
    for b in everyone:
        rows = chosen[chosen["annotators"].map(lambda xs: b in xs)]
        rows = rows.sample(frac=1, random_state=random.Random(f"{seed}-{b}").randrange(2**32))
        batches[b] = rows[["item_id", "text"]].rename(columns={"text": "headline"})             .reset_index(drop=True)
    key = chosen.copy()
    key["annotators"] = key["annotators"].map(lambda xs: " ".join(map(str, xs)))
    return batches, key


SHEET_COLUMNS = {"item_id": "id", "headline": "naglowek"}


def annotation_sheet(batch: pd.DataFrame, labels: list[str], flags: list[str]) -> pd.DataFrame:
    """Batch as the annotator sees it: id, naglowek, then empty label and flag columns."""
    sheet = batch.rename(columns=SHEET_COLUMNS)
    for col in labels + flags:
        sheet[col] = ""
    return sheet
