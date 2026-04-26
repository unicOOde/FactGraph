# FactoryMemoryData

A multi-stage data pipeline that transforms 17 heterogeneous enterprise data sources (the **Inazuma.co** synthetic dataset) into a structured knowledge graph, culminating in a fine-tuned entity extraction model via Pioneer.ai — and a React frontend that makes the resulting company memory inspectable, editable, and usable by both humans and AI.

---

## Dataset

The `Dataset/` directory contains a synthetic enterprise dataset across 17 sources, 14 domains:

| Format | Count | Domains |
|--------|-------|---------|
| JSON | 12 | CRM, HR, IT, Email, Collaboration, Social, Overflow, GitHub, Business |
| CSV | 1 | HR Resumes |
| PDF | 4 | Policy Documents, Customer Invoices |

Three canonical anchor entities span the dataset:
- **Employee** — `emp_XXXX` format, master in `employees.json`
- **Customer** — 5-char Northwind code, master in `customers.json`
- **Product** — Amazon ASIN, master in `products.json`

---

## Pipeline Stages

```
Dataset/                            ← raw sources — never modified
Pipeline/
  01_source_analysis/               ✅ complete
  02_extraction_contracts/          ✅ complete
  03_gliner_pilot_extraction/       ✅ complete  83,505 accepted mentions
  04_pioneer_training_package/      ✅ complete  Pioneer training job running
  05_entity_resolution/             ✅ complete  3,625 nodes · 26,996 edges
app/                                ← frontend (Vite + React + TypeScript + shadcn/ui)
src/                                ← Python pipeline code
scripts/                            ← smoke tests, training pipeline, data bridge
tasks/                              ← per-stage implementation specs
```

### Stage 01 — Source Analysis
Profiled all 17 sources. Established entity anchors, 19 global join keys, and 13 data quality risks (DQR-001 through DQR-013).

**Output:** `Pipeline/01_source_analysis/source_data_analysis.json`

### Stage 02 — Extraction Contracts
Schema-driven contract defining which fields are extracted by GLiNER vs. deterministic read, with label packs, confidence thresholds, chunking strategies, validation rules, and a pilot manifest.

**Output:** `Pipeline/02_extraction_contracts/` (10 files)

| File | Purpose |
|------|---------|
| `ontology.yaml` | 20 entity types, attributes, FK targets |
| `source_routing.yaml` | Per-field dispatch: GLiNER / deterministic / excluded |
| `gliner_label_packs.yaml` | 5 domain label packs with confidence thresholds |
| `gliner_runtime_config.yaml` | Model, chunking strategies, output paths |
| `mention_schema.json` | Runtime GLiNER output record shape |
| `relationship_contract.yaml` | 30 relationship types with graph write specs |
| `provenance_schema.json` | Full provenance record validation schema |
| `validation_rules.yaml` | 25 rules encoding all DQR constraints |
| `pilot_gold_sample_template.jsonl` | Annotation task templates |
| `gliner_pilot_manifest.jsonl` | 5,326 records across 11 sources (scaled up from 49-record pilot) |

### Stage 03 — Extraction
Runs entity extraction against the manifest via either the local GLiNER model or the Pioneer.ai inference endpoint. Produces validated mention records with full provenance. Supports two backends — select via `EXTRACTION_BACKEND` env var (`local` or `pioneer`).

**Pilot results:** 49 records → 235 accepted, 52 review  
**Full-scale results:** 5,326 rows → **83,505 accepted mentions**, 18 labels (Pioneer backend)  
**Output:** `Pipeline/03_gliner_pilot_extraction/`

### Stage 04 — Pioneer Training Package
Builds `train.jsonl`, `eval.jsonl`, `hard_negatives.jsonl`, and `regression_tests.jsonl` from Stage 03 outputs. Dataset uploaded to Pioneer.ai for fine-tuning.

**Package:** 1,978 records · 18 labels · 80/20 split (`dataset_id: f7ddb364`, `inazuma-ner-v1`)  
**Training job:** `dbdc3f65` — running on Modal L4 (training_loss: 11.567, val_loss: 16.258)  
**Output:** `Pipeline/04_pioneer_training_package/`

Run the training pipeline end-to-end:
```bash
.venv/Scripts/python scripts/pioneer_training_pipeline.py --step all
```

### Stage 05 — Entity Resolution
Resolves mentions to canonical entity nodes, extracts deterministic FK edges, and exports the full knowledge graph.

**Results:** 3,625 nodes · 26,996 edges  
**Output:** `Pipeline/05_entity_resolution/`

---

## Quick Start

### 1. Create the virtual environment

```bash
python -m venv .venv
```

### 2. Install dependencies

```bash
.venv/Scripts/pip install gliner pydantic pyyaml tqdm pandas requests python-dotenv
```

> **Corporate proxy:** if pip defaults to an internal Artifactory mirror, pass `--index-url https://pypi.org/simple/`

### 3. Configure the extraction backend

Copy `.env.example` to `.env` and fill in:

```
EXTRACTION_BACKEND=local       # or "pioneer"
PIONEER_ENDPOINT=https://api.pioneer.ai/inference
PIONEER_API_KEY=your-key-here
```

**Local backend** uses `knowledgator/gliner-multitask-large-v0.5` (~500 MB, downloaded on first run).  
**Pioneer backend** calls the fine-tuned inference endpoint — no local GPU needed.

Smoke tests:

