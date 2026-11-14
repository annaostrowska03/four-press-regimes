"""Review sheet for the selected headlines: one tab per period, suspicious rows first.

Usage: python scripts/make_review_sheet.py [--no-images]
Input: data/processed/headlines.csv, data/interim/reserve.csv; for the crops also the page
images (data/raw/images/ from scripts/harvest_images.py, data/raw/wbc_pages/ from
scripts/fetch_wbc_pages.py).
Output: data/interim/review.xlsx (not in git).

Each scanned row shows a crop of the page around the headline (red box = version A) and
what two other detector settings capture at the same spot (B, C). Pick `choice` = A/B/C/NO
or type `corrected_text`; then run scripts/apply_review.py.
"""
import argparse
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.harvest.alto import (Block, Line, is_boilerplate, line_headline_candidates,  # noqa: E402
                              merge_adjacent, page_size, parse_lines)
from src.periods import ROOT  # noqa: E402

TABS = {"interwar": "1918-39", "occupation": "1939-45", "prl": "1945-89", "post1989": "1989-now"}
GUIDE = [
    "Review of the selected headlines before the batches are sent out",
    "",
    "Each tab is one period (one reviewer). Suspicious rows are at the top (column reason).",
    "image: the page around the headline; the red box is what version A captured.",
    "A: the headline as selected now (tall lines of one OCR block).",
    "B: longer version: also joins smaller subtitle lines and headline pieces directly below.",
    "C: the whole OCR text block around the headline.",
    "Empty B or C: that version is the same as A (or found nothing).",
    "choice = A, B or C: that version is a real, complete, readable headline; use it.",
    "choice = NO: notice, advert, section name, date/price, cut fragment, article text, "
    "unreadable OCR, a private person (crime report, obituary).",
    "corrected_text: when no version is right, type the correct headline from the image "
    "(the row is then used as is).",
    "No image for 1989-now (web pages and the Rzeczpospolita text corpus): check the link.",
    "reserve = YES: a reserve row; it replaces rejected ones. Review the reserve too.",
    "Empty choice: the row stays selected automatically, as before (version A).",
    "Then: python scripts/apply_review.py, python scripts/select_headlines.py, "
    "python scripts/make_batches.py --allow-review",
]
COLUMNS = ["no", "reserve", "reason", "image", "A", "B", "C", "choice", "corrected_text",
           "newspaper", "date", "link", "cand_file", "cand_row"]
WIDTHS = [6, 8, 16, 72, 40, 40, 40, 9, 40, 20, 11, 30, 18, 8]
CROP_W = 500  # px of a crop in the sheet
MAX_CROP_H = 360
WBC_ZOOM = 1.5  # must match scripts/fetch_wbc_pages.py

# A headline ending in a hyphenated word piece or a function word was probably cut.
CUT_END = re.compile(r"([a-ząćęłńóśźż]-|\b(w|we|na|i|z|ze|do|dla|o|że|od|po|przez|pod|nad|za|oraz|a|lub|"
                     r"się|jest|nie|by|aby|który|która|które|jak|co))$", re.IGNORECASE)


def reasons(text: str, conf: float, needs_review: bool) -> str:
    out = []
    if CUT_END.search(text.strip()):
        out.append("cut?")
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


def covered(a: Block, b: Block) -> float:
    """Share of a's area covered by b."""
    ix = max(0.0, min(a.hpos + a.width, b.hpos + b.width) - max(a.hpos, b.hpos))
    iy = max(0.0, min(a.vpos + a.height, b.vpos + b.height) - max(a.vpos, b.vpos))
    return ix * iy / max(a.width * a.height, 1e-9)


def best_match(box: Block, blocks: list[Block], min_cover: float = 0.5) -> str:
    """Text of the smallest block covering at least `min_cover` of `box`, else ''."""
    hits = [b for b in blocks if covered(box, b) >= min_cover]
    return min(hits, key=lambda b: b.width * b.height).text if hits else ""


def ocr_blocks(lines: list[Line], max_chars: int = 300) -> list[Block]:
    """Whole OCR text blocks, rebuilt from their lines (short ones only)."""
    out = []
    for _, g in pd.Series(lines).groupby([ln.block for ln in lines]):
        g = list(g)
        text = ""
        for i, ln in enumerate(g):
            text = text + ln.text if i and g[i - 1].hyphen else " ".join(filter(None, [text, ln.text]))
        if len(text) > max_chars or is_boilerplate(text):
            continue
        x0, y0 = min(ln.hpos for ln in g), min(ln.vpos for ln in g)
        x1 = max(ln.hpos + ln.width for ln in g)
        y1 = max(ln.vpos + ln.height for ln in g)
        out.append(Block(text, 0, x0, y0, x1 - x0, y1 - y0))
    return out


