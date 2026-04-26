# FactoryMemoryData

A multi-stage data pipeline that transforms 17 heterogeneous enterprise data sources (the **Inazuma.co** synthetic dataset) into a structured knowledge graph, culminating in a fine-tuned entity extraction model via Pioneer.ai.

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
  03_gliner_pilot_extraction/       ✅ complete
  04_pioneer_training_package/      ⏳ pending
src/                                ← Python pipeline code
scripts/                            ← smoke tests and utilities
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
| `gliner_pilot_manifest.jsonl` | 49 pilot records across 12 sources |

### Stage 03 — GLiNER Pilot Extraction
Runs `knowledgator/gliner-multitask-large-v0.5` against the pilot manifest, producing validated mention records with full provenance.

**Results:** 49 records → **235 accepted**, 52 review, across all 5 label packs  
**Output:** `Pipeline/03_gliner_pilot_extraction/`

### Stage 04 — Pioneer Training Package *(pending)*
Builds `train.jsonl`, `eval.jsonl`, `hard_negatives.jsonl`, and `regression_tests.jsonl` from Stage 03 outputs for Pioneer.ai fine-tuning.

---

## Quick Start

### 1. Create the virtual environment

```bash
python -m venv .venv
```

### 2. Install dependencies

```bash
.venv/Scripts/pip install gliner pydantic pyyaml tqdm pandas
```

> **Corporate proxy:** if pip defaults to an internal Artifactory mirror, pass `--index-url https://pypi.org/simple/`

### 3. Smoke-test GLiNER

```bash
.venv/Scripts/python scripts/smoke_test_gliner.py
```

Expected output — extracted spans with labels and confidence scores.  
The model (`~500 MB`) is downloaded and cached to `~/.cache/huggingface/hub/` on first run.

### 4. Run the pilot extraction

```bash
.venv/Scripts/python src/extraction/run_pilot.py
```

Outputs are written to `Pipeline/03_gliner_pilot_extraction/`.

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
    run_pilot.py          ← main entry point
    contract_loader.py    ← loads all Pipeline/02_extraction_contracts/ files
    gliner_runner.py      ← GlinerRunner wrapping GLiNER.from_pretrained()
    chunking.py           ← SW512-50 / MH-SW512-50 / RS / FB512 strategies
    mention_schema.py     ← Pydantic Mention model
    validation.py         ← confidence routing + forbidden field guards
  resolution/
    build_graph.py        ← Stage 05 entity resolution + graph export
  training/
    build_pioneer_package.py  ← Stage 04 Pioneer training package builder
  utils/
    io.py                 ← JSONL / JSON read-write helpers
    logging.py            ← console + file logging setup
scripts/
  smoke_test_gliner.py        ← minimal GLiNER connectivity test
  validate_pioneer_package.py ← Stage 04 sanity checks
  load_neo4j.py               ← loads build_graph.cypher into local Neo4j
  run_queries.py              ← runs queries.cypher against local Neo4j
build_graph.cypher        ← meta-graph of the repo itself (Cypher)
queries.cypher            ← 10 demo queries on the meta-graph
.env.example              ← template for Neo4j connection vars
```

---

## Meta-Graph

In addition to the data pipeline, this repo ships a small **knowledge graph
of factgraph itself** — its 5 pipeline stages, 17 sources, 21 entity types,
25 relationship types, 5 label packs, 13 DQRs, 25 validation rules, 19
global join keys, and the modules / contracts that tie them together —
loaded into a local Neo4j database for browsing and querying.

**Graph size:** 257 nodes, 558 relationships across 19 labels.

### Quick Start

```bash
pip install neo4j
cp .env.example .env       # edit with your local Neo4j password
# Start a local DBMS in Neo4j Desktop (default user: neo4j)
python scripts/load_neo4j.py
python scripts/run_queries.py
```

Browse at http://localhost:7474 and run e.g. `MATCH (n) RETURN n LIMIT 200`,
or open `queries.cypher` for examples like:

- Which sources feed which label pack?
- Which DQRs affect more than one source?
- Which entity types are extracted by GLiNER vs structured read?
- Which validation rules encode each DQR?
- Full data-flow path: Source → Field → LabelPack → GlinerLabel → EntityType

### Files

| File | Purpose |
|------|---------|
| `build_graph.cypher` | 65 idempotent MERGE statements |
| `queries.cypher` | 10 demo queries |
| `scripts/load_neo4j.py` | Reads `.env`, loads the Cypher |
| `scripts/run_queries.py` | Runs all queries and prints counts |
| `.env.example` | Template for `NEO4J_URI/USER/PASSWORD/DATABASE` (`.env` is gitignored) |
