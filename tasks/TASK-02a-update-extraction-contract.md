## Update GLiNER Integration Requirements

The extraction contract must be directly executable by a downstream GLiNER runner.

Generate the following GLiNER-specific artifacts:

1. `gliner_label_packs.yaml`
   - Contains domain-specific label packs.
   - Labels must be grouped by extraction domain.
   - No label pack should mix unrelated domains.
   - Do not create one global label list.

2. `source_routing.yaml`
   - Maps each source_id + field to:
     - extraction method: deterministic | gliner_ner | gliner_relation | parser_only | excluded
     - label_pack
     - confidence_threshold
     - chunking_strategy
     - output_target

3. `gliner_runtime_config.yaml`
   - Defines:
     - default model name
     - default threshold
     - max chunk length
     - overlap strategy
     - batch size
     - device preference
     - output path

4. `mention_schema.json`
   - Defines the normalized GLiNER output format.
   - Every mention must include:
     - mention_id
     - source_id
     - file_path
     - record_id
     - field
     - text
     - label
     - char_start
     - char_end
     - confidence
     - model_name
     - label_pack
     - extraction_method
     - canonical_entity_id
     - requires_review

5. `gliner_pilot_manifest.jsonl`
   - Contains the selected pilot records for GLiNER extraction.
   - Include only high-value unstructured fields first.
   - Do not include already-structured ID fields.

Rules:
- GLiNER must not be used to rediscover existing primary keys or foreign keys.
- GLiNER is only used for prose, conversations, tickets, support chats, resumes, policy clauses, and issue descriptions.
- Known data-quality risks from source analysis must become validation or exclusion rules.