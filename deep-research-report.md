# FactoryMemory deep research and build plan

## Challenge

Most AI systems still reconstruct company reality at runtime: they pull scattered facts from mail, CRM, policies, tickets, docs, and chat, then hope the prompt is good enough. That does not scale.

In this track, you do not start with an agent. You start with company data. We provide a simulated enterprise dataset including email, CRM, HR, policy documents, collaboration/workspace data, IT service data, and business records. Your job is to turn that raw company state into a real, inspectable context base AI can work with and collaborate on top of.

This track starts with unstructured and semi-structured internal company data. It ends with a virtual file system plus graph that makes this company legible to both machines and humans.

**Your Goal**

Build a system that turns the dataset into a structured company memory:

- a virtual file system that documents the business: static data (employees, customers, products), procedural knowledge (processes, SOPs, rules), and trajectory information (tasks, projects, progress)
- explicit references both inside and outside the graph: links to other files, and links to the underlying source records where the information comes from
- interface(s) that enable AI systems to efficiently retrieve context and both business users and AI systems to inspect, validate, edit, and extend the company memory

**Criteria for a strong solution**

- generalize beyond the provided dataset and data format
- resolve easy information conflicts automatically and involve humans where ambiguity actually matters
- preserve provenance at the fact level and update automatically when source facts change

This is not a challenge about dumping markdown into folders or building a documentation chatbot. It is about designing a context base that is explainable, editable, robust under change, and useful in practice. Involve humans when it matters, and take over their work as much as possible where it does not.

**Other Product Thoughts**

- cover both graph construction and retrieval
- treat the virtual file system as a product surface, not just storage
- optimize for long-term maintainability by humans and machines; however, the goal shall be achieved

---

## Project plan

The strongest reading of this brief is not “build a smarter RAG agent”, but “compile messy company state into a maintained knowledge product”. Recent knowledge-graph construction work treats heterogeneous, semi-structured and unstructured sources as a natural fit for graph-based integration because graphs are schema-flexible, can carry origin and temporal metadata, and need explicit support for incremental maintenance; at the same time, entity["organization","Microsoft Research","research lab"]’s GraphRAG research and documentation separate entity-centred local retrieval from broader corpus-level global retrieval, which is exactly the distinction this hackathon brief is pushing you towards. FactoryMemory should therefore be a graph-backed company memory with generated, inspectable files on top, not a chatbot with a folder icon. citeturn8view0turn0search1turn7search1turn6search19

**Product summary**

FactoryMemory is a context-base compiler. It ingests raw internal source records, normalises them, extracts entities and facts, resolves duplicates, scores and links evidence, builds a labelled property graph, and then generates a virtual company file system as a human-readable projection of that graph. The graph is the machine-readable structure; the file system is the human-readable surface; fact-level provenance is the trust layer; conflict routing is the human safety valve; retrieval is the AI interface.

The core product object is not a Markdown file. It is a **fact with provenance**. Files, summaries, graph neighbourhoods, and AI context payloads are all projections of the same canonical fact set.

**Winning hackathon narrative**

The winning story is: **“We made a company legible.”** The fastest way to communicate that is to show four states in sequence:

1. raw, messy source records;
2. compiled company memory;
3. one fact traced all the way back to its source;
4. one source update propagating through memory, graph, and risk status.

That narrative maps cleanly to the three judging criteria: **provenance at the fact level** (step 3), **automatic update propagation** (step 4), and **conflict resolution with human escalation** as the throughline. The generalization criterion is addressed by making the Python bridge the only extension point — adding a new source type requires no frontend changes.

**MVP scope**

| Ship in the MVP | Keep for stretch | Deliberately out |
|---|---|---|
| Ingest mock JSON/text records for email, CRM, HR, policy, workspace, ticket, business records | Optional LLM extraction fallback | Live integrations |
| Build canonical entities, facts, relationships, conflicts | Global/community summarisation | Auth and permissions |
| Generate `/company/...` virtual file tree | Editable write-back to source systems | Full-text search infrastructure |
| Render `/customers/acme-corp.md` with clickable facts | PROV-JSONLD export | Real graph database |
| Fact-level provenance drawer | Multi-user collaboration | Generic chatbot shell |
| Graph neighbourhood view for ACME | Graph analytics beyond neighbourhoods | Full document editing workflow |
| Review queue with one resolvable and one escalated conflict | Rich diff timeline across many versions | Enterprise-grade sync engine |
| Source update flow with before/after diff | Role-aware context policies | Generic Markdown dump |
| Novel source type via Python bridge (generalization proof, TASK-20) | Additional source adapters | Live system integrations |

**Non-goals**

Do not build a documentation bot. Do not build a generic RAG chat interface. Do not implement a full RDF store, permissions system, or multi-tenant backend. Do not depend on an LLM for every extraction step. Do not let generated Markdown become the source of truth.

**Fastest realistic stack**

For a local, demo-first hackathon build, the best default is **Vite + React + TypeScript** rather than Next.js. Vite’s official docs emphasise fast startup and extremely fast HMR, while Next.js explicitly positions itself as a broader full-stack React framework whose App Router uses Server Components, Suspense, and Server Functions. That extra surface area is useful in production, but it is unnecessary ceremony for a single-machine demo unless you explicitly need server-side routing, auth, or deployment-specific features. citeturn0search2turn3search0turn3search8

Use **Tailwind CSS** for speed and polish, **React Flow** for the graph and review-oriented node UI, **react-markdown** for file rendering, **JSON Schema + Ajv** for schema validation, and **Vitest** for smoke tests. Tailwind remains utility-first and Tailwind v4 is positioned by its maintainers as a performance- and flexibility-focused release; React Flow supports custom nodes and custom edges, keyboard and screen-reader accessibility, and publishes MIT-licensed examples; react-markdown safely renders Markdown strings to React elements; JSON Schema provides a declarative validation language; Ajv compiles those schemas into efficient validators; and Vitest is explicitly powered by Vite. citeturn1search1turn1search5turn0search3turn0search11turn7search2turn3search23turn3search1turn2search3turn5search16turn5search7

For persistence, keep the canonical dataset in local JSON files and in-memory stores during the demo. Use `localStorage` only for harmless UX persistence such as selected tab, open file, and demo snapshot choice, because it persists across browser sessions. If you later need file-based save/load without spinning up a server, SQLite remains self-contained, serverless, and zero-configuration. citeturn5search2turn5search9

For app state, start with React hooks and a single `useReducer`-driven app store. React’s current docs highlight `useState` and `useReducer` as the built-in state primitives; if cross-panel state subscriptions become awkward, add Zustand later rather than at the start. citeturn1search6turn3search2

**System architecture**

