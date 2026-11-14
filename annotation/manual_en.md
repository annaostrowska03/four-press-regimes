# Annotation guide: is the headline clickbait?

*Version 1.0 (14.11.2026). NLP project, topic 1: Polish front-page headlines 1918–today.*

## The task
You get a batch of **100 headlines**, in three formats with the same content (`paczka_XXX.xlsx`, `.docx` or `.txt`; return one of them), of Polish newspapers and news websites from 1918-2025. For **every** headline choose **TAK** (yes) or **NIE** (no) in the `clickbait` column; **no justification is needed**; do not leave empty fields. Columns: `id`, `naglowek` (do not edit), `clickbait` (TAK/NIE), `nieczytelne` (1 if the text cannot be judged). It takes about 1-1.5 hours. Newspaper and year are hidden on purpose. Some headlines come from OCR of old scans and may contain typos.

## What counts as clickbait here
**A lure headline raises curiosity or emotion at the expense of information:** instead of saying what happened, it pushes you to read on. We do **not** judge whether the headline is true, whether the topic is serious or sensational (a crime reported plainly is not a device), period spelling (e.g. "Kurjer"), or political content and propaganda as such.

## When to answer TAK: four typical devices
One device is enough for TAK. You do not record which one; the list only helps you decide.

1. **forward-reference.** Points to something it does not name ("to", "ten", "oto", "dlaczego", "jak", a colon or ellipsis announcing more). The information is only in the article. *Yes:* „Oto co zrobił minister po powrocie z Paryża”. *No:* „Minister wrócił z Paryża; rozmowy o kredycie zakończone”.
2. **curiosity gap.** Deliberately withholds the key fact (who, what, how much, the outcome) or stresses mystery or surprise. *Yes:* „Tajemnicza wizyta w Belwederze”. *No:* „Wizyta ambasadora Francji w Belwederze”. Often co-occurs with forward-reference; that is still one TAK.
3. **direct address.** Speaks to the reader: "ty/wy", "Pan/Pani", imperative, a question to the reader. *Yes:* „Sprawdź, czy twoje oszczędności są bezpieczne”. *No:* „Rząd apeluje o udział w wyborach”.
4. **emotional wording.** Strongly evaluative or emotive words beyond what the news needs ("szok", "skandal", "dramat", "niesamowity"), exclamation marks, hyperbole. *Yes:* „Skandal! Radni podnieśli sobie pensje”. *No:* „Radni podnieśli wynagrodzenia o 20%”.

Real examples from our data: TAK „Szok! Emisja »Klanu« w TVP1 zawieszona. To pierwsza taka sytuacja w 25-letniej historii serialu” (fakt.pl, 21.11.2022); NIE „MON podpisuje offset za miliard złotych. Chodzi o śmigłowce Apache” (rp.pl, 5.08.2024). The Polish version (`manual_pl.md`) has more examples.

## Decision rules
1. Judge the headline alone, without looking for the article.
2. One device is enough for TAK; most headlines are NIE, which is fine.
3. If in doubt, decide anyway.
4. If OCR errors make the headline impossible to judge, type 1 in `nieczytelne` and choose NIE; small typos and old spelling ("Kurjer") are not a reason for it.
5. Do not edit the text.
6. Three people label each headline independently; do not consult others.

## Consent and alternative task *(to be confirmed with the instructor)*
Your annotations will be used in the team's project and may be published with the corpus **only anonymously**: no names are collected, a batch has only a number. Participation is voluntary; if you do not agree, you can do an alternative task agreed with the instructor, with no effect on your grade. How consent is recorded (e.g. a short separate form) will be agreed with the instructor. Some 1939–1945 headlines come from occupation press (German propaganda in Polish) and are shown for research purposes only.

Contact: Anna Ostrowska, 01180729@pw.edu.pl
