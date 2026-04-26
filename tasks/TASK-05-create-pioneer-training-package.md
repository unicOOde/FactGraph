# TASK-05 — Create Pioneer Training Package for Custom Company-Memory Extractor

## Role

You are a senior AI engineer preparing a schema-driven extraction model for fine-tuning with Pioneer.ai.

## Goal

Create a clean training package for a customized extraction model. The model must learn to extract entity mentions and relationship candidates from company data according to the extraction contract created in TASK-02 and the GLiNER pilot outputs from TASK-03.

## Inputs

Read:

- Pipeline/02_extraction_contracts/ontology.yaml
- Pipeline/02_extraction_contracts/source_routing.yaml
- Pipeline/02_extraction_contracts/gliner_label_packs.yaml
- Pipeline/02_extraction_contracts/relationship_contract.yaml
- Pipeline/02_extraction_contracts/mention_schema.json
- Pipeline/02_extraction_contracts/validation_rules.yaml
- Pipeline/03_gliner_pilot_extraction/mentions.jsonl
- Pipeline/03_gliner_pilot_extraction/review_queue.jsonl
- Pipeline/03_gliner_pilot_extraction/rejected_mentions.jsonl
- Dataset/

## Outputs

Create:

- Pipeline/04_pioneer_training_package/README.md
- Pipeline/04_pioneer_training_package/pioneer_prompt.md
- Pipeline/04_pioneer_training_package/train.jsonl
- Pipeline/04_pioneer_training_package/eval.jsonl
- Pipeline/04_pioneer_training_package/hard_negatives.jsonl
- Pipeline/04_pioneer_training_package/regression_tests.jsonl
- Pipeline/04_pioneer_training_package/ontology.yaml
- Pipeline/04_pioneer_training_package/source_routing.yaml
- Pipeline/04_pioneer_training_package/gliner_label_packs.yaml
- Pipeline/04_pioneer_training_package/relationship_contract.yaml
- Pipeline/04_pioneer_training_package/mention_schema.json
- Pipeline/04_pioneer_training_package/validation_rules.yaml
- Pipeline/04_pioneer_training_package/package_report.json

## Rules

1. Do not include raw full company files unless needed.
2. Do not include deterministic ID extraction as model training examples.
3. Use accepted mentions as positive examples.
4. Use rejected mentions as negative examples.
5. Use review queue examples as borderline examples.
6. Preserve source_id, file_path, record_id, field, label_pack, and text.
7. Every output must be strict JSON.
8. Every example must obey the mention schema.
9. Include hard negatives for known data-quality risks.
10. Build eval slices by domain:
   - support_chat_extraction
   - it_ticket_extraction
   - communication_extraction
   - resume_extraction
   - policy_extraction
   - forbidden_id_hallucination
   - invalid_label_detection
   - regression_suite

## Training Example Format

Each JSONL row must follow:

{
  "input": {
    "source_id": "...",
    "file_path": "...",
    "record_id": "...",
    "field": "...",
    "label_pack": "...",
    "allowed_labels": [],
    "text": "..."
  },
  "output": {
    "mentions": [],
    "relationship_candidates": [],
    "warnings": []
  }
}

## Acceptance Criteria

The task is complete when:

- train.jsonl exists and contains positive examples
- eval.jsonl exists and contains domain-specific eval slices
- hard_negatives.jsonl contains known forbidden patterns
- regression_tests.jsonl contains previously accepted good extractions
- pioneer_prompt.md contains the complete prompt for Pioneer
- package_report.json summarizes counts by source_id, field, label, and split
- no raw unrelated dataset dumps are included