Use a labelled property graph in JSON for the MVP. The Leipzig survey explicitly contrasts RDF triples with property graphs’ labelled vertices, labelled edges, and attachable properties, and it also calls out origin metadata, transformation metadata, temporal analysis, and versioning as desirable capabilities for knowledge-graph construction. That maps directly to a TypeScript-first local graph model that you can render in the browser today and export later if needed. citeturn8view0

The architecture should be:

`Source records` → `normalisation` → `entity/fact candidate extraction` → `entity resolution` → `fact graph` → `conflict detection + authority rules` → `memory-file generation` → `context retrieval views` → `human review/update propagation`

The provenance model should explicitly borrow from entity["organization","World Wide Web Consortium","web standards consortium"] PROV: **entity**, **activity**, and **agent**. PROV-DM is domain-agnostic and extensible, PROV-O formalises the model for interchange, PROV-JSON is designed as a compact representation suitable for web services and clients, and PROV-JSONLD was submitted specifically as a JavaScript-friendly provenance serialisation for lightweight web applications. In practice, that means every fact should know: which source entity it came from, which extraction or resolution activity produced it, and which source system or human agent asserted it. citeturn0search0turn7search7turn7search3turn7search10

For extensibility, borrow the idea of metadata “facets” from OpenLineage. The standard’s core model is intentionally extensible through facets, and that is a useful pattern for attaching authority, freshness, conflict, or resolver metadata to facts and relationships without destabilising the core schema. citeturn1search0turn1search4

For retrieval, implement **local retrieval now** and leave **global retrieval as stretch**. GraphRAG’s official docs describe local search as combining structured graph data with unstructured source text for entity-specific questions, while global search works over community reports in a map-reduce style. For a 24-hour hackathon, implement the local mode well: `getContext(entityId)` should return the selected entity, its most important facts, 1-hop and 2-hop neighbours, supporting source excerpts, active conflicts, and a generated summary. Do not attempt full community detection and global map-reduce unless everything else is already done. citeturn7search1turn6search19turn6search0turn7search11

**Data model**

The schema below is intentionally minimal, but it already supports provenance, conflict status, versioning, reverse dependency tracking, and generated file projections. It is designed to validate cleanly with JSON Schema and Ajv. citeturn2search3turn5search16

```ts
type SourceType='email'|'crm'|'hr'|'policy'|'workspace'|'ticket'|'business_record'
type EntityType='person'|'customer'|'product'|'policy'|'process'|'project'|'task'|'ticket'|'department'
type FactStatus='active'|'stale'|'conflicted'|'superseded'|'needs_review'
type ConflictSeverity='low'|'medium'|'high'
type ReviewStatus='open'|'resolved'|'ignored'

type SourceRecord={
  id:string
  type:SourceType
  title:string
  content:string
  structuredFields?:Record<string,unknown>
  timestamp:string
  authorOrSystem:string
  reliability:number
  path:string
}

type SourceRef={
  sourceId:string
  sourceType:SourceType
  field?:string
  excerpt?:string
  observedAt:string
  confidence:number
  prov:{
    entityId:string
    activityId?:string
    agentId?:string
  }
  facets?:{
    authorityScore?:number
    freshnessHours?:number
    resolver?:string
    notes?:string[]
  }
}

type Entity={
  id:string
  type:EntityType
  name:string
  aliases:string[]
  description?:string
  confidence:number
  sourceIds:string[]
  canonicalPath:string
}

type Fact={
  id:string
  entityId:string
  claim:string
  attribute:string
  value:string|number|boolean|Record<string,unknown>
  confidence:number
  sourceRefs:SourceRef[]
  status:FactStatus
  authorityWinner?:string
  lastSeen:string
  updatedAt:string
  version:number
}

type Relationship={
  id:string
  sourceEntityId:string
  targetEntityId:string
  type:string
  claim:string
  confidence:number
  sourceRefs:SourceRef[]
  status:FactStatus
  updatedAt:string
}

type Conflict={
  id:string
  entityId:string
  attribute:string
  competingFactIds:string[]
  severity:ConflictSeverity
  resolutionStrategy:'auto'|'human_review'
  status:ReviewStatus
  recommendedAction:string
  rationale:string
}

type MemoryFile={
  path:string
  entityId:string
  title:string
  markdownContent:string
  factIds:string[]
  relatedPaths:string[]
  sourceRefs:SourceRef[]
  updatedAt:string
  confidence:number
}

type ReverseIndex={
  sourceToFacts:Record<string,string[]>
  sourceToEntities:Record<string,string[]>
  entityToFiles:Record<string,string[]>
  factToFiles:Record<string,string[]>
}

type MemorySnapshot={
  generatedAt:string
  sourceRecords:Record<string,SourceRecord>
  entities:Record<string,Entity>
  facts:Record<string,Fact>
  relationships:Record<string,Relationship>
  conflicts:Record<string,Conflict>
  files:Record<string,MemoryFile>
  reverseIndex:ReverseIndex
}
```

**Folder structure**

```text
/src
  /app
  /components
    AppShell.tsx
    Sidebar.tsx
    FileTree.tsx
    MemoryFileView.tsx
    FactChip.tsx
    ProvenancePanel.tsx
    GraphView.tsx
    ConflictQueue.tsx
    SourceTable.tsx
    UpdateDiffModal.tsx
    ContextApiView.tsx
  /data
    /raw
      emails.json
      crm.json
      hr.json
      policies.json
      workspace.json
      tickets.json
      business-records.json
    /updates
      ticket-resolved.json
      security-review-complete.json
  /lib
    /schema
      source-record.schema.json
      memory-snapshot.schema.json
      validators.ts
      types.ts
    /ingestion
      normalise.ts
      adapters.ts
    /extraction
      entity-candidates.ts
      fact-candidates.ts
      relationship-candidates.ts
    /entity-resolution
      resolve.ts
      alias-map.ts
    /graph
      build-graph.ts
      reverse-index.ts
      layout.ts
    /conflicts
      detect.ts
      resolve.ts
      authority-map.ts
    /memory-files
      generate.ts
      templates.ts
      renderers.ts
    /retrieval
      get-context.ts
      search-memory.ts
      neighbourhood.ts
    /state
      store.ts
      actions.ts
      selectors.ts
    /utils
      ids.ts
      time.ts
      diff.ts
      scores.ts
  /tests
    schema.test.ts
    build-memory.test.ts
    source-update.test.ts
```

**Component structure**

