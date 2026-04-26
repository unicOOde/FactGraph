# TASK-10a — Demo Hero Identification and Demo Adaptation

## Status
Ready (no pipeline dependency — uses real pipeline output from Stages 03–05)

## What changed
TASK-10a previously specified creating synthetic "ACME Corp" fixtures.
**That approach is cancelled.** The demo uses the actual Inazuma.co pipeline output.
The demo narrative is adapted to fit the real data.

---

## Demo hero: Sophia Brown (emp_9001)

Confirmed in `Pipeline/05_entity_resolution/nodes.jsonl`:

| Property | Value |
|----------|-------|
| node_id | `emp_9001` |
| Name | Sophia Brown |
| Title | HR Director |
| Category | HR |
| Level | HR14 |
| Email | sophia.brown@inazuma.com |
| Graph edges | **1,961 total**: 1,958 × SENT_EMAIL, 3 × REPORTS_TO (she is root, no manager) |
| Reportees | 3 direct reports (edge type REPORTS_TO, `to_node_id = emp_9001`) |
| Experience | "HR Director with 15+ years of experience in Talent Acquisition, Employee Engagement, Organizational Development, and Performance Management..." |
| Performance | 5/5 rating |

**Why Sophia Brown**: highest-degree node among employees (1,961 edges), authoritative HR source,
rich description, clear organisational position, 28 email mentions in SRC-009.

**Canonical path in the app**: `/company/people/sophia-brown.md`

**GLiNER coverage**: `emp_9001` was NOT included in `gliner_pilot_manifest.jsonl`. Her entity file
will be built from Tier 1 structured facts only (level, email, category, skills, performance_rating
from `nodes.jsonl` properties). This is fine for the demo — the provenance story shows structured
HR data traced to SRC-011, which is the most authoritative source.

**Conflict caveat**: because emp_9001 has no GLiNER mentions, her entity cannot be the subject of
a GLiNER-vs-structured attribute conflict. The conflict shown in the demo comes from a covered
employee (see "Conflict sourcing" below). Sophia is the hero for provenance and graph demos only.

---

## Update fixture: IT Ticket 900

Selected from `Dataset/IT_Service_Management/it_tickets.json` as the best update story:

| Property | Value |
|----------|-------|
| ticket id | `900` |
| Priority | **HIGH** |
| emp_id (assignee) | emp_1106 = **Matthew Brooks** (IT Manager, IN12) |
| raised_by | emp_0057 |
| Issue | Alee Oliver (Sales) cannot access email account — critical for press releases and media coordination |
| Resolution | Matthew Brooks resets credentials; instructs on VPN stability |
| GLiNER extracted | person: "Alee Oliver", "Matthew Brooks"; org: "Inazuma.co", "Sales department"; technology: "VPN" |

The fixture for the "Change over time" demo step is:
```json
{
  "sourceId": "SRC-014",
  "recordId": "900",
  "field": "Resolution",
  "updateType": "status_change",
  "before": { "status": "open", "priority": "high" },
  "after": {
    "status": "resolved",
    "resolvedAt": "2026-04-25T16:30:00Z",
    "resolution": "Email credentials reset. VPN configuration verified. User confirmed access restored. Ticket closed."
  },
  "updatedAt": "2026-04-25T16:30:00Z"
}
```

Save to: `app/public/api/update-preview.json` (as `UpdatePreviewResponse` shape — see TASK-10)

---

## Demo script — adapted for Inazuma data

