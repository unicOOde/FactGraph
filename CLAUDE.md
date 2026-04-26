# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Engineering rules

## 1. Think before coding
Before editing:
- restate the task goal briefly
- state assumptions explicitly
- inspect related files first
- if the repo differs from expectations, adapt minimally and say so

## 2. Simplicity first
- write only what is needed
- avoid extra abstraction
- avoid “future-proofing” unless required by repeated usage
- prefer shorter, clearer code

## 3. Surgical changes
- only change what is required for the current task
- do not refactor unrelated code
- do not “clean up” nearby code unless the task breaks it
- match the existing style unless the task explicitly changes structure

## 4. Goal-driven execution
- define success in observable terms before editing
- prefer tasks with acceptance criteria
- validate with a build when runtime code changes
- report what changed and whether success criteria passed

## What This Repository Is

A multi-stage data pipeline that transforms 17 heterogeneous enterprise data sources (Inazuma.co synthetic dataset) into a knowledge graph. Stages are numbered and sequential. Each stage produces artifacts consumed by the next.

```
Dataset/                          ← 17 raw sources (JSON, CSV, PDF) — never modified
Pipeline/
  01_source_analysis/             ← Stage 01 complete: source_data_analysis.json
  02_extraction_contracts/        ← Stage 02 complete: 10 contract files
  03_gliner_pilot_extraction/     ← Stage 03 complete: 83,505 accepted mentions
  04_pioneer_training_package/    ← Stage 04 complete: Pioneer training package + job running
  05_entity_resolution/           ← Stage 05 complete: 3,625 nodes · 26,996 edges
app/                              ← Frontend app (Vite + React + TypeScript + shadcn/ui)
src/                              ← Python pipeline code (Stage 03+)
scripts/                          ← Standalone scripts (smoke tests, data bridge)
tasks/                            ← Task specs (TASK-09 done; TASK-10 through TASK-20 pending)
gliner.md                         ← GLiNER strategy reference
```

## Pipeline Stage Sequence

**Stage 01** (`Pipeline/01_source_analysis/source_data_analysis.json`) — Profiled all 17 sources. Established entity anchors, global join keys, and 13 data quality risks (DQR-001 through DQR-013). **Complete.**

**Stage 02** (`Pipeline/02_extraction_contracts/`) — Schema-driven extraction contract for GLiNER. **Complete.** All 10 contract files present. `gliner_pilot_manifest.jsonl` scaled from 49-record pilot to **5,326 records** across 11 sources via `scripts/build_full_manifest.py`. See files below.

**Stage 03** (`Pipeline/03_gliner_pilot_extraction/`) — Full-scale entity extraction. **Complete.** Pilot: 49 records → 235 accepted, 52 review. Full manifest (5,326 rows via Pioneer backend): **83,505 accepted mentions**, 18 labels. Outputs: `mentions.jsonl`, `review_queue.jsonl`, `rejected_mentions.jsonl`, `extraction_run_report.json`. Backend controlled by `EXTRACTION_BACKEND` env var (`local` | `pioneer`).

**Stage 04** (`Pipeline/04_pioneer_training_package/`) — Pioneer.ai fine-tuning package from full-scale Stage 03 output. **Complete.** Dataset `inazuma-ner-v1` uploaded to Pioneer (1,978 records, 18 labels, 80/20 split, `dataset_id: f7ddb364`). Training job `dbdc3f65` running on Modal L4. Generator: `src/training/build_pioneer_package.py`. Training pipeline: `scripts/pioneer_training_pipeline.py`.

**Stage 05** (`Pipeline/05_entity_resolution/`) — Entity resolution and full graph export. **Complete.** 3,625 nodes · 26,996 edges. Fuzzy match thresholds: person ≥ 0.85, product ≥ 0.80, org ≥ 0.80. Generator: `src/resolution/build_graph.py`.

## Installation (Stage 03+)

```bash
pip install gliner pydantic pyyaml tqdm pandas requests python-dotenv
```

GLiNER model: `knowledgator/gliner-multitask-large-v0.5`

Backend selection — set in `.env` (copied from `.env.example`):
```
EXTRACTION_BACKEND=local     # or "pioneer" to use Pioneer.ai inference endpoint
PIONEER_ENDPOINT=https://api.pioneer.ai/inference
PIONEER_API_KEY=your-key
```
`EXTRACTION_BACKEND` overrides the `backend:` key in `gliner_runtime_config.yaml`.

