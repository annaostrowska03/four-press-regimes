# four-press-regimes

Nagłówki z pierwszych stron polskiej prasy 1918–dziś. Projekt NLP, PW 2026/27, temat 1.
Majstrak, Opała, Ostrowska.

Okresy: 1918–39, 1939–45, 1945–89, 1989–dziś (`config/periods.yaml`).

## Uruchomienie

```
pip install -r requirements.txt
pytest
```

Zbieranie nagłówków (kandydaci trafiają do `data/interim/*_candidates.csv`):

```
python scripts/harvest_alto.py --per-period 95      # 1918–45: Polona, domena publiczna
python scripts/extract_alto.py
python scripts/harvest_wbc.py --per-period 95       # PRL: Głos Wielkopolski (WBC)
python scripts/harvest_rzeczpospolita.py            # 1993–2002: Korpus Rzeczpospolitej
python scripts/harvest_web.py                       # ~1998–2017: strony główne (Wayback)
python scripts/harvest_gdelt.py --hours 12          # 2018–dziś: strony główne (GDELT)
python scripts/select_headlines.py --per-period 500 # -> data/processed/headlines.csv (+ reserve)
```

Ręczny przegląd wybranych nagłówków (`keep`):

```
python scripts/make_review_sheet.py                 # -> data/interim/przeglad.xlsx, kolumna zostaw TAK/NIE
python scripts/apply_review.py --sheet przeglad_*.xlsx
python scripts/select_headlines.py                  # odrzucone zastępuje zapas
```

Wykresy i notatnik PoC:

```
python scripts/make_figures.py                      # -> reports/figures/
python scripts/make_poc_notebook.py                 # -> notebooks/poc_demo.ipynb (uruchomiony)
```

Detekcja nagłówków, OCR i normalizacja (1918–45, skany w domenie publicznej):

```
python scripts/harvest_images.py                     # obrazy pierwszych stron -> data/raw/images/
python scripts/detect_headlines.py --method alto --level line --viz
python scripts/labelstudio_to_gt.py export.json      # ręczne ramki -> data/gt/headline_boxes.csv
python scripts/eval_detection.py data/interim/detections_*.csv
python scripts/run_ocr.py --engines alto easyocr     # OCR ramek wzorcowych
python scripts/eval_ocr.py data/interim/ocr_*.csv    # CER/WER per okres
python scripts/eval_normalization.py                 # potrzebna kolumna text_modern
```

Paczki do anotacji i zgodność:

```
python scripts/make_guide_pdf.py                 # annotation/manual_pl.md -> instrukcja.pdf
python scripts/make_batches.py --allow-review    # 60 paczek x 100 -> data/batches/do_rozeslania/
#   (--allow-review: dane osobowe filtruje już select_headlines.py)
python scripts/agreement.py <folder z wypełnionymi arkuszami>
```

## Dane

- Polona: stare API (`/api/entities/`, pypolona) nie działa, używamy `/api/search-service/`.
- Po 1939 tylko tekst nagłówków, bez skanów. Skany i ALTO zostają lokalnie w `data/raw/` (poza gitem).
- Wyniki sprawdzenia źródeł i braki: `config/sources.yaml`.
- Korpus Rzeczpospolitej (D. Weiss, (c) Presspublica) wolno używać tylko do badań i nie wolno go udostępniać:
  jego tytuły nie trafiają do gita (`data/interim/rz_candidates.csv`, `data/processed/headlines.csv`, `data/batches/`).
- Po 1989: luka 1989–92; 1993–2002 to tytuły z całej gazety (bez numeru strony), od ~1998 strony główne portali.
