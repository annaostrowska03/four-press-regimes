"""First RQ3 baseline: TF-IDF + logistic regression on the class labels (1918-45), with runtime.

Trains on one period and tests on the other (a first, short temporal transfer), and runs
5-fold cross-validation grouped by issue within 1918-45. A length-only model is the control.

Usage: python scripts/baseline_tfidf.py --labels data/batches_filled/labels_long.csv --key ../klucz.csv
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold

from src.headlines.normalize import normalize_text
from src.periods import ROOT

SEED = 2026


def majority(labels: pd.DataFrame) -> pd.DataFrame:
    """One row per headline with a clear majority (ties and unreadable labels left out)."""
    ok = labels[(labels["nieczytelne"] == 0) & labels["clickbait"].notna()]
    share = ok.groupby("item_id")["clickbait"].mean()
    share = share[share != 0.5]
    return (share > 0.5).astype(int).rename("y").reset_index()


class TfidfModel:
    def __init__(self, c=1.0):
        self.words = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
        self.chars = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2)
        self.clf = LogisticRegression(C=c, class_weight="balanced", max_iter=2000, random_state=SEED)

    def fit(self, text, y):
        self.clf.fit(hstack([self.words.fit_transform(text), self.chars.fit_transform(text)]), y)
        return self

    def predict(self, text):
        return self.clf.predict(hstack([self.words.transform(text), self.chars.transform(text)]))


class LengthModel:
    def __init__(self):
        self.clf = LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED)

    @staticmethod
    def features(text):
        return np.c_[text.str.split().str.len(), text.str.len()]

    def fit(self, text, y):
        self.clf.fit(self.features(text), y)
        return self

    def predict(self, text):
        return self.clf.predict(self.features(text))


def macro_f1(model, train, test) -> float:
    model.fit(train["text"], train["y"])
    return f1_score(test["y"], model.predict(test["text"]), average="macro")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--labels", type=Path, default=ROOT / "data/batches_filled/labels_long.csv")
    ap.add_argument("--key", type=Path, required=True)
    args = ap.parse_args()

    key = pd.read_csv(args.key).rename(columns={"id_naglowka": "item_id"})
    data = majority(pd.read_csv(args.labels)).merge(key[["item_id", "text", "period", "source"]], on="item_id")
    data["text"] = data["text"].astype(str).map(normalize_text)   # modern spelling for the classifier
    print(f"{len(data)} headlines with a majority label:", data.groupby("period")["y"].agg(["size", "mean"]).round(3).to_dict())

    proc = psutil.Process()
    rows = []
    for name, make in (("TF-IDF + LR", TfidfModel), ("length only", LengthModel)):
        for train_p, test_p in (("interwar", "occupation"), ("occupation", "interwar")):
            t0 = time.perf_counter()
            f1 = macro_f1(make(), data[data["period"] == train_p], data[data["period"] == test_p])
            rows.append((name, f"train {train_p}, test {test_p}", f1, time.perf_counter() - t0))
        scores = []
        t0 = time.perf_counter()
        for tr, te in GroupKFold(n_splits=5).split(data, groups=data["source"]):
            scores.append(macro_f1(make(), data.iloc[tr], data.iloc[te]))
        rows.append((name, "5-fold CV by issue, 1918-45", float(np.mean(scores)), time.perf_counter() - t0))
        rows.append((name, "  (std over folds)", float(np.std(scores)), 0.0))
    out = pd.DataFrame(rows, columns=["model", "setting", "macro_f1", "seconds"])
    print(out.round(3).to_string(index=False))
    print(f"peak resident memory: {proc.memory_info().peak_wset / 2**20:.0f} MB"
          if hasattr(proc.memory_info(), "peak_wset") else f"memory: {proc.memory_info().rss / 2**20:.0f} MB")
    path = ROOT / "reports/baseline_tfidf.csv"
    out.to_csv(path, index=False)
    print("->", path)


if __name__ == "__main__":
    main()
