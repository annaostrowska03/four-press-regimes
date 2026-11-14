"""Krippendorff's alpha (nominal) for filled annotation sheets."""
from collections import Counter
from itertools import permutations
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from src.annotation.sheet import CONSENT_CELL, SHEET_NAME


def krippendorff_alpha(units: dict) -> float:
    """Nominal alpha. `units` maps item -> list of values from different coders
    (missing values left out). Items with fewer than 2 values are ignored.
    """
    coincidence = Counter()
    for values in units.values():
        m = len(values)
        if m < 2:
            continue
        for a, b in permutations(range(m), 2):
            coincidence[(values[a], values[b])] += 1 / (m - 1)
    n_c = Counter()
    for (a, _), w in coincidence.items():
        n_c[a] += w
    n = sum(n_c.values())
    if n <= 1:
        return float("nan")
    observed = sum(w for (a, b), w in coincidence.items() if a != b)
    expected = (n * n - sum(v * v for v in n_c.values())) / (n - 1)
    if expected == 0:
        return 1.0  # every coder gave the same single value everywhere
    return 1 - observed / expected


def to_binary(value) -> int:
    """Sheet cell -> 0/1: anything ticked (1, x, tak, yes, True) counts as 1."""
    if pd.isna(value):
        return 0
    return int(str(value).strip().casefold() in {"1", "x", "tak", "t", "yes", "y", "true", "1.0"})


def to_label(value):
    """Label cell -> 1 (TAK/1/x/yes), 0 (NIE/0/no) or None (empty: not labelled)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    v = str(value).strip().casefold()
    if v in {"tak", "t", "1", "1.0", "x", "yes", "y", "true"}:
        return 1
    if v in {"nie", "n", "0", "0.0", "no", "false"}:
        return 0
    return None


def read_one(path: Path) -> tuple[pd.DataFrame, object]:
    """(rows, consent) from one returned batch: .xlsx, .docx, .txt or .csv."""
    from src.annotation.documents import read_docx, read_txt

    if path.suffix == ".csv":
        return pd.read_csv(path), None
    if path.suffix == ".docx":
        return read_docx(path)
    if path.suffix == ".txt":
        return read_txt(path)
    df = pd.read_excel(path, sheet_name=SHEET_NAME)
    wb = load_workbook(path, read_only=True)
    consent = wb["Instrukcja"][CONSENT_CELL].value
    wb.close()
    return df, consent


def read_sheets(folder: str | Path, label: str = "clickbait") -> pd.DataFrame:
    """Long table (annotator, item_id, label columns, consent) from returned batches.

    Batches may come back as .xlsx, .docx or .txt. If one batch number was returned in
    several formats, the file with the most filled labels is used.
    """
    best = {}
    for path in sorted([*Path(folder).glob("batch_*.*"), *Path(folder).glob("paczka_*.*")]):
        if path.suffix not in {".csv", ".xlsx", ".docx", ".txt"}:
            continue
        df, consent = read_one(path)
        df = df.rename(columns={"id": "item_id", "naglowek": "headline"})
        annotator = path.stem.split("_", 1)[1]
        filled = df[label].map(to_label).notna().sum() if label in df else 0
        if annotator not in best or filled > best[annotator][0]:
            best[annotator] = (filled, df.assign(annotator=annotator, consent=consent))
    if not best:
        raise FileNotFoundError(f"no filled batches in {folder}")
    return pd.concat([df for _, df in best.values()], ignore_index=True)


def alpha_per_label(long: pd.DataFrame, labels: list[str], skip_flag: str = "nieczytelne") -> dict:
    """Alpha for each label; with several labels also "any" (at least one = 1).

    Labels are explicit TAK/NIE: empty cells are missing, not "no". Rows flagged
    unreadable are skipped.
    """
    df = long.copy()
    if skip_flag in df:
        df = df[df[skip_flag].map(to_binary) == 0]
    for col in labels:
        df[col] = df[col].map(to_label)
    cols = list(labels)
    if len(labels) > 1:
        df["any"] = df[labels].max(axis=1, skipna=True)
        cols.append("any")
    out = {}
    for col in cols:
        known = df[df[col].notna()]
        out[col] = krippendorff_alpha(known.groupby("item_id")[col].apply(list).to_dict())
    return out


def missing_labels(long: pd.DataFrame, labels: list[str]) -> pd.Series:
    """Number of empty label cells per annotator (items they did not decide)."""
    empty = long[labels].map(to_label).isna().any(axis=1)
    return empty.groupby(long["annotator"]).sum()


def fleiss_kappa(units: dict) -> float:
    """Fleiss' kappa for items rated by the same number of raters.

    `units` maps item -> list of labels; only items with the most common number of
    ratings (e.g. 3 when some sheets have empty cells) are used.
    """
    sizes = Counter(len(v) for v in units.values() if len(v) >= 2)
    if not sizes:
        return float("nan")
    n = sizes.most_common(1)[0][0]
    items = [v for v in units.values() if len(v) == n]
    cats = sorted({x for v in items for x in v})
    counts = [[v.count(c) for c in cats] for v in items]
    N = len(counts)
    p_j = [sum(row[j] for row in counts) / (N * n) for j in range(len(cats))]
    P_i = [(sum(c * c for c in row) - n) / (n * (n - 1)) for row in counts]
    P_bar, P_e = sum(P_i) / N, sum(p * p for p in p_j)
    return 1.0 if P_e == 1 else (P_bar - P_e) / (1 - P_e)


def kappa_per_label(long: pd.DataFrame, labels: list[str], skip_flag: str = "nieczytelne") -> dict:
    """Fleiss' kappa for each label, on the same rows as alpha_per_label."""
    df = long.copy()
    if skip_flag in df:
        df = df[df[skip_flag].map(to_binary) == 0]
    out = {}
    for col in labels:
        vals = df[col].map(to_label)
        known = df[vals.notna()].assign(_v=vals[vals.notna()])
        out[col] = fleiss_kappa(known.groupby("item_id")["_v"].apply(list).to_dict())
    return out