Smoke tests:
```bash
python scripts/smoke_test_gliner.py    # local GLiNER
python scripts/smoke_test_pioneer.py   # Pioneer.ai endpoint
```

## Stage 03 Python Structure

```
src/
  extraction/
    run_pilot.py          ← main entry point: reads manifest, runs extraction, writes output
    gliner_runner.py      ← GlinerRunner wrapping GLiNER.from_pretrained()
    pioneer_runner.py     ← PioneerRunner (Pioneer.ai API) + create_runner() factory
    chunking.py           ← SW512-50 / MH-SW512-50 / RS / FB512 strategies
    mention_schema.py     ← Pydantic Mention model matching provenance_schema.json
    contract_loader.py    ← Loads all 02_extraction_contracts/ YAML files
    validation.py         ← Enforces validation_rules.yaml on each mention
  utils/
    io.py                 ← JSONL read/write helpers
    logging.py
scripts/
  build_full_manifest.py       ← builds 5,326-row manifest from all 11 GLiNER sources
  build_policy_manifest.py     ← builds manifest for SRC-017 policy PDFs
  merge_policy_mentions.py     ← merges policy mentions into main extraction output
  pioneer_training_pipeline.py ← upload dataset → start training job → poll → download model
  smoke_test_gliner.py         ← local GLiNER connectivity test
  smoke_test_pioneer.py        ← Pioneer.ai endpoint connectivity test
  validate_pioneer_package.py  ← validates Stage 04 output completeness
```

`create_runner(runtime_config)` in `pioneer_runner.py` reads `EXTRACTION_BACKEND` and returns either `GlinerRunner` or `PioneerRunner`. Both expose the same `extract(text, labels, threshold)` interface so `run_pilot.py` needs no branching.

Pioneer API: `POST PIONEER_ENDPOINT`, header `X-API-Key`, body `{model_id, text, schema: {entities: [...]}}`, response `{result: {entities: {label: [span_text, ...]}}}`. Position offsets located via `str.find()`.

Run extraction:
```bash
python src/extraction/run_pilot.py
```

Rebuild manifest (scales from 49-record pilot to full dataset):
```bash
python scripts/build_full_manifest.py
```

Outputs to `Pipeline/03_gliner_pilot_extraction/`: `mentions.jsonl`, `review_queue.jsonl`, `rejected_mentions.jsonl`, `extraction_run_report.json`.

## Stage 04 Python Structure

```
src/
  training/
    build_pioneer_package.py  ← reads Stage 03 outputs + Stage 02 contracts, writes training package
```

Run the package builder:
```bash
python src/training/build_pioneer_package.py
```

Outputs to `Pipeline/04_pioneer_training_package/`: `train.jsonl`, `eval.jsonl`, `hard_negatives.jsonl`, `regression_tests.jsonl`, `pioneer_prompt.md`, `package_report.json`, `README.md`, and copies of all 6 Stage 02 contract files.

Validate the package:
```bash
python scripts/validate_pioneer_package.py
```

## Stage 05 Python Structure

```
src/
  resolution/
    build_graph.py  ← resolves mentions to canonical nodes, extracts FK edges, writes graph export
```

Run the graph builder:
```bash
python src/resolution/build_graph.py
```

Outputs to `Pipeline/05_entity_resolution/`: `nodes.jsonl`, `edges.jsonl`, `resolved_mentions.jsonl`, `unresolved_mentions.jsonl`, `resolution_report.json`.

- **3,625 nodes**: Employee (1260), Product (1351), Customer (89), Client (400), Vendor (400), + 125 unresolved stubs
- **26,996 edges**: PURCHASED_PRODUCT (13,496), SENT_EMAIL (11,928), REPORTS_TO (1,208), RAISED_TICKET/ASSIGNED_TICKET (163 each), MENTIONED_IN (38)
- Fuzzy match thresholds: person ≥ 0.85, product ≥ 0.80, organization ≥ 0.80 (from ontology.yaml)
- 72 attribute mentions (date, skill, etc.) pass through with `canonical_entity_id: null`

## Frontend App (`app/`)

Vite 5 + React 18 + TypeScript + Tailwind CSS + shadcn/ui. All 10 screens already implemented. TASK-09 complete.

