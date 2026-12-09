# J4 — ręczna anotacja ramek nagłówków

Próbka obejmuje do 30 pierwszych stron gazet: po 10 z dwudziestolecia, okupacji i PRL. Współczesny zbiór projektu zawiera nagłówki portali i pozostaje poza tą ewaluacją detekcji na skanach.

## Dane z paczki zespołu

Jeśli masz `paczka_a07_labelstudio.zip`, wypakuj zawartość katalogu `labelstudio/` bezpośrednio do `data/labelstudio/`. A07 zawiera gotową próbkę 30 czystych skanów, listę pustych zadań, konfigurację i CSV z przewidywaniami. Przy pracy na A07 pomiń pobieranie PDF-ów i generowanie zadań, aby zachować próbkę i jej oryginalne przewidywania.

- Z `2_alto_i_obrazy_1918-45.zip` wypakuj katalogi `data/raw/alto/` i `data/raw/images/` do katalogu repozytorium. W paczce jest 140 stron z dwudziestolecia i 95 z okupacji, dla których metadane wskazują pasujący skan i ALTO.
- Z `1_dane_niepubliczne.zip` wypakuj `data/raw/wbc/`. Paczka zawiera warstwę OCR dla 145 wydań, a skrypt pobiera PDF-y i renderuje pierwsze strony do `data/raw/wbc_pages/`.
- Archiwum wizualizacji przedstawia przewidywania detektora. Do ręcznej anotacji użyj czystych skanów. Skany, OCR, zadania i eksporty przechowuj lokalnie.

## Przygotowanie i uruchomienie w Windows

Z katalogu repozytorium, w PowerShell, z Pythonem 3.12:

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install label-studio 'sentry-sdk<3' pandas Pillow requests PyMuPDF PyYAML opencv-python scipy
& $python -m scripts.fetch_wbc_pages --for-detection 10
& $python -m scripts.make_labelstudio_tasks --per-period 10
powershell -ExecutionPolicy Bypass -File .\scripts\start_labelstudio.ps1
```

Jeśli pobranie z WBC się nie powiedzie, generator nadal przygotuje zadania dla dostępnych stron. Wypisze liczbę stron w każdym okresie.

1. Wejdź na `http://127.0.0.1:8080`, załóż konto lokalne i utwórz projekt **J4 — detekcja nagłówków**.
2. W **Settings → Labeling Interface → Code** wklej zawartość `data/labelstudio/label_config.xml` i zapisz.
3. W **Settings → Cloud Storage → Add Source Storage** wybierz **Local Files** i podaj pełną ścieżkę do `data/labelstudio/images`. Zapisz konfigurację. Zadania zaimportujesz z JSON-a, więc pozostaw synchronizację folderu wyłączoną.
4. Zaimportuj `data/labelstudio/tasks_blank.json`. Jeśli zespół nadal ocenia clickbait w ciemno, najpierw użyj `tasks_blank_1_1918-45.json`, a po zakończeniu tej oceny doimportuj `tasks_blank_2_prl.json`. Wybierz jeden z tych dwóch sposobów importu.
5. Narysuj jedną ramkę **Headline** wokół każdego nagłówka artykułu, obejmując wszystkie wiersze tytułu. Pomiń winietę gazety, datę, podpisy, treść artykułów i reklamy. Transkrypcja jest opcjonalna. Zatwierdź każdą przejrzaną stronę, także gdy nie ma na niej żadnego nagłówka. Pomiń strony, których nie zdążysz przejrzeć. [Dokumentacja lokalnego storage Label Studio](https://labelstud.io/guide/storage_local)

## Eksport i wyniki

Wyeksportuj projekt jako **JSON** do `data/labelstudio/export.json`. W katalogu repozytorium uruchom:

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m scripts.labelstudio_to_gt data/labelstudio/export.json --pages-out data/labelstudio/completed_pages.csv
& $python -m scripts.eval_detection data/labelstudio/detections_line.csv --pages data/labelstudio/completed_pages.csv
```

Wyniki znajdziesz w `reports/eval_detection.csv`. Do kolumny **Ours** przepisz P/R dla danego okresu, podaj kryterium dopasowania (domyślnie IoU ≥ 0,5) i liczbę rzeczywiście ukończonych stron z kolumny `pages`. Jeśli w danym okresie nie ukończono żadnej strony, oznacz wynik jako brak pomiaru.