| Component | Responsibility |
|---|---|
| `AppShell` | Three-pane layout, tab routing, shared state wiring |
| `Sidebar` | Primary navigation and top-level entity folders |
| `FileTree` | Virtual file system tree and open-file selection |
| `MemoryFileView` | Markdown-like document rendering with embedded fact chips |
| `FactChip` | Confidence, freshness, conflict, linked-source badge |
| `ProvenancePanel` | Fact evidence, source excerpt, timestamps, review actions |
| `GraphView` | Node-link graph with clickable nodes and highlighted conflicts |
| `ConflictQueue` | Open conflicts, stale facts, suggested merges |
| `SourceTable` | Raw source records and update simulation controls |
| `UpdateDiffModal` | Before/after impact on facts, files, edges |
| `ContextApiView` | AI-readable context payload preview for selected entity |

**API and function design**

| Function | Purpose | Output |
|---|---|---|
| `ingestSources(sources)` | Validate and normalise raw records | `SourceRecord[]` |
| `extractEntities(sources)` | Produce entity candidates from all source types | candidate entities |
| `extractFacts(sources, entities)` | Produce canonical fact candidates and evidence | candidate facts |
| `resolveEntities(entities)` | Alias resolution and canonical IDs | resolved entities |
| `buildGraph(entities, facts, relationships)` | Build canonical graph store | graph objects + reverse index |
| `generateMemoryFiles(graph, facts)` | Project graph into file system | `MemoryFile[]` |
| `detectConflicts(facts)` | Group competing values and assign strategy | `Conflict[]` |
| `resolveConflict(conflictId, resolution)` | Accept, merge, or escalate a conflict | updated snapshot |
| `updateSource(sourceId, newContent)` | Replace a source record or apply a patch | updated source record |
| `rebuildAffectedMemory(sourceId)` | Recompute impacted facts/entities/files only | diff + new snapshot |
| `getContext(entityId)` | AI-oriented local context bundle | summary + facts + evidence |
| `searchMemory(query)` | Search names, aliases, claims, titles | ranked hits |
| `getGraphNeighborhood(entityId)` | Return 1-hop and 2-hop neighbourhood | nodes + edges |

**Mock dataset design**

Make the dataset small enough to understand in one glance, but rich enough to prove generalisation. I would aim for **28–36 total records** across seven source types.

| Source type | Suggested count | Primary purpose |
|---|---:|---|
| Email | 6 | conversational updates, soft overrides, approvals |
| CRM | 5 | customer records, owner, renewal date, status |
| HR | 4 | employee profile, title, manager, department |
| Policy | 3 | binding rules and obligations |
| Workspace/chat | 6 | project/task/status chatter |
| Ticket | 5 | operational incidents and resolution state |
| Business record | 3 | project tracker, product catalogue, account mappings |

Use one central narrative spine and two smaller side narratives:

- **Spine:** ACME renewal, blocked by a security review while CRM still says “on track”.
- **Side thread:** a ticket for dashboard latency flips from open to resolved in the update event.
- **Side thread:** an employee title or department changes between HR and workspace chatter, which should auto-resolve to HR.

That gives you:
- one **human-review conflict**,
- one **auto-resolved conflict**,
- one **source-update propagation** moment,
- one **graph neighbourhood** rich enough to browse.

**Core algorithms and heuristics**

Hybrid extraction is the right compromise. GraphRAG demonstrates that you can extract structured data from unstructured text, but human-reviewed KG tools such as CleanGraph and WAKA exist precisely because automatic graph construction produces noisy triples that need CRUD, refinement, and correction. Uncertainty surveys in KG construction also argue for carrying confidence and unresolved ambiguity through the pipeline instead of collapsing everything into a single brittle truth too early. For a hackathon, deterministic parsers and explicit authority rules should be the default, with optional LLM fallback only for free-text summaries. citeturn6search0turn2search0turn2search11turn6search6

| Step | MVP approach | Notes |
|---|---|---|
| Normalisation | Map every raw record into `SourceRecord` | One adapter per source type |
| Entity extraction | Regex + aliases + structured field parsing | Prefer deterministic extraction on demo data |
| Entity resolution | Lowercase normalisation, alias dictionary, exact-and-near match | Manual alias map seeded for known entities |
| Fact extraction | Attribute-specific extractors per type | Preserve source excerpt and field name |
| Relationship extraction | Small set of verbs: owns, uses, blocked_by, governed_by, depends_on, belongs_to | Enough for graph legibility |
| Authority scoring | Per attribute, not global | HR wins on job title; CRM wins on renewal date; policy wins on obligations; ticket wins on incident status |
| Conflict detection | Same entity + same attribute + different surviving values | Route by severity and authority gap |
| Auto-resolution | Strong authority lead or newer authoritative source | Mark loser fact as superseded, not deleted |
| Human review | Material business ambiguity | Keep both facts visible until resolution |
| Update propagation | Reverse index from source → facts/entities/files | Recompute only impacted paths |
| Retrieval | Local entity pack only | Summary + top facts + neighbours + cited evidence |

A practical authority map:

- `person.title`, `person.department`, `person.manager` → **HR > business_record > workspace > email**
- `customer.accountOwner`, `customer.renewalDate`, `customer.crmStatus` → **CRM > business_record > email > workspace**
- `ticket.status`, `ticket.priority`, `ticket.assignee` → **ticket > workspace > email**
- `policy.requirement` → **policy > business_record > email**
- `project.status`, `task.owner`, `task.deadline` → **business_record/workspace > email**

**UI screens**

The judge-facing graph should prioritise custom product UI over graph-theory depth. React Flow is a better default because it is built for custom node-based interfaces, custom edges, and accessible keyboard/screen-reader interaction; Cytoscape.js is stronger when graph analysis itself is the product, because it brings graph-theory algorithms such as BFS and DFS. For this demo, the graph is a product surface, not a research tool, so React Flow should be the main canvas and Cytoscape should stay a stretch option. citeturn0search3turn0search11turn7search2turn1search3turn1search13

| Screen | What must be visible | Key interaction |
|---|---|---|
| Company Memory | File tree, selected file, related files | Open `/customers/acme-corp.md` |
| Sources | Raw records list, filter by type, apply update | Trigger source update |
| Graph | ACME neighbourhood with badges | Click node to open file |
| Conflicts | Open queue with severity and action buttons | Accept, merge, escalate |
| Review Queue | Same queue plus stale and low-confidence facts | Triage items |
| API Context | JSON preview from `getContext(entityId)` | Show AI-ready payload |

The three-pane layout should stay consistent throughout:
- **left:** navigation + file tree,
- **centre:** selected file or graph,
- **right:** provenance and review drawer.

That consistency makes the demo feel productised.

## Implementation backlog

The schedule below assumes one strong builder or two coordinated builders. If you have three people, split **data pipeline**, **UI**, and **graph/provenance** in parallel after the schema is locked.

**24-hour build schedule**