```
app/
  src/
    pages/
      memory/       ← entity file viewer (MemoryPage + file tree)
      sources/      ← data source list
      build/        ← pipeline build steps progress
      conflicts/    ← conflict list and resolution
      graph/        ← SVG entity graph (circle-layout auto-pos)
      api-context/  ← AI context bundle viewer
      updates/      ← source update diff view
      changelog/    ← memory change log
      review/       ← human review queue
      settings/     ← reset edits, preferences
    lib/
      api/
        types.ts      ← all response type definitions (single source of truth)
        endpoints.ts  ← typed routes to app/public/api/*.json
        client.ts     ← fetch wrapper (reads VITE_API_BASE)
  public/
    api/            ← static JSON files read by the app (written by build_app_snapshot.py)
```

**Running the frontend:**
```bash
cd app
npm install
npm run dev       # dev server at http://localhost:5173
npm run build     # production build to app/dist/
npm test          # Vitest smoke tests
```

**Data bridge — TASK-10 (pending):**  
`scripts/build_app_snapshot.py` writes 10 JSON files to `app/public/api/` that match the shapes in `types.ts`. Run this before `npm run dev` to populate real Inazuma data. Key outputs: `entity-{id}.json` per entity, `graph.json` (top-60 subgraph), `conflicts.json`, `provenance.json`, `files.json` (virtual tree), `snapshot.json` (builtAt timestamp).

**Generalization proof — TASK-20 (pending):**  
`python scripts/build_app_snapshot.py --include-contacts` ingests `scripts/contacts_fixture.json` as a novel source type. No frontend changes required.

**Entity routing:**  
`api.entity(id)` → `GET /api/entity-{id}.json`. The hero entity for demos is `emp_9001` (Sophia Brown).

## Key Architecture Decisions

### GLiNER Is Never Used on Structured ID Fields

Structured FK fields (`emp_id`, `customer_id`, `product_id`, `client_id`, `chat_id`, `email_id`, `sales_record_id`, `ticket_id`) are resolved by `structured_read` only. `validation_rules.yaml` VAL-022 enforces this. Any mention produced by GLiNER on these fields must be rejected.

### Canonical Anchors Are Built Before GLiNER Runs

The three anchor entity tables must be loaded as trusted nodes before any extraction:
- `Employee` ← `SRC-011` (employees.json), key: `emp_id` format `emp_XXXX`
- `Customer` ← `SRC-004` (customers.json), key: `customer_id` format `[A-Z]{5}`
- `Product` ← `SRC-005` (products.json), key: `product_id` format ASIN `[A-Z0-9]{10}`

All deterministic edges (e.g. `REPORTS_TO`, `PURCHASED_PRODUCT`, `RAISED_TICKET`) are written from FK fields before any GLiNER pass.

### GLiNER Targets: Prose Fields Only

From `source_routing.yaml`, the 11 sources with GLiNER-eligible fields in the current manifest (SRC-017 PDF expansion excluded — no PDF library available):

| Source | Field | Label Pack |
|--------|-------|------------|
| SRC-003 | text (conversations) | core_enterprise |
| SRC-005 | about_product | crm_support |
| SRC-007 | text (support chats) | crm_support |
| SRC-008 | review_title, review_content | crm_support |
| SRC-009 | subject, body (emails) | core_enterprise |
| SRC-010 | Title, Post | core_enterprise |
| SRC-011 | description | hr_resume |
| SRC-012 | content (resumes) | hr_resume |
| SRC-013 | Title, Body (SO posts) | technical_it |
| SRC-014 | Issue, Resolution (IT tickets) | technical_it |
| SRC-015 | code_comments, issues.description | technical_it |
| SRC-017 | section_text (policies) | policy_doc |

GitHub `code` field: extract comments and identifiers via AST/language parser first; pass only those to GLiNER — not raw source.

### Every Mention Carries Full Provenance

Every extracted mention (GLiNER or structured) must conform to `provenance_schema.json`. Required fields: `mention_id`, `source_id`, `file_path`, `record_id`, `field`, `span_text`, `label`, `confidence`, `model_name` (GLiNER only), `label_pack`, `label_pack_version`, `char_start`, `char_end` (GLiNER only), `provenance_created_at`.

### Confidence Routing

Per label pack (from `gliner_label_packs.yaml`):
- `core_enterprise`: 0.60 — `technical_it`: 0.55 — `crm_support`: 0.60 — `hr_resume`: 0.60 — `policy_doc`: 0.65

