# TASK-10 — Pipeline Data Bridge (`build_app_snapshot.py`)

## Status
Pending (blocked on TASK-09)

## What changed
TASK-10 previously specified building a TypeScript data model (`MemorySnapshot`), JSON
Schema validators, and a complex client-side ingestion compiler. **All of that is cancelled.**

The existing frontend (`app/`) already has a typed API layer in `src/lib/api/types.ts`
that defines every response shape the pages consume. The data bridge is a single Python
script that reads pipeline outputs and writes correctly-shaped JSON into `app/public/api/`.
The frontend reads those files unchanged via React Query — no TypeScript compiler needed.

## Goal
Write `scripts/build_app_snapshot.py` — a Python script that reads the Stage 03–05 pipeline
outputs and writes all 10 JSON fixtures into `app/public/api/`, populating the existing
frontend with real Inazuma.co data.

## Output files and source mapping

All output files go to `app/public/api/`. They must exactly match the TypeScript types in
`app/src/lib/api/types.ts`.

### `sources.json` → `SourcesResponse`
Source: `Pipeline/01_source_analysis/source_data_analysis.json` + extraction report.
Map 17 source IDs to 10 grouped cards (collapse related sources):

| card id | name | sources grouped | icon |
|---------|------|----------------|------|
| `email` | Emails | SRC-009 | mail |
| `crm` | CRM Records | SRC-004, SRC-005, SRC-006, SRC-007, SRC-008 | database |
| `hr` | HR Records | SRC-011, SRC-012 | users |
| `policies` | Policy Documents | SRC-017 | fileText |
| `workspace` | Workspace (Slack) | SRC-003, SRC-010 | messageSquare |
| `tickets` | IT Service Tickets | SRC-014 | ticket |
| `business` | Business Records | SRC-001, SRC-002 | briefcase |
| `github` | GitHub | SRC-015 | database |
| `overflow` | Inazuma Overflow | SRC-013 | messageSquare |
| `invoices` | Invoices | SRC-016 | fileText |

`count` = total records in that source group from `source_data_analysis.json`.
`newCount` = 0 (static for demo). `lastSyncedMinutesAgo` = 1.

### `build-steps.json` → `BuildStepsResponse`
All steps `done: true`. Use real pipeline stats in `detail`:
- Normalize source records: "17 sources · 16,000+ records"
- Extract entities: "83,505 mentions accepted"
- Resolve entities: "3,625 canonical nodes"
- Build graph: "26,996 edges"
- Detect conflicts: count from conflict detection below
- Generate memory files: count of entity files written
- Create AI context: "ready"

### `graph.json` → `GraphResponse`
Source: `Pipeline/05_entity_resolution/nodes.jsonl` + `edges.jsonl`.

**Subsample**: select the top 60 nodes by total edge degree. Then include all edges where
both endpoints are in that 60-node set, capped at 300 edges (sorted by frequency of
edge type).

Map:
- `node_id` → `id`
- `node_type` → `type` (keep as-is: Employee, Product, Customer, Client, Vendor, etc.)
- `properties.name` (Employee) or `node_id` → `label`

Shape: `{ nodes: [{id, type, label}], edges: [{from, to, label}] }`

Edge `label` = lowercase edge_type with underscore replaced by space
(e.g. `SENT_EMAIL` → `sent email`, `REPORTS_TO` → `reports to`).

**Important — edge field names**: `edges.jsonl` uses `from_node_id` / `to_node_id`, not
`from` / `to`. Map them explicitly:
```python
{ "from": edge["from_node_id"], "to": edge["to_node_id"], "label": edge["edge_type"].lower().replace("_", " ") }
```

### `files.json` → `FilesResponse`
Source: `nodes.jsonl`.
Build a virtual file tree with four top-level sections matching the demo content categories:
```
/company/
  people/         ← Employee nodes
  customers/      ← Customer nodes
  products/       ← Product nodes  (sample 50 most-mentioned)
  policies/       ← SRC-017 policy sections as files
  tasks/          ← IT tickets (SRC-014) as task files
  org-chart.md    ← REPORTS_TO hierarchy summary
  account-map.md  ← Customer→Product links summary
```
Each tree node: `{ name, type: "file"|"folder", id?, active?, children? }`.
`id` = `node_id` for entity files; used by MemoryPage to load `entity-{id}.json`.
Cap people/products/customers to 100 nodes each in the tree — the rest are retrievable
by search but don't clutter the tree.

### `entity-{id}.json` → `EntityResponse`
Write one file per entity node in the file tree. At minimum write for:
- All Employee nodes (1,260 files) — includes `emp_9001` (Sophia Brown)
- All Customer nodes (89 files)
- Top 100 Product nodes by mention count

Map from `nodes.jsonl`:
```python
{
  "id":          node["node_id"],
  "path":        canonical_path(node),           # /company/people/sophia-brown.md
  "name":        node["properties"]["name"],
  "type":        node["node_type"],
  "lastUpdated": "just now",
  "summary":     node["properties"].get("experience", "")[:300],
  "keyFacts":    build_key_facts(node, mentions), # from resolved_mentions.jsonl
  "openRisks":   build_open_risks(node, conflicts),
  "recentChanges": []
}
```

