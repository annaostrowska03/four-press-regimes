import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from make_review_sheet import reasons  # noqa: E402


def test_cut_headlines_are_flagged():
    assert "cut?" in reasons("Walka między obozem rządowym a", 1.0, False)
    assert "cut?" in reasons("Nowe przepi-", 1.0, False)
    assert "cut?" not in reasons("Spotkanie w Kraków", 1.0, False)
    assert reasons("Dalsze aresztowania na Śląsku", 1.0, False) == ""


from PIL import Image  # noqa: E402

from make_review_sheet import alternatives, best_match, crop  # noqa: E402
from src.harvest.alto import Block, Line  # noqa: E402


def _lines():
    body = [Line(9, f"tekst artykułu numer {i}", 10, 0, 300 + 12 * i, 400) for i in range(30)]
    return [Line(1, "Wielki pożar", 40, 0, 100, 300), Line(1, "w stolicy", 40, 0, 145, 250),
            Line(1, "Spłonęły trzy domy", 20, 0, 190, 260)] + body


def test_alternatives_give_longer_versions():
    a = Block("Wielki pożar w stolicy", 40, 0, 100, 300, 85)
    b, c = alternatives(a, a.text, _lines())
    assert b == "Wielki pożar w stolicy Spłonęły trzy domy"
    assert c == ""  # whole block equals B here


def test_best_match_needs_overlap():
    far = Block("x", 1, 1000, 1000, 10, 10)
    assert best_match(Block("a", 1, 0, 0, 10, 10), [far]) == ""


def test_crop_marks_box(tmp_path):
    img = Image.new("RGB", (1000, 1000), "white")
    crop(img, (400, 400, 200, 50), tmp_path / "c.jpg")
    out = Image.open(tmp_path / "c.jpg")
    assert out.width <= 500 and out.height <= 360
    assert out.getpixel((out.width // 2, int(out.height * 0.3)))[1] > 200  # background stays white
