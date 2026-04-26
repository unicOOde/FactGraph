# TASK-17 — Demo Polish, Smoke Tests, and Presentation Fixtures

## Status
Pending (blocked on TASK-16)

## What changed
TASK-17 is largely the same goal. Updated smoke tests to match the simpler architecture:
no `buildMemory()` compiler, no `MemorySnapshot` schema — tests verify the data bridge
output and the pure `applySourceUpdate` function. Also dropped the Ajv schema test
since the Python bridge is now the validation layer.

## Goal
Harden the app for a judged three-minute demo. Add Vitest smoke tests for the three
critical paths, polish all empty states, and confirm the demo script can be executed
click-by-click without crashes.

## Acceptance criteria

### Smoke tests
`npm test` passes all three test files:

#### `app/src/test/data-bridge.test.ts`
Verify `app/public/api/entity-emp_9001.json` exists and has the correct shape:
```typescript
import { describe, it, expect } from 'vitest'
import sophia from '../../public/api/entity-emp_9001.json'

describe('data bridge output', () => {
  it('entity-emp_9001.json has required fields', () => {
    expect(sophia.id).toBe('emp_9001')
    expect(sophia.name).toBe('Sophia Brown')
    expect(sophia.keyFacts.length).toBeGreaterThan(0)
    // emp_9001 has structured-only keyFacts from SRC-011 (no GLiNER coverage in manifest)
    const factLabels = sophia.keyFacts.map((f: { label: string }) => f.label)
    expect(factLabels).toContain('email')
  })
})
```

#### `app/src/test/search.test.ts`
Verify `searchMemory` is a pure function:
```typescript
import { describe, it, expect } from 'vitest'
import { searchMemory } from '../lib/search'

describe('searchMemory', () => {
  it('returns Sophia Brown as first hit for "Sophia"', () => {
    const entities = [
      { id: 'emp_9001', name: 'Sophia Brown', type: 'Employee', path: '/company/people/sophia-brown.md' },
      { id: 'emp_0001', name: 'Raj Patel', type: 'Employee', path: '/company/people/raj-patel.md' },
    ]
    const hits = searchMemory('Sophia', entities)
    expect(hits[0].id).toBe('emp_9001')
  })
})
```

#### `app/src/test/source-update.test.ts`
Verify `applySourceUpdate` is pure and callable from Node.js (no browser globals):
```typescript
import { describe, it, expect } from 'vitest'
import { applySourceUpdate } from '../lib/updates'
import ticket900 from '../../public/api/update-preview.json'

describe('applySourceUpdate', () => {
  it('returns changedFiles for ticket 900 fixture', () => {
    const fixture = {
      sourceId: ticket900.ticket.id,
      recordId: '900',
      field: 'Resolution',
      updateType: 'status_change',
      before: { status: ticket900.ticket.currentStatus },
      after:  { status: ticket900.ticket.newStatus },
      updatedAt: ticket900.ticket.updateTime,
    }
    const { changedFacts, changedFiles, summary } = applySourceUpdate(fixture)
    expect(changedFiles.length).toBeGreaterThan(0)
    expect(summary).toBeTruthy()
  })
})
```

### App quality
- No `console.error` or unhandled rejections on load
- All 10 routes are navigable without crashes
- No visible placeholder text ("Lorem ipsum", "TODO", "Coming soon")
- Empty states are polished: icon + headline + supporting text
- `ConfidenceBadge` consistent across Conflicts, MemoryPage, and ProvenancePanel
- App loads in < 3 seconds on cold start (entity JSON files are small)
- `npm run build` exits 0 with no TypeScript errors

### Demo fixtures verified
- App boots to `/memory/emp_9001` — Sophia Brown pre-loaded
- `/conflicts` shows at least 3 real conflicts
- `/review` shows at least 1 "human review" conflict
- `/updates` pre-loaded with ticket 900 (from `update-preview.json`)
- `/graph` renders 60-node Inazuma subgraph
- `/api-context?entity=emp_9001` shows Sophia's context bundle

## Demo script verification checklist

| Step | Action | What to verify |
|------|--------|----------------|
| 1 | App loads | `/memory/emp_9001` open, Sophia Brown's name visible |
| 2 | Open her entity file | Generated key facts visible (real labels/values, not ACME) |
| 3 | Click a fact chip (level or email — structured facts from SRC-011) | Provenance sheet opens, shows `SRC-011/emp_9001`, HR record excerpt; Sophia has no GLiNER mentions |
| 4 | Open `/conflicts` | ≥ 1 auto-resolvable, ≥ 1 human-review conflict visible |
| 5 | Open `/graph` | Sophia's node visible, at least her reportees connected, no crash |
| 6 | Click Sophia's node in graph | Navigates to `/memory/emp_9001` |
| 7 | Open `/api-context?entity=emp_9001` | JSON shows `id: "emp_9001"`, keyFacts, graphNeighbours |
| 8 | Open `/updates`, click Apply | Toast fires, UpdateDiffPanel shows before/after for ticket 900 |

## Steps

1. Create the three test files above.

2. Run `npm test` — fix any failures (likely import path issues).

3. Walk the demo script step by step in the browser — note any crashes or blank states.

4. Polish: replace any remaining ACME Corp hardcodes with real entity names or generic labels.

5. Ensure the Sidebar badge "3" on Conflicts updates to reflect real conflict count from
   `conflicts.json` (read dynamically with `useConflicts()`).

6. Run `npm run build` — fix any TypeScript errors.

7. Check bundle size: `ls -lh dist/assets/*.js` — warn if any chunk > 1 MB.

## Final build check
```bash
cd app
npm run build
# Must exit 0, no TypeScript errors
# dist/ must build cleanly
```

## Notes
- The demo should never require typing anything — all interactions are clicks.
- If `app/public/api/entity-*.json` are too numerous to serve in Vite dev, they are
  still static files — Vite handles them correctly. No special config needed.
- Sidebar conflict badge: replace the hardcoded `badge: 3` in `AppSidebar.tsx` with a
  dynamic count from `useConflicts()`. One small change, high demo polish value.