```bash
# Local GLiNER
.venv/Scripts/python scripts/smoke_test_gliner.py

# Pioneer.ai
.venv/Scripts/python scripts/smoke_test_pioneer.py
```

### 4. Rebuild the full manifest (optional)

```bash
.venv/Scripts/python scripts/build_full_manifest.py
```

Replaces the 49-record pilot manifest with 5,326 rows across all 11 GLiNER-eligible sources.

### 5. Run extraction

```bash
.venv/Scripts/python src/extraction/run_pilot.py
```

Outputs are written to `Pipeline/03_gliner_pilot_extraction/`.

### 6. Build the Pioneer training package

```bash
.venv/Scripts/python src/training/build_pioneer_package.py
```

### 7. Run entity resolution

```bash
.venv/Scripts/python src/resolution/build_graph.py
```

---

## Frontend App

The `app/` directory contains the company memory UI — a Vite 5 + React 18 app with 10 pre-built screens.

### Run the frontend

```bash
cd app
npm install
npm run dev       # dev server → http://localhost:5173
```

### Populate with real Inazuma data (TASK-10, pending)

```bash
# From repo root — writes app/public/api/*.json from Pipeline/ outputs
.venv/Scripts/python scripts/build_app_snapshot.py

# Include novel contact source (generalization proof)
.venv/Scripts/python scripts/build_app_snapshot.py --include-contacts
```

### Screens

| Route | Screen |
|-------|--------|
| `/memory` | Entity file viewer — file tree + key facts + provenance |
| `/sources` | Data source list with sync status |
| `/build` | Pipeline build steps and progress |
| `/conflicts` | Conflict list with auto/human resolution |
| `/graph` | Entity relationship graph |
| `/api-context` | AI context bundle for any entity (`?entity=emp_9001`) |
| `/updates` | Source update diff preview |
| `/changelog` | Memory change log |
| `/review` | Human review queue |
| `/settings` | Reset edits, preferences |

The hero entity for demos is **Sophia Brown** (`emp_9001`). App boots to `/memory/emp_9001` for the demo script.

---

## Design Principles

**GLiNER is never used on structured ID fields.**  
`emp_id`, `customer_id`, `product_id`, `chat_id`, `email_id`, etc. are resolved deterministically. `validation_rules.yaml` VAL-022 enforces this at runtime.

**Mentions before entities.**  
Every GLiNER result is written as a `Mention` record first. Entity resolution happens in a later stage. This prevents premature graph corruption from low-confidence extractions.

**Domain-scoped label packs.**  
Five packs (`core_enterprise`, `crm_support`, `technical_it`, `hr_resume`, `policy_doc`) keep label sets small and precision high. A single global label list would degrade GLiNER accuracy.

**Data quality risks are contract-level, not code-level.**  
All 13 DQRs from Stage 01 are encoded in `validation_rules.yaml` and enforced before any mention reaches the graph.

---

## Known Data Quality Issues

| ID | Source | Issue |
|----|--------|-------|
| DQR-001 | employees.json | `DOJ` field is a synthetic constant (`03-01-2012`) for all records — excluded from extraction |
| DQR-002 | product_sentiment.json | `review_content` is per-product aggregate, not per-customer — deduplicated by `product_id` |
| DQR-003 | resume_information.csv | `emp_id` does not match the resume owner — all Resume→Employee edges flagged `linkage_confidence=low` |
| DQR-004 | emails.json | `signature` field references a different employee than the sender — excluded from extraction |
| DQR-005 | customers.json | `customer_id='ADDED'` is anomalous — quarantined |
| DQR-007 | vendors.json | `client_id` collides with clients.json namespace — renamed to `vendor_id` at ingest |
| DQR-008 | GitHub.json | `issues.created_at` is a constant generation artifact (`2025-05-08`) — excluded |

---

## Source Code Layout

```
src/
  extraction/
    run_pilot.py          ← main entry point: reads manifest, runs extraction, writes output
    contract_loader.py    ← loads all Pipeline/02_extraction_contracts/ files
    gliner_runner.py      ← GlinerRunner wrapping GLiNER.from_pretrained()
    pioneer_runner.py     ← PioneerRunner + create_runner() factory (local vs Pioneer backend)
    chunking.py           ← SW512-50 / MH-SW512-50 / RS / FB512 strategies
    mention_schema.py     ← Pydantic Mention model
    validation.py         ← confidence routing + forbidden field guards
  training/
    build_pioneer_package.py  ← builds Pioneer fine-tuning package from Stage 03 outputs
  resolution/
    build_graph.py        ← entity resolution, FK edge extraction, graph export
  utils/
    io.py                 ← JSONL / JSON read-write helpers
    logging.py            ← console + file logging setup
scripts/
  build_full_manifest.py       ← builds 5,326-row manifest from all 11 GLiNER sources
  build_policy_manifest.py     ← builds manifest for SRC-017 policy PDFs
  merge_policy_mentions.py     ← merges policy mentions into main extraction output
  pioneer_training_pipeline.py ← upload dataset → start job → poll → download model
  smoke_test_gliner.py         ← minimal local GLiNER connectivity test
  smoke_test_pioneer.py        ← Pioneer.ai endpoint connectivity test
  validate_pioneer_package.py  ← validates Stage 04 output completeness
  build_app_snapshot.py        ← (TASK-10) writes app/public/api/*.json from pipeline output
```
