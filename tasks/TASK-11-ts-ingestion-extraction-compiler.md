# TASK-11 — Wire Dynamic Entity Routing and File Tree Navigation

## Status
Pending (blocked on TASK-10)

## What changed
TASK-11 previously specified building a large client-side TypeScript compiler
(`buildMemory()`, `detectConflicts()`, `generateMemoryFiles()`, etc.). **All of that is
cancelled.** The compilation now happens in Python (`build_app_snapshot.py` from TASK-10),
which writes pre-computed JSON the frontend reads directly.

This task is now about wiring the existing, already-built UI components to the real data
produced by TASK-10.

## Goal
Make the Company Memory screen fully dynamic:
- File tree node clicks load the correct entity via `entity-{id}.json`
- Opening an entity updates the URL for shareability
- Provenance panel is wired to the real `provenance.json` keyed by fact ID

Also wire the remaining pages to real data by validating each page loads correctly with
real pipeline JSON (no remaining ACME Corp hardcodes anywhere).

## Acceptance criteria
- Clicking any file in the file tree loads that entity's `entity-{id}.json`
- `MemoryPage` reads the entity ID from the URL (`/memory/:entityId`) or query param
- `useEntity(id)` calls `GET /api/entity-{id}.json` — confirmed in browser Network tab
- Clicking a fact chip in the entity view opens the provenance drawer with data from
  `provenance.json[factId]`
- App boots with `/memory/emp_9001` pre-loaded (Sophia Brown as hero)
- Sources page shows real source card counts (not 3–7 from mock)
- Graph page loads without crash (real `graph.json` with 60 nodes)
- Conflicts page shows real conflicts from `conflicts.json`
- `searchMemory(query)` — simple client-side filter over the loaded entity list;
  searching "Sophia" returns Sophia Brown as first result
- Review Queue page shows conflicts where `recommended === "Human review required"`

## Files to modify (surgical changes only)

### `app/src/pages/memory/MemoryPage.tsx`
- Add URL param: `const { entityId = "emp_9001" } = useParams()`
- Pass `entityId` to `useEntity(entityId)` (already takes an ID in queries/index.ts)
- Wire file tree node `onClick` to `navigate(\`/memory/${node.id}\`)` (when node has an id)

### `app/src/App.tsx`
- Change memory route from `path="/memory"` to `path="/memory/:entityId?"` to accept
  an optional entity ID in the URL

### `app/src/pages/review/ReviewQueuePage.tsx`
- Currently shows empty state or placeholder
- Filter `conflicts.json` items where `recommended === "Human review required"`
  (or contains "Human") and render them using the same `ConflictCard` from ConflictsPage

### `app/src/lib/api/endpoints.ts`
- Already fixed in TASK-09 (entity route uses dynamic ID) — verify here

### Global search (lightweight)
Add a simple `searchEntities(query: string)` helper in `app/src/lib/search.ts`:
```typescript
// Client-side filter over loaded file tree nodes
// Returns matching nodes sorted by name match quality
// Wires to the existing sidebar or a search input
```
This is intentionally minimal — a full-featured search can come later.

## Steps

1. Update memory route in `App.tsx` to accept optional `:entityId` param.

2. Update `MemoryPage.tsx` to read `entityId` from URL params and pass to `useEntity`.

3. Wire file tree node clicks to `navigate()`.

4. Wire provenance drawer: confirm `openFact` state passes to `prov[openFact]` correctly
   with real `provenance.json` keys (mention IDs, not synthetic keys like `fact_secreview`).

5. Update `ReviewQueuePage.tsx` to filter from `useConflicts()` data.

6. Smoke-check each page with real data:
   - `/memory/emp_9001` → Sophia Brown loads
   - `/sources` → real source counts
   - `/graph` → 60 nodes, no crash
   - `/conflicts` → ≥ 3 real conflicts
   - `/review` → ≥ 1 item (human_review conflicts)

7. Add minimal `searchEntities` to `lib/search.ts` and wire a filter input in the file
   tree (optional — only if time permits, not blocking other tasks).

## Notes
- Do not rebuild any logic that `build_app_snapshot.py` already computes. The frontend
  is a reader, not a compiler. Keep all data transformation in Python.
- The `MemoryPage` provenance drawer key must match the `mention_id` used as the key in
  `provenance.json`. Confirm this matches what `build_app_snapshot.py` writes.
- `useEntity("emp_9001")` must be the default on initial load — set this in the route
  default (`entityId = "emp_9001"` fallback in useParams).
