import pandas as pd

from src.annotation.agreement import read_sheets
from src.annotation.documents import read_docx, read_txt, write_docx, write_txt

BATCH = pd.DataFrame({"item_id": ["i00001", "i00002", "i00003"],
                      "headline": ["Wojna!", "Nowy rząd | portal", "Co dalej?"]})


def test_docx_round_trip(tmp_path):
    from docx import Document
    path = tmp_path / "paczka_001.docx"
    write_docx(path, 1, BATCH)
    doc = Document(path)
    doc.tables[0].cell(0, 1).text = "TAK"                 # consent
    doc.tables[1].cell(1, 2).text = "TAK"
    doc.tables[1].cell(2, 2).text = "nie"
    doc.tables[1].cell(3, 3).text = "1"
    doc.save(path)
    df, consent = read_docx(path)
    assert consent == "TAK"
    assert list(df.item_id) == ["i00001", "i00002", "i00003"]
    assert list(df.headline) == list(BATCH.headline)
    assert list(df.clickbait) == ["TAK", "nie", None] and list(df.nieczytelne) == [None, None, "1"]


def test_txt_round_trip(tmp_path):
    path = tmp_path / "paczka_002.txt"
    write_txt(path, 2, BATCH)
    lines = path.read_text(encoding="utf-8").split("\n")
    answers = iter(["clickbait: TAK", "clickbait:NIE", "clickbait: "])
    for i, line in enumerate(lines):
        if line.startswith("ZGODA"):
            lines[i] = line + "TAK"
        elif line.startswith("clickbait:"):          # only the answer lines, not the guide
            lines[i] = next(answers)
    path.write_text("\n".join(lines), encoding="utf-8")
    df, consent = read_txt(path)
    assert consent == "TAK"
    assert list(df.headline) == list(BATCH.headline)     # a '|' in a headline is safe
    assert list(df.clickbait) == ["TAK", "NIE", None]


def test_read_sheets_mixed_formats_prefers_filled(tmp_path):
    write_txt(tmp_path / "paczka_001.txt", 1, BATCH)     # empty copy
    path = tmp_path / "paczka_001.docx"
    write_docx(path, 1, BATCH)
    from docx import Document
    doc = Document(path)
    for i in range(1, 4):
        doc.tables[1].cell(i, 2).text = "NIE"
    doc.save(path)
    write_txt(tmp_path / "paczka_002.txt", 2, BATCH)
    long = read_sheets(tmp_path)
    one = long[long.annotator == "001"]
    assert len(one) == 3 and set(one.clickbait) == {"NIE"}
    assert set(long.annotator) == {"001", "002"}
