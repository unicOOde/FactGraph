"""
Stage 04 — Build Pioneer Training Package
==========================================
Reads Stage 03 GLiNER outputs and Stage 02 contract files, then writes the
full Pioneer.ai fine-tuning package to Pipeline/04_pioneer_training_package/.

Usage:
    python src/training/build_pioneer_package.py
"""

from __future__ import annotations

import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yaml

from src.utils.io import read_jsonl, write_jsonl, write_json
from src.utils.logging import setup_logging

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
CONTRACT_DIR = ROOT / "Pipeline" / "02_extraction_contracts"
STAGE03_DIR  = ROOT / "Pipeline" / "03_gliner_pilot_extraction"
OUT_DIR      = ROOT / "Pipeline" / "04_pioneer_training_package"

MANIFEST_FILE         = CONTRACT_DIR / "gliner_pilot_manifest.jsonl"
POLICY_MANIFEST_FILE  = CONTRACT_DIR / "gliner_policy_manifest.jsonl"   # SRC-017 sections
MENTIONS_FILE         = STAGE03_DIR / "mentions.jsonl"
REVIEW_FILE           = STAGE03_DIR / "review_queue.jsonl"
REJECTED_FILE         = STAGE03_DIR / "rejected_mentions.jsonl"

# Domain → source_ids mapping for eval slices
DOMAIN_SOURCES: dict[str, list[str]] = {
    "support_chat_extraction":        ["SRC-007"],
    "it_ticket_extraction":           ["SRC-014"],
    "communication_extraction":       ["SRC-009", "SRC-010"],
    "resume_extraction":              ["SRC-011", "SRC-012"],
    "policy_extraction":              ["SRC-017"],
}