Mentions in the band `[threshold, threshold+0.10)` go to `review_queue.jsonl`. Mentions below threshold go to `rejected_mentions.jsonl`.

## Hard Data Quality Constraints

These DQRs from Stage 01 are encoded as validation rules and must never be violated:

| Rule | Source | Constraint |
|------|--------|------------|
| DQR-001 / VAL-006 | SRC-011 | Drop `DOJ` field entirely — synthetic constant `03-01-2012` |
| DQR-002 / VAL-007 | SRC-008 | Run GLiNER on `review_content` once per unique `product_id`, not per row |
| DQR-003 / VAL-008 | SRC-012 | All `Resume→Employee` edges are `linkage_confidence=low` — `emp_id` mismatches resume owner |
| DQR-004 / VAL-009 | SRC-009 | Drop `signature` field entirely — references wrong employee |
| DQR-005 / VAL-002 | SRC-004 | Quarantine `customer_id='ADDED'` and `invoice_ADDED.pdf` |
| DQR-007 / VAL-011 | SRC-002 | Rename `client_id` → `vendor_id` at ingest to prevent namespace collision |
| DQR-008 / VAL-012 | SRC-015 | Drop `issues.created_at` — constant `2025-05-08` artifact |

## Contract Files Reference

All files in `Pipeline/02_extraction_contracts/`:

| File | Purpose |
|------|---------|
| `ontology.yaml` | 20 entity types with attribute specs, FK targets, and GLiNER eligibility per field |
| `source_routing.yaml` | Per-source field dispatch: which fields go to GLiNER vs structured_read vs excluded |
| `gliner_label_packs.yaml` | 5 versioned label packs with resolution strategies and confidence thresholds |
| `gliner_runtime_config.yaml` | Model name, device, batch size, chunking strategies, output paths, per-pack thresholds |
| `mention_schema.json` | Runtime GLiNER output record shape (narrow); `provenance_schema.json` is the full validation schema |
| `relationship_contract.yaml` | 30 relationship types with extraction rules and graph write specs |
| `provenance_schema.json` | JSON Schema (draft 2020-12) for full mention provenance — validated before graph write |
| `validation_rules.yaml` | 25 rules encoding all DQR flags and structural invariants |
| `pilot_gold_sample_template.jsonl` | 19 annotation task templates (16 pending + 3 negative examples) |
| `gliner_pilot_manifest.jsonl` | 5,326 records across 11 sources — generated by `scripts/build_full_manifest.py`, consumed by `run_pilot.py` |

## Dataset Sources Quick Reference

| ID | File | Key Field | GLiNER? |
|----|------|-----------|---------|
| SRC-001 | Business_and_Management/clients.json | client_id (UUID) | No |
| SRC-002 | Business_and_Management/vendors.json | vendor_id (CLNT-XXXX) | No |
| SRC-003 | Collaboration_tools/conversations.json | conversation_id | text only |
| SRC-004 | Customer_Relation_Management/customers.json | customer_id (5-char) | No |
| SRC-005 | Customer_Relation_Management/products.json | product_id (ASIN) | about_product only |
| SRC-006 | Customer_Relation_Management/sales.json | sales_record_id | No |
| SRC-007 | Customer_Relation_Management/Customer Support/customer_support_chats.json | chat_id | text only |
| SRC-008 | Customer_Relation_Management/Product Sentiment/product_sentiment.json | product_id+customer_id | review fields (deduped by product_id) |
| SRC-009 | Enterprise_Mail_System/emails.json | email_id | subject, body only |
| SRC-010 | Enterprise_Social_Platform/posts.json | surrogate sha256 | Title, Post |
| SRC-011 | Human_Resource_Management/Employees/employees.json | emp_id | description only |
| SRC-012 | Human_Resource_Management/Resume/resume_information.csv | resume_id | content (after markdown→JSON parse) |
| SRC-013 | Inazuma_overflow/overflow.json | so_id (integer) | Title, Body (strip HTML first) |
| SRC-014 | IT_Service_Management/it_tickets.json | id (string integer) | Issue, Resolution |
| SRC-015 | Workspace/GitHub/GitHub.json | hash (md5) | code_comments, issues.title, issues.description |
| SRC-016 | Customer_Relation_Management/Customer_orders/invoice_*.pdf | customer_id from header | No (table parse only) |
| SRC-017 | Policy_Documents/*.pdf | policy_id (slugified filename) | section_text (strip placeholders first) |
