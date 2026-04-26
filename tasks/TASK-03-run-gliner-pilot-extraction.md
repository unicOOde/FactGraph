# TASK-03 — Run GLiNER Pilot Extraction

## Role

You are a senior AI engineer building a schema-driven entity extraction runtime for enterprise company memory.

You are not building a generic NER demo. You are implementing GLiNER as a controlled extraction engine that consumes the extraction contract produced in TASK-02.

## Goal

Implement a pilot GLiNER extraction pipeline that reads:

- `ontology.yaml`
- `source_routing.yaml`
- `gliner_label_packs.yaml`
- `gliner_runtime_config.yaml`
- `mention_schema.json`
- `gliner_pilot_manifest.jsonl`

and produces normalized entity mention outputs with full provenance.

## Important Concept

GLiNER must be used only where the extraction contract says `extraction_method: gliner_ner` or `extraction_method: gliner_relation`.

Do not use GLiNER for deterministic IDs such as:

- emp_id
- customer_id
- product_id
- client_id
- sales_record_id
- email_id
- chat_id
- ticket id

These are parsed deterministically before or after GLiNER.

## Required Dependencies

Add or verify these dependencies:

pip install gliner pydantic pyyaml tqdm pandas

Use the GLiNER Python package and load the configured model via:

from gliner import GLiNER

model = GLiNER.from_pretrained(model_name)

The baseline GLiNER API uses predict_entities(text, labels, threshold=...) for entity extraction.

Recommended Default Model

Use this default unless the config overrides it:

model_name: knowledgator/gliner-multitask-large-v0.5

The model is suitable for broader information extraction tasks, including NER and relation extraction, according to the model card.

Input Files

Expected contract files:

Pipeline/02_extraction_contracts/
├── ontology.yaml
├── source_routing.yaml
├── gliner_label_packs.yaml
├── gliner_runtime_config.yaml
├── mention_schema.json
├── validation_rules.yaml
└── gliner_pilot_manifest.jsonl

Dataset root:

Dataset/
Output Files

Create:

Pipeline/03_gliner_pilot_extraction/
├── mentions.jsonl
├── extraction_run_report.json
├── rejected_mentions.jsonl
├── review_queue.jsonl
└── logs/
    └── gliner_pilot.log
Runtime Behavior

For each record in gliner_pilot_manifest.jsonl:

Load the source record.
Select the configured field.
Apply the configured chunking strategy.
Load the configured label pack.
Run GLiNER.
Normalize each extracted entity into the mention schema.
Preserve provenance.
Validate against validation_rules.yaml.
Write accepted mentions to mentions.jsonl.
Write low-confidence or suspicious mentions to review_queue.jsonl.
Write invalid mentions to rejected_mentions.jsonl.
Output Mention Format

Each accepted mention must follow this structure:

{
  "mention_id": "uuid",
  "pipeline_stage": "03_gliner_pilot_extraction",
  "source_id": "SRC-014",
  "file_path": "Dataset/IT_Service_Management/it_tickets.json",
  "record_id": "ticket:123",
  "field": "Issue",
  "label": "technical issue",
  "text": "VPN connection fails after password reset",
  "normalized_text": "vpn connection fails after password reset",
  "char_start": 42,
  "char_end": 83,
  "confidence": 0.84,
  "extraction_method": "gliner_ner",
  "model_name": "knowledgator/gliner-multitask-large-v0.5",
  "label_pack": "it_ticket_labels:v0.1",
  "canonical_entity_id": null,
  "requires_review": false
}
Confidence Rules

Default thresholds:

default_threshold: 0.50

thresholds:
  support_chat_labels: 0.45
  it_ticket_labels: 0.50
  communication_labels: 0.55
  resume_labels: 0.50
  policy_labels: 0.55

Review rules:

confidence < threshold → reject
threshold <= confidence < threshold + 0.10 → send to review queue
confidence >= threshold + 0.10 → accept
any mention matching known invalid source/field rules → reject
Chunking Rules

Use chunking only for long text fields.

Recommended strategies:

chunking:
  short_text:
    max_chars: 1500
    overlap_chars: 0

  long_text:
    max_chars: 2500
    overlap_chars: 250

  transcript:
    split_on:
      - "\n"
      - "Customer:"
      - "Agent:"
      - "Employee:"
    max_chars: 2500
    overlap_chars: 250

  policy:
    split_on:
      - "\n## "
      - "\n### "
      - "\n"
    max_chars: 2200
    overlap_chars: 200

