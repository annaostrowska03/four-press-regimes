# Class annotation: results

Files returned: 61; kept: 57 (annotators); dropped: 4 (4 duplicate). A duplicate has exactly the same answers as another file of the same batch.

Labels: 5628; headlines with a label: 1000 of 1000; marked unreadable: 84 labels (1.5%).

Labels per headline: median 7, min 1, max 9.

## Agreement

| period | headlines (>=2 labels) | Krippendorff alpha | Fleiss kappa |
|---|---|---|---|
| all | 897 | 0.290 | 0.303 |
| 1918-39 | 448 | 0.254 | 0.271 |
| 1939-45 | 449 | 0.323 | 0.331 |

## Clickbait rate

| period | headlines | share of TAK labels (95% CI) | headlines with TAK majority (95% CI) |
|---|---|---|---|
| 1918-39 | 448 | 35.3% (32.5%-38.1%) | 29.8% (25.8%-33.9%) |
| 1939-45 | 449 | 28.4% (25.6%-31.4%) | 23.1% (19.3%-26.9%) |

Difference 1918-39 minus 1939-45 (majority share): +6.7% (95% CI +0.9% to +12.4%).

## Annotators

Share of TAK per annotator: median 30%, min 7%, max 82%. Annotators above 60%: b008b.

## OCR quality and surface cues

Text confidence (share of known words x share of normal characters) per period: 1918-39 0.993, 1939-45 0.997. Correlation of confidence with the TAK share: +0.03; with the unreadable share: -0.03.

| cue in the headline | headlines | TAK share with cue | without |
|---|---|---|---|
| question mark | 17 | 75% | 31% |
| ellipsis | 14 | 81% | 31% |
| exclamation mark | 12 | 64% | 31% |

## Exactly three labels per headline

793 headlines with at least 3 labels, 3 random labels kept, 200 runs (mean and 2.5-97.5 percentiles): alpha 0.262 (0.218-0.298), kappa 0.262 (0.217-0.298), 1918-39 0.293 (0.266-0.316), 1939-45 0.233 (0.209-0.251).

## Team round (1945-89, 1989-now, 60 controls)

Members: 3; labels: 2865 of 2880; marked unreadable: 15 (0.5%). Share of TAK per member: m1 24%, m2 17%, m3 15%.

| set | headlines (>=2 labels) | Krippendorff alpha | Fleiss kappa | unreadable |
|---|---|---|---|---|
| 1945-89 | 449 | 0.383 | 0.376 | 0.5% |
| 1989-now | 450 | 0.357 | 0.357 | 0.6% |
| controls (1918-45) | 60 | 0.251 | 0.247 | 0.0% |
| all | 959 | 0.405 | 0.404 | 0.5% |

| period | headlines | share of TAK labels (95% CI) | headlines with TAK majority (95% CI) |
|---|---|---|---|
| 1945-89 | 449 | 7.2% (5.3%-9.1%) | 5.9% (3.9%-8.1%) |
| 1989-now | 450 | 29.7% (26.6%-32.9%) | 27.2% (23.2%-31.6%) |

1989-now by source (majority share): gdelt 36.0% (n=150), rzeczpospolita 10.3% (n=150), wayback 35.3% (n=150).

### Controls: team vs class

60 control headlines (class majority: 30 TAK, 30 NIE). Team majority agrees with the class majority on 53% (Cohen kappa 0.07). Team TAK majority on class-TAK controls: 20%; on class-NIE controls: 13%. Mean share of TAK labels: team 21.7%, class 48.3%.

### Differences between periods (majority share, 95% bootstrap CI)

Class labels for 1918-45, team labels for 1945-now; the controls above show how the two groups differ.

- 1918-39 minus 1945-89: +23.9% (+19.1% to +28.7%)
- 1939-45 minus 1945-89: +17.1% (+12.8% to +21.5%)
- 1989-now minus 1945-89: +21.3% (+16.7% to +25.9%)
- 1989-now minus 1918-39: -2.6% (-8.2% to +3.2%)
- 1989-now print only (Rzeczpospolita) minus 1945-89: +4.4% (-0.6% to +9.7%)

## Examples (all annotators agree)

- 1918-39, TAK: „Dzikie wybryki szowinistów litewskich”; „Nie pamiętam, nie pamiętam, nie pamiętam... Zeznania żony ogrodnika w procesie Gorgonowej”; „Coraz to większa fala oburzenia Nieuczciwy manewr Hoare'a”; „Ofiarna walka trwa dalej”
- 1918-39, NIE: „Strajk giserów zakończony”; „Kontrola ksiąg "Wspólnoty Interesów"”; „Zderzenie tramwaju z samochodem”; „Wybory do Rady Miejskiej w Poznaniu”
- 1939-45, TAK: „"Jeniec" Churchilla”; „Rozpoznane ofiary”; „Zapowiedzi się nie sprawdziły”; „Blum uciekł już czy dopiero ucieknie?”
- 1939-45, NIE: „Łódź podwodna "Orzeł" zaginęła”; „Wybuch zniszczył fabrykę w Belgii 250 zabitych, tysiąc rannych”; „Port w Cherbourgu nadal nieczynny”; „Uchwala tureckiej rady ministrów”
