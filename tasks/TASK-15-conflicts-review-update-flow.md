# TASK-15 — Conflicts, Review Queue, and Source Update Flow

## Status
Pending (blocked on TASK-11)

## What changed
TASK-15 previously specified building `ConflictQueue.tsx`, `ReviewQueue.tsx`, and
`UpdateDiffModal.tsx` from scratch. `ConflictsPage.tsx` and `ReviewQueuePage.tsx` **already
exist** in the frontend with working card layouts. `UpdatesPage.tsx` also exists.
This task wires them to real data and builds the `applySourceUpdate` propagation logic.

## What already exists

### `ConflictsPage.tsx`
- Loads `conflicts.json` via `useConflicts()` ✓
- Renders conflict cards with severity badge, side-by-side source comparison, action buttons ✓
- Action buttons: Accept A, Accept B, Create merged fact, Assign human owner — all fire
  `toast()` but do not mutate state yet

### `ReviewQueuePage.tsx`
- Exists but renders empty state / placeholder — needs wiring to real data

### `UpdatesPage.tsx`
- Exists — needs wiring to ticket-900-resolved fixture and real propagation

## Remaining work

### Conflicts page: wire action buttons to real state mutation
Currently all conflict action buttons fire `toast.success(...)` but do not update any state.
Add a React Query mutation (or a simple `useState` on the loaded data) so:
- "Accept A" marks `sources[0]` as winner — updates local conflict state to `resolved`
- "Accept B" marks `sources[1]` as winner
- "Create merged fact" marks conflict as `merged`
- "Assign human owner" moves conflict to review queue

Persist resolution in component state (no backend needed). Resolved conflicts collapse
into a "Resolved (N)" accordion at the bottom of the page.

### Review Queue page: filter from `conflicts.json`
`ReviewQueuePage` currently shows placeholder content. Wire it to `useConflicts()` and
filter for items where `recommended` contains "Human review" (or add an explicit
`resolutionStrategy` field in `build_app_snapshot.py`):
```tsx
const { data } = useConflicts()
const reviewItems = data?.items.filter(c =>
  c.recommended.toLowerCase().includes("human")
) ?? []
```
Render using the same `ConflictCard` component pattern. Action buttons: **Approve A**,
**Approve B**, **Request Context** (fires toast).

### Updates page: wire to fixture and show diff
`UpdatesPage.tsx` currently loads `update-preview.json` via `useUpdatePreview()`. Wire:
1. Show the ticket info (`ticket.id`, `title`, `currentStatus`, `newStatus`, `note`)
2. Show the impact preview (`impact.facts`, `impact.files`, `impact.graph`, `impact.risk`)
3. "Apply Update" button: fire a toast, then show `UpdateDiffPanel` inline

`UpdateDiffPanel` (new component, inline in `UpdatesPage`):
- Two-column layout: "Before" / "After"
- Left: `ticket.currentStatus` — Right: `ticket.newStatus`
- A short list of what changed (`impact.facts`, `impact.files`)
- No line-by-line diff needed for the demo — a summary view is sufficient

### `applySourceUpdate` — pure function for programmatic use
Add `app/src/lib/updates.ts`:
```typescript
export interface SourceUpdateFixture {
  sourceId: string
  recordId: string
  field: string
  updateType: string
  before: Record<string, string>
  after: Record<string, string>
  updatedAt: string
}
export interface UpdateDiff {
  changedFacts: string[]    // fact IDs that changed
  changedFiles: string[]    // canonicalPaths of regenerated entity files
  summary: string
}
export function applySourceUpdate(
  fixture: SourceUpdateFixture
): UpdateDiff {
  // For the demo: return a static diff derived from the fixture fields
  // Does not modify any global state — pure function
  return {
    changedFacts: [`${fixture.sourceId}-${fixture.recordId}-${fixture.field}`],
    changedFiles: [`/company/tasks/ticket-${fixture.recordId}.md`],
    summary: `${fixture.field} changed from "${fixture.before.status}" to "${fixture.after.status}"`
  }
}
```
This is intentionally simple — the demo shows the concept, not a live graph re-crawl.
The key requirement is that it is a **pure function** callable from a Node.js test without
any React or browser globals (TASK-17 smoke test will call it directly).

## Acceptance criteria

### Conflicts tab
- Shows real conflicts from `conflicts.json` (at least 3, from real Inazuma data)
- Severity badges render for HIGH/MEDIUM/LOW
- Accepting a source changes the conflict card to show a resolved state (local state mutation)
- Resolved conflicts are visible in a collapsed accordion

### Review Queue tab
- Shows conflicts where `recommended` contains "Human review"
- At least 1 item visible (from real pipeline data)
- Action buttons fire toasts

### Updates tab
- Shows ticket 900 pre-loaded from `update-preview.json`
- "Apply Update" fires toast + shows `UpdateDiffPanel`
- `applySourceUpdate()` is a pure function, no browser globals

## Files to modify/create

```
app/src/pages/conflicts/ConflictsPage.tsx   ← add local state for resolution
app/src/pages/review/ReviewQueuePage.tsx     ← wire to conflicts data
app/src/pages/updates/UpdatesPage.tsx        ← wire fixture + UpdateDiffPanel
app/src/lib/updates.ts                       ← new: pure applySourceUpdate
app/src/data/updates/ticket-900-resolved.json  ← new: update fixture (per TASK-10a)
```

## Steps

1. Add `resolvedIds: Set<string>` state to `ConflictsPage`. On accept action: add conflict
   ID to set, show resolved badge on the card, move to collapsed section after 1s animation.

2. Wire `ReviewQueuePage` to `useConflicts()`, filter by `recommended` contains "Human review".

3. Write `app/src/lib/updates.ts` with pure `applySourceUpdate`.

4. Wire `UpdatesPage` to `useUpdatePreview()`. Add "Apply Update" button that calls
   `applySourceUpdate` and shows the diff in an inline panel.

5. Create `app/public/api/update-preview.json` (ticket 900 content, per TASK-10a spec).

6. Verify smoke test (TASK-17): `applySourceUpdate(ticket900Fixture)` called from Node.js
   returns `{ changedFacts: [...], changedFiles: [...], summary: "..." }` with no errors.

## Notes
- Do not build a real incremental graph re-crawl — `applySourceUpdate` returns a
  pre-computed diff for the demo fixture. That is sufficient for the demo story.
- **Two distinct auto-update mechanisms** — do not conflate them:
  - **Snapshot watcher** (TASK-19): runtime detection. When `build_app_snapshot.py` re-runs
    and replaces `snapshot.json` with a new `builtAt` timestamp, the frontend detects the
    change within 5s and re-fetches all data. This is how the system "updates automatically
    when source facts change" in production use.
  - **`applySourceUpdate`** (this task): demo story. A static fixture shows what would happen
    if ticket 900's status changed — before/after diff rendered in the UI. This demonstrates
    the *propagation concept* without requiring the Python bridge to re-run during the demo.
  Both are needed. The smoke test (TASK-17) tests `applySourceUpdate` as a pure function.
  The snapshot watcher is tested by running `build_app_snapshot.py` in a live dev session.
