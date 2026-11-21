# Error analysis of the automatic headlines

From the manual review of 2394 rows. A row with an error is one where the reviewer rejected the automatic text (A) or replaced it. Share of all reviewed rows in brackets.

29 examples below.
| error type | 1918-39 | 1939-45 | 1945-89 | 1989-now |
|---|---|---|---|---|
| not a headline (notice, advert, masthead, article text) | 57 (9%) | 63 (11%) | 51 (10%) | 41 (6%) |
| title needed its subtitle (version B) | 80 (13%) | 22 (4%) | 18 (4%) | 0 (0%) |
| headline cut short; smaller lines below belong to it (C, F) | 31 (5%) | 21 (4%) | 5 (1%) | 0 (0%) |
| only the whole OCR block was right (D) | 6 (1%) | 1 (0%) | 8 (2%) | 0 (0%) |
| kicker line above the title was missing (E) | 0 (0%) | 1 (0%) | 0 (0%) | 0 (0%) |
| headline split into separate OCR blocks (G) | 5 (1%) | 0 (0%) | 0 (0%) | 0 (0%) |
| right boundaries, OCR errors fixed by hand (typed, CER < 0.3) | 71 (11%) | 52 (9%) | 9 (2%) | 9 (1%) |
| typed by hand, boundaries and text wrong (typed, CER >= 0.3) | 76 (12%) | 55 (9%) | 46 (9%) | 13 (2%) |
| link text cut or with labels; article title used (B-D, web) | 0 (0%) | 0 (0%) | 0 (0%) | 85 (13%) |
| **automatic text kept as it is** | 310 (49%) | 380 (64%) | 376 (73%) | 502 (77%) |

## Examples (public-domain periods only)

**not a headline (notice, advert, masthead, article text)**

- 1939-45: „W kilku wierszach”
- 1918-39: „Burza" i w drodze”
- 1939-45: „Pierwszy krok”
- 1939-45: „Znów 18.600 ton zatopiono na wodach greckich”

**title needed its subtitle (version B)**

- 1939-45: „Rok wojny lotnictwa niemieckiego” → „Rok wojny lotnictwa niemieckiego 3.500 nalotów — 5 milionów bomb 6.950 zestrzelonych samolotów”
- 1918-39: „Bijemy na alarm!” → „Bijemy na alarm! Przemysłowcy węglowi przeprowadzają masowe redukcje”
- 1918-39: „Uciekają z raja hitlerowskiego kobiety i mężczyźni, robotnicy i chłopi, oficerowie i żołnierze” → „Na wszystkich granicach pełno uciekinierów Uciekają z raja hitlerowskiego kobiety i mężczyźni, robotnicy i chłopi, oficerowie i żołnierze”
- 1939-45: „Prasa londyńska przeciw” → „Prasa londyńska przeciw „Gazecie Polskiej"”

**headline cut short; smaller lines below belong to it (C, F)**

- 1939-45: „Dla Norwegii” → „Dla Norwegii wojna się skończyła”
- 1918-39: „Wielki pożar” → „Wielki pożar Spowodowany uderzeniem pioruna”
- 1939-45: „Blum uciekł już” → „Blum uciekł już czy dopiero ucieknie?”
- 1939-45: „Rozbity konwój” → „Rozbity konwój przez działa dalekonośne”

**only the whole OCR block was right (D)**

- 1939-45: „"Graf Spee" wysadzony w powietrze” → „„Graf Spee" wysadzony w powietrze na rozkaz Kanclerza”
- 1918-39: „Z powodu fajnego memorjału do rządu rosyjskiego prowokatora” → „Z powodu fajnego memorjału do rządu rosyjskiego prowokatora Smółki.”
- 1918-39: „Strzaskane wagony w straszliwej katastrofie kolejowej pod” → „Strzaskane wagony w straszliwej katastrofie kolejowej pod Powsinem.”
- 1918-39: „0 PEŁNOMOCNICTWACH W KOMISJI KONSTYTUCYJNEJ.” → „TRZECIE CZYTANIE USTAWY O PEŁNOMOCNICTWACH W KOMISJI KONSTYTUCYJNEJ.”

**kicker line above the title was missing (E)**

- 1939-45: „Niemieckiej Kwatery Głównej” → „Komunikat Niemieckiej Kwatery Głównej”

**headline split into separate OCR blocks (G)**

- 1918-39: „Surowa cenzura prasy litewskiej” → „Surowa cenzura prasy litewskiej razi Litwinów amerykańskich”
- 1918-39: „Wielka bitwę” → „Wielka bitwę pomiędzy wojskiem a szajką bandytów”
- 1918-39: „Sprawa Konstytucji” → „Sprawa Konstytucji Ust sen. J. Woźnlcklego”
- 1918-39: „Sąd doraźny” → „Sąd doraźny we Lwowie.”

**right boundaries, OCR errors fixed by hand (typed, CER < 0.3)**

- 1918-39: „SPRAWA SĄDOWA "ROBOTNIKA PRZECIWKO PAST. SAD ROZSTRZYGNIE CZY PASTA MA PRAWO OBDZIERAĆ n KONSUMENTÓW” → „SPRAWA SĄDOWA "ROBOTNIKA PRZECIWKO PAST. SAD ROZSTRZYGNIE CZY PASTA MA PRAWO OBDZIERAĆ KONSUMENTÓW”
- 1939-45: „T 'wyższy order chorwacki dla marsz, Goeringa” → „Najwyższy order chorwacki dla marsz, Goeringa”
- 1939-45: „Niemieckie Dowództwo Naczelne do ludności polskie!” → „Niemieckie Dowództwo Naczelne do ludności polskiej”
- 1939-45: „Not $w. Bartłomieja w Tunisie” → „Noc Św. Bartłomieja w Tunisie”

**typed by hand, boundaries and text wrong (typed, CER >= 0.3)**

- 1918-39: „Sztuczne serce czeka” → „Sztuczne serce czeka Lindbergha”
- 1939-45: „Włosi bombardowali Maltę Walki powietrzne w Afryce północnej” → „Włosi bombardowali Maltę”
- 1939-45: „Podróż uchodźców” → „Podróż uchodźców w nieznane”
- 1918-39: „Rokotnmlo o pakt nieagresji które obecnie toczą się w Rydze” → „Jak przedstawiają się rokowania o pakt nieagresji które obecnie toczą się w Rydze”