`keyFacts` — two-tier strategy:

**Tier 1 — structured fields** (all entities, from `nodes.jsonl` properties):
```python
# Employee example:
facts = [
  {"id": f"{node_id}-level",      "label": "level",      "value": props["level"],      "confidence": "high"},
  {"id": f"{node_id}-email",      "label": "email",      "value": props["email"],       "confidence": "high"},
  {"id": f"{node_id}-category",   "label": "department",  "value": props["category"],    "confidence": "high"},
  {"id": f"{node_id}-rating",     "label": "performance", "value": props["performance_rating"], "confidence": "high"},
  {"id": f"{node_id}-reports-to", "label": "reports to",  "value": props["reports_to"] or "—",  "confidence": "high"},
]
# Skills: split by ", " and take top 5 as individual skill facts
```
These always have `SRC-011` provenance.

**Tier 2 — GLiNER extractions** (only for employees with manifest coverage — 500/1260):
```python
# In mentions.jsonl, SRC-011 mentions are indexed by record_id = node_id
# Do NOT use canonical_entity_id — it is unpopulated in the full-scale extraction
# (Stage 05 only resolved 38 pilot mentions, not the 83,505 full-scale ones)
src011_mentions = [m for m in mention_index["SRC-011"] if m["record_id"] == node_id]
# Group by label, take highest confidence per label, append up to 3 more facts
```
If the employee is not in the 500-employee SRC-011 coverage set (e.g. `emp_9001`),
Tier 2 is empty — Tier 1 structured facts are sufficient.

Total keyFacts capped at 8. `confidence` thresholds: high ≥ 0.80 / medium 0.60–0.79 / low < 0.60.

### `provenance.json` → `ProvenanceResponse`
Keyed by `factId` (same string used in `keyFacts[].id`). Two tiers matching `keyFacts`:

**Tier 1 — structured facts**: use deterministic factId like `{node_id}-level`
```python
{
  f"{node_id}-level": {
    "claim":      f"level: {props['level']}",
    "source":     f"SRC-011/{node_id}",
    "section":    "level",
    "excerpt":    props["level"],
    "observed":   "2026-04-26",
    "confidence": 1.0,
    "filesUsed":  1
  }
}
```

**Tier 2 — GLiNER extractions**: use `mention_id` as factId (matches `keyFacts[].id`)
```python
{
  mention["mention_id"]: {
    "claim":      f"{mention['label']}: {mention['normalized_text']}",
    "source":     f"{mention['source_id']}/{mention['record_id']}",
    "section":    mention["field"],
    "excerpt":    mention["text"][:200],
    "observed":   "2026-04-26",
    "confidence": mention["confidence"],
    "filesUsed":  1
  }
}
```
Only write provenance entries for facts that appear as keyFacts in entity files.
The provenance drawer in `MemoryPage` looks up `provenance[fact.id]` — the `fact.id`
must exactly match the key in this dict.

### `conflicts.json` → `ConflictsResponse`

**Conflict detection — source constraints:**
- `mentions.jsonl` (83,505 records) does NOT have `canonical_entity_id` populated —
  Stage 05 entity resolution only resolved the 38 pilot mentions.
- `unresolved_mentions.jsonl` contains only 125 pilot-run entries — do not use as conflict source.
- Conflict detection must work from `record_id` + `normalized_text` matching.

**Strategy A — same-record, different-label conflicts** (most reliable):
For SRC-011 mentions (4,960 records keyed by `record_id = emp_id`), group by `(record_id, label)`.
If GLiNER extracted a `job_title` value that differs substantially from the structured
`level` in `nodes.jsonl` for the same employee → emit MEDIUM conflict.
```python
# Build index: src011_by_record = defaultdict(list) keyed on record_id
for m in mentions where source_id == "SRC-011":
    src011_by_record[m["record_id"]].append(m)
# For each employee in nodes with SRC-011 GLiNER coverage (500/1260 employees):
#   compare extracted skill set vs properties["skills"] split
#   compare extracted job_title vs properties["level"]
```

**Strategy B — cross-source person conflicts** (secondary):
`mentions.jsonl` has 10,673 person mentions and 2,538 job title mentions from SRC-009
(emails) and other sources. Group `job_title` + `person` extractions by `normalized_text`
(the person name). If the same name appears with different `department` values in
SRC-009 vs SRC-011 → emit HIGH conflict routed to review queue.

**Important**: `emp_9001` (Sophia Brown) is NOT in the SRC-011 extraction manifest —
she has zero GLiNER mentions. Her entity conflicts cannot come from GLiNER extraction
disagreement. The conflicts shown in the demo come from the 500 covered employees.
Sophia is the hero for provenance and graph demos, not the conflict demo.

