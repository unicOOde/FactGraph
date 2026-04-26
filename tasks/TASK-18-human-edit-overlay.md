# TASK-18 — Human Edit Overlay

## Status
Pending (blocked on TASK-12)

## What changed
There is no `buildMemory()` compiler in TypeScript — all data comes from static JSON files
written by `build_app_snapshot.py`. Human edits are therefore a **client-side overlay**:
stored in `localStorage`, applied when rendering `FactRow`, and never written back to the
static JSON. They survive page reloads but are cleared if `build_app_snapshot.py` re-runs
and React Query re-fetches the entity files.

Remove all references to `buildMemory()` accepting `UserEditStore` — that function does
not exist in this architecture.

## Goal
Let users correct extracted facts and add new facts in the UI. Edits are persisted to
`localStorage`, visually distinguished from pipeline output, and applied as an overlay on
the fetched entity JSON.

## Context
The final criteria requires "both business users and AI to inspect, validate, **edit, and
extend**." Every task up to this point treats facts as read-only. This task adds the write
path.

Human edits are a client-side overlay — they do not touch the static JSON files. If the
Python bridge re-runs, the overlay remains in `localStorage` and is re-applied on top of
whatever the bridge wrote.

## Acceptance criteria
- Double-clicking a fact row in `MemoryPage` enters edit mode for that fact
- On confirm: edit is saved to `localStorage` and the fact displays the new value
  with an `(edited)` label
- New facts can be added to any entity via an "Add Fact" button
- Human-edited facts show `confidence: 1.0` and `(edited)` indicator
- Edits survive page reload (`localStorage` persists)
- A `UserEdit` record stores: `editId`, `entityId`, `factId`, `attribute`, `newValue`,
  `editedAt`, `note?`
- A "Reset edits" button clears all `localStorage` edits and restores pipeline values

## Data types (add to `app/src/lib/types.ts` or `app/src/lib/edits.ts`)
```typescript
interface UserEdit {
  editId: string
  entityId: string
  factId: string        // fact being overridden (or 'new' for additions)
  attribute: string
  newValue: string
  editedAt: string
  note?: string
}

type UserEditStore = Record<string, UserEdit>  // keyed by editId
```

## Implementation

### `useUserEdits` hook (`app/src/lib/use-user-edits.ts`)
```typescript
export function useUserEdits() {
  const [edits, setEdits] = useState<UserEditStore>(() =>
    JSON.parse(localStorage.getItem('factoryMemory.userEdits') ?? '{}')
  )
  const addEdit = (edit: UserEdit) => {
    const next = { ...edits, [edit.editId]: edit }
    setEdits(next)
    localStorage.setItem('factoryMemory.userEdits', JSON.stringify(next))
  }
  const removeEdit = (editId: string) => {
    const next = { ...edits }
    delete next[editId]
    setEdits(next)
    localStorage.setItem('factoryMemory.userEdits', JSON.stringify(next))
  }
  return { edits, addEdit, removeEdit }
}
```

### `FactRow` edit mode (in `MemoryPage.tsx`)
- Double-click on a `FactRow` → replaces display with inline `<input>` + confirm/cancel
- On confirm: calls `addEdit({ editId: uuid(), entityId, factId: f.id, attribute: f.label,
  newValue, editedAt: new Date().toISOString() })`
- After save: `FactRow` renders the `newValue` with a small `edited` badge

### Overlay logic
In `MemoryPage.tsx` (or a helper), apply edits to the entity's `keyFacts` before rendering:
```typescript
const displayFacts = entity.keyFacts.map(f => {
  const edit = Object.values(edits).find(e => e.factId === f.id)
  return edit ? { ...f, value: edit.newValue, confidence: 'high', edited: true } : f
})
```

### `AddFactPanel.tsx` (new minimal component)
- "Add Fact" button opens a small inline form: `attribute` input + `value` input + save
- On save: generates a new fact ID (`'new-' + uuid()`), calls `addEdit`
- New fact appended to `displayFacts` with `edited: true`

## Steps

1. Create `app/src/lib/use-user-edits.ts` with the `useUserEdits` hook.

2. Update `MemoryPage.tsx`: import `useUserEdits`, apply overlay to `keyFacts` before
   passing to `EntityView`, pass `edits` and `addEdit` down to `FactRow`.

3. Update `FactRow` in `MemoryPage.tsx` to support double-click edit mode.

4. Add `edited` visual treatment to `FactRow`: small `pencil` icon + `(edited)` text
   in muted colour next to the value.

5. Build `AddFactPanel.tsx` — inline form below the key facts table.

6. Add "Reset all edits" button in Settings page (`/settings`) that clears `localStorage`.

7. Verify: edit Sophia Brown's title → reload page → edited value still shows →
   click reset → original value restored.

## Notes
- No store actions needed — `useUserEdits` is a self-contained hook with localStorage.
- Human edits are not sent to the Python pipeline. They are purely a UI layer.
- `edited: true` on the fact object is a display flag — the underlying `entity-*.json`
  is never modified.
