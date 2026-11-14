# four-press-regimes

Front-page headlines of the Polish press, 1918–today. NLP course project, Warsaw University of Technology 2026/27, topic 1.
Majstrak, Opała, Ostrowska.

Periods: 1918–39, 1939–45, 1945–89, 1989–today (`config/periods.yaml`).

## Setup

```
pip install -r requirements.txt
pytest
```

Collecting headlines (candidates go to `data/interim/*_candidates.csv`):

```
python scripts/harvest_alto.py --per-period 95      # 1918–45: Polona, public domain
python scripts/extract_alto.py
python scripts/harvest_wbc.py --per-period 95       # PRL: Głos Wielkopolski (WBC)
python scripts/harvest_rzeczpospolita.py            # 1993–2002: Rzeczpospolita corpus
python scripts/harvest_web.py                       # ~1998–2017: news home pages (Wayback)
python scripts/harvest_gdelt.py --hours 12          # 2018–today: news home pages (GDELT)
python scripts/select_headlines.py --per-period 500 # -> data/processed/headlines.csv (+ reserve)
```

Manual review of the selected headlines (`keep`):

```
python scripts/make_review_sheet.py                 # -> data/interim/review.xlsx, column keep = YES/NO
python scripts/apply_review.py --sheet review_*.xlsx
python scripts/select_headlines.py                  # rejected rows are replaced from the reserve
```

Figures and the proof-of-concept notebook:

```
python scripts/make_figures.py                      # -> reports/figures/
python scripts/make_poc_notebook.py                 # -> notebooks/poc_demo.ipynb (executed)
```

Headline detection, OCR and spelling normalization (1918–45, public-domain scans):

```
python scripts/harvest_images.py                     # front-page images -> data/raw/images/
python scripts/detect_headlines.py --method alto --level line --viz
python scripts/labelstudio_to_gt.py export.json      # hand-drawn boxes -> data/gt/headline_boxes.csv
python scripts/eval_detection.py data/interim/detections_*.csv
python scripts/run_ocr.py --engines alto easyocr     # OCR of the ground-truth boxes
python scripts/eval_ocr.py data/interim/ocr_*.csv    # CER/WER per period
python scripts/eval_normalization.py                 # needs a text_modern column
```

Annotation batches and agreement:

```
python scripts/make_guide_pdf.py                 # annotation/manual_pl.md -> instrukcja.pdf
python scripts/make_batches.py --allow-review    # 60 batches x 100 (xlsx, docx, txt) -> data/batches/do_rozeslania/
#   (--allow-review: personal data is already filtered by select_headlines.py)
python scripts/agreement.py <folder with filled sheets> --key data/batches/klucz.csv
```

The annotator guide is in Polish (`annotation/manual_pl.md`, PDF `annotation/instrukcja.pdf`) because the annotators are Polish students; `annotation/manual_en.md` is the English version.

## Data

- Polona: the old API (`/api/entities/`, used by pypolona) no longer works; we use `/api/search-service/`.
- After 1939 only headline text is kept, never scans. Scans and ALTO stay local in `data/raw/` (not in git).
- Source checks and known gaps: `config/sources.yaml`.
- The Rzeczpospolita corpus (D. Weiss, (c) Presspublica) may be used for research only and must not be redistributed:
  its titles never go to git (`data/interim/rz_candidates.csv`, `data/processed/headlines.csv`, `data/batches/`).
- Post-1989: gap 1989–92; 1993–2002 are titles from the whole paper (no page numbers); from ~1998 news home pages.
- Texts published in this repository: public-domain headlines (1918–45) only. Later periods are kept as ids, dates and links.