| Time | Action | Say | Real entity |
|------|--------|-----|-------------|
| Opening | Land on Company Memory | "Most AI systems reconstruct company reality at runtime from scattered email, HR, ticket, and policy data. That does not scale." | Company Memory tab, file tree visible |
| Early reveal | Click **Build Memory** | "FactoryMemory compiles that raw company state into a living company memory: a graph underneath and a virtual file system on top." | 3,625 nodes + 26,996 edges shown |
| Core file view | Open `/company/people/sophia-brown.md` | "This is not a manually written document. It is a generated projection of the canonical fact graph for Sophia Brown, Inazuma's HR Director." | `emp_9001` |
| Trust layer | Click her **title** or **skills** fact | "Every important claim is inspectable. Here is the fact-level provenance: exact HR record, extraction confidence, and where else this fact is referenced." | Fact from `employees.json` SRC-011 |
| Conflict moment | Open Conflicts tab | "When GLiNER extracts different role or skill descriptions for the same employee from multiple sources, FactoryMemory detects the disagreement. We route ambiguous conflicts to human review rather than silently overwriting." | Real attribute conflict from a covered employee in the extraction data |
| Machine surface | Open Graph tab, zoom to Sophia | "The same memory is machine-readable as a graph. Sophia connects to her three direct reports, her email network, and the HR policies she owns." | Sophia → Nisha Verma, Liam Warren, Rajesh Ranjan + SENT_EMAIL edges |
| AI interface | Open API Context for Sophia | "An AI system can retrieve a structured context bundle grounded in the graph and its evidence — not a reconstructed guess from raw emails." | `getContext('emp_9001')` |
| Change over time | Apply ticket-900-resolved fixture | "Now a source fact changes: a high-priority IT incident affecting the Sales team is resolved. FactoryMemory rebuilds the affected facts, updates the file, updates the graph, and shows the diff." | Ticket 900: Alee Oliver email access → resolved by Matthew Brooks |
| Closing | Return to Sophia's file | "That is the point of the product: inspectable company memory that remains robust under change." | File shows ticket status now resolved in team context |

---

## Conflict sourcing — confirmed after data inspection (2026-04-26)

**Full-scale extraction**: 83,505 accepted mentions, **0 in review queue** (`review_queue.jsonl`
is empty — Pioneer never sets `requires_review: true`). Do not use `review_queue.jsonl` or
`unresolved_mentions.jsonl` (pilot-only, 125 records) as conflict sources.

**Confirmed conflict strategy** (matches TASK-10 conflict detection):

`mentions.jsonl` does NOT have `canonical_entity_id` populated for the full-scale run.
Group by `(source_id, record_id, label)` to find intra-entity conflicts:

- **Strategy A** (primary): For SRC-011 mentions (4,960 records), group by `(record_id, label)`.
  500 out of 1,260 employees have GLiNER coverage. For these, compare extracted `job_title`
  or `skill` values against the structured equivalents in `nodes.jsonl properties`.
  Discrepancy → MEDIUM conflict, auto-resolvable (take structured SRC-011 value).

- **Strategy B** (secondary): 10,673 `person` mentions + 2,538 `job_title` mentions across
  SRC-009, SRC-010, SRC-011. Group `(normalized_text, label="job_title")` across sources.
  Same name with different department values → HIGH conflict → Review Queue.

**`emp_9001` (Sophia Brown) conflict gap**: emp_9001 is NOT in the SRC-011 extraction manifest
and has zero GLiNER mentions. She cannot be the subject of an attribute conflict. The demo
conflict page shows conflicts from other employees — this does not weaken the demo since the
Conflicts tab is its own step, not tied to the Sophia Brown provenance path.

**Review Queue source**: `conflicts.json` items where `recommended` contains "Human review".
The ReviewQueuePage filters on this string (per TASK-11 and TASK-15). No separate data source
is needed.

---

## Changes to other tasks

| Task | Change |
|------|--------|
| TASK-10 | Hero entity = `emp_9001`; keyFacts are structured-only (Tier 1, SRC-011); conflicts come from the 500 covered employees, not emp_9001 |
| TASK-12 | Hero file on app load = `/company/people/sophia-brown.md`; provenance shows SRC-011 structured data |
| TASK-13 | ProvenancePanel demo path: click Sophia's `level` or `email` fact → show SRC-011 as structured source |
| TASK-14 | Graph default view: Sophia's ego-network (3 REPORTS_TO reportees + SENT_EMAIL sample); `from_node_id`/`to_node_id` field names in edges.jsonl |
| TASK-15 | Update fixture = ticket 900; Review Queue = `conflicts.json` items where `recommended` contains "Human review" |
| TASK-17 | Demo walkthrough uses Sophia Brown for provenance/graph; a covered employee for the conflict step |

---

## What does NOT need synthetic fixtures

Everything in the demo comes from real pipeline data:
- Sophia Brown's profile: `employees.json` (SRC-011) via `nodes.jsonl`
- Her email network: `emails.json` (SRC-009) via `edges.jsonl` (SENT_EMAIL)
- Her reportees: `employees.json` reports_to field via `edges.jsonl` (REPORTS_TO)
- Her skills/description: GLiNER extracted from SRC-011, SRC-012 (if resolved)
- Ticket 900: `it_tickets.json` (SRC-014) — already in the dataset
- The conflict: will come from full-scale extraction GLiNER output (or minimal review-band
  enrichment described above)

No new source data files need to be created.