| Time block | Focus | Outcome |
|---|---|---|
| Opening sprint | Lock architecture, schema, data story | Types, authority map, dataset spine agreed |
| Early build | Scaffold app and seed dataset | App boots, mock records load |
| Morning core | Ingestion, extraction, entity resolution | Canonical entities and facts exist |
| Midday core | Graph build and memory-file generation | `/company/...` file tree renders |
| Afternoon UI | App shell, file tree, memory file view | ACME file opens and reads cleanly |
| Late afternoon trust layer | Provenance panel and conflict queue | Fact click shows evidence |
| Evening graph | Graph neighbourhood and node interactions | ACME graph is demoable |
| Night update flow | Source update, reverse index, diff | One update propagates end-to-end |
| Final hours | Smoke tests, empty states, copy polish, pitch rehearsal | Stable demo narrative |

**Prioritised implementation tasks**

| Task | Priority | Acceptance criteria |
|---|---|---|
| Scaffold Vite/React/TS/Tailwind app shell | P0 | App runs locally; dark sidebar/light workspace appears; tabs work |
| Define core TypeScript types and JSON Schemas | P0 | All record types validate; invalid mock record fails cleanly |
| Seed realistic dataset | P0 | At least 28 records exist; ACME storyline and one update are present |
| Build ingestion and normalisation | P0 | Raw sources become canonical `SourceRecord[]` |
| Build entity extraction and alias resolution | P0 | ACME, account owner, product, ticket, policy entities appear correctly |
| Build fact extraction with provenance | P0 | Facts include source refs, confidence, timestamps |
| Build graph and reverse index | P0 | Nodes/edges render; impacted entities can be found from a source ID |
| Generate memory files | P0 | `/customers/acme-corp.md` and at least 8 other files generate deterministically |
| Build file tree and memory-file renderer | P0 | Clicking a file updates centre pane |
| Build provenance panel | P0 | Clicking a fact opens source evidence and badges |
| Detect conflicts and review queue | P0 | One auto-resolved and one human-review conflict are visible |
| Build source update flow | P0 | Applying a source update changes facts, graph, file content, and diff view |
| Build graph screen | P1 | ACME neighbourhood is navigable and node clicks open files |
| Add API Context preview | P1 | `getContext(entityId)` renders JSON preview for ACME |
| Add smoke tests | P1 | Schema validation, build-memory, and source-update tests pass |
| Polish, copy, and demo fixtures | P0 | All empty states, labels, and badges look judge-ready |

**Risks and mitigations**

| Risk | Why it bites | Mitigation |
|---|---|---|
| Extraction becomes unreliable | Demo collapses when core facts are wrong | Seed demo data with explicit patterns; deterministic extraction first |
| Graph layout looks chaotic | Judges stop understanding the model | Use deterministic dagre-style layout or fixed positions for the hero entities |
| Provenance panel is underbuilt | Product feels like generic RAG | Treat provenance as P0, not P1 |
| Update propagation is buggy | “Robust under change” claim disappears | Keep reverse index simple; if incremental rebuild fails, fall back to full rebuild |
| UI sprawl eats time | Too many tabs, too much unfinished chrome | Keep one three-pane shell and swap content within it |
| LLM integration wastes hours | Rate limits, prompt fragility, inconsistent output | Make LLM extraction optional and non-critical |
| Editable write-back scope explodes | Hidden backend project | Keep edits as review actions on facts, not source-system sync |

**Stretch goals**

If you finish early, add:
- an editable summary section that opens a “propose fact patch” modal;
- a global company summary page;
- export to PROV-JSONLD;
- saved snapshots via SQLite or downloadable JSON;
- role filters such as “sales”, “ops”, “security” context packs;
- optional LLM-generated file summaries on top of deterministic fact extraction.

## Claude Code prompts

**Prompt A — scaffold the repository**

```text
Read the existing repository and do not ask clarifying questions. If the repo is empty, scaffold a Vite + React + TypeScript app with Tailwind CSS. Build a polished three-pane enterprise SaaS shell for a local demo app called FactoryMemory.

Requirements:
- dark left sidebar
- light main workspace
- right drawer/panel area
- tabs or nav items for Company Memory, Graph, Conflicts, Sources, Review Queue, API Context
- no backend
- no auth
- no React Router unless absolutely necessary; tabs in a single-page app are fine
- use a clean component structure under /src/components
- create a minimal global app store using React Context + useReducer
- create placeholder screens with realistic headings, empty states, and badges
- use sensible typography and spacing
- make the UI look investor-demo ready, not like a starter template

Deliver:
- runnable app
- summary of files created/changed
- exact command to start the app
- exact command to build the app
```

**Prompt B — create types, schemas, and demo dataset**

```text
Implement the core FactoryMemory data model and mock dataset.

Create:
- TypeScript types for SourceRecord, SourceRef, Entity, Fact, Relationship, Conflict, MemoryFile, ReverseIndex, MemorySnapshot
- JSON Schemas for source records and the full memory snapshot
- a validator layer using Ajv
- mock source datasets under /src/data/raw:
  - emails.json
  - crm.json
  - hr.json
  - policies.json
  - workspace.json
  - tickets.json
  - business-records.json
- at least 28 records total

Narrative requirements:
- central ACME Corp renewal storyline
- one dashboard latency incident
- one security policy / review requirement
- one account owner person entity
- one product entity
- one project entity
- one task entity
- one auto-resolvable conflict
- one human-review conflict
- one source update fixture under /src/data/updates/ticket-resolved.json

Data requirements:
- realistic titles
- timestamps
- author/source system
- structured fields where appropriate
- enough content excerpts that provenance looks believable

Deliver:
- changed files
- one short explanation of the demo storyline
- confirmation that dataset validation passes
```

**Prompt C — implement ingestion and normalisation**

```text
Implement the ingestion pipeline for FactoryMemory.

Create:
- /src/lib/ingestion/normalise.ts
- /src/lib/ingestion/adapters.ts

Requirements:
- load all mock source files
- normalise them into canonical SourceRecord objects
- preserve timestamps, source type, title, content, structured fields, source system, reliability
- compute a stable path or location string for each source
- expose ingestSources() and loadDemoSources() helpers
- run Ajv validation during ingest
- return structured errors instead of crashing on invalid records

Add a lightweight developer view or console hook so I can inspect the normalised records.

Deliver:
- changed files
- brief explanation of the normalisation approach
- example of one normalised record from each source type
```

**Prompt D — implement entity extraction, fact extraction, and entity resolution**

