# TASK-06 — Rebuild Pioneer Training Package from Full-Scale Extraction

## Status
Ready — extraction complete (2026-04-26: 80,513 accepted, 0 review, 0 rejected)

## Goal
After the full-scale extraction run (5,326-record manifest via Pioneer backend) finishes writing
to `Pipeline/03_gliner_pilot_extraction/`, rebuild the Pioneer training package so that
`train.jsonl`, `eval.jsonl`, `hard_negatives.jsonl`, and `regression_tests.jsonl` reflect
the full dataset rather than the 49-record pilot.

## Context
The pilot extraction (49 records) produced 14 train examples — too few for meaningful fine-tuning.
The full-scale manifest covers 5,326 rows across 11 sources. When that run completes,
`mentions.jsonl` will contain hundreds or thousands of accepted mentions, which should produce
a substantially larger training corpus.

The builder is `src/training/build_pioneer_package.py`.
The validator is `scripts/validate_pioneer_package.py`.

## Prerequisites
- `Pipeline/03_gliner_pilot_extraction/mentions.jsonl` has been rewritten by the full-scale run
- `Pipeline/03_gliner_pilot_extraction/extraction_run_report.json` shows `mentions_accepted > 100`

## Acceptance criteria
- `python src/training/build_pioneer_package.py` exits 0
- `python scripts/validate_pioneer_package.py` exits 0
- `Pipeline/04_pioneer_training_package/package_report.json` shows:
  - `train_count` > 100
  - `eval_count` > 200
  - `hard_negatives_count` >= 10
  - `regression_tests_count` > 50
- `train.jsonl` has balanced domain coverage (not dominated by one source)

## Steps

1. ~~Monitor extraction run~~ — complete. Report: `mentions_accepted=80513`, top labels:
   skill (12,512), product_feature (11,823), person (10,673), job_title (2,538).
   Note: `mentions_for_review=0` — Pioneer never sets `requires_review: true`. This does
   not affect the training package (review mentions were used as negative examples only).

2. Rebuild the training package:
   ```bash
   .venv/Scripts/python src/training/build_pioneer_package.py
   ```

3. Validate:
   ```bash
   .venv/Scripts/python scripts/validate_pioneer_package.py
   ```

4. If `train_count` is still low (< 100), investigate:
   - Check if Pioneer returned empty results for most records (network / API issue)
   - Check `extraction_run_report.json` for `mentions_accepted` vs `mentions_for_review`
   - If the run was aborted, rerun `src/extraction/run_pilot.py`

## Notes
- Hard negatives and the forbidden-field test set are constructed, not extracted — they will
  not change much regardless of extraction volume.
- The eval domain slices are sampled from accepted mentions; if a domain has < 2 accepted
  mentions it will have no eval slice. Check `package_report.json` for gaps.
- **`policy_extraction` domain is currently 0** — SRC-017 was not in the manifest when the
  full-scale run executed. TASK-05b adds Docling-based PDF extraction for SRC-017 and merges
  the resulting mentions into `mentions.jsonl`. Re-run step 3 of this task after TASK-05b
  completes to get a non-zero `policy_extraction` eval count.
