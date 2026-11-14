"""Review sheet for the selected headlines: one tab per period, suspicious rows first.

Usage: python scripts/make_review_sheet.py
Input: data/processed/headlines.csv, data/interim/reserve.csv
Output: data/interim/przeglad.xlsx (not in git). Fill `zostaw` (TAK/NIE) and, if
needed, `poprawiony_tekst`; then run scripts/apply_review.py.
"""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.periods import ROOT  # noqa: E402

TABS = {"interwar": "1918-39", "occupation": "1939-45", "prl": "1945-89", "post1989": "1989-dzis"}
GUIDE = [
    "Przegląd nagłówków przed rozesłaniem paczek",
    "",
    "Każda zakładka to jeden okres (jedna osoba). Na górze są wiersze podejrzane (kolumna powod).",
    "zostaw = TAK: to prawdziwy nagłówek artykułu, czytelny.",
    "zostaw = NIE: ogłoszenie, reklama, nazwa działu, data/cena, urwany fragment, tekst artykułu, "
    "nieczytelny OCR, dane osoby prywatnej (kryminał, nekrolog).",
    "poprawiony_tekst: tylko gdy nagłówek jest dobry, ale ma oczywiste błędy OCR albo doklejony "
    "fragment; wpisz poprawną wersję (wiersz zostanie użyty jako TAK).",
    "rezerwa = TAK: wiersz z zapasu; zastąpi odrzucone. Przejrzyj też zapas.",
    "Puste zostaw = wiersz zostaje wybrany automatycznie jak dotąd.",
    "Link: źródło (Polona, WBC, archiwum) do sprawdzenia w razie wątpliwości.",
    "Potem: python scripts/apply_review.py, python scripts/select_headlines.py, "
    "python scripts/make_batches.py --allow-review",
]


def reasons(text: str, conf: float, needs_review: bool) -> str:
    out = []
    letters = [c for c in text if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        out.append("wielkie litery")
    if len(text) < 15:
        out.append("krótki")
    if len(text) > 140:
        out.append("długi")
    if any(k in text for k in ("|", ".pl", "www.")):
        out.append("portal/reklama?")
    if conf < 0.95:
        out.append("niepewny OCR")
    if needs_review:
        out.append("nazwisko?")
    return ", ".join(out)


def main():
    head = pd.read_csv(ROOT / "data/processed/headlines.csv")
    head["rezerwa"] = "NIE"
    res_path = ROOT / "data/interim/reserve.csv"
    res = pd.read_csv(res_path) if res_path.exists() else pd.DataFrame()
    if not res.empty:
        res["rezerwa"] = "TAK"
    df = pd.concat([head, res], ignore_index=True)
    df["powod"] = [reasons(str(t), c, bool(n)) for t, c, n in
                   zip(df["text"], df["conf"], df.get("needs_review", False))]

    wb = Workbook()
    g = wb.active
    g.title = "Instrukcja"
    for i, line in enumerate(GUIDE, 1):
        g.cell(row=i, column=1, value=line).alignment = Alignment(wrap_text=True)
    g["A1"].font = Font(bold=True, size=13)
    g.column_dimensions["A"].width = 120

    cols = ["nr", "rezerwa", "powod", "naglowek", "zostaw", "poprawiony_tekst", "gazeta", "data",
            "link", "cand_file", "cand_row"]
    widths = [6, 8, 22, 80, 9, 50, 22, 11, 45, 22, 9]
    flag_fill = PatternFill("solid", fgColor="FFF2CC")
    for period, tab in TABS.items():
        part = df[df["period"] == period].copy()
        part["_flag"] = part["powod"] != ""
        part = part.sort_values(["rezerwa", "_flag"], ascending=[True, False]).reset_index(drop=True)
        ws = wb.create_sheet(tab)
        ws.append(cols)
        for i, r in part.iterrows():
            ws.append([i + 1, r["rezerwa"], r["powod"], r["text"], "", "", r["newspaper"],
                       str(r["date"])[:10], r["source"], r["cand_file"], int(r["cand_row"])])
            if r["powod"]:
                ws.cell(row=i + 2, column=3).fill = flag_fill
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = w
        for cell in ws[1]:
            cell.font = Font(bold=True)
        ws.freeze_panes = "E2"
        dv = DataValidation(type="list", formula1='"TAK,NIE"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"E2:E{len(part) + 1}")
        for row in ws.iter_rows(min_row=2, min_col=5, max_col=6):
            for cell in row:
                cell.protection = Protection(locked=False)
        ws.protection.sheet = True  # only zostaw and poprawiony_tekst are editable
        print(f"{tab}: {len(part)} rows, {int(part['_flag'].sum())} flagged")
    out = ROOT / "data/interim/przeglad.xlsx"
    wb.save(out)
    print("->", out)


if __name__ == "__main__":
    main()
