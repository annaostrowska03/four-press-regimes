"""Results of the class annotation: cleaning, agreement and clickbait rate per period.

Usage: python scripts/annotation_results.py FOLDER --key klucz.csv
"""
import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src.annotation.agreement import fleiss_kappa, krippendorff_alpha, read_one, to_binary, to_label
from src.periods import ROOT

PERIOD_NAMES = {"interwar": "1918-39", "occupation": "1939-45", "prl": "1945-89", "post1989": "1989-now"}
FILE = re.compile(r"paczka_0*(\d+)", re.IGNORECASE)
N_BOOT = 2000


def load(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(long table of labels, one row per file with what happened to it)."""
    files, kept, seen = [], [], {}
    for path in sorted(folder.iterdir()):
        m = FILE.match(path.name)
        if not m or path.suffix.lower() not in {".xlsx", ".docx", ".txt"}:
            continue
        batch = int(m.group(1))
        try:
            df, consent = read_one(path)
        except Exception as e:  # noqa: BLE001
            files.append({"file": path.name, "batch": batch, "status": f"unreadable: {e}"})
            continue
        df = df.rename(columns={"id": "item_id", "naglowek": "headline"})
        df["clickbait"] = df["clickbait"].map(to_label)
        df["nieczytelne"] = df.get("nieczytelne", pd.Series(index=df.index)).map(to_binary)
        filled = int(df["clickbait"].notna().sum())
        signature = (batch, tuple(df.sort_values("item_id")["clickbait"].fillna(-1)))
        if signature in seen:
            status = f"duplicate of {seen[signature]}"
        elif filled < len(df) / 2:
            status = "less than half filled"
        else:
            status = "kept"
            seen[signature] = path.name
            df["batch"] = batch
            df["english"] = "_en" in path.stem.lower()
            df["consent"] = consent
            kept.append(df[["batch", "item_id", "clickbait", "nieczytelne", "english", "consent"]])
        files.append({"file": path.name, "batch": batch, "status": status, "filled": filled})
    long = pd.concat(kept, keys=range(len(kept)), names=["file_no"]).reset_index(level=0)
    # anonymous ids: batch number and a running letter, no part of the file name
    order = long.groupby("file_no")["batch"].first().sort_values(kind="stable")
    ids = {f: f"b{b:03d}{chr(97 + i)}" for b, g in order.groupby(order) for i, f in enumerate(g.index)}
    long["annotator"] = long.pop("file_no").map(ids)
    return long.reset_index(drop=True), pd.DataFrame(files)


def agreement(df: pd.DataFrame) -> tuple[float, float, int]:
    """alpha, Fleiss kappa, items with at least 2 labels (unreadable labels skipped)."""
    ok = df[(df["nieczytelne"] == 0) & df["clickbait"].notna()]
    units = ok.groupby("item_id")["clickbait"].apply(list).to_dict()
    units = {k: v for k, v in units.items() if len(v) >= 2}
    return krippendorff_alpha(units), fleiss_kappa(units), len(units)


def item_table(df: pd.DataFrame) -> pd.DataFrame:
    ok = df[(df["nieczytelne"] == 0) & df["clickbait"].notna()]
    t = ok.groupby("item_id")["clickbait"].agg(n="size", tak="sum").reset_index()
    t["share"] = t["tak"] / t["n"]
    t["majority"] = (t["share"] > 0.5).astype(float)
    t.loc[t["share"] == 0.5, "majority"] = 0.5  # a tie counts half
    return t


def boot_ci(values: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    idx = rng.integers(0, len(values), size=(N_BOOT, len(values)))
    means = values[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


CUES = {"question mark": r"\?", "ellipsis": r"\.\.\.|…", "exclamation mark": r"!"}


def three_labels(long: pd.DataFrame, rng, runs: int = 200) -> list[str]:
    """The design gave every headline 3 labels; several students took the same batch,
    so most headlines got 7-9. Does the result change if we keep 3 random labels?"""
    ok = long[(long["nieczytelne"] == 0) & long["clickbait"].notna()]
    ok = ok[ok.groupby("item_id")["item_id"].transform("size") >= 3]
    res = []
    for _ in range(runs):
        s = ok.assign(r=rng.random(len(ok))).sort_values("r").groupby("item_id").head(3)
        units = s.groupby("item_id")["clickbait"].apply(list).to_dict()
        maj = s.groupby("item_id").agg(p=("period", "first"), m=("clickbait", "mean"))
        rates = (maj["m"] > 0.5).groupby(maj["p"]).mean()
        res.append({"alpha": krippendorff_alpha(units), "kappa": fleiss_kappa(units), **rates.to_dict()})
    res = pd.DataFrame(res)
    cells = ", ".join(f"{PERIOD_NAMES.get(c, c) if c in PERIOD_NAMES else c} {res[c].mean():.3f} "
                      f"({res[c].quantile(.025):.3f}-{res[c].quantile(.975):.3f})" for c in res.columns)
    return ["## Exactly three labels per headline", "",
            f"{ok['item_id'].nunique()} headlines with at least 3 labels, 3 random labels kept, "
            f"{runs} runs (mean and 2.5-97.5 percentiles): {cells}.", ""]


def robustness(long: pd.DataFrame, key: pd.DataFrame) -> list[str]:
    """Does OCR quality explain the labels? And do surface cues match the guide?"""
    from src.ocr.confidence import text_confidence

    t = item_table(long)
    t = t[t["n"] >= 2].merge(key[["text", "period"]], left_on="item_id", right_index=True)
    t["conf"] = t["text"].map(text_confidence)
    unread = long.groupby("item_id")["nieczytelne"].mean()
    t["unread"] = t["item_id"].map(unread)
    lines = ["## OCR quality and surface cues", "",
             "Text confidence (share of known words x share of normal characters) per period: "
             + ", ".join(f"{PERIOD_NAMES.get(p, p)} {g['conf'].mean():.3f}" for p, g in t.groupby("period"))
             + f". Correlation of confidence with the TAK share: {t['conf'].corr(t['share']):+.2f}; "
             f"with the unreadable share: {t['conf'].corr(t['unread']):+.2f}.", "",
             "| cue in the headline | headlines | TAK share with cue | without |", "|---|---|---|---|"]
    for name, pattern in CUES.items():
        has = t["text"].str.contains(pattern)
        lines.append(f"| {name} | {int(has.sum())} | {t.loc[has, 'share'].mean():.0%} "
                     f"| {t.loc[~has, 'share'].mean():.0%} |")
    return lines + [""]


def load_team(folder: Path, team_key: pd.DataFrame) -> pd.DataFrame:
    """Labels of the team batch: every member labels the same headlines (ids t001...).

    Members get anonymous ids (m1, m2, ...) in file-name order; names never reach the output.
    """
    rows = []
    paths = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".xlsx", ".docx", ".txt"})
    for i, path in enumerate(paths, 1):
        df, _ = read_one(path)
        df = df.rename(columns={"id": "item_id"})
        df["clickbait"] = df["clickbait"].map(to_label)
        df["nieczytelne"] = df.get("nieczytelne", pd.Series(index=df.index)).map(to_binary)
        rows.append(df[["item_id", "clickbait", "nieczytelne"]].assign(annotator=f"m{i}"))
    long = pd.concat(rows, ignore_index=True)
    return long.merge(team_key[["item_id", "period", "control", "class_tak_share", "extraction"]], on="item_id")


def diff_ci(a: np.ndarray, b: np.ndarray, rng) -> tuple[float, float, float]:
    diffs = [a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean()
             for _ in range(N_BOOT)]
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return a.mean() - b.mean(), lo, hi


def team_section(team: pd.DataFrame, rates: dict, rng) -> list[str]:
    """Team round (1945-now plus 60 class controls): agreement, rates, controls, contrasts."""
    lines = ["## Team round (1945-89, 1989-now, 60 controls)", "",
             f"Members: {team['annotator'].nunique()}; labels: {int(team['clickbait'].notna().sum())} "
             f"of {len(team)}; marked unreadable: {int(team['nieczytelne'].sum())} "
             f"({team['nieczytelne'].mean():.1%}). Share of TAK per member: "
             + ", ".join(f"{a} {g['clickbait'].mean():.0%}" for a, g in team.groupby("annotator")) + ".", "",
             "| set | headlines (>=2 labels) | Krippendorff alpha | Fleiss kappa | unreadable |",
             "|---|---|---|---|---|"]
    groups = [("1945-89", team[~team["control"] & (team["period"] == "prl")]),
              ("1989-now", team[~team["control"] & (team["period"] == "post1989")]),
              ("controls (1918-45)", team[team["control"]]),
              ("all", team)]
    for name, g in groups:
        a, k, n = agreement(g)
        lines.append(f"| {name} | {n} | {a:.3f} | {k:.3f} | {g['nieczytelne'].mean():.1%} |")
    lines += ["", "| period | headlines | share of TAK labels (95% CI) | headlines with TAK majority (95% CI) |",
              "|---|---|---|---|"]
    for p in ("prl", "post1989"):
        t = item_table(team[~team["control"] & (team["period"] == p)])
        t = t[t["n"] >= 2]
        share, maj = t["share"].to_numpy(), t["majority"].to_numpy()
        rates[p] = (share, maj)
        lo, hi = boot_ci(share, rng)
        mlo, mhi = boot_ci(maj, rng)
        lines.append(f"| {PERIOD_NAMES[p]} | {len(t)} | {share.mean():.1%} ({lo:.1%}-{hi:.1%}) "
                     f"| {maj.mean():.1%} ({mlo:.1%}-{mhi:.1%}) |")
    lines.append("")

    post = team[~team["control"] & (team["period"] == "post1989")]
    src = item_table(post).merge(post.drop_duplicates("item_id")[["item_id", "extraction"]], on="item_id")
    lines += ["1989-now by source (majority share): " + ", ".join(
        f"{s} {g['majority'].mean():.1%} (n={len(g)})" for s, g in src.groupby("extraction")) + ".", ""]

    ctrl = item_table(team[team["control"]]).merge(
        team.drop_duplicates("item_id")[["item_id", "class_tak_share"]], on="item_id")
    class_maj = (ctrl["class_tak_share"] > 0.5).astype(float)
    team_maj = ctrl["majority"].clip(0, 1).round()
    po = float((team_maj == class_maj).mean())
    pa, pb = team_maj.mean(), class_maj.mean()
    pe = pa * pb + (1 - pa) * (1 - pb)
    lines += ["### Controls: team vs class", "",
              f"{len(ctrl)} control headlines (class majority: {int(class_maj.sum())} TAK, "
              f"{int(len(ctrl) - class_maj.sum())} NIE). Team majority agrees with the class majority on "
              f"{po:.0%} (Cohen kappa {(po - pe) / (1 - pe):.2f}). Team TAK majority on class-TAK controls: "
              f"{team_maj[class_maj == 1].mean():.0%}; on class-NIE controls: {team_maj[class_maj == 0].mean():.0%}. "
              f"Mean share of TAK labels: team {ctrl['share'].mean():.1%}, class {ctrl['class_tak_share'].mean():.1%}.",
              ""]

    lines += ["### Differences between periods (majority share, 95% bootstrap CI)", "",
              "Class labels for 1918-45, team labels for 1945-now; the controls above show how the two "
              "groups differ.", ""]
    for a, b in (("interwar", "prl"), ("occupation", "prl"), ("post1989", "prl"), ("post1989", "interwar")):
        if a in rates and b in rates:
            d, lo, hi = diff_ci(rates[a][1], rates[b][1], rng)
            lines.append(f"- {PERIOD_NAMES[a]} minus {PERIOD_NAMES[b]}: {d:+.1%} ({lo:+.1%} to {hi:+.1%})")
    rz = src[src["extraction"] == "rzeczpospolita"]["majority"].to_numpy()
    if len(rz) and "prl" in rates:
        d, lo, hi = diff_ci(rz, rates["prl"][1], rng)
        lines.append(f"- 1989-now print only (Rzeczpospolita) minus 1945-89: {d:+.1%} ({lo:+.1%} to {hi:+.1%})")
    return lines + [""]


PUBLIC = {"interwar", "occupation"}  # headline text may be released only for 1918-45
COUNTS = ROOT / "data/labels/labels_per_headline.csv"


def counts(labels: pd.DataFrame) -> pd.DataFrame:
    """yes / no / unreadable labels per headline; nothing about who gave them."""
    lab = labels[labels["clickbait"].notna() | (labels["nieczytelne"] == 1)]
    unread = lab["nieczytelne"] == 1
    return pd.DataFrame({"yes": (~unread & (lab["clickbait"] == 1)).groupby(lab["item_id"]).sum(),
                         "no": (~unread & (lab["clickbait"] == 0)).groupby(lab["item_id"]).sum(),
                         "unreadable": unread.groupby(lab["item_id"]).sum()}).astype(int).reset_index()


def export_counts(long, key, team, team_key):
    """Aggregated labels for the repository: enough to recompute the rates and alpha."""
    k = key.reset_index().rename(columns={"id_naglowka": "item_id", "id_korpusu": "id"})
    parts = [counts(long).merge(k[["item_id", "id", "period", "newspaper", "date", "source", "text"]],
                                on="item_id").assign(round="class")]
    if team is not None:
        tk = team_key.rename(columns={"corpus_id": "id"})
        t = counts(team).merge(tk[["item_id", "id", "period", "newspaper", "date", "source", "text", "control"]],
                               on="item_id")
        parts.append(t.assign(round=np.where(t["control"], "team control", "team")).drop(columns="control"))
    out = pd.concat(parts, ignore_index=True)
    out.loc[~out["period"].isin(PUBLIC), "text"] = ""   # no post-1945 text in the repository
    cols = ["id", "round", "period", "newspaper", "date", "source", "text", "yes", "no", "unreadable"]
    COUNTS.parent.mkdir(parents=True, exist_ok=True)
    out[cols].sort_values(["round", "id"]).to_csv(COUNTS, index=False, encoding="utf-8")
    print("->", COUNTS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument("--team", type=Path, help="folder with the team's filled batches")
    ap.add_argument("--team-key", type=Path, default=ROOT / "data/batches_team/klucz_zespol.csv")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    long, files = load(args.folder)
    key = pd.read_csv(args.key).set_index("id_naglowka")
    long["period"] = long["item_id"].map(key["period"])
    out_dir = ROOT / "data/batches_filled"
    out_dir.mkdir(parents=True, exist_ok=True)
    long.to_csv(out_dir / "labels_long.csv", index=False, encoding="utf-8-sig")

    # report reasons only, never file names (some contain students' initials)
    dropped = files.loc[files["status"] != "kept", "status"].str.replace(r" of .*", "", regex=True)
    lines = ["# Class annotation: results", "",
             f"Files returned: {len(files)}; kept: {(files['status'] == 'kept').sum()} "
             f"(annotators); dropped: {len(dropped)} "
             f"({', '.join(f'{n} {s}' for s, n in dropped.value_counts().items()) or 'none'}). "
             "A duplicate has exactly the same answers as another file of the same batch.", "",
             f"Labels: {long['clickbait'].notna().sum()}; headlines with a label: "
             f"{long.loc[long['clickbait'].notna(), 'item_id'].nunique()} of {len(key)}; "
             f"marked unreadable: {int(long['nieczytelne'].sum())} labels "
             f"({long['nieczytelne'].mean():.1%}).", ""]

    per_item = long[long["clickbait"].notna()].groupby("item_id").size()
    lines += [f"Labels per headline: median {per_item.median():.0f}, min {per_item.min()}, "
              f"max {per_item.max()}.", ""]

    lines += ["## Agreement", "",
              "| period | headlines (>=2 labels) | Krippendorff alpha | Fleiss kappa |", "|---|---|---|---|"]
    for name, g in [("all", long), *long.groupby("period")]:
        a, k, n = agreement(g)
        lines.append(f"| {PERIOD_NAMES.get(name, name)} | {n} | {a:.3f} | {k:.3f} |")
    lines.append("")

    lines += ["## Clickbait rate", "",
              "| period | headlines | share of TAK labels (95% CI) | headlines with TAK majority (95% CI) |",
              "|---|---|---|---|"]
    rates = {}
    for name, g in long.groupby("period"):
        t = item_table(g)
        t = t[t["n"] >= 2]
        share, maj = t["share"].to_numpy(), t["majority"].to_numpy()
        rates[name] = (share, maj)
        lo, hi = boot_ci(share, rng)
        mlo, mhi = boot_ci(maj, rng)
        lines.append(f"| {PERIOD_NAMES.get(name, name)} | {len(t)} | {share.mean():.1%} ({lo:.1%}-{hi:.1%}) "
                     f"| {maj.mean():.1%} ({mlo:.1%}-{mhi:.1%}) |")
    lines.append("")
    if {"interwar", "occupation"} <= set(rates):
        a, b = rates["interwar"][1], rates["occupation"][1]
        diffs = [a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean()
                 for _ in range(N_BOOT)]
        lo, hi = np.percentile(diffs, [2.5, 97.5])
        lines += [f"Difference 1918-39 minus 1939-45 (majority share): {a.mean() - b.mean():+.1%} "
                  f"(95% CI {lo:+.1%} to {hi:+.1%}).", ""]

    tak = long[long["clickbait"].notna()].groupby("annotator")["clickbait"].mean()
    lines += ["## Annotators", "",
              f"Share of TAK per annotator: median {tak.median():.0%}, min {tak.min():.0%}, "
              f"max {tak.max():.0%}. Annotators above 60%: "
              f"{', '.join(tak[tak > 0.6].index) or 'none'}.", ""]

    lines += robustness(long, key)
    lines += three_labels(long, rng)

    team = None
    if args.team:
        team = load_team(args.team, pd.read_csv(args.team_key))
        team.to_csv(out_dir / "team_labels_long.csv", index=False, encoding="utf-8-sig")
        lines += team_section(team, rates, rng)
    export_counts(long, key, team, pd.read_csv(args.team_key) if args.team else None)

    examples = item_table(long)
    examples = examples[examples["n"] >= 3].merge(key[["text", "period"]], left_on="item_id",
                                                  right_index=True)
    lines += ["## Examples (all annotators agree)", ""]
    for name, g in examples.groupby("period"):
        for label, sub in (("TAK", g[g["share"] == 1]), ("NIE", g[g["share"] == 0])):
            ex = "; ".join(f"„{t}”" for t in sub.sort_values("n", ascending=False)["text"].head(4))
            lines.append(f"- {PERIOD_NAMES.get(name, name)}, {label}: {ex or '(none)'}")
    lines.append("")

    report = ROOT / "reports/annotation_results.md"
    report.parent.mkdir(exist_ok=True)
    report.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    plot(rates, ROOT / "reports/figures/fig9_clickbait_rate.png", rng)


def plot(rates: dict, path: Path, rng):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = [n for n in PERIOD_NAMES if n in rates]
    means = [rates[n][1].mean() * 100 for n in names]
    cis = [boot_ci(rates[n][1], rng) for n in names]
    err = [[m - lo * 100 for m, (lo, _) in zip(means, cis)], [hi * 100 - m for m, (_, hi) in zip(means, cis)]]
    team = {"prl", "post1989"}  # labelled by the team, the other periods by the class
    colors = ["#eb6834" if n in team else "#2a78d6" for n in names]
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.bar([PERIOD_NAMES[n] for n in names], means, color=colors, width=0.55, yerr=err, capsize=6)
    for i, m in enumerate(means):
        ax.text(i, m / 2, f"{m:.0f}%", ha="center", color="white", fontweight="bold")
    if team & set(names):
        from matplotlib.patches import Patch
        ax.legend(handles=[Patch(color="#2a78d6", label="class (57 students)"),
                           Patch(color="#eb6834", label="team (3 members)")], fontsize=8, frameon=False)
    ax.set_ylabel("headlines judged clickbait (%)")
    ax.set_title("Clickbait rate by period (majority of annotators, 95% CI)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    print("->", path)


if __name__ == "__main__":
    main()