```text
Implement the FactoryMemory extraction pipeline.

Create:
- /src/lib/extraction/entity-candidates.ts
- /src/lib/extraction/fact-candidates.ts
- /src/lib/extraction/relationship-candidates.ts
- /src/lib/entity-resolution/alias-map.ts
- /src/lib/entity-resolution/resolve.ts

Requirements:
- deterministic first, no LLM dependency
- extract people, customers, products, policies, projects, tasks, tickets, departments
- extract facts with attribute, value, claim, confidence, sourceRefs, timestamps
- extract relationships such as owns, uses, blocked_by, governed_by, depends_on, belongs_to
- resolve aliases like ACME / Acme Corp / ACME Corp to one canonical entity
- assign canonical file paths like /company/customers/acme-corp.md
- produce stable IDs to avoid UI jitter

Business rules:
- HR is authoritative for title/department
- CRM is authoritative for account owner/renewal date
- ticket system is authoritative for incident status
- policy docs are authoritative for policy obligations

Deliver:
- changed files
- one printed example of resolved entities
- one printed example of extracted facts with provenance
- one printed example of extracted relationships
```

**Prompt E — build the graph, reverse index, conflict detection, and memory-file generator**

```text
Implement the canonical FactoryMemory build pipeline.

Create:
- /src/lib/graph/build-graph.ts
- /src/lib/graph/reverse-index.ts
- /src/lib/conflicts/detect.ts
- /src/lib/conflicts/resolve.ts
- /src/lib/conflicts/authority-map.ts
- /src/lib/memory-files/generate.ts
- /src/lib/memory-files/templates.ts
- /src/lib/retrieval/get-context.ts
- /src/lib/retrieval/search-memory.ts
- /src/lib/retrieval/neighbourhood.ts

Requirements:
- build a graph snapshot from resolved entities/facts/relationships
- build reverse indexes from source -> facts/entities/files
- detect conflicts where the same entity attribute has competing values
- auto-resolve easy conflicts using authority + recency rules
- keep human-review conflicts open
- generate human-readable memory files for all canonical entities
- generate /company/customers/acme-corp.md with:
  - current summary
  - key facts
  - open risks
  - related files
  - source records
- expose getContext(entityId) returning an AI-ready bundle:
  - summary
  - key facts
  - evidence
  - active conflicts
  - graph neighbours

Deliver:
- changed files
- one sample generated memory file
- one sample conflict object
- one sample getContext response for ACME
```

**Prompt F — build the Company Memory screen**

```text
Implement the main Company Memory UI.

Create or update:
- FileTree
- MemoryFileView
- FactChip
- Sidebar
- AppShell integration

Requirements:
- render the virtual file system grouped by people, customers, products, policies, processes, projects, tasks
- clicking a file opens the generated memory file
- memory file should render markdown-like content using react-markdown or an equivalent safe renderer
- fact chips inline or adjacent to facts should show confidence, status, and freshness
- related files should be clickable
- selected file state should persist during navigation
- use polished, enterprise-grade empty states and badges

Make ACME the initial hero file when the app first loads.

Deliver:
- changed files
- screenshot-ready summary of what the screen now supports
```

**Prompt G — build the provenance drawer and Sources screen**

```text
Implement the provenance UX.

Create or update:
- ProvenancePanel
- SourceTable
- supporting selectors/actions in the app store

Requirements:
- clicking any fact in a memory file opens the provenance panel
- provenance panel must show:
  - source type
  - source ID
  - field or excerpt
  - timestamp
  - confidence
  - source system / author
  - where else the fact is used
- sources screen must show all raw source records with filtering by source type
- selecting a source record highlights related facts/entities if possible
- styling should make provenance feel like the trust layer of the product

Deliver:
- changed files
- confirmation that clicking a fact in ACME opens full provenance
```

**Prompt H — build the graph screen**

```text
Implement the graph UI using React Flow.

Create or update:
- GraphView
- graph node and edge renderers
- graph layout helper under /src/lib/graph/layout.ts

Requirements:
- render the ACME neighbourhood as the default view
- node badges must show type and conflict/risk state
- clicking a node opens the corresponding memory file
- highlight conflicted nodes and edges
- keep the graph readable; use deterministic layout
- include a simple legend or badge explanation
- preserve accessibility and keyboard interaction where practical

Do not build advanced graph analytics. This is a product surface, not a graph science demo.

Deliver:
- changed files
- explanation of the layout strategy
- confirmation that graph node clicks open files
```

**Prompt I — build the conflict queue, review actions, and source update flow**

```text
Implement the trust-and-change workflows.

Create or update:
- ConflictQueue
- Review Queue screen
- UpdateDiffModal
- source update actions in the app store

Requirements:
- show open conflicts with severity, rationale, competing facts, and recommended action
- support actions:
  - accept fact A
  - accept fact B
  - merge facts
  - mark needs human owner
- applying a source update fixture must:
  - update the source record
  - rebuild affected facts/entities/files
  - update the graph
  - update the ACME file if impacted
  - show before/after diff
- keep an event log or simple update summary visible in the UI

Demo target:
- update a ticket from open to resolved
- show risk or issue status changing accordingly

Deliver:
- changed files
- confirmation that the update propagates end-to-end
```

**Prompt J — polish, test, and harden for demo**

```text
Polish the FactoryMemory demo for a hackathon presentation.

Create or update:
- /src/tests/schema.test.ts
- /src/tests/build-memory.test.ts
- /src/tests/source-update.test.ts
- demo copy, badges, empty states, and loading states
- optional seed action that rebuilds the whole memory from scratch

Requirements:
- schema validation test passes
- full build-memory smoke test passes
- source update propagation smoke test passes
- app boot path starts in a polished demo state
- labels are concise and consistent
- colours/statuses feel coherent
- no obvious placeholder lorem ipsum remains
- add a short README section with:
  - how to run
  - how to rebuild memory
  - how to trigger the update demo

Deliver:
- changed files
- exact commands to run tests and build
- a final demo checklist
```

## Demo script

Use this as a judged **three-minute** demo. The important rule is that every click reveals a new capability.

| Time | Action | What to say |
|---|---|---|
| Opening | Land on Sources or Company Memory home | “Most AI systems reconstruct company reality at runtime from scattered email, CRM, policy, ticket, and chat data. That does not scale.” |
| Early reveal | Click **Build Memory** or show the already-built snapshot | “MemoryFS compiles that raw company state into a living company memory: a graph underneath and a virtual file system on top.” |
| Core file view | Open `/company/customers/acme-corp.md` | “This is not a manually written document. It is a generated projection of the canonical fact graph for ACME.” |
| Trust layer | Click the renewal-risk fact | “Every important claim is inspectable. Here is the fact-level provenance: exact source record, timestamp, excerpt, confidence, and where else this fact is used.” |
| Conflict moment | Open Conflicts / Review Queue | “Here the CRM says the renewal is on track, but email says it is blocked by a security review. We do not flatten that ambiguity away. We route it to human review.” |
| Machine surface | Open Graph view focused on ACME | “The same memory is machine-readable as a graph. ACME connects to its owner, product, ticket, renewal project, and the governing security policy.” |
| AI interface | Open API Context for ACME | “An AI system does not need to scrape Slack each time. It can retrieve a structured context bundle grounded in the graph and its evidence.” |
| Change over time | Apply the ticket update fixture | “Now a source fact changes: the dashboard incident is resolved. FactoryMemory rebuilds the affected facts, updates the file, updates the graph, and shows the diff.” |
| Closing | Return to ACME file and show updated status | “That is the point of the product: inspectable company memory that remains robust under change.” |

