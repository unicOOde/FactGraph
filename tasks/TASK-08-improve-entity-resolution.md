# TASK-08 — Improve Entity Resolution with Embedding Similarity

## Status
Pending (can run after full-scale extraction completes)

## Goal
Replace the `difflib.SequenceMatcher` fuzzy match in `src/resolution/build_graph.py`
with a bi-encoder embedding approach so that generic mention spans (e.g. `"smartwatch"`,
`"laptop"`) resolve to specific product SKUs rather than becoming `UnresolvedProduct` stubs.
Also expand the person name index to improve person resolution coverage.

## Context
Current entity resolution results (from pilot extraction, 235 mentions):
- 38 of 163 resolvable mentions linked (23% resolution rate)
- Person resolution: 36/74 linked (good, but misses first-name-only references)
- Product resolution: 2/57+ linked (poor — generic terms vs specific SKU names)
- Organization: 0/30 linked (clients/vendors only resolvable via alias mining)

The `deep-research-report.md` identifies six theoretical improvements:
1. Embedding similarity (bi-encoder, `all-MiniLM-L6-v2`)
2. Multi-surface person name index (first name, email local-part, sender_name)
3. Source-context priors (narrow candidates by source before matching)
4. Alias table mining (extract org aliases from prose fields)
5. Review queue inclusion (52 review-band mentions have entity signal)
6. Co-occurrence second pass

This task implements improvements 1, 2, and 3 as the highest-leverage changes.

## Acceptance criteria
- `python src/resolution/build_graph.py` exits 0
- `Pipeline/05_entity_resolution/resolution_report.json` shows:
  - `mentions_linked` > 60 (vs 38 from pilot)
  - `UnresolvedProduct` nodes reduced from 57 toward < 30
  - `UnresolvedPerson` nodes reduced from 38 toward < 20
- No new false-positive links (spot-check 10 random resolved mentions in `resolved_mentions.jsonl`)

## Implementation approach

### 1. Bi-encoder embedding similarity for products

Install `sentence-transformers`:
```bash
.venv/Scripts/pip install sentence-transformers
```

In `build_graph.py`, after the existing fuzzy match fails for a product mention:
- Embed the mention text using `all-MiniLM-L6-v2`
- Embed all product names (pre-compute and cache at graph build start)
- Compute cosine similarity; if max similarity ≥ 0.55, link to that product
- If max similarity < 0.55, create UnresolvedProduct stub as before

```python
from sentence_transformers import SentenceTransformer, util
import numpy as np

model = SentenceTransformer('all-MiniLM-L6-v2')
# Pre-compute at start of build_graph():
product_names = [n['name'] for n in product_nodes.values()]
product_ids   = [n['node_id'] for n in product_nodes.values()]
product_embs  = model.encode(product_names, convert_to_tensor=True)

# In resolution loop, after fuzzy miss:
mention_emb = model.encode(mention_text, convert_to_tensor=True)
scores = util.cos_sim(mention_emb, product_embs)[0]
best_idx = scores.argmax().item()
if scores[best_idx] >= 0.55:
    link to product_ids[best_idx]
```

### 2. Multi-surface person name index

Extend the person resolution candidate pool to include:
- `first_name` index (first token of `Name` field in employees.json)
- Email local-part index (e.g. `priya.sharma` → `Priya Sharma`)
- `sender_name` from emails.json (already present in the source data)

Build these in `build_graph.py` during the anchor table loading phase:
```python
# Additional index entries
for emp in employees:
    first_name = emp['Name'].split()[0].lower()
    name_index[first_name].append(emp['emp_id'])   # list — may be ambiguous
    local_part = emp['email'].split('@')[0].lower()
    name_index[local_part] = emp['emp_id']
```

Disambiguate first-name-only matches using source context (source_id, record_id) if available.

### 3. Source-context priors

Before fuzzy/embedding matching, narrow the candidate pool:
- `SRC-014` (IT tickets) mentions: candidates restricted to employees (not external)
- `SRC-011` (employee descriptions) person mentions: almost certainly inazuma.com employees
- `SRC-012` (resumes) person mentions: likely the resume owner (match against `name` column)
- `SRC-007` (support chats) person mentions: likely employees or customers

Implement as a `candidate_filter(source_id, label) -> set[node_ids]` function.

## Files to modify
- `src/resolution/build_graph.py` — main changes
- `Pipeline/05_entity_resolution/` — outputs (regenerated)

## Notes
- Embedding the entire product catalog (1,351 items) takes ~2s on CPU — acceptable at build time.
- Cache the pre-computed product embeddings as `Pipeline/05_entity_resolution/product_embs.npy`
  to avoid recomputation on incremental rebuilds.
- Do not lower thresholds below 0.50 for embedding similarity — below that the matches are
  typically false positives on domain-generic terms.
