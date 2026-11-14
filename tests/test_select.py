import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from select_headlines import auto_ok  # noqa: E402


def test_auto_ok_accepts_clean_headlines():
    assert auto_ok("Powers odpowiada przed trybunałem ZSRR", 1.0)
    assert auto_ok("Walka z lichwą mięsną", 1.0)
    assert auto_ok("Rozbity konwój", 1.0)


def test_auto_ok_rejects_noise():
    assert not auto_ok("czat Poznaniu rozpo", 1.0)            # fragment, lower case
    assert not auto_ok("Erwawa tragedia mffiossia", 0.6)      # low confidence
    assert not auto_ok("Robotnik", 1.0)                       # too short / masthead
    assert not auto_ok("GŁOS WIELKOPOLSKI", 1.0)              # masthead
    assert not auto_ok("Dziś 18 stron", 1.0)                  # page furniture
    assert not auto_ok("tłumaczyć obawą przed utratą", 1.0)   # body text
    assert not auto_ok("Zabójstwo Jana Kowalskiego w Radomiu", 1.0)  # private person + crime


def test_auto_ok_rejects_odd_ocr_characters():
    assert not auto_ok("Mjr. Makowski ^ kanałem Panamskim", 1.0)
    assert not auto_ok("Panorama bitwy w Olszynce Grochowskie] sianie", 1.0)