def alternatives(box: Block, a_text: str, lines: list[Line]) -> tuple[str, str]:
    """Versions B (longer line run, pieces below joined) and C (whole block); '' if same as A."""
    longer = merge_adjacent(line_headline_candidates(lines, continue_ratio=1.1))
    b, c = best_match(box, longer), best_match(box, ocr_blocks(lines))
    norm = lambda s: " ".join(s.split())  # noqa: E731
    b = "" if norm(b) == norm(a_text) else b
    c = "" if norm(c) in (norm(a_text), norm(b)) else c
    return b, c


def crop(img: Image.Image, box: tuple, out: Path):
    """Save the page around `box` (x, y, w, h in image px) with the box drawn in red."""
    x, y, w, h = box
    pad_x, pad_y = w * 0.1 + 40, max(h * 1.0, 80)
    x0, y0 = max(0, x - pad_x), max(0, y - pad_y * 0.6)
    x1, y1 = min(img.width, x + w + pad_x), min(img.height, y + h + pad_y * 1.4)
    piece = img.crop((int(x0), int(y0), int(x1), int(y1))).convert("RGB")
    ImageDraw.Draw(piece).rectangle((x - x0, y - y0, x - x0 + w, y - y0 + h),
                                    outline=(220, 30, 30), width=4)
    scale = min(CROP_W / piece.width, MAX_CROP_H / piece.height)
    piece = piece.resize((max(1, int(piece.width * scale)), max(1, int(piece.height * scale))))
    piece.save(out, "JPEG", quality=70)


def alto_rows(rows: pd.DataFrame, tmp: Path) -> dict:
    """For ALTO rows: {key: (crop path or None, B, C)}."""
    cand = pd.read_csv(ROOT / "data/interim/alto_candidates.csv")
    images = pd.read_csv(ROOT / "data/raw/images.csv").set_index(["object_id", "page"])
    rows = rows.assign(_oid=[cand.at[int(r), "object_id"] for r in rows["cand_row"]],
                       _page=[int(cand.at[int(r), "page"]) for r in rows["cand_row"]])
    out = {}
    for (oid, page), g in rows.groupby(["_oid", "_page"]):
        try:
            with zipfile.ZipFile(ROOT / "data/raw/alto" / f"{oid}.zip") as z:
                xml = z.read(f"pages/page{page}.xml")
        except (FileNotFoundError, KeyError):
            continue
        lines = parse_lines(xml)
        img, sx, sy = None, 1.0, 1.0
        if (oid, page) in images.index:
            info = images.loc[(oid, page)]
            img_path = ROOT / "data/raw/images" / info["file"]
            if img_path.exists():
                img = Image.open(img_path)
                aw, ah = page_size(xml)
                sx, sy = img.width / aw, img.height / ah
        for r in g.itertuples():
            x, y, w, h = (float(v) for v in str(cand.at[int(r.cand_row), "bbox"]).split(","))
            box = Block(r.text, 0, x, y, w, h)
            path = None
            if img is not None:
                path = tmp / f"alto_{int(r.cand_row)}.jpg"
                crop(img, (x * sx, y * sy, w * sx, h * sy), path)
            out[r.key] = (path, *alternatives(box, str(cand.at[int(r.cand_row), "text"]), lines))
    return out


