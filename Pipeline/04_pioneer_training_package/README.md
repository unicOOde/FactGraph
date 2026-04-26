# Pioneer Training Package — Inazuma.co Entity Extractor

Built from Stage 03 GLiNER pilot outputs. This package trains a Pioneer.ai model to
extract entity mentions from 17 heterogeneous enterprise data sources.

## Files

| File | Purpose |
|------|---------|
| `pioneer_prompt.md` | Full task description and label pack reference for Pioneer |
| `train.jsonl` | 1968 positive training examples (accepted GLiNER mentions) |
| `eval.jsonl` | 8792 eval examples across 8 domain slices |
| `hard_negatives.jsonl` | 10 forbidden-pattern examples (model must output no mentions) |
| `regression_tests.jsonl` | 5264 high-confidence accepted extractions for regression |
| `ontology.yaml` | Entity type ontology (copy of Stage 02 contract) |
| `source_routing.yaml` | Per-source field dispatch rules (copy of Stage 02 contract) |
| `gliner_label_packs.yaml` | 5 domain label packs with thresholds (copy of Stage 02 contract) |
| `relationship_contract.yaml` | 30 relationship types (copy of Stage 02 contract) |
| `mention_schema.json` | Runtime mention record schema (copy of Stage 02 contract) |
| `validation_rules.yaml` | 25 validation rules including all DQR constraints (copy of Stage 02 contract) |
| `package_report.json` | Counts by source, field, label, and split |

## Eval Domain Slices

| Domain | Examples |
|--------|----------|
| `support_chat_extraction` | 300 |
| `it_ticket_extraction` | 326 |
| `communication_extraction` | 1600 |
| `resume_extraction` | 900 |
| `policy_extraction` | 396 |
| `forbidden_id_hallucination` | 5 |
| `invalid_label_detection` | 1 |
| `regression_suite` | 5264 |

## Sources in Training Set

| source_id | train examples |
|-----------|---------------|
| SRC-003 | 400 |
| SRC-005 | 499 |
| SRC-008 | 300 |
| SRC-013 | 493 |
| SRC-015 | 276 |

## Design Notes

- ID fields (`emp_id`, `customer_id`, `product_id`, etc.) are **never** in training inputs.
- `hard_negatives.jsonl` teaches the model to output zero mentions for forbidden inputs.
- All 13 Stage 01 DQRs are represented in hard negatives or validation rules.
- Confidence routing: review band = `[threshold, threshold + 0.10)`.