A few presentational rules matter:
- keep the graph zoomed in to the hero neighbourhood;
- never read the whole screen aloud;
- always click from **raw source → fact → graph → update**;
- do not open more than one side narrative unless time is clearly available.

## Final pitch

FactoryMemory turns messy company data into a living company memory.

We start with the raw state of a business: email, CRM, HR records, policies, workspace chatter, tickets, and business records. From that, we compile a canonical fact graph with fact-level provenance, conflict handling, and update propagation.

On top of that graph, we generate a virtual file system that humans can inspect and AI systems can retrieve from. So a business user can open `/customers/acme-corp.md` and understand the customer instantly, while an AI system can retrieve the same entity as a structured, source-grounded context bundle.

The key difference is trust. Every important fact links back to the exact source record it came from. Easy conflicts are resolved automatically with authority rules. Meaningful ambiguity is routed to humans. And when a source fact changes, FactoryMemory updates the graph, the file system, and the AI context automatically.

This is not a chatbot and it is not a folder of generated Markdown. It is the missing company memory layer reliable enterprise AI needs before agents can safely collaborate on real work.

## Major-phase coding prompts

**Phase prompt — foundation**

```text
Set up the FactoryMemory foundation as a polished local demo app.

Use Vite + React + TypeScript + Tailwind. Build a three-pane enterprise SaaS shell with navigation for Company Memory, Graph, Conflicts, Sources, Review Queue, and API Context. Add a small global app store with React Context + useReducer. No backend, no auth, no routing complexity unless necessary. The result should already look investor-demo ready before any real data logic is added.
```

**Phase prompt — data compiler**

```text
Implement the FactoryMemory compiler pipeline from raw source records to canonical memory snapshot.

Create validated source schemas, demo data, ingestion, entity extraction, fact extraction, relationship extraction, alias resolution, graph build, reverse indexes, conflict detection, and memory-file generation. The graph is the source of truth. Memory files are generated projections. Provenance must exist at fact level with source ID, excerpt or field, timestamp, confidence, and source system metadata.
```

**Phase prompt — trust layer**

```text
Implement the trust layer for FactoryMemory.

Build the provenance drawer, conflict queue, authority rules, review actions, and source update propagation. Users must be able to click any fact and inspect exactly where it came from. The system must auto-resolve easy conflicts and escalate material ambiguity. A source update fixture must trigger affected fact, file, and graph updates with a before/after diff.
```

**Phase prompt — product surface**

```text
Turn the compiler output into a compelling product surface.

Build the Company Memory screen with a virtual file tree, generated markdown-like memory files, related file links, inline fact chips, badges for confidence and freshness, and an API Context view that previews the AI-ready retrieval payload for the selected entity. Make ACME Corp the default hero flow.
```

**Phase prompt — graph and demo polish**

```text
Build the graph screen and final demo polish.

Use React Flow to render the ACME neighbourhood with readable layout, node badges, conflict highlighting, and click-through to the related memory file. Add smoke tests for schema validation, full memory build, and source update propagation. Polish spacing, copy, empty states, and status labels so the app is ready for a three-minute judged demo.
```

---

## What has been built — implementation record

This section documents what was actually implemented in this repository against the plan above.
The working directory is `C:\Code\FactoryMemoryData`. All pipeline stages operate on the
**Inazuma.co** synthetic enterprise dataset: 17 sources, 14 domains, ~30,000 records.

---

### Dataset

17 source IDs across 14 domains. The company is **Inazuma.co** (trade name); internal email domain is `inazuma.com`.

| Format | Source IDs | Actual file count |
|--------|-----------|-------------------|
| JSON | 15 | 15 files |
| CSV | 1 | 1 file |
| PDF | 2 source IDs | 24 policy PDFs + 267 invoice PDFs = 291 PDFs |

> The original plan document stated "4 PDFs" — this was based on a 4-file pilot sample.
> The actual Policy_Documents directory contains **24 PDFs** and Customer_orders contains **267 invoice PDFs**.

**Per-source record counts:**

| Source ID | File | Records | Domain |
|-----------|------|---------|--------|
| SRC-001 | clients.json | 400 | Business_and_Management |
| SRC-002 | vendors.json | 400 | Business_and_Management |
| SRC-003 | conversations.json | 2,897 | Collaboration_tools |
| SRC-004 | customers.json | 90 (89 valid) | CRM |
| SRC-005 | products.json | 1,351 | CRM |
| SRC-006 | sales.json | 13,510 | CRM |
| SRC-007 | customer_support_chats.json | 1,000 | CRM/Customer_Support |
| SRC-008 | product_sentiment.json | 13,510 | CRM/Product_Sentiment |
| SRC-009 | emails.json | 11,928 | Enterprise_Mail_System |
| SRC-010 | posts.json | 971 | Enterprise_Social_Platform |
| SRC-011 | employees.json | 1,260 | HR/Employees |
| SRC-012 | resume_information.csv | 1,013 | HR/Resume |
| SRC-013 | overflow.json | 10,823 | Inazuma_overflow |
| SRC-014 | it_tickets.json | 163 | IT_Service_Management |
| SRC-015 | GitHub.json | 750 records, 4,482 issues | Workspace/GitHub |
| SRC-016 | invoice PDFs | 267 PDFs | CRM/Customer_orders |
| SRC-017 | policy PDFs | 24 PDFs | Policy_Documents |

Three canonical anchor entities span all sources:

| Entity | Key format | Master source | Count |
|--------|-----------|---------------|-------|
| Employee | `emp_XXXX` | `employees.json` | 1,260 |
| Customer | 5-char Northwind code | `customers.json` | 89 valid (1 quarantined: `ADDED`) |
| Product | Amazon ASIN (India catalog) | `products.json` | 1,351 |

**Product catalog nature:** Amazon India-style consumer electronics and appliances — computers, monitors, mobile accessories, home appliances, kitchen appliances, stationery. Prices are ₹-prefixed strings and require parsing before numeric operations.

**Employee structure:** 8 categories — BPO, Business Development, Engineering, Finance, HR, Information Technology, Management, Sales. Levels follow a band system (e.g. EN09, EN10, EN12, EN14 for Engineering).

---

### Stage 01 — Source Data Analysis ✅

**Output:** `Pipeline/01_source_analysis/source_data_analysis.json`