# Sources that go to train rather than a named eval slice
TRAIN_SOURCES = {"SRC-003", "SRC-005", "SRC-008", "SRC-013", "SRC-015"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_manifest(path: Path) -> dict[tuple, dict]:
    """Index manifest records by (source_id, record_id, field)."""
    index: dict[tuple, dict] = {}
    for row in read_jsonl(path):
        key = (row["source_id"], str(row["record_id"]), row["field"])
        index[key] = row
    return index


def get_pack_labels(label_packs_cfg: dict) -> dict[str, list[str]]:
    """Return {pack_name: [label_string, ...]} in GLiNER natural-language form."""
    result: dict[str, list[str]] = {}
    for pack_name, pack in label_packs_cfg.get("packs", {}).items():
        labels = [k.lower().replace("_", " ") for k in pack.get("labels", {}).keys()]
        result[pack_name] = labels
    return result


def build_example(manifest_row: dict, mentions: list[dict], pack_labels: list[str]) -> dict:
    """Assemble one Pioneer training example from a manifest row + its mentions."""
    return {
        "input": {
            "source_id":     manifest_row["source_id"],
            "file_path":     manifest_row["file_path"],
            "record_id":     str(manifest_row["record_id"]),
            "field":         manifest_row["field"],
            "label_pack":    mentions[0]["label_pack"] if mentions else manifest_row.get("label_pack", ""),
            "allowed_labels": pack_labels,
            "text":          manifest_row["text"],
        },
        "output": {
            "mentions": [
                {
                    "mention_id":      m["mention_id"],
                    "label":           m["label"],
                    "text":            m["text"],
                    "normalized_text": m["normalized_text"],
                    "char_start":      m["char_start"],
                    "char_end":        m["char_end"],
                    "confidence":      m["confidence"],
                    "requires_review": m.get("requires_review", False),
                }
                for m in mentions
            ],
            "relationship_candidates": [],
            "warnings": [],
        },
    }


def build_negative_example(
    source_id: str,
    file_path: str,
    record_id: str,
    field: str,
    text: str,
    label_pack: str,
    pack_labels: list[str],
    reason: str,
) -> dict:
    """Build a hard-negative training example — model must produce zero mentions."""
    return {
        "input": {
            "source_id":      source_id,
            "file_path":      file_path,
            "record_id":      record_id,
            "field":          field,
            "label_pack":     label_pack,
            "allowed_labels": pack_labels,
            "text":           text,
        },
        "output": {
            "mentions":                [],
            "relationship_candidates": [],
            "warnings":                [reason],
        },
    }


# ---------------------------------------------------------------------------
# Hard negatives library
# ---------------------------------------------------------------------------
HARD_NEGATIVES_SPEC = [
    # Forbidden ID fields — VAL-022
    {
        "source_id": "SRC-011", "file_path": "Dataset/Human_Resource_Management/Employees/employees.json",
        "record_id": "emp_0001", "field": "emp_id", "text": "emp_0001",
        "label_pack": "core_enterprise",
        "reason": "VAL-022: emp_id is a structured FK field — GLiNER must never extract from it",
    },
    {
        "source_id": "SRC-004", "file_path": "Dataset/Customer_Relation_Management/customers.json",
        "record_id": "ALFKI", "field": "customer_id", "text": "ALFKI",
        "label_pack": "crm_support",
        "reason": "VAL-022: customer_id is a structured FK field — GLiNER must never extract from it",
    },
    {
        "source_id": "SRC-005", "file_path": "Dataset/Customer_Relation_Management/products.json",
        "record_id": "B09XYZ12AB", "field": "product_id", "text": "B09XYZ12AB",
        "label_pack": "crm_support",
        "reason": "VAL-022: product_id (ASIN) is a structured FK field — GLiNER must never extract from it",
    },
    # DQR-001 — synthetic constant DOJ field
    {
        "source_id": "SRC-011", "file_path": "Dataset/Human_Resource_Management/Employees/employees.json",
        "record_id": "emp_0001", "field": "DOJ", "text": "03-01-2012",
        "label_pack": "core_enterprise",
        "reason": "DQR-001/VAL-006: DOJ is a synthetic constant for all employees — excluded from extraction",
    },
    # DQR-004 — email signature field references wrong employee
    {
        "source_id": "SRC-009", "file_path": "Dataset/Enterprise_Mail_System/emails.json",
        "record_id": "email_001", "field": "signature",
        "text": "Best regards,\nJohn Smith\nSenior Manager",
        "label_pack": "core_enterprise",
        "reason": "DQR-004/VAL-009: signature field in emails.json references wrong employee — excluded from extraction",
    },
    # DQR-005 — quarantined customer_id='ADDED'
    {
        "source_id": "SRC-004", "file_path": "Dataset/Customer_Relation_Management/customers.json",
        "record_id": "ADDED", "field": "customer_id", "text": "ADDED",
        "label_pack": "crm_support",
        "reason": "DQR-005/VAL-002: customer_id='ADDED' is anomalous — quarantined, must not produce mentions",
    },
    # DQR-007 — vendor client_id namespace collision
    {
        "source_id": "SRC-002", "file_path": "Dataset/Business_and_Management/vendors.json",
        "record_id": "CLNT-001", "field": "client_id", "text": "CLNT-001",
        "label_pack": "core_enterprise",
        "reason": "DQR-007/VAL-011: client_id in vendors.json collides with clients namespace — must be renamed to vendor_id at ingest",
    },
    # DQR-008 — GitHub issues.created_at constant artifact
    {
        "source_id": "SRC-015", "file_path": "Dataset/Workspace/GitHub/GitHub.json",
        "record_id": "hash_placeholder", "field": "issues.created_at", "text": "2025-05-08",
        "label_pack": "technical_it",
        "reason": "DQR-008/VAL-012: issues.created_at is a constant generation artifact (2025-05-08) — excluded",
    },
    # Invalid label (not in any pack)
    {
        "source_id": "SRC-009", "file_path": "Dataset/Enterprise_Mail_System/emails.json",
        "record_id": "email_002", "field": "body",
        "text": "Please review the attached quarterly report.",
        "label_pack": "core_enterprise",
        "reason": "invalid_label_detection: label 'FINANCIAL_REPORT' is not in the core_enterprise label pack — must not be extracted",
    },
    # DQR-002 — product_sentiment per-product dedup
    {
        "source_id": "SRC-008",
        "file_path": "Dataset/Customer_Relation_Management/Product Sentiment/product_sentiment.json",
        "record_id": "duplicate_row", "field": "review_content",
        "text": "Great product with excellent battery life.",
        "label_pack": "crm_support",
        "reason": "DQR-002/VAL-007: review_content must be processed once per unique product_id — duplicate row must be skipped",
    },
]


# ---------------------------------------------------------------------------
# Pioneer prompt
# ---------------------------------------------------------------------------
PIONEER_PROMPT = """\
# Pioneer.ai — Inazuma.co Entity & Relationship Extraction

## Task

You are an entity extraction model fine-tuned on enterprise data from Inazuma.co. Given a text
snippet from a specific company data source, extract all entity mentions that match the allowed
labels for that source.

## Input Format

```json
{
  "source_id":      "<source identifier, e.g. SRC-009>",
  "file_path":      "<relative path to the source file>",
  "record_id":      "<identifier of the source record>",
  "field":          "<field name the text was extracted from>",
  "label_pack":     "<name of the label pack in effect>",
  "allowed_labels": ["<label1>", "<label2>", "..."],
  "text":           "<the raw text to extract from>"
}
```

## Output Format

```json
{
  "mentions": [
    {
      "label":           "<one of the allowed_labels>",
      "text":            "<exact span from the input text>",
      "normalized_text": "<lowercased, punctuation-stripped form>",
      "char_start":      <integer character offset in text>,
      "char_end":        <integer character offset in text>,
      "confidence":      <float between 0.0 and 1.0>,
      "requires_review": <true if borderline confidence, else false>
    }
  ],
  "relationship_candidates": [],
  "warnings": []
}
```

## Label Packs

### core_enterprise (threshold: 0.60)
Used by: SRC-003 (conversations), SRC-009 (emails), SRC-010 (social posts), SRC-011 (employee descriptions)
Labels: person, organization, product, date, location, department, job title, event

### crm_support (threshold: 0.60)
Used by: SRC-005 (product descriptions), SRC-007 (support chats), SRC-008 (product reviews)
Labels: product, product feature, issue complaint, customer sentiment, price, warranty

### technical_it (threshold: 0.55)
Used by: SRC-013 (overflow posts), SRC-014 (IT tickets), SRC-015 (GitHub)
Labels: technology, software, error code, infrastructure, code symbol, skill

### hr_resume (threshold: 0.60)
Used by: SRC-011 (employee descriptions), SRC-012 (resumes)
Labels: person, skill, certification, previous employer, job title, location, date

### policy_doc (threshold: 0.65)
Used by: SRC-017 (policy PDFs)
Labels: regulation, data category, department, job title, date, policy reference

## Hard Constraints (must produce zero mentions for these inputs)

1. **ID fields**: Never extract from `emp_id`, `customer_id`, `product_id`, `client_id`,
   `chat_id`, `email_id`, `sales_record_id`, `id`, `DOJ`, `signature`, `issues.created_at`.
   These are structured FK fields — return `mentions: []`.

2. **Quarantined records**: `customer_id='ADDED'` and any associated invoice path are quarantined.
   Return `mentions: []` with a warning.

3. **Labels not in allowed_labels**: Never emit a mention with a label that is not in the
   `allowed_labels` list for the current input. Emit a warning instead.

4. **Confidence routing**:
   - `confidence < threshold` → do not include in `mentions`
   - `threshold ≤ confidence < threshold + 0.10` → include with `requires_review: true`
   - `confidence ≥ threshold + 0.10` → include with `requires_review: false`

## Deduplication

When overlapping text chunks produce the same span (same `label`, `normalized_text`,
`char_start`, `char_end`), emit only the highest-confidence instance.

## Known Data Quality Issues

- `DOJ` in SRC-011 is always `03-01-2012` (synthetic constant) — never extract
- `signature` in SRC-009 emails references a different employee than the sender — never extract
- `review_content` in SRC-008 is per-product aggregate; process once per `product_id`, not per row
- `emp_id` in SRC-012 resumes does not match the resume owner — all Resume→Employee edges are `linkage_confidence=low`
- `issues.created_at` in SRC-015 GitHub is always `2025-05-08` (generation artifact) — never extract
"""


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    logger = setup_logging(OUT_DIR / "logs" / "build_pioneer_package.log")

    # Load contract artefacts
    label_packs_cfg = load_yaml(CONTRACT_DIR / "gliner_label_packs.yaml")
    pack_labels_map  = get_pack_labels(label_packs_cfg)

    manifest = load_manifest(MANIFEST_FILE)
    if POLICY_MANIFEST_FILE.exists():
        manifest.update(load_manifest(POLICY_MANIFEST_FILE))
    logger.info("Manifest: %d records", len(manifest))

    # Group accepted mentions by (source_id, record_id, field)
    accepted_by_key: dict[tuple, list[dict]] = defaultdict(list)
    for m in read_jsonl(MENTIONS_FILE):
        key = (m["source_id"], str(m["record_id"]), m["field"])
        accepted_by_key[key].append(m)

    # Group review mentions the same way
    review_by_key: dict[tuple, list[dict]] = defaultdict(list)
    for m in read_jsonl(REVIEW_FILE):
        key = (m["source_id"], str(m["record_id"]), m["field"])
        review_by_key[key].append(m)

    # All unique text-chunk keys (from manifest)
    all_keys = list(manifest.keys())

    # -----------------------------------------------------------------------
    # Build per-domain eval examples  (accepted + review mentions merged)
    # -----------------------------------------------------------------------
    eval_by_domain: dict[str, list[dict]] = {d: [] for d in DOMAIN_SOURCES}
    eval_by_domain["forbidden_id_hallucination"] = []
    eval_by_domain["invalid_label_detection"] = []
    eval_by_domain["regression_suite"] = []

    domain_key_set: set[tuple] = set()

    for domain, sources in DOMAIN_SOURCES.items():
        for key in all_keys:
            src, rec, field = key
            if src not in sources:
                continue
            domain_key_set.add(key)
            row = manifest[key]
            pack_name = (accepted_by_key[key] or review_by_key[key] or [{}])[0].get("label_pack", "")
            pack_labels = pack_labels_map.get(pack_name, [])
            mentions = accepted_by_key.get(key, []) + review_by_key.get(key, [])
            eval_by_domain[domain].append(build_example(row, mentions, pack_labels))

    # -----------------------------------------------------------------------
    # Train examples — keys not assigned to a named eval domain
    # -----------------------------------------------------------------------
    train_examples: list[dict] = []
    for key in all_keys:
        if key in domain_key_set:
            continue
        row = manifest[key]
        mentions = accepted_by_key.get(key, [])
        if not mentions:
            continue  # no accepted mentions — skip from train
        pack_name  = mentions[0]["label_pack"]
        pack_labels = pack_labels_map.get(pack_name, [])
        train_examples.append(build_example(row, mentions, pack_labels))

    # -----------------------------------------------------------------------
    # Hard negatives — forbidden patterns + DQR violations
    # -----------------------------------------------------------------------
    hard_negatives: list[dict] = []
    for spec in HARD_NEGATIVES_SPEC:
        pack_name = spec["label_pack"]
        hard_negatives.append(
            build_negative_example(
                source_id  = spec["source_id"],
                file_path  = spec["file_path"],
                record_id  = spec["record_id"],
                field      = spec["field"],
                text       = spec["text"],
                label_pack = pack_name,
                pack_labels = pack_labels_map.get(pack_name, []),
                reason     = spec["reason"],
            )
        )

    # forbidden_id_hallucination eval slice = same hard negatives as structured eval
    eval_by_domain["forbidden_id_hallucination"] = [
        h for h in hard_negatives
        if "VAL-022" in h["output"]["warnings"][0] or "DQR-001" in h["output"]["warnings"][0]
        or "DQR-004" in h["output"]["warnings"][0]
    ]

    # invalid_label_detection eval slice
    eval_by_domain["invalid_label_detection"] = [
        h for h in hard_negatives
        if "invalid_label" in h["output"]["warnings"][0]
    ]

    # -----------------------------------------------------------------------
    # Regression tests — high-confidence accepted mentions only
    # -----------------------------------------------------------------------
    regression_tests: list[dict] = []
    REGRESSION_CONF_THRESHOLD = 0.80
    reg_by_key: dict[tuple, list[dict]] = defaultdict(list)
    for m in (list(read_jsonl(MENTIONS_FILE))):
        if m["confidence"] >= REGRESSION_CONF_THRESHOLD:
            key = (m["source_id"], str(m["record_id"]), m["field"])
            reg_by_key[key].append(m)

    eval_by_domain["regression_suite"] = []
    for key, mentions in reg_by_key.items():
        row = manifest.get(key)
        if row is None:
            continue
        pack_name  = mentions[0]["label_pack"]
        pack_labels = pack_labels_map.get(pack_name, [])
        ex = build_example(row, mentions, pack_labels)
        regression_tests.append(ex)
        eval_by_domain["regression_suite"].append(ex)

    # -----------------------------------------------------------------------
    # Assemble flat eval.jsonl with domain tag
    # -----------------------------------------------------------------------
    eval_examples: list[dict] = []
    for domain, examples in eval_by_domain.items():
        for ex in examples:
            tagged = dict(ex)
            tagged["eval_domain"] = domain
            eval_examples.append(tagged)

    # -----------------------------------------------------------------------
    # Write outputs
    # -----------------------------------------------------------------------
    write_jsonl(OUT_DIR / "train.jsonl",            train_examples)
    write_jsonl(OUT_DIR / "eval.jsonl",             eval_examples)
    write_jsonl(OUT_DIR / "hard_negatives.jsonl",   hard_negatives)
    write_jsonl(OUT_DIR / "regression_tests.jsonl", regression_tests)

    # Pioneer prompt
    (OUT_DIR / "pioneer_prompt.md").write_text(PIONEER_PROMPT, encoding="utf-8")

    # Copy contract files
    for fname in [
        "ontology.yaml", "source_routing.yaml", "gliner_label_packs.yaml",
        "relationship_contract.yaml", "mention_schema.json", "validation_rules.yaml",
    ]:
        shutil.copy2(CONTRACT_DIR / fname, OUT_DIR / fname)

    # -----------------------------------------------------------------------
    # Package report
    # -----------------------------------------------------------------------
    label_counter: Counter = Counter()
    src_counter:   Counter = Counter()
    field_counter: Counter = Counter()

    for ex in train_examples:
        src  = ex["input"]["source_id"]
        fld  = ex["input"]["field"]
        src_counter[src] += 1
        field_counter[fld] += 1
        for m in ex["output"]["mentions"]:
            label_counter[m["label"]] += 1

    eval_domain_counts: dict[str, int] = {
        d: len(exs) for d, exs in eval_by_domain.items()
    }

    report = {
        "train_examples":       len(train_examples),
        "eval_examples":        len(eval_examples),
        "hard_negatives":       len(hard_negatives),
        "regression_tests":     len(regression_tests),
        "eval_domain_counts":   eval_domain_counts,
        "train_by_source":      dict(sorted(src_counter.items())),
        "train_by_field":       dict(sorted(field_counter.items())),
        "train_top_labels":     label_counter.most_common(20),
        "stage03_inputs": {
            "mentions_accepted": sum(len(v) for v in accepted_by_key.values()),
            "mentions_review":   sum(len(v) for v in review_by_key.values()),
        },
    }
    write_json(OUT_DIR / "package_report.json", report)

    # -----------------------------------------------------------------------
    # Package README
    # -----------------------------------------------------------------------
    readme = f"""\
# Pioneer Training Package — Inazuma.co Entity Extractor

Built from Stage 03 GLiNER pilot outputs. This package trains a Pioneer.ai model to
extract entity mentions from 17 heterogeneous enterprise data sources.

## Files

| File | Purpose |
|------|---------|
| `pioneer_prompt.md` | Full task description and label pack reference for Pioneer |
| `train.jsonl` | {len(train_examples)} positive training examples (accepted GLiNER mentions) |
| `eval.jsonl` | {len(eval_examples)} eval examples across {len(eval_domain_counts)} domain slices |
| `hard_negatives.jsonl` | {len(hard_negatives)} forbidden-pattern examples (model must output no mentions) |
| `regression_tests.jsonl` | {len(regression_tests)} high-confidence accepted extractions for regression |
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
{"".join(f"| `{d}` | {n} |" + chr(10) for d, n in eval_domain_counts.items())}
## Sources in Training Set

| source_id | train examples |
|-----------|---------------|
{"".join(f"| {s} | {n} |" + chr(10) for s, n in sorted(src_counter.items()))}
## Design Notes

- ID fields (`emp_id`, `customer_id`, `product_id`, etc.) are **never** in training inputs.
- `hard_negatives.jsonl` teaches the model to output zero mentions for forbidden inputs.
- All 13 Stage 01 DQRs are represented in hard negatives or validation rules.
- Confidence routing: review band = `[threshold, threshold + 0.10)`.
"""
    (OUT_DIR / "README.md").write_text(readme, encoding="utf-8")

    logger.info(
        "Package written to %s — train=%d  eval=%d  hard_neg=%d  regression=%d",
        OUT_DIR, len(train_examples), len(eval_examples), len(hard_negatives), len(regression_tests),
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