When merging results from overlapping chunks, deduplicate by:

source_id + record_id + field + label + normalized_text + char_start + char_end
Required Python Structure

Create or update:

src/
├── extraction/
│   ├── __init__.py
│   ├── gliner_runner.py
│   ├── chunking.py
│   ├── mention_schema.py
│   ├── contract_loader.py
│   ├── validation.py
│   └── run_pilot.py
└── utils/
    ├── io.py
    └── logging.py
Minimal Implementation Shape

gliner_runner.py:

from gliner import GLiNER

class GlinerRunner:
    def __init__(self, model_name: str, device: str | None = None):
        self.model_name = model_name
        self.model = GLiNER.from_pretrained(model_name)

    def extract(self, text: str, labels: list[str], threshold: float):
        if not text or not text.strip():
            return []
        return self.model.predict_entities(text, labels, threshold=threshold)

mention_schema.py:

from pydantic import BaseModel
from typing import Optional
from uuid import uuid4

class Mention(BaseModel):
    mention_id: str
    pipeline_stage: str
    source_id: str
    file_path: str
    record_id: str
    field: str
    label: str
    text: str
    normalized_text: str
    char_start: int
    char_end: int
    confidence: float
    extraction_method: str
    model_name: str
    label_pack: str
    canonical_entity_id: Optional[str] = None
    requires_review: bool = False

def new_mention(**kwargs):
    return Mention(mention_id=str(uuid4()), **kwargs)

run_pilot.py:

from pathlib import Path
from extraction.contract_loader import load_contract
from extraction.gliner_runner import GlinerRunner
from extraction.chunking import chunk_text
from extraction.mention_schema import new_mention
from extraction.validation import validate_mention
from utils.io import read_jsonl, write_jsonl

def main():
    contract_dir = Path("Pipeline/02_extraction_contracts")
    output_dir = Path("Pipeline/03_gliner_pilot_extraction")
    output_dir.mkdir(parents=True, exist_ok=True)

    contract = load_contract(contract_dir)
    runner = GlinerRunner(contract.runtime.model_name)

    accepted, review, rejected = [], [], []

    for item in read_jsonl(contract_dir / "gliner_pilot_manifest.jsonl"):
        route = contract.get_route(item["source_id"], item["field"])
        if route["extraction_method"] not in {"gliner_ner", "gliner_relation"}:
            continue

        labels = contract.get_label_pack(route["label_pack"])
        threshold = route.get("confidence_threshold", contract.runtime.default_threshold)
        chunks = chunk_text(item["text"], route.get("chunking_strategy", "long_text"))

        for chunk in chunks:
            entities = runner.extract(chunk["text"], labels, threshold)

            for entity in entities:
                mention = new_mention(
                    pipeline_stage="03_gliner_pilot_extraction",
                    source_id=item["source_id"],
                    file_path=item["file_path"],
                    record_id=item["record_id"],
                    field=item["field"],
                    label=entity["label"],
                    text=entity["text"],
                    normalized_text=entity["text"].strip().lower(),
                    char_start=chunk["offset"] + entity["start"],
                    char_end=chunk["offset"] + entity["end"],
                    confidence=float(entity["score"]),
                    extraction_method=route["extraction_method"],
                    model_name=contract.runtime.model_name,
                    label_pack=route["label_pack"],
                    canonical_entity_id=None,
                    requires_review=False
                )

                status = validate_mention(mention, contract.validation_rules, threshold)

                if status == "accepted":
                    accepted.append(mention.model_dump())
                elif status == "review":
                    mention.requires_review = True
                    review.append(mention.model_dump())
                else:
                    rejected.append(mention.model_dump())

    write_jsonl(output_dir / "mentions.jsonl", accepted)
    write_jsonl(output_dir / "review_queue.jsonl", review)
    write_jsonl(output_dir / "rejected_mentions.jsonl", rejected)

if __name__ == "__main__":
    main()
Acceptance Criteria

The task is complete when:

