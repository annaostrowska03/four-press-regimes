# Codebook (team version)

The annotator guide is `manual_pl.md` (PDF: `instrukcja.pdf`) and `manual_en.md`.
This file records why the scheme looks like this and what is still open. Owner: Gabriela.

## Design
- **Unit:** one headline judged without the article (as in Webis Clickbait 17,
  Potthast et al. 2018): kicker, title and subtitle of one article count as one
  headline. Newspaper and year are hidden from annotators.
- **Label:** clickbait TAK/NIE, no justification. Changed on 13.11 from the four
  device labels of Phase 1 to fit one class session. The devices - forward-reference
  (Blom & Hansen 2015), curiosity gap, direct address, emotional wording
  (Chakraborty et al. 2016; Nickl et al. 2025) - are the decision criteria in the
  guide: one device is enough for TAK. A binary label also agrees better than a
  graded one (Potthast et al.: κ = 0.21 for four grades, 0.36 binarised).
  Consequence for the report: RQ1/H1 are about the clickbait rate per period.
- **Flag:** `nieczytelne` = 1 when OCR errors make the headline impossible to judge;
  such rows are left out of agreement and of the final labels.
- **Empty cells** are missing values, not NIE.
- **Session design:** 60 batches x 100 headlines, 25 per period; batches 1-3, 4-6, ...
  share the same headlines, so every headline gets 3 labels (`config/annotation.yaml`).
  2000 headlines, 500 per period.
- **Agreement:** Krippendorff's α, overall and per period (`scripts/agreement.py`).
- **Final label:** majority of 3 (no ties with k = 3).
- **Not judged:** truth, how serious the topic is, period spelling, propaganda as such.

## Open questions
1. Rhetorical questions without a reader address („Czy Polska przystąpi do paktu?”):
   NIE unless another device applies. Keep?
2. Is an exclamation mark alone enough for TAK? Interwar headlines use "!" often,
   which could inflate the interwar rate. Proposed rule: "!" alone is not enough.
3. Wartime and PRL slogans („Cały naród buduje swoją stolicę!”): count as direct
   address only for 2nd person or an explicit appeal to readers.
4. Section labels and slogans („Z OSTATNIEJ CHWILI”) should be removed in review.

## Pilot
The 3 team members label the same 30 headlines
(`python scripts/make_batches.py --config annotation_pilot.yaml --out data/batches_pilot`),
then `python scripts/agreement.py <folder>`; clarify the guide where we disagree.
