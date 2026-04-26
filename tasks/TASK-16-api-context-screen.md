# TASK-16 — API Context Screen: Wire to Real Entity Data

## Status
Pending (blocked on TASK-11)

## What changed
TASK-16 previously specified building `ApiContextScreen.tsx` from scratch.
`ApiContextPage.tsx` **already exists** in the frontend. This task wires it to the
real `api-context.json` from TASK-10 and connects it to whatever entity is currently
open in the Company Memory tab.

## What already exists
`app/src/pages/api-context/ApiContextPage.tsx` — fully built page. Currently loads
`api-context.json` via `useApiContext()`. Displays the payload as formatted JSON with
a copy button.

## Remaining work

### Wire to active entity (not just static `api-context.json`)
The existing page always loads the same static `api-context.json`. To show the context
for whatever entity is open, the page needs to know the active entity ID.

Options (pick the simpler one):
1. Share `entityId` state via URL: `/api-context?entity=emp_9001` — `ApiContextPage`
   reads the query param and fetches `/api/entity-{id}.json`, then formats it as a
   context bundle in the component.
2. Write one `api-context-{id}.json` per entity in `build_app_snapshot.py` and fetch
   that file.

**Recommendation: Option 1** — simpler, no extra Python output files.
`ApiContextPage` reads `entity` query param, falls back to `emp_9001`, fetches the
entity JSON, and transforms it into a context bundle shape for display.

### Context bundle shape
```typescript
interface ContextBundle {
  entityId: string
  name: string
  type: string
  summary: string
  keyFacts: Array<{ label: string; value: string; confidence: string }>
  activeConflicts: Array<{ title: string; severity: string }>
  graphNeighbours: string[]   // neighbour entity names (from graph.json)
  retrievedAt: string
}
```
Build this in the component from the loaded `EntityResponse`. `graphNeighbours` —
read from `graph.json` and find edges where `from === entityId` or `to === entityId`.

### JSON syntax highlighting
The existing page likely renders `<pre>{JSON.stringify(data)}</pre>`. Add minimal
colour-coding using inline spans:
- Keys: `text-blue-400`
- String values: `text-green-400`
- Numbers: `text-amber-400`
- Booleans/null: `text-purple-400`

A ~30-line regex over the JSON string is sufficient — no library needed.

### "Get Context" for current entity
Add a link in the `AppSidebar` or `MemoryPage` header: "View API Context" that navigates
to `/api-context?entity={currentEntityId}`. This makes the demo flow natural:
open Sophia's file → click "View API Context" → see her context bundle.

## Acceptance criteria
- Opening `/api-context?entity=emp_9001` shows Sophia Brown's context bundle
- Context bundle contains: entityId, name, type, summary, keyFacts (from `keyFacts`
  in `entity-emp_9001.json`), graphNeighbours (from `graph.json`)
- JSON is syntax-highlighted (keys blue, strings green, numbers amber)
- "Copy JSON" button copies the full payload
- If no `entity` param: defaults to `emp_9001`
- "View API Context" button/link is visible in `MemoryPage` header area

## Files to modify

```
app/src/pages/api-context/ApiContextPage.tsx   ← wire entity param + context bundle
app/src/components/layout/PageHeader.tsx        ← add "View API Context" action slot
app/src/pages/memory/MemoryPage.tsx             ← add "View API Context" button
```

## Steps

1. Add `useSearchParams` to `ApiContextPage` — read `entity` param (default `emp_9001`).

2. Fetch `entity-{entityId}.json` via `useEntity(entityId)`.

3. Also fetch `graph.json` via `useGraph()` — extract 1-hop neighbour names for this entity.

4. Build `ContextBundle` object from the fetched data.

5. Add minimal JSON syntax highlighter (30-line regex colorizer).

6. Add "View API Context" button to `MemoryPage`'s `PageHeader` actions that navigates
   to `/api-context?entity=${entityId}`.

7. Verify: open Sophia's file → click "View API Context" → payload shows `emp_9001` with
   her key facts and reportees as graph neighbours.

## Notes
- Keep the context bundle concise — the demo point is that it is *structured and grounded*,
  not that it contains everything. `keyFacts` capped at 8, `graphNeighbours` capped at 10.
- The copy button should copy the full JSON (not just visible keys) — use
  `JSON.stringify(bundle, null, 2)`.
