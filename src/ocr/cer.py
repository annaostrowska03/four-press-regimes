"""Character error rate (CER) with a bootstrap confidence interval."""
import random
import unicodedata


def normalize(text: str) -> str:
    """NFC + collapsed whitespace. Case and diacritics are kept."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(reference: str, hypothesis: str) -> float:
    ref, hyp = normalize(reference), normalize(hypothesis)
    return edit_distance(ref, hyp) / max(len(ref), 1)


def wer(reference: str, hypothesis: str) -> float:
    """Word error rate: edit distance over word tokens."""
    ref, hyp = normalize(reference).split(), normalize(hypothesis).split()
    return edit_distance(ref, hyp) / max(len(ref), 1)


def corpus_wer(pairs: list[tuple[str, str]]) -> float:
    edits = sum(edit_distance(normalize(r).split(), normalize(h).split()) for r, h in pairs)
    words = sum(len(normalize(r).split()) for r, _ in pairs)
    return edits / max(words, 1)


def corpus_cer(pairs: list[tuple[str, str]]) -> float:
    """Micro-averaged CER: total edits / total reference characters."""
    edits = sum(edit_distance(normalize(r), normalize(h)) for r, h in pairs)
    chars = sum(len(normalize(r)) for r, _ in pairs)
    return edits / max(chars, 1)


def _counts(pairs, metric: str) -> list[tuple[int, int]]:
    """(edits, reference length) per pair, in characters ("cer") or words ("wer")."""
    if metric == "cer":
        return [(edit_distance(normalize(r), normalize(h)), len(normalize(r))) for r, h in pairs]
    if metric == "wer":
        return [(edit_distance(normalize(r).split(), normalize(h).split()),
                 len(normalize(r).split())) for r, h in pairs]
    raise ValueError(metric)


def bootstrap_ci(pairs: list[tuple[str, str]], n_boot: int = 1000, alpha: float = 0.05,
                 seed: int = 0, metric: str = "cer") -> tuple[float, float, float]:
    """(CER or WER, lower, upper), resampling headlines with replacement.

    Edit distances are computed once per pair; resampling only re-sums them.
    """
    counts = _counts(pairs, metric)
    if not counts:
        return float("nan"), float("nan"), float("nan")

    def rate(sample):
        return sum(e for e, _ in sample) / max(sum(n for _, n in sample), 1)

    rng = random.Random(seed)
    stats = sorted(rate([rng.choice(counts) for _ in counts]) for _ in range(n_boot))
    lo = stats[int(alpha / 2 * n_boot)]
    hi = stats[int((1 - alpha / 2) * n_boot) - 1]
    return rate(counts), lo, hi


if __name__ == "__main__":
    demo = [("Wojna w Europie!", "Wojna w Enropie!"), ("Nowy rząd", "Nowy rzad")]
    print(bootstrap_ci(demo, n_boot=200))
