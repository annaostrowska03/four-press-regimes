"""Review sheet for the selected headlines: one tab per period, suspicious rows first.

Usage: python scripts/make_review_sheet.py
Input: data/processed/headlines.csv, data/interim/reserve.csv
Output: data/interim/review.xlsx (not in git). Fill `keep` (YES/NO) and, if needed,
`corrected_text`; then run scripts/apply_review.py.
"""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.periods import ROOT  # noqa: E402

TABS = {"interwar": "1918-39", "occupation": "1939-45", "prl": "1945-89", "post1989": "1989-now"}
GUIDE = [
    "Review of the selected headlines before the batches are sent out",
    "",
    "Each tab is one period (one reviewer). Suspicious rows are at the top (column reason).",
    "keep = YES: a real, readable headline of an article.",
    "keep = NO: notice, advert, section name, date/price, cut fragment, article text, "
    "unreadable OCR, a private person (crime report, obituary).",
    "corrected_text: only when the headline is fine but has obvious OCR errors or a glued "
    "fragment; type the correct version (the row is then used as YES).",
    "reserve = YES: a reserve row; it replaces rejected ones. Review the reserve too.",
    "Empty keep: the row stays selected automatically, as before.",
    "link: the source (Polona, WBC, archive) to check when in doubt.",
    "Then: python scripts/apply_review.py, python scripts/select_headlines.py, "
    "python scripts/make_batches.py --allow-review",
]
COLUMNS = ["no", "reserve", "reason", "headline", "keep", "corrected_text", "newspaper", "date",
           "link", "cand_file", "cand_row"]
WIDTHS = [6, 8, 22, 80, 9, 50, 22, 11, 45, 22, 9]


def reasons(text: str, conf: float, needs_review: bool) -> str:
    out = []
    letters = [c for c in text if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        out.append("all caps")
    if len(text) < 15:
        out.append("short")
    if len(text) > 140:
        out.append("long")
    if any(k in text for k in ("|", ".pl", "www.")):
        out.append("portal/advert?")
    if conf < 0.95:
        out.append("uncertain OCR")
    if needs_review:
        out.append("surname?")
    return ", ".join(out)


def main():
    head = pd.read_csv(ROOT / "data/processed/headlines.csv")
    head["reserve"] = "NO"
    res_path = ROOT / "data/interim/reserve.csv"
    res = pd.read_csv(res_path) if res_path.exists() else pd.DataFrame()
    if not res.empty:
        res["reserve"] = "YES"
    df = pd.concat([head, res], ignore_index=True)
    df["reason"] = [reasons(str(t), c, bool(n)) for t, c, n in
                    zip(df["text"], df["conf"], df.get("needs_review", False))]

    wb = Workbook()
    g = wb.active
    g.title = "Guide"
    for i, line in enumerate(GUIDE, 1):
        g.cell(row=i, column=1, value=line).alignment = Alignment(wrap_text=True)
    g["A1"].font = Font(bold=True, size=13)
    g.column_dimensions["A"].width = 120

    flag_fill = PatternFill("solid", fgColor="FFF2CC")
    keep_col = COLUMNS.index("keep") + 1
    for period, tab in TABS.items():
        part = df[df["period"] == period].copy()
        part["_flag"] = part["reason"] != ""
        part = part.sort_values(["reserve", "_flag"], ascending=[True, False]).reset_index(drop=True)
        ws = wb.create_sheet(tab)
        ws.append(COLUMNS)
        for i, r in part.iterrows():
            ws.append([i + 1, r["reserve"], r["reason"], r["text"], "", "", r["newspaper"],
                       str(r["date"])[:10], r["source"], r["cand_file"], int(r["cand_row"])])
            if r["reason"]:
                ws.cell(row=i + 2, column=COLUMNS.index("reason") + 1).fill = flag_fill
        for j, w in enumerate(WIDTHS, 1):
            ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = w
        for cell in ws[1]:
            cell.font = Font(bold=True)
        ws.freeze_panes = "E2"
        dv = DataValidation(type="list", formula1='"YES,NO"', allow_blank=True)
        ws.add_data_validation(dv)
        letter = ws.cell(row=1, column=keep_col).column_letter
        dv.add(f"{letter}2:{letter}{len(part) + 1}")
        for row in ws.iter_rows(min_row=2, min_col=keep_col, max_col=keep_col + 1):
            for cell in row:
                cell.protection = Protection(locked=False)
        ws.protection.sheet = True  # only keep and corrected_text are editable
        print(f"{tab}: {len(part)} rows, {int(part['_flag'].sum())} flagged")
    out = ROOT / "data/interim/review.xlsx"
    wb.save(out)
    print("->", out)


if __name__ == "__main__":
    main()
