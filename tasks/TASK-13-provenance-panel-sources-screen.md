# TASK-13 — Provenance Panel and Sources Screen: Wire to Real Data

## Status
Pending (blocked on TASK-12)

## What changed
TASK-13 previously specified building `ProvenancePanel.tsx`, `SourceTable.tsx`, and
`SearchBar.tsx` from scratch. The provenance Sheet drawer **is already built** in
`MemoryPage.tsx`. `SourcesPage.tsx` is **already built** as a source card grid.
This task wires them to real data and fills remaining gaps.

## What already exists
- **Provenance drawer** (Sheet in `MemoryPage.tsx`): shows claim, source, section,
  excerpt, confidence %, files used — wired to `provenance.json` via `openFact` state ✓
- **SourcesPage**: grid of source cards loaded from `sources.json` ✓
- **ConfidenceBadge**: shared component used across pages ✓

## Remaining gaps

### Gap 1: Provenance drawer shows `filesUsed` count but not "Also cited by" entities
The existing drawer does not cross-reference which other entities use the same source.
Add a `Also cited in: [entity names]` line below `filesUsed` — derive this from
`provenance.json` entries that share the same `source` value.

### Gap 2: Sources page has no detail view
Currently clicking a source card does nothing. Add a click handler that shows a
detail `Sheet` listing:
- Which entity files were populated from this source (cross-reference from `files.json`)
- How many facts came from this source (`provenance.json` entries with matching `source`)
- A "View in Memory" link that navigates to the first linked entity

### Gap 3: No global search
Add `SearchBar.tsx` to the `PageHeader` area or `AppSidebar` footer:
- Filter input that calls `searchEntities(query)` from `app/src/lib/search.ts` (TASK-11)
- Dropdown of top 5 matching entities
- Selecting a result navigates to `/memory/{entityId}`
- `Ctrl+K` / `Cmd+K` focuses the input

The full machine-accessible contract:
```typescript
interface SearchHit {
  type: 'entity' | 'fact'
  id: string
  label: string
  canonicalPath: string
  score: number
  excerpt: string
}
export function searchMemory(query: string, entities: EntityResponse[]): SearchHit[]
```
This function must be a pure function callable without a browser (no DOM imports).

## Acceptance criteria
- Clicking a fact chip opens the provenance drawer with real data (claim, source, excerpt,
  confidence) from `provenance.json`
- Provenance drawer shows "Also cited in: N entities" derived from shared source IDs
- Sources page shows real source card counts (17 sources, real record counts)
- Clicking a source card opens a detail sheet with linked entity list
- SearchBar is visible; typing "Sophia" returns Sophia Brown as first hit
- `searchMemory()` is a pure function — no React/DOM imports — confirmed in the smoke
  test (TASK-17)
- `Ctrl+K` focuses the search input

## Files to modify/create

```
app/src/pages/memory/MemoryPage.tsx      ← add "Also cited in" to provenance Sheet
app/src/pages/sources/SourcesPage.tsx    ← add source detail Sheet on card click
app/src/components/layout/PageHeader.tsx ← add SearchBar slot
app/src/lib/search.ts                    ← pure searchMemory() function (from TASK-11)
app/src/components/SearchBar.tsx         ← new: search input + dropdown
```

## Steps

1. Add "Also cited in" to the provenance Sheet: scan `provenance.json` entries for
   matching `source` value and list entity names.

2. Add `onClick` to `SourceCard` in `SourcesPage` — open a detail `Sheet` with linked
   entities and fact count.

3. Write pure `searchMemory(query, entities)` in `lib/search.ts` — no DOM imports.

4. Build `SearchBar.tsx`: input + dropdown list of `SearchHit` items, `Ctrl+K` shortcut.

5. Slot `SearchBar` into `PageHeader.tsx` (or AppSidebar header area).

6. Verify end-to-end: open Sophia's file → click title fact → provenance shows SRC-011
   HR record → see "Also cited in" count.

## Notes
- `searchMemory` scoring: exact name match = 1.0, starts-with = 0.8, substring = 0.5.
  No need for fuzzy matching — simple string ops suffice for the demo.
- Keep `SourcesPage` card grid unchanged — only add a click handler. Do not replace
  the grid with a table (the card layout is intentional for the demo).