- Profiled all 17 sources: field inventories, key types, record counts, join-key coverage
- Established 19 global join keys and 3 canonical anchor entities
- Identified 13 data quality risks (DQR-001 through DQR-013)

Notable DQRs that constrain every downstream stage:

| DQR | Source | Issue |
|-----|--------|-------|
| DQR-001 | employees.json | `DOJ` is a synthetic constant (`03-01-2012`) for all 1,260 records |
| DQR-002 | product_sentiment.json | `review_content` is per-product aggregate — identical per product across all reviewers |
| DQR-003 | resume_information.csv | `emp_id` field does not match the resume owner's name in the `content` field |
| DQR-004 | emails.json | `signature` field references a different person than the sender |
| DQR-005 | customers.json | `customer_id='ADDED'` is anomalous — quarantined throughout pipeline |
| DQR-006 | customers.json | `order_list_path` and `financial_summary_path` point to `Financial System/Customer_orders/` which does not exist on disk; only `Customer_orders/` (267 PDFs) is valid |
| DQR-007 | vendors.json | `client_id` (CLNT-XXXX sequential IDs) collides with clients.json UUID namespace |
| DQR-008 | GitHub.json | `issues.created_at` is always `2025-05-08` — generation artifact |
| DQR-009 | policy PDFs | Section text contains unfilled template placeholders: `[Provide a detailed description...]` — must be stripped before extraction |
| DQR-010 | overflow.json | Dual identity: native StackOverflow integer `so_id` + enterprise `emp_id` overlay — linkage is approximate |
| DQR-011 | it_tickets.json | `id` field is an integer stored as a string and is non-sequential |
| DQR-012 | Customer_orders | `invoice_alfki.pdf` lacks invoice number, date, total, tax, and payment terms |
| DQR-013 | CRM domain | Price fields (`discounted_price`, `actual_price`) use ₹-prefixed strings throughout — numeric operations require parsing |

---

### Stage 02 — Extraction Contracts ✅

**Output:** `Pipeline/02_extraction_contracts/` — 10 files

| File | Purpose |
|------|---------|
| `ontology.yaml` | 20 entity types with attributes, FK targets, GLiNER eligibility per field |
| `source_routing.yaml` | Per-source, per-field dispatch: `gliner_ner` / `structured_read` / `excluded` |
| `gliner_label_packs.yaml` | 5 domain label packs with confidence thresholds and resolution strategies |
| `gliner_runtime_config.yaml` | Model name, chunking strategies, output paths, per-pack thresholds |
| `mention_schema.json` | Runtime GLiNER output record shape |
| `relationship_contract.yaml` | 30 relationship types with graph write specs |
| `provenance_schema.json` | Full provenance record validation schema (JSON Schema draft 2020-12) |
| `validation_rules.yaml` | 25 rules encoding all 13 DQRs as enforceable constraints |
| `pilot_gold_sample_template.jsonl` | 19 annotation task templates |
| `gliner_pilot_manifest.jsonl` | 49 pilot records across 12 GLiNER-eligible sources |

**Five label packs and their confidence thresholds:**

| Pack | Threshold | Used by |
|------|-----------|---------|
| `core_enterprise` | 0.60 | SRC-003, SRC-009, SRC-010, SRC-011 |
| `crm_support` | 0.60 | SRC-005, SRC-007, SRC-008 |
| `technical_it` | 0.55 | SRC-013, SRC-014, SRC-015 |
| `hr_resume` | 0.60 | SRC-011, SRC-012 |
| `policy_doc` | 0.65 | SRC-017 |

**Pilot manifest coverage note:** SRC-017 (policy PDFs) had 4 records in the pilot manifest, sampled from the actual corpus of **24 policy PDFs**. SRC-015 (GitHub) records are all Python-language files; GitHub has 750 code records with 4,482 issues distributed across them.

**Key architectural decision:** GLiNER is never used on structured ID fields. All FK fields
(`emp_id`, `customer_id`, `product_id`, etc.) are resolved deterministically. VAL-022 enforces
this at runtime.

---

### Stage 03 — GLiNER Pilot Extraction ✅

**Model:** `knowledgator/gliner-multitask-large-v0.5`  
**Output:** `Pipeline/03_gliner_pilot_extraction/`  
**Code:** `src/extraction/` (6 modules)

**Results:**

| File | Records |
|------|---------|
| `mentions.jsonl` | 235 accepted |
| `review_queue.jsonl` | 52 borderline (review band) |
| `rejected_mentions.jsonl` | 4,443 below threshold |
| `extraction_run_report.json` | Summary report |

**Top labels in accepted mentions:**

| Label | Count | Label | Count |
|-------|-------|-------|-------|
| person | 74 | product feature | 12 |
| product | 59 | technology | 7 |
| organization | 30 | skill | 6 |
| date | 17 | previous employer | 5 |

**Label pack distribution (accepted + review):**

| Pack | Mentions |
|------|---------|
| core_enterprise | 97 |
| crm_support | 94 |
| technical_it | 49 |
| hr_resume | 25 |
| policy_doc | 22 |

**Confidence routing:** mentions in `[threshold, threshold + 0.10)` → review queue;
`≥ threshold + 0.10` → accepted; `< threshold` → rejected.

**Deduplication:** tuple key of `(source_id, record_id, field, label, normalized_text, char_start, char_end)`.
`normalized_text` strips trailing punctuation before lowercasing to prevent duplicates from
GLiNER span boundary variation (e.g. `"Aarav Mittal."` vs `"Aarav Mittal"`).

**Python module structure:**

```
src/extraction/
  run_pilot.py         ← main entry point
  contract_loader.py   ← loads all Stage 02 YAML/JSON contract files
  gliner_runner.py     ← GlinerRunner wrapping GLiNER.from_pretrained()
  chunking.py          ← SW512-50 / MH-SW512-50 / RS / FB512 strategies
  mention_schema.py    ← Pydantic Mention model (17 fields)
  validation.py        ← confidence routing + forbidden field guards
src/utils/
  io.py                ← JSONL / JSON read-write helpers
  logging.py           ← console + file logging setup
```

---

### Stage 04 — Pioneer Training Package ✅

**Output:** `Pipeline/04_pioneer_training_package/` — 13 files  
**Code:** `src/training/build_pioneer_package.py`  
**Validation:** `scripts/validate_pioneer_package.py`

**Package contents:**

| File | Purpose | Count |
|------|---------|-------|
| `train.jsonl` | Positive training examples (accepted GLiNER mentions) | 14 examples |
| `eval.jsonl` | Domain-specific eval slices | 70 examples |
| `hard_negatives.jsonl` | Forbidden-pattern examples (model must output zero mentions) | 10 examples |
| `regression_tests.jsonl` | High-confidence (≥ 0.80) accepted extractions for regression | 37 examples |
| `pioneer_prompt.md` | Full task spec: label packs, confidence routing, hard constraints | — |
| `package_report.json` | Counts by source, field, label, split | — |
| 6× contract files | Copies of Stage 02 artefacts for Pioneer context | — |