def pdf_rows(rows: pd.DataFrame, tmp: Path) -> dict:
    """For WBC rows: {key: (crop path or None, B, C)}. Boxes are re-found by text."""
    cand = pd.read_csv(ROOT / "data/interim/pdf_candidates.csv")
    rows = rows.assign(_ed=[str(cand.at[int(r), "edition"]) for r in rows["cand_row"]])
    out = {}
    for ed, g in rows.groupby("_ed"):
        lines_path, page_path = ROOT / f"data/raw/wbc/{ed}.json", ROOT / f"data/raw/wbc_pages/{ed}.jpg"
        if not lines_path.exists():
            continue
        lines = [Line(**d) for d in json.loads(lines_path.read_text(encoding="utf-8"))]
        found = {b.text: b for b in merge_adjacent(line_headline_candidates(lines))}
        img = Image.open(page_path) if page_path.exists() else None
        for r in g.itertuples():
            text = str(cand.at[int(r.cand_row), "text"])
            box = found.get(text)
            if box is None:
                continue
            path = None
            if img is not None:
                path = tmp / f"pdf_{int(r.cand_row)}.jpg"
                crop(img, (box.hpos * WBC_ZOOM, box.vpos * WBC_ZOOM, box.width * WBC_ZOOM,
                           box.height * WBC_ZOOM), path)
            out[r.key] = (path, *alternatives(box, text, lines))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-images", action="store_true", help="skip crops and alternative versions")
    args = ap.parse_args()

    head = pd.read_csv(ROOT / "data/processed/headlines.csv")
    head["reserve"] = "NO"
    res_path = ROOT / "data/interim/reserve.csv"
    res = pd.read_csv(res_path) if res_path.exists() else pd.DataFrame()
    if not res.empty:
        res["reserve"] = "YES"
    df = pd.concat([head, res], ignore_index=True)
    df["reason"] = [reasons(str(t), c, bool(n)) for t, c, n in
                    zip(df["text"], df["conf"], df.get("needs_review", False))]
    df["key"] = df["cand_file"] + ":" + df["cand_row"].astype(int).astype(str)

    extra = {}
    tmp = Path(tempfile.mkdtemp(prefix="review_crops_"))
    if not args.no_images:
        extra.update(alto_rows(df[df["cand_file"] == "alto_candidates.csv"], tmp))
        extra.update(pdf_rows(df[df["cand_file"] == "pdf_candidates.csv"], tmp))
        print(f"crops: {sum(1 for v in extra.values() if v[0])}, "
              f"rows with B or C: {sum(1 for v in extra.values() if v[1] or v[2])}")

    wb = Workbook()
    g = wb.active
    g.title = "Guide"
    for i, line in enumerate(GUIDE, 1):
        g.cell(row=i, column=1, value=line).alignment = Alignment(wrap_text=True)
    g["A1"].font = Font(bold=True, size=13)
    g.column_dimensions["A"].width = 120

    flag_fill = PatternFill("solid", fgColor="FFF2CC")
    col = {name: i + 1 for i, name in enumerate(COLUMNS)}
    for period, tab in TABS.items():
        part = df[df["period"] == period].copy()
        part["_flag"] = part["reason"] != ""
        part = part.sort_values(["reserve", "_flag"], ascending=[True, False]).reset_index(drop=True)
        ws = wb.create_sheet(tab)
        ws.append(COLUMNS)
        for i, r in part.iterrows():
            row = i + 2
            path, b, c = extra.get(r["key"], (None, "", ""))
            ws.append([i + 1, r["reserve"], r["reason"], "" if path else "(no image)", r["text"], b, c,
                       "", "", r["newspaper"], str(r["date"])[:10], r["source"], r["cand_file"],
                       int(r["cand_row"])])
            for name in ("reason", "A", "B", "C"):
                ws.cell(row=row, column=col[name]).alignment = Alignment(wrap_text=True, vertical="top")
            if r["reason"]:
                ws.cell(row=row, column=col["reason"]).fill = flag_fill
            if path:
                pic = XLImage(str(path))
                ws.add_image(pic, ws.cell(row=row, column=col["image"]).coordinate)
                ws.row_dimensions[row].height = pic.height * 0.75 + 6  # px -> points
            else:
                ws.row_dimensions[row].height = 45
        for j, w in enumerate(WIDTHS, 1):
            ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = w
        for cell in ws[1]:
            cell.font = Font(bold=True)
        ws.freeze_panes = ws.cell(row=2, column=col["image"]).coordinate
        dv = DataValidation(type="list", formula1='"A,B,C,NO"', allow_blank=True)
        ws.add_data_validation(dv)
        letter = ws.cell(row=1, column=col["choice"]).column_letter
        dv.add(f"{letter}2:{letter}{len(part) + 1}")
        for cells in ws.iter_rows(min_row=2, min_col=col["choice"], max_col=col["corrected_text"]):
            for cell in cells:
                cell.protection = Protection(locked=False)
        ws.protection.sheet = True  # only choice and corrected_text are editable
        print(f"{tab}: {len(part)} rows, {int(part['_flag'].sum())} flagged")
    out = ROOT / "data/interim/review.xlsx"
    wb.save(out)
    print("->", out, f"({out.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
