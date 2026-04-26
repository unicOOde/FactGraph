# FactoryMemory

> Investor-demo-ready frontend shell for a company-memory product. A dark, Linear/Vercel-style React app that turns the output of a Python entity/fact pipeline into a browsable, queryable company brain.

![Stack](https://img.shields.io/badge/stack-Vite%20%2B%20React%2018%20%2B%20TS-7C5CFF)
![Style](https://img.shields.io/badge/style-Tailwind%20%2B%20shadcn%2Fui-0B0B12)
![State](https://img.shields.io/badge/data-React%20Query%20%2B%20Mock%20REST-191925)

---

## Table of contents

1. [What it is](#what-it-is)
2. [Quick start](#quick-start)
3. [Tech stack](#tech-stack)
4. [Project structure](#project-structure)
5. [The 9 panels](#the-9-panels)
6. [Data layer](#data-layer)
7. [Interfaces](#interfaces)
   - [Endpoint ↔ UI map](#endpoint--ui-map)
8. [Example responses](#example-responses)
9. [Design system](#design-system)
10. [Wiring a real backend](#wiring-a-real-backend)
11. [Conventions](#conventions)
12. [Roadmap](#roadmap)

---

## What it is

**FactoryMemory** is the human-facing surface for a backend that ingests a company's
unstructured data (email, CRM, HR, policies, Slack, tickets, business records) and
produces a normalized, conflict-resolved **company memory**: entities, facts,
relationships, provenance, and a knowledge graph.

This repo is the **frontend shell only** — every screen is wired to mock JSON
fixtures under `public/api/` so the demo runs with zero backend. A single typed
adapter (`src/lib/apiClient.ts`) is the swap-in point for the real Python
pipeline.

The shell ships with a realistic **ACME Corp** scenario so investors and design
partners can click through the full workflow end-to-end.

---

## Quick start

```bash
# Install
bun install        # or: npm install

# Dev server (http://localhost:8080)
bun dev            # or: npm run dev

# Type-check + production build
bun run build

# Tests
bunx vitest run
```

No environment variables, no backend, no auth required for the demo.

---

## Tech stack

| Concern        | Choice |
|----------------|--------|
| Build          | Vite 5 |
| Language       | TypeScript 5 |
| UI             | React 18 + React Router 6 |
| Styling        | Tailwind CSS v3 + shadcn/ui primitives |
| Data fetching  | TanStack React Query |
| Graph view     | reactflow (SVG fallback for simple cases) |
| Markdown       | react-markdown |
| Icons          | lucide-react |
| Toasts         | sonner |
| Tests          | Vitest + Testing Library |

---

## Project structure

```
src/
├── App.tsx                       # Router + providers
├── main.tsx                      # Entry
├── index.css                     # Design tokens (HSL) + Tailwind layers
│
├── components/
│   ├── layout/
│   │   ├── AppLayout.tsx         # Sidebar + header shell
│   │   ├── AppSidebar.tsx        # Collapsible nav (9 routes)
│   │   └── PageHeader.tsx        # Per-page title bar
│   ├── common/
│   │   └── ConfidenceBadge.tsx   # Reused high/med/low chip
│   └── ui/                       # shadcn primitives (don't edit by hand)
│
├── pages/                        # One file per panel, see "The 9 panels"
│   ├── MemoryPage.tsx
│   ├── SourcesPage.tsx
│   ├── BuildPage.tsx
│   ├── ConflictsPage.tsx
│   ├── GraphPage.tsx
│   ├── ApiContextPage.tsx
│   ├── UpdatesPage.tsx
│   ├── ChangelogPage.tsx
│   ├── ReviewQueuePage.tsx
│   └── SettingsPage.tsx
│
├── lib/
│   ├── apiClient.ts              # Single fetch adapter + all response types
│   └── utils.ts
│
└── hooks/                        # use-mobile, use-toast

public/api/                       # Mock REST fixtures (one per endpoint)
├── sources.json
├── build-steps.json
├── files.json
├── entity-acme.json
├── provenance.json
├── conflicts.json
├── graph.json
├── api-context.json
├── update-preview.json
└── changelog.json
```

---

## The 9 panels

Every screen from the product workflow is reachable from the sidebar. `/`
redirects to `/memory`.

| # | Route          | Page                    | What it shows |
|---|----------------|-------------------------|---------------|
| 1 | `/sources`     | `SourcesPage`           | Connected source cards (Email, CRM, HR, Policies, Slack, Tickets, Records) with counts and "+N new" badges. Build CTA. |
| 2 | `/build`       | `BuildPage`             | Animated pipeline checklist: Normalize → Extract entities → Facts → Relationships → Conflicts → Memory files → Graph → AI context. |
| 3 | `/memory`      | `MemoryPage`            | **Virtual file system** — left tree (`/company/people`, `/customers`, `/products`, …), right markdown viewer with summary, key facts, open risks, status. |
| 4 | `/memory` drawer | `MemoryPage`          | **Fact provenance** — click any fact to open a right drawer with claim, source, excerpt, observed time, confidence %, file count, source-doc link. |
| 5 | `/conflicts`   | `ConflictsPage`         | HIGH/MED conflict cards with side-by-side source comparison (e.g. CRM vs Email), "why this matters", recommended action, Accept-A / Accept-B / Merge / Assign. |
| 6 | `/graph`       | `GraphPage`             | Entity relationship canvas — People / Customer / Product / Policy / Ticket / Project nodes with labeled edges. Filter legend, "show conflicts" toggle. |
| 7 | `/api-context` | `ApiContextPage`        | Entity selector + "Get Context" → tabbed JSON / Markdown output with copy button. The structured payload an agent would consume. |
| 8 | `/updates`     | `UpdatesPage`           | Pick a ticket/source, change status, see **Impact Preview** (facts / files / graph / risk that will change). Apply triggers a simulated propagation toast. |
| 9 | `/changelog`   | `ChangelogPage`         | Diff feed (strikethrough old → new) grouped by fact / file / graph. Mirrored as a "Recent Changes" panel inside `/memory`. |

Two utility routes (not part of the core 9): `/review` (review queue) and
`/settings`.

---

## Data layer

### The contract

All page-level data goes through one adapter:

```ts
// src/lib/apiClient.ts
export const api = {
  sources:       () => get<SourcesResponse>("/api/sources.json"),
  buildSteps:    () => get<BuildStepsResponse>("/api/build-steps.json"),
  files:         () => get<FilesResponse>("/api/files.json"),
  entity:        (id: string) => get<EntityResponse>("/api/entity-acme.json"),
  provenance:    () => get<Record<string, ProvenanceItem>>("/api/provenance.json"),
  conflicts:     () => get<ConflictsResponse>("/api/conflicts.json"),
  graph:         () => get<GraphResponse>("/api/graph.json"),
  apiContext:    () => get<unknown>("/api/api-context.json"),
  updatePreview: () => get<UpdatePreviewResponse>("/api/update-preview.json"),
  changelog:     () => get<ChangelogResponse>("/api/changelog.json"),
};
```

Every response type is exported from the same file so pages stay end-to-end
typed. Pages consume it via React Query:

```ts
const { data, isLoading } = useQuery({
  queryKey: ["entity", "acme"],
  queryFn: () => api.entity("acme"),
});
```

### Fixtures

Mock JSON lives in `public/api/`. Vite serves `public/` at the site root, so
`fetch("/api/sources.json")` works in dev and in the production build with no
config. Edit the JSON to reshape the demo without touching components.

### Endpoint ↔ UI map

The exact wiring between each `apiClient` method, its TypeScript interface, the
mock fixture, the route, the page component, and the specific UI surface that
renders it. Use this as the single index when changing a contract.

| `api.*` method     | Response interface           | Fixture                          | Route            | Page component                     | UI surface that consumes it |
|--------------------|------------------------------|----------------------------------|------------------|-------------------------------------|------------------------------|
| `sources()`        | `SourcesResponse`            | `public/api/sources.json`        | `/sources`       | `SourcesPage`                       | KPI header (`totalRecords`, `lastSyncedMinutesAgo`) + grid of source cards (one per `SourceItem`) with "+N new" badges. Also feeds the "Synced Nm ago" pill in `AppLayout` header. |
| `buildSteps()`     | `BuildStepsResponse`         | `public/api/build-steps.json`    | `/build`         | `BuildPage`                         | Top progress bar (`progress`) + animated checklist (`steps[]`), one row per pipeline stage with done/spinner state. |
| `files()`          | `FilesResponse`              | `public/api/files.json`          | `/memory`        | `MemoryPage`                        | Left **virtual file system** tree. Recursive `TreeNode` rendering; `active: true` highlights the selected file; `id` is the key passed to `entity()`. |
| `entity(id)`       | `EntityResponse`             | `public/api/entity-acme.json`    | `/memory`        | `MemoryPage`                        | Right pane entity viewer: header (`name`, `type`, `path`, `lastUpdated`), `summary` (markdown), `keyFacts` list, `openRisks` bullets, `recentChanges` mini-feed. |
| `provenance()`     | `Record<id, ProvenanceItem>` | `public/api/provenance.json`     | `/memory` drawer | `MemoryPage` → `ProvenanceDrawer`   | Right-side drawer opened when a `KeyFact` is clicked. Shows `claim`, `source`, `section`, `excerpt`, `observed`, `confidence` %, `filesUsed`. Lookup key = `KeyFact.id`. |
| `conflicts()`      | `ConflictsResponse`          | `public/api/conflicts.json`      | `/conflicts`     | `ConflictsPage`                     | One card per `Conflict`: severity badge, side-by-side `sources[]` columns, `why` block, `recommended` action, Accept-A / Accept-B / Merge / Assign buttons. Also drives the "3" badge on the sidebar `Conflicts` item. |
| `graph()`          | `GraphResponse`              | `public/api/graph.json`          | `/graph`         | `GraphPage`                         | Relationship canvas. `nodes[].type` → color via `COLORS` map; `edges[].label` rendered on each connector. Type filter legend reads from `nodes[].type`. |
| `apiContext()`     | `unknown` (agent-owned)      | `public/api/api-context.json`    | `/api-context`   | `ApiContextPage`                    | Entity selector + "Get Context" → tabbed JSON / Markdown viewer with copy-to-clipboard. UI does not introspect fields. |
| `updatePreview()`  | `UpdatePreviewResponse`      | `public/api/update-preview.json` | `/updates`       | `UpdatesPage`                       | Left: `ticket` form (`currentStatus` → `newStatus`, `note`). Right: **Impact Preview** card with `impact.facts`, `impact.files`, `impact.graph`, `impact.risk`. Apply triggers a propagation toast. |
| `changelog()`      | `ChangelogResponse`          | `public/api/changelog.json`      | `/changelog`     | `ChangelogPage`                     | Diff feed grouped by `kind` (fact / file / graph). `from`/`to` render as strikethrough → new; `detail` shown otherwise. Same data also powers the "Recent Changes" panel inside `MemoryPage`. |

**How nested types are consumed**

| Nested interface  | Lives on                            | Rendered by |
|-------------------|--------------------------------------|-------------|
| `SourceItem`      | `SourcesResponse.items[]`            | Source card on `/sources`. |
| `BuildStep`       | `BuildStepsResponse.steps[]`         | Checklist row on `/build`. |
| `TreeNode`        | `FilesResponse.tree[]` (recursive)   | `FileTree` row on `/memory` (folder vs file branch). |
| `KeyFact`         | `EntityResponse.keyFacts[]`          | Fact row on `/memory`; click opens `ProvenanceDrawer`. |
| `RecentChange`    | `EntityResponse.recentChanges[]`     | Per-entity "Recent Changes" mini-feed on `/memory`. |
| `ProvenanceItem`  | `provenance()` map values            | `ProvenanceDrawer` body on `/memory`. |
| `Conflict`        | `ConflictsResponse.items[]`          | Conflict card on `/conflicts`. |
| `ConflictSource`  | `Conflict.sources[]`                 | Side-by-side comparison column on `/conflicts`. |
| `GraphNode`       | `GraphResponse.nodes[]`              | Node on `/graph` canvas; `type` drives color. |
| `GraphEdge`       | `GraphResponse.edges[]`              | Labeled connector on `/graph` canvas. |
| `ChangelogItem`   | `ChangelogResponse.items[]`          | Diff row on `/changelog`. |
| `Confidence`      | `KeyFact.confidence`                 | `<ConfidenceBadge />` in entity viewer (high/medium/low chip). |

Cross-page reuse to be aware of:

- `sources()` — used on `/sources` **and** the header "Synced Nm ago" indicator in `AppLayout`.
- `entity()` — used on `/memory` **and** as the source of truth previewed by `/api-context`.
- `changelog()` — used on `/changelog` **and** mirrored as the "Recent Changes" panel inside `/memory`.
- `conflicts()` — drives `/conflicts` **and** the unread-count badge on the sidebar nav item.

---


## Interfaces

All response and entity types are defined in `src/lib/apiClient.ts` and exported
for use across pages. They are the **contract** between the frontend and any
backend (mock or real). Keep these stable; version them if they need to change.

### Shared primitives

```ts
export type Confidence = "high" | "medium" | "low";
```

A coarse-grained confidence band used by `KeyFact` and rendered by
`<ConfidenceBadge />`. Numeric per-claim confidence (0–1) lives on
`ProvenanceItem.confidence` and `ConflictSource.confidence` instead.

---

### Sources — `api.sources()`

Powers the `/sources` panel.

```ts
interface SourceItem {
  id: string;          // stable key, e.g. "email"
  name: string;        // display name, e.g. "Email"
  icon: string;        // lucide icon name
  count: number;       // total records ingested from this source
  newCount: number;    // records added since last sync (drives "+N new" badge)
  color: string;       // semantic token name for the card accent
}

interface SourcesResponse {
  lastSyncedMinutesAgo: number;   // header "Synced Nm ago"
  totalRecords: number;           // KPI on the Sources page
  items: SourceItem[];            // grid of source cards
}
```

---

### Build pipeline — `api.buildSteps()`

Powers the `/build` animated checklist.

```ts
interface BuildStep {
  id: string;          // stable key, e.g. "extract-entities"
  label: string;       // step title
  detail: string;      // one-line subtitle shown under the label
  done: boolean;       // checked / spinning state
}

interface BuildStepsResponse {
  progress: number;    // 0–100, drives the top progress bar
  steps: BuildStep[];  // ordered pipeline steps
}
```

---

### Memory file system — `api.files()`

Powers the left tree on `/memory`.

```ts
interface TreeNode {
  name: string;                 // node label
  type: "file" | "folder";
  id?: string;                  // entity id when type === "file"
  active?: boolean;             // currently selected node
  open?: boolean;               // initial expanded state for folders
  children?: TreeNode[];        // recursive folder contents
}

interface FilesResponse {
  tree: TreeNode[];             // root-level nodes
}
```

The tree is recursive: folders contain `children`, files terminate the branch
and carry the `id` used to look up the entity.

---

### Entity viewer — `api.entity(id)`

Powers the right pane on `/memory`. One markdown-style record per entity.

```ts
interface KeyFact {
  id: string;                   // unique within the entity, used to open provenance
  label: string;                // human label, e.g. "MRR"
  value: string;                // displayed value, e.g. "$48,000"
  confidence: Confidence;       // drives the badge color
}

interface RecentChange {
  kind: "fact" | "file" | "graph";
  title: string;                // headline of the change
  detail?: string;              // optional supporting line
  from?: string;                // previous value (for diff rendering)
  to?: string;                  // new value (for diff rendering)
}

interface EntityResponse {
  id: string;                   // matches TreeNode.id
  path: string;                 // virtual FS path, e.g. "/customers/acme.md"
  name: string;                 // display name
  type: string;                 // "Customer", "Person", "Product", …
  lastUpdated: string;          // ISO or human string
  summary: string;              // markdown-rendered intro paragraph
  keyFacts: KeyFact[];          // structured facts shown as a list
  openRisks: string[];          // bulleted risk items
  recentChanges: RecentChange[];// per-entity changelog excerpt
}
```

---

### Fact provenance — `api.provenance()`

Powers the right drawer that opens when a `KeyFact` is clicked. The response
is a map keyed by `KeyFact.id`.

```ts
interface ProvenanceItem {
  claim: string;       // the asserted statement, e.g. "MRR is $48,000"
  source: string;      // source system, e.g. "Stripe export"
  section: string;     // location within the source, e.g. "March 2025 invoices"
  excerpt: string;     // verbatim snippet supporting the claim
  observed: string;    // when the evidence was observed
  confidence: number;  // 0–1, rendered as a percentage
  filesUsed: number;   // how many files contributed to the claim
}

// Response shape:
type ProvenanceResponse = Record<string /* KeyFact.id */, ProvenanceItem>;
```

---

### Conflicts — `api.conflicts()`

Powers `/conflicts` resolution cards.

```ts
interface ConflictSource {
  label: string;       // source name, e.g. "CRM"
  ref: string;         // record reference, e.g. "Deal #4821"
  claim: string;       // what this source asserts
  observed: string;    // when it was observed
  confidence: number;  // 0–1
}

interface Conflict {
  id: string;
  severity: "HIGH" | "MEDIUM" | "LOW";  // drives badge + sort order
  title: string;                         // human headline
  sources: ConflictSource[];             // typically 2 for side-by-side compare
  why: string;                           // "why this matters" copy
  recommended: string;                   // suggested resolution
}

interface ConflictsResponse {
  items: Conflict[];
}
```

---

### Knowledge graph — `api.graph()`

Powers `/graph`.

```ts
interface GraphNode {
  id: string;          // unique node id
  type: string;        // "Person" | "Customer" | "Product" | "Policy" | "Ticket" | "Project"
  label: string;       // displayed label
}

interface GraphEdge {
  from: string;        // GraphNode.id
  to: string;          // GraphNode.id
  label: string;       // relationship label, e.g. "owns", "blocks"
}

interface GraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
}
```

Node `type` drives the color class lookup in `GraphPage`. Add a new type by
extending the `COLORS` map there.

---

### Update preview — `api.updatePreview()`

Powers the `/updates` impact-preview panel.

```ts
interface UpdatePreviewResponse {
  ticket: {
    id: string;            // ticket reference, e.g. "TCK-204"
    title: string;         // ticket title
    currentStatus: string; // status before the change
    newStatus: string;     // proposed new status
    note: string;          // free-text note attached to the update
    updateTime: string;    // when the change would be applied
  };
  impact: {
    facts: string;         // human summary of fact-level impact
    files: string;         // memory-file impact
    graph: string;         // graph impact (edges added/removed)
    risk: string;          // risk-level impact
  };
}
```

---

### API context — `api.apiContext()`

Powers `/api-context`. The shape is intentionally **`unknown`** because this
endpoint returns the structured payload an external agent would consume — it
is the contract owned by the agent, not by this UI. The page renders it as
JSON or Markdown without inspecting individual fields.

```ts
api.apiContext: () => Promise<unknown>;
```

---

### Changelog — `api.changelog()`

Powers `/changelog` and the "Recent Changes" panel inside `/memory`.

```ts
interface ChangelogItem {
  kind: "fact" | "file" | "graph";  // drives the icon and grouping
  title: string;                     // headline of the change
  from?: string;                     // previous value (for strikethrough diff)
  to?: string;                       // new value
  detail?: string;                   // optional supporting line
  when: string;                      // ISO or human timestamp
}

interface ChangelogResponse {
  items: ChangelogItem[];            // newest first
}
```

`ChangelogItem` and `RecentChange` (on `EntityResponse`) are intentionally
similar but distinct: `RecentChange` is scoped to a single entity, while
`ChangelogItem` is the global feed and adds a `when` timestamp.

---

## Example responses

Real payloads served from `public/api/*.json` — these are the exact shapes the
frontend consumes today and the contract a real backend should match.

### `GET /sources` → `SourcesResponse`

```json
{
  "lastSyncedMinutesAgo": 1,
  "totalRecords": 34,
  "items": [
    { "id": "email",    "name": "Emails",            "icon": "mail",          "count": 6, "newCount": 2, "color": "info" },
    { "id": "crm",      "name": "CRM Records",       "icon": "database",      "count": 5, "newCount": 1, "color": "success" },
    { "id": "hr",       "name": "HR Records",        "icon": "users",         "count": 4, "newCount": 0, "color": "warning" },
    { "id": "policies", "name": "Policy Documents",  "icon": "fileText",      "count": 3, "newCount": 0, "color": "primary" },
    { "id": "slack",    "name": "Workspace (Slack)", "icon": "messageSquare", "count": 7, "newCount": 3, "color": "primary" },
    { "id": "tickets",  "name": "IT Service Tickets","icon": "ticket",        "count": 6, "newCount": 1, "color": "destructive" },
    { "id": "business", "name": "Business Records",  "icon": "briefcase",     "count": 3, "newCount": 0, "color": "info" }
  ]
}
```

---

### `GET /build-steps` → `BuildStepsResponse`

```json
{
  "progress": 100,
  "steps": [
    { "id": "normalize",     "label": "Normalize source records",   "detail": "34 / 34",   "done": true },
    { "id": "entities",      "label": "Extract entities",           "detail": "19 found",  "done": true },
    { "id": "facts",         "label": "Extract facts",              "detail": "67 found",  "done": true },
    { "id": "relationships", "label": "Identify relationships",     "detail": "42 created","done": true },
    { "id": "conflicts",     "label": "Detect conflicts",           "detail": "3 found",   "done": true },
    { "id": "files",         "label": "Generate memory files",      "detail": "23 created","done": true },
    { "id": "graph",         "label": "Build knowledge graph",      "detail": "100%",      "done": true },
    { "id": "context",       "label": "Create AI context endpoints","detail": "100%",      "done": true }
  ]
}
```

---

### `GET /files` → `FilesResponse`

Recursive tree. Folders carry `children`; files terminate the branch and carry
the `id` used to look up the entity. `active` and `open` are UI hints.

```json
{
  "tree": [
    {
      "name": "company",
      "type": "folder",
      "children": [
        {
          "name": "customers",
          "type": "folder",
          "open": true,
          "children": [
            { "name": "acme-corp.md", "type": "file", "id": "customer.acme-corp", "active": true },
            { "name": "globex.md",    "type": "file", "id": "customer.globex" }
          ]
        },
        {
          "name": "policies",
          "type": "folder",
          "children": [
            { "name": "security-review-policy.md",  "type": "file", "id": "policy.sec_policy_R1" },
            { "name": "renewal-approval-policy.md", "type": "file", "id": "policy.renewal_R1" }
          ]
        }
      ]
    }
  ]
}
```

---

### `GET /entities/{id}` → `EntityResponse`

```json
{
  "id": "customer.acme-corp",
  "path": "/company/customers/acme-corp.md",
  "name": "ACME Corp",
  "type": "Customer",
  "lastUpdated": "2 min ago",
  "summary": "ACME Corp is an enterprise customer using Analytics Suite. The Q3 renewal is at risk because security review approval is unresolved and a dashboard latency issue was reported.",
  "keyFacts": [
    { "id": "fact_owner",     "label": "Account owner",                            "value": "Anna Meyer",      "confidence": "high" },
    { "id": "fact_product",   "label": "Product",                                  "value": "Analytics Suite", "confidence": "high" },
    { "id": "fact_renewal",   "label": "Renewal date",                             "value": "2026-08-31",      "confidence": "high" },
    { "id": "fact_status",    "label": "Renewal status",                           "value": "Conflicted",      "confidence": "medium" },
    { "id": "fact_secreview", "label": "Security review required before renewal",  "value": "",                "confidence": "high" },
    { "id": "fact_latency",   "label": "Dashboard latency issue",                  "value": "Open",            "confidence": "medium" }
  ],
  "openRisks": [
    "Renewal may be blocked by missing security review.",
    "Customer reported dashboard latency issues."
  ],
  "recentChanges": [
    { "kind": "fact",  "title": "Fact updated",  "detail": "Dashboard latency issue", "from": "Open", "to": "Resolved" },
    { "kind": "file",  "title": "File updated",  "detail": "/customers/acme-corp.md" },
    { "kind": "graph", "title": "Graph updated", "detail": "INC-882 no longer blocks ACME Renewal Q3" }
  ]
}
```

---

### `GET /provenance` → `Record<KeyFact.id, ProvenanceItem>`

Keyed by `KeyFact.id` so the drawer can do an O(1) lookup when a fact is
clicked.

```json
{
  "fact_secreview": {
    "claim":      "Security review is required before ACME renewal can be completed.",
    "source":     "security-review-policy.md",
    "section":    "Enterprise customer renewals",
    "excerpt":    "All enterprise renewals above €100k require security review approval before signature.",
    "observed":   "2026-04-24 09:12",
    "confidence": 0.96,
    "filesUsed":  3
  },
  "fact_latency": {
    "claim":      "Dashboard latency issue reported by customer.",
    "source":     "tickets/INC-882.json",
    "section":    "Description",
    "excerpt":    "Customer reports dashboards loading > 8s after Q2 update.",
    "observed":   "2026-04-22 14:30",
    "confidence": 0.88,
    "filesUsed":  2
  }
}
```

---

### `GET /conflicts` → `ConflictsResponse`

```json
{
  "items": [
    {
      "id": "conf_1",
      "severity": "HIGH",
      "title": "ACME renewal status",
      "sources": [
        { "label": "CRM",   "ref": "deal_431",   "claim": "Renewal on track",                                       "observed": "2026-04-23 10:10", "confidence": 0.92 },
        { "label": "Email", "ref": "thread_119", "claim": "Renewal is blocked until security review is complete",   "observed": "2026-04-24 14:32", "confidence": 0.87 }
      ],
      "why":         "These sources disagree on the renewal status. This impacts revenue forecasting and customer communication.",
      "recommended": "Human review required"
    },
    {
      "id": "conf_2",
      "severity": "MEDIUM",
      "title": "Account owner email",
      "sources": [
        { "label": "HR",  "ref": "hr.emp_12", "claim": "anna.meyer@company.com", "observed": "2026-03-01", "confidence": 0.99 },
        { "label": "CRM", "ref": "deal_431",  "claim": "a.meyer@company.com",    "observed": "2026-04-12", "confidence": 0.71 }
      ],
      "why":         "Likely formatting drift in CRM. Low impact, but agents will pick the wrong identity.",
      "recommended": "Auto-merge with HR as source of truth"
    }
  ]
}
```

---

### `GET /graph` → `GraphResponse`

```json
{
  "nodes": [
    { "id": "anna",    "type": "Person",   "label": "Anna Meyer" },
    { "id": "acme",    "type": "Customer", "label": "ACME Corp" },
    { "id": "product", "type": "Product",  "label": "Analytics Suite" },
    { "id": "policy",  "type": "Policy",   "label": "Security Review" },
    { "id": "ticket",  "type": "Ticket",   "label": "INC-882 Dashboard Latency" },
    { "id": "project", "type": "Project",  "label": "ACME Renewal Q3" }
  ],
  "edges": [
    { "from": "anna",    "to": "acme",    "label": "owns account" },
    { "from": "acme",    "to": "product", "label": "uses" },
    { "from": "acme",    "to": "policy",  "label": "governed by" },
    { "from": "ticket",  "to": "product", "label": "depends on" },
    { "from": "project", "to": "ticket",  "label": "affected by" },
    { "from": "project", "to": "acme",    "label": "for" }
  ]
}
```

---

### `POST /updates/preview` → `UpdatePreviewResponse`

```json
{
  "ticket": {
    "id":            "INC-882",
    "title":         "Dashboard latency issue",
    "currentStatus": "Open",
    "newStatus":     "Resolved",
    "note":          "Customer confirmed the issue has been fixed after UI optimization.",
    "updateTime":    "2026-04-25 11:20"
  },
  "impact": {
    "facts": "2 will change",
    "files": "3 will update",
    "graph": "2 relationships will change",
    "risk":  "ACME operational risk will decrease"
  }
}
```

---

### `GET /changelog` → `ChangelogResponse`

Newest first. `from`/`to` render as a strikethrough diff; `detail` is shown
when the change isn't a value swap.

```json
{
  "items": [
    { "kind": "fact",  "title": "Dashboard latency issue",                    "from": "Open",       "to": "Resolved",  "when": "2 min ago" },
    { "kind": "file",  "title": "/customers/acme-corp.md",                    "detail": "Updated open risks",          "when": "2 min ago" },
    { "kind": "graph", "title": "INC-882 no longer blocks ACME Renewal Q3",                                            "when": "2 min ago" },
    { "kind": "fact",  "title": "Renewal status",                             "from": "Conflicted", "to": "On track",  "when": "5 min ago" },
    { "kind": "file",  "title": "/projects/acme-renewal-Q3.md",               "detail": "Risk lowered",                "when": "5 min ago" }
  ]
}
```

---

## Design system



```css
/* src/index.css */
:root {
  --background: 240 20% 6%;          /* near-black #0B0B12 */
  --foreground: 0 0% 98%;
  --card:       240 17% 10%;         /* panel #13131C */
  --secondary:  240 14% 14%;         /* surface #191925 */
  --primary:    252 95% 68%;         /* violet #7C5CFF */
  --border:     240 10% 18%;
  --muted-foreground: 240 5% 65%;
}
```

Rules:

- Use semantic Tailwind tokens (`bg-background`, `text-foreground`,
  `border-border`, `bg-primary`) — **never** `bg-[#0B0B12]` or `text-white`.
- Type scale is dense (13–14px body). Headings are tight, weight-driven.
- Hairline borders (`border border-border`) over heavy shadows.
- Reuse shadcn primitives: `sidebar`, `card`, `badge`, `dialog`, `tabs`,
  `table`, `tooltip`, `sonner`.
- Confidence is always rendered through `<ConfidenceBadge />`.

---

## Wiring a real backend

The Python pipeline produces the same shapes as the fixtures. To wire it up:

1. Stand up the pipeline behind any HTTP server (FastAPI, Flask, Cloudflare
   Worker, edge function, etc.).
2. Edit **only** `src/lib/apiClient.ts`:
   ```ts
   const BASE = import.meta.env.VITE_API_BASE ?? "/api";
   async function get<T>(path: string): Promise<T> {
     const res = await fetch(`${BASE}${path}`, { credentials: "include" });
     if (!res.ok) throw new Error(`Failed to fetch ${path}: ${res.status}`);
     return res.json() as Promise<T>;
   }
   ```
3. Rename routes to match your backend (e.g. `"/sources"` instead of
   `"/sources.json"`).
4. Delete `public/api/` once you no longer need the fixtures.

No page or component should need to change.

---

## Conventions

- **Routing** — `react-router-dom` v6, all routes registered in `src/App.tsx`.
- **State** — server state goes through React Query; UI state stays local.
  Avoid global stores until there's a real reason.
- **Components** — small, focused files. Page-specific pieces live next to
  the page; cross-cutting pieces live in `components/common/`.
- **Imports** — use the `@/` alias (`@/components/...`, `@/lib/...`).
- **Tests** — Vitest under `src/test/`. Run `bunx vitest run`.
- **Don't** put business logic in components for UI-only changes — keep
  presentation and data-shaping clearly separated.

---

## Roadmap

Out of scope for v1 (intentionally):

- Real authentication and multi-tenant workspaces
- Persistence of edits made in the UI (Accept-A, merged facts, etc.)
- A working ⌘K command palette
- Custom force-directed graph layout
- Real-time sync indicators

These are placeholders in the current shell and become trivial once the
pipeline backend is connected.

---

## License

Internal / unreleased. © FactoryMemory.
