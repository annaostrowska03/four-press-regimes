import random

import pandas as pd
import pytest

from src.annotation.agreement import alpha_per_label, krippendorff_alpha, to_binary


def test_alpha_perfect_and_random():
    same = {i: [i % 2] * 3 for i in range(50)}
    assert krippendorff_alpha(same) == pytest.approx(1.0)
    rng = random.Random(0)
    noise = {i: [rng.randint(0, 1) for _ in range(3)] for i in range(2000)}
    assert abs(krippendorff_alpha(noise)) < 0.05


def test_alpha_known_value():
    # Two coders, one disagreement in 4 items: n=8 values (three 1s, five 0s),
    # observed off-diagonal = 2, expected = (8^2 - 3^2 - 5^2) / 7 = 30/7.
    units = {1: [1, 1], 2: [0, 0], 3: [1, 0], 4: [0, 0]}
    assert krippendorff_alpha(units) == pytest.approx(1 - 2 / (30 / 7))  # 0.533


def test_alpha_per_label_reads_ticks():
    long = pd.DataFrame({
        "annotator": ["1", "2"] * 3,
        "item_id": ["a", "a", "b", "b", "c", "c"],
        "forward_ref": ["x", "1", None, "", "tak", "1"],
        "nieczytelne": ["", "", "", "", "", ""],
    })
    assert alpha_per_label(long, ["forward_ref"])["forward_ref"] == pytest.approx(1.0)
    assert to_binary("Tak") == 1 and to_binary(float("nan")) == 0


def test_binary_clickbait_empty_is_missing_not_no():
    from src.annotation.agreement import missing_labels, to_label
    assert (to_label("TAK"), to_label("nie"), to_label(None), to_label("")) == (1, 0, None, None)
    long = pd.DataFrame({
        "annotator": ["1", "2", "3"] * 2,
        "item_id": ["a"] * 3 + ["b"] * 3,
        "clickbait": ["TAK", "TAK", None, "NIE", "NIE", "NIE"],
    })
    res = alpha_per_label(long, ["clickbait"])
    assert list(res) == ["clickbait"]               # no "any" for a single label
    assert res["clickbait"] == pytest.approx(1.0)   # the empty cell is not a "NIE"
    assert missing_labels(long, ["clickbait"]).to_dict() == {"1": 0, "2": 0, "3": 1}


def test_fleiss_kappa_known_values():
    from src.annotation.agreement import fleiss_kappa
    assert fleiss_kappa({i: [i % 2] * 3 for i in range(10)}) == pytest.approx(1.0)
    # Fleiss (1971)-style toy: 4 items, 3 raters, mixed agreement
    units = {1: [1, 1, 1], 2: [0, 0, 0], 3: [1, 1, 0], 4: [0, 0, 1]}
    # P_i = 1, 1, 1/3, 1/3 -> P_bar = 2/3; p = 0.5/0.5 -> P_e = 0.5; kappa = 1/3
    assert fleiss_kappa(units) == pytest.approx(1 / 3)
    assert fleiss_kappa({1: [1, 1, 1], 2: [0, 0], 3: [1, 0, 1], 4: [0, 0, 0]}) == pytest.approx(
        fleiss_kappa({1: [1, 1, 1], 3: [1, 0, 1], 4: [0, 0, 0]}))
