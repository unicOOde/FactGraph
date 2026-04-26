Build the schema-driven extraction contract for GLiNER.

Input:
- 01_source_analysis JSON
- Dataset folder structure

Output:
- ontology.yaml
- source_routing.yaml
- gliner_label_packs.yaml
- relationship_contract.yaml
- provenance_schema.json
- validation_rules.yaml
- pilot_gold_sample_template.jsonl

Rules:
- Do not run full extraction yet.
- Do not use GLiNER on structured ID fields.
- Build canonical entities deterministically from anchor tables.
- Use GLiNER only for long text fields and prose-like document content.
- Every extracted mention must preserve source_id, file_path, record_id, field, char offsets, model name, label pack version, and confidence.
- Known data-quality risks from 01_source_analysis must be encoded as validation or exclusion rules.