Emit up to 20 conflicts sorted by severity desc:
```python
{
  "id":       f"conf_{hash}",
  "severity": "HIGH" | "MEDIUM" | "LOW",
  "title":    f"{entity_name} — {label}",
  "sources":  [{ "label": source_id, "ref": record_id, "claim": normalized_text,
                  "observed": "2026-04-26", "confidence": confidence }, ...],
  "why":      "Competing extractions from different sources",
  "recommended": "Human review required" if severity == "HIGH" else "Accept higher-confidence source"
}
```
Conflicts with `recommended` containing "Human review" feed the Review Queue page.

### `api-context.json`
Static structured payload for the hero entity `emp_9001` (Sophia Brown). Build from her
entity file. Sophia's keyFacts are structured-only (no GLiNER coverage), which makes
this a clean demo of structured-fact retrieval:
```json
{
  "entityId": "emp_9001",
  "summary": "...",
  "keyFacts": [...],
  "evidence": [],
  "activeConflicts": [],
  "graphNeighbours": ["<name of each REPORTS_TO reportee>", "..."],
  "retrievedAt": "2026-04-26T00:00:00Z"
}
```
`graphNeighbours` = names of entities connected by 1-hop edges in `graph.json`.

### `update-preview.json` → `UpdatePreviewResponse`
Static fixture for ticket 900 (per TASK-10a). See TASK-10a for exact content.

### `changelog.json` → `ChangelogResponse`
Static demo fixture — 5–8 recent changes showing facts updated, files regenerated,
graph edges resolved. Reference Sophia Brown and ticket 900.

### `snapshot.json`
Written last. Used by the snapshot watcher (TASK-19):
```json
{ "builtAt": "<ISO timestamp>", "entityCount": N, "conflictCount": N }
```

## Acceptance criteria
- `python scripts/build_app_snapshot.py` runs without errors
- All output files are written to `app/public/api/`
- `app/public/api/entity-emp_9001.json` exists with Sophia Brown's structured keyFacts
- `app/public/api/conflicts.json` has at least 3 conflict items (from covered employees)
- `app/public/api/graph.json` has 60 nodes and ≤ 300 edges
- `cd app && npm run dev` → all pages load with real Inazuma data (no ACME Corp placeholders)
- `app/public/api/sources.json` shows real source record counts (not 3–7 from mock)
- `app/public/api/provenance.json` keys match the `keyFacts[].id` values in entity files

## Files to create/modify
```
scripts/build_app_snapshot.py          ← new, main bridge script
app/public/api/sources.json            ← overwritten with real data
app/public/api/build-steps.json        ← overwritten with real pipeline stats
app/public/api/graph.json              ← overwritten with real subgraph
app/public/api/files.json              ← overwritten with real entity tree
app/public/api/entity-*.json           ← one per entity (~1,400 files)
app/public/api/provenance.json         ← keyed by mention_id
app/public/api/conflicts.json          ← from conflict detection
app/public/api/api-context.json        ← static for emp_9001
app/public/api/update-preview.json     ← ticket 900 fixture
app/public/api/changelog.json          ← demo changelog
app/public/api/snapshot.json           ← build metadata
```

Add `app/public/api/entity-*.json` to `.gitignore` (too many files to commit).

## Steps

1. Scaffold the script with path constants. Hero entity is `emp_9001` — no override flag
   needed since it's always an employee node written in step 7.

2. Load pipeline data: `nodes.jsonl`, `edges.jsonl`, `mentions.jsonl`,
   `resolved_mentions.jsonl`, `source_data_analysis.json`.

3. Write `sources.json` and `build-steps.json` (use real stats).

4. Compute conflict detection — run before writing entity files so `openRisks` can
   reference conflict IDs.

5. Write `graph.json` (top-60 subgraph).

6. Write `files.json` (virtual tree).

7. Write `entity-{id}.json` for all in-tree entities.

8. Write `provenance.json`.

9. Write `conflicts.json`.

10. Write static fixtures: `api-context.json`, `update-preview.json`, `changelog.json`.

11. Write `snapshot.json` last.

12. Verify: `cd app && npm run dev` — navigate to `/memory/emp_9001`, confirm Sophia Brown
    loads with structured keyFacts (level, email, department, skills, performance_rating).

## Notes
- Index `mentions.jsonl` by `(source_id, record_id)` before processing — do NOT index
  by `canonical_entity_id` (unpopulated in full-scale run). Build:
  `mention_index[(source_id, record_id)] = [mention, ...]`
- `emp_9001` (Sophia Brown) has no SRC-011 GLiNER mentions — she was not in the
  `gliner_pilot_manifest.jsonl`. Her entity file uses Tier 1 structured facts only.
  500 out of 1,260 employees have SRC-011 GLiNER coverage for Tier 2 enrichment.
- `source_data_analysis.json` has record counts per source — use those for `sources.json`
  card counts rather than counting JSONL rows.
- Writing ~1,400 `entity-*.json` files is fast (< 5s) — do not over-engineer batching.
- `snapshot.json` must be written last — it is the trigger for the TASK-19 frontend watcher.