**Eval domain slices:**

| Domain | Examples | Sources |
|--------|---------|---------|
| support_chat_extraction | 3 | SRC-007 |
| it_ticket_extraction | 6 | SRC-014 |
| communication_extraction | 12 | SRC-009, SRC-010 |
| resume_extraction | 2 | SRC-011, SRC-012 |
| policy_extraction | 4 | SRC-017 |
| forbidden_id_hallucination | 5 | Constructed hard negatives |
| invalid_label_detection | 1 | Constructed hard negatives |
| regression_suite | 37 | All high-confidence accepted |

**Training example format:**
```json
{
  "input": {
    "source_id": "SRC-014",
    "file_path": "Dataset/...",
    "record_id": "717",
    "field": "Issue",
    "label_pack": "technical_it",
    "allowed_labels": ["technology", "software", "error code", "..."],
    "text": "..."
  },
  "output": {
    "mentions": [{"label": "...", "text": "...", "char_start": 0, "char_end": 10, ...}],
    "relationship_candidates": [],
    "warnings": []
  }
}
```

Hard negatives teach the model to output `mentions: []` for forbidden inputs (ID fields,
DQR-flagged fields, quarantined records, out-of-pack labels).

---

### Stage 05 — Entity Resolution & Graph Export ✅

**Output:** `Pipeline/05_entity_resolution/` — 5 files  
**Code:** `src/resolution/build_graph.py`

**Results:**

| File | Records |
|------|---------|
| `nodes.jsonl` | 3,625 canonical nodes |
| `edges.jsonl` | 26,996 edges |
| `resolved_mentions.jsonl` | 235 mentions (38 linked to canonical nodes) |
| `unresolved_mentions.jsonl` | 125 mentions that could not be linked |
| `resolution_report.json` | Counts by node type, edge type, resolution status |

**Node breakdown:**

| Type | Count | Source |
|------|-------|--------|
| Product | 1,351 | products.json |
| Employee | 1,260 | employees.json |
| Client | 400 | clients.json |
| Vendor | 400 | vendors.json |
| Customer | 89 | customers.json (1 quarantined) |
| UnresolvedProduct | 57 | GLiNER mentions not matched |
| UnresolvedPerson | 38 | GLiNER mentions not matched |
| UnresolvedOrganization | 30 | GLiNER mentions not matched |

**Edge breakdown:**

| Type | Count | Source |
|------|-------|--------|
| PURCHASED_PRODUCT | 13,496 | sales.json FK fields |
| SENT_EMAIL | 11,928 | emails.json sender/recipient emp_ids |
| REPORTS_TO | 1,208 | employees.json reports_to field |
| RAISED_TICKET | 163 | it_tickets.json raised_by_emp_id |
| ASSIGNED_TICKET | 163 | it_tickets.json emp_id |
| MENTIONED_IN | 38 | GLiNER-resolved person/product mentions |

**Fuzzy match thresholds** (from ontology.yaml resolution strategies):
- `person` → Employee name: ≥ 0.85
- `product` → Product name: ≥ 0.80
- `organization` → Client/Vendor business_name: ≥ 0.80

**Resolution rate note:** 38 of 163 resolvable mentions linked. The low product hit rate is
expected — GLiNER extracts generic terms (`"smartwatch"`) that don't string-match specific
SKU product names (`"realme Narzo N53 4G"`). Person resolution worked well (36/74 linked).
The graph is loadable into Neo4j or any property graph database via `MERGE` on `node_id`.

**Mention resolution flow:**
1. Exact match on name index (lowercased)
2. Fuzzy match via `difflib.SequenceMatcher` if no exact hit
3. If score < threshold → create `UnresolvedPerson/Product/Organization` stub node
4. Attribute labels (`date`, `skill`, `technology`, etc.) pass through with `canonical_entity_id: null`

---

### Known data quality constraints enforced throughout

| Rule | Constraint |
|------|-----------|
| VAL-022 | GLiNER never runs on FK fields (`emp_id`, `customer_id`, `product_id`, etc.) |
| DQR-001 / VAL-006 | `DOJ` field excluded entirely — synthetic constant `03-01-2012` for all 1,260 employees |
| DQR-002 / VAL-007 | `review_content` processed once per unique `product_id` — identical text across all reviewers |
| DQR-003 / VAL-008 | All Resume→Employee edges carry `linkage_confidence=low` — `emp_id` in CSV ≠ resume owner |
| DQR-004 / VAL-009 | `signature` field in emails.json excluded entirely — references wrong employee |
| DQR-005 / VAL-002 | `customer_id='ADDED'` quarantined throughout the pipeline |
| DQR-006 | `order_list_path` / `financial_summary_path` in customers.json point to non-existent directory; only `Customer_orders/` (267 PDFs) is valid |
| DQR-007 / VAL-011 | `client_id` in vendors.json renamed to `vendor_id` at ingest to prevent namespace collision |
| DQR-008 / VAL-012 | `issues.created_at` in GitHub.json excluded entirely — constant `2025-05-08` artifact |
| DQR-009 | Policy PDF section text stripped of template placeholders before GLiNER extraction |
| DQR-010 | overflow.json `emp_id` overlay is approximate — dual identity with native `so_id` retained |
| DQR-011 | IT ticket `id` is integer-as-string and non-sequential — not used as a numeric sort key |
| DQR-012 | `invoice_alfki.pdf` flagged as incomplete — missing invoice number, date, total, tax, payment terms |
| DQR-013 | CRM price fields (₹-prefixed strings) require parsing before any numeric comparison |

---

### Theoretical resolution improvements (not implemented)

Identified but not built — kept as reference for future work:

1. **Embedding similarity** — replace `difflib` with a bi-encoder (e.g. `all-MiniLM-L6-v2`)
   to bridge semantic gaps like `"smartwatch"` → `"Apple Watch SE 2"`.
2. **Multi-surface person name index** — add first-name index, email local-part index,
   and `sender_name` from emails.json to improve person resolution.
3. **Source-context priors** — narrow candidate pool by `source_id` before fuzzy matching
   (IT ticket mentions are almost certainly employees, not external contacts).
4. **Alias table mining** — auto-extract org aliases from `engagement_description` and
   `relationship_description` prose in clients/vendors.json.
5. **Review queue inclusion** — the 52 review-queue mentions were not used in resolution
   but carry valid entity signal.
6. **Co-occurrence second pass** — if two mentions in the same record share a relationship
   and one resolves, use that to narrow candidates for the other.