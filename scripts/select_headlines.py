"""Pick about N headlines per period from all candidate files.

Usage: python scripts/select_headlines.py --per-period 500
keep=1 is always used, keep=0 never; unreviewed rows are used if auto_ok() passes.
Output: data/processed/headlines.csv
"""
import argparse
import random
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.harvest.alto import is_boilerplate  # noqa: E402
from src.harvest.gdelt import SPONSORED  # noqa: E402
from src.headlines.clean import NAME_LIKE, SENSITIVE, clean  # noqa: E402
from src.headlines.normalize import normalize_text  # noqa: E402
from src.ocr.confidence import text_confidence  # noqa: E402
from src.periods import ROOT, period_of  # noqa: E402

MIN_CONF = 0.85
ODD_CHARS = re.compile(r"[\^\[\]{}|\\<>@#~_*]")  # OCR noise in a headline
MASTHEADS = re.compile(r"robotnik|abc|dobry wiecz|kurjer|kurier|głos wielkopolski|"
                       r"nowiny codzienne|ilustrowane pismo", re.IGNORECASE)


def auto_ok(text: str, conf: float) -> bool:
    """True if an unreviewed candidate looks like a clean headline."""
    t = str(text).strip()
    first = next((c for c in t if c.isalpha()), "")
    return (conf >= MIN_CONF and len(t) >= 8 and len(t.split()) >= 2 and len(t) <= 200
            and first.isupper() and not t.endswith("-") and not is_boilerplate(t)
            and not ODD_CHARS.search(t) and not SPONSORED.search(t)
            and not (MASTHEADS.search(t) and len(t.split()) <= 4)
            and not (SENSITIVE.search(t) and NAME_LIKE.search(t)))  # private persons


def load(name: str, group_col: str, extraction: str, period: str | None = None) -> pd.DataFrame:
    path = ROOT / "data/interim" / name
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path, dtype={"keep": str})
    if period:
        df["period"] = period
    df["group"] = df[group_col].astype(str)
    df["extraction"] = extraction
    return df


def pick(df: pd.DataFrame, n: int, rng: random.Random) -> pd.DataFrame:
    """Round robin over issues/pages in random order, most prominent first in each."""
    groups = [g.sort_values("rank").to_dict("records") for _, g in df.groupby("group")]
    rng.shuffle(groups)
    out = []
    while len(out) < n and any(groups):
        for g in groups:
            if g and len(out) < n:
                out.append(g.pop(0))
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-period", type=int, default=500)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    meta = pd.read_csv(ROOT / "data/raw/harvest.csv").set_index("object_id")["period"]
    alto = load("alto_candidates.csv", "object_id", "alto")
    if not alto.empty:
        alto["period"] = alto["object_id"].map(meta)
    parts = [alto, load("pdf_candidates.csv", "edition", "pdf", "prl"),
             load("rz_candidates.csv", "date", "rzeczpospolita", "post1989"),
             load("web_candidates.csv", "page_id", "wayback", "post1989"),
             load("gdelt_candidates.csv", "page_id", "gdelt", "post1989")]
    for p in sorted((ROOT / "data/interim").glob("manual_entry_*.csv")):
        if "template" in p.name:
            continue
        m = pd.read_csv(p).rename(columns={"headline": "text"})
        m["period"] = pd.to_datetime(m["date"]).dt.date.map(period_of)
        m["group"], m["rank"], m["keep"], m["extraction"] = m["date"].astype(str), 0, "1", "manual"
        parts.append(m)
    df = pd.concat([p for p in parts if not p.empty], ignore_index=True)

    df["text"] = df["text"].astype(str).str.strip()
    df["conf"] = df["text"].map(text_confidence)
    keep = pd.to_numeric(df["keep"], errors="coerce")
    auto = pd.Series([auto_ok(t, c) for t, c in zip(df["text"], df["conf"])], index=df.index)
    df["accepted"] = (keep == 1) | (keep.isna() & auto)
    df["reviewed"] = keep.notna()
    usable = clean(df[df["accepted"]].copy())
    print("usable after filters and dedup:")
    print(usable.groupby(["period", "extraction"]).size().to_string())

    chosen = []
    for period, g in usable.groupby("period"):
        sources = sorted(g["extraction"].unique())
        if len(sources) > 1:  # split the quota evenly, give leftovers to larger sources
            quota, left = {}, args.per_period
            for i, s in enumerate(sorted(sources, key=lambda s: (g["extraction"] == s).sum())):
                fair = left // (len(sources) - i)
                quota[s] = min(fair, int((g["extraction"] == s).sum()))
                left -= quota[s]
            sel = pd.concat([pick(g[g["extraction"] == s], quota[s], rng) for s in sources])
        else:
            sel = pick(g, args.per_period, rng)
        chosen.append(sel)
        print(f"{period}: {len(sel)} selected", sel["extraction"].value_counts().to_dict())
    out = pd.concat(chosen, ignore_index=True)
    out["date"] = out["date"].astype(str)
    out.insert(0, "id", [f"h{n:05d}" for n in range(1, len(out) + 1)])
    out["text_norm"] = out["text"].map(normalize_text)
    cols = ["id", "period", "newspaper", "date", "text", "text_norm", "source", "license",
            "extraction", "conf", "reviewed", "needs_review"]
    path = ROOT / "data/processed/headlines.csv"
    out[[c for c in cols if c in out.columns]].to_csv(path, index=False, encoding="utf-8-sig")
    print(f"{len(out)} headlines -> {path}")


if __name__ == "__main__":
    main()