GLiNER is installed and callable.
The pipeline reads the Task 02 contract files.
The pipeline only runs GLiNER on routed text fields.
Structured IDs are not extracted by GLiNER.
Output mentions contain full provenance.
Low-confidence mentions are separated from accepted mentions.
Known data-quality risks are enforced as validation rules.
mentions.jsonl, review_queue.jsonl, and rejected_mentions.jsonl are created.
The pilot can be rerun without overwriting previous outputs unless explicitly configured.
Non-Goals

Do not:

build the final graph yet
perform entity resolution yet
fine-tune GLiNER yet
run full-dataset extraction yet
use GLiNER for deterministic foreign keys
use an LLM fallback yet
Final Output

After implementation, produce a short report:

{
  "records_processed": 0,
  "chunks_processed": 0,
  "mentions_accepted": 0,
  "mentions_for_review": 0,
  "mentions_rejected": 0,
  "label_pack_stats": {},
  "top_labels": [],
  "known_issues": []
}

---

# 3. Add these config files if Task 02 has not created them yet

## `gliner_runtime_config.yaml`

```yaml
model_name: "knowledgator/gliner-multitask-large-v0.5"
default_threshold: 0.50
device: "auto"
batch_size: 8
max_chars_per_chunk: 2500
overlap_chars: 250

output:
  base_dir: "Pipeline/03_gliner_pilot_extraction"
  mentions: "mentions.jsonl"
  review_queue: "review_queue.jsonl"
  rejected_mentions: "rejected_mentions.jsonl"
  report: "extraction_run_report.json"
source_routing.yaml
routes:
  - source_id: "SRC-007"
    field: "text"
    extraction_method: "gliner_ner"
    label_pack: "support_chat_labels:v0.1"
    confidence_threshold: 0.45
    chunking_strategy: "transcript"

  - source_id: "SRC-014"
    field: "Issue"
    extraction_method: "gliner_ner"
    label_pack: "it_ticket_labels:v0.1"
    confidence_threshold: 0.50
    chunking_strategy: "short_text"

  - source_id: "SRC-014"
    field: "Resolution"
    extraction_method: "gliner_ner"
    label_pack: "it_ticket_labels:v0.1"
    confidence_threshold: 0.50
    chunking_strategy: "short_text"

  - source_id: "SRC-009"
    field: "body"
    extraction_method: "gliner_ner"
    label_pack: "communication_labels:v0.1"
    confidence_threshold: 0.55
    chunking_strategy: "long_text"

  - source_id: "SRC-003"
    field: "text"
    extraction_method: "gliner_ner"
    label_pack: "communication_labels:v0.1"
    confidence_threshold: 0.55
    chunking_strategy: "transcript"

  - source_id: "SRC-012"
    field: "content"
    extraction_method: "gliner_ner"
    label_pack: "resume_labels:v0.1"
    confidence_threshold: 0.50
    chunking_strategy: "long_text"

  - source_id: "SRC-017"
    field: "policy_text"
    extraction_method: "gliner_ner"
    label_pack: "policy_labels:v0.1"
    confidence_threshold: 0.55
    chunking_strategy: "policy"

excluded_fields:
  - source_id: "SRC-009"
    field: "signature"
    reason: "Known sender/signature identity mismatch"

  - source_id: "SRC-011"
    field: "DOJ"
    reason: "Synthetic constant date, not reliable"
gliner_label_packs.yaml
label_packs:
  support_chat_labels:v0.1:
    labels:
      - customer problem
      - product defect
      - product feature
      - order issue
      - delivery issue
      - refund request
      - warranty issue
      - customer sentiment
      - resolution action
      - unresolved issue
      - escalation reason

  it_ticket_labels:v0.1:
    labels:
      - software system
      - hardware asset
      - technical issue
      - error message
      - root cause
      - resolution action
      - access problem
      - performance problem
      - security issue
      - affected service

  communication_labels:v0.1:
    labels:
      - project
      - decision
      - action item
      - deadline
      - risk
      - blocker
      - stakeholder
      - business process
      - system
      - customer
      - product

  resume_labels:v0.1:
    labels:
      - skill
      - job title
      - employer
      - education
      - certification
      - project experience
      - programming language
      - tool
      - domain expertise

  policy_labels:v0.1:
    labels:
      - policy section
      - obligation
      - responsible role
      - regulated data
      - security control
      - exception
      - definition
      - scope statement
      - compliance requirement
      - retention requirement