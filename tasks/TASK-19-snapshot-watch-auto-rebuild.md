# TASK-19 — Snapshot Watch and Auto-Rebuild

## Status
Pending (blocked on TASK-18)

## What changed
There is no `buildMemory()` TypeScript compiler to re-run. "Rebuilding" in this
architecture means re-fetching all static JSON files from `app/public/api/` via React
Query's `invalidateQueries`. When `build_app_snapshot.py` re-runs on the server and
replaces the JSON files, the app detects the change and re-fetches everything —
no TypeScript compilation needed.

Remove all references to `buildMemory(newSnap, userEdits, previous)` and
`MemoryFile.versions[]` from this task — those concepts do not exist in this architecture.

## Goal
When `build_app_snapshot.py` re-runs and writes a new `snapshot.json` with an updated
`builtAt` timestamp, the app detects the change within 5 seconds and re-fetches all data
without a page reload. A visible indicator shows when a re-fetch is in progress.

## Context
The final criteria requires "update automatically when source facts change." This task
adds the detection layer: polling `snapshot.json`, comparing `builtAt`, and triggering
React Query cache invalidation when a new build is detected.

## Acceptance criteria
- When `snapshot.json` is replaced by a new `build_app_snapshot.py` run, the app detects
  the change within 5 seconds
- All React Query caches are invalidated: entity files, conflicts, graph, sources, provenance
- A toast notification announces "Memory updated — N entities, N conflicts"
- A "Last updated" timestamp is shown in the sidebar footer or header
- A manual "Rebuild Memory" button in the sidebar triggers the same invalidation
- Polling is active in development; disabled in production unless
  `VITE_ENABLE_SNAPSHOT_WATCH=true`

## Implementation

### `snapshot-watcher.ts` (`app/src/lib/snapshot-watcher.ts`)
```typescript
interface SnapshotMeta {
  builtAt: string
  entityCount: number
  conflictCount: number
}

export function startSnapshotWatcher(
  onNewBuild: (meta: SnapshotMeta) => void,
  intervalMs = 3000,
): () => void {
  let lastBuiltAt: string | null = null

  const check = async () => {
    try {
      const res = await fetch('/api/snapshot.json', { cache: 'no-store' })
      if (!res.ok) return
      const meta: SnapshotMeta = await res.json()
      if (meta.builtAt !== lastBuiltAt) {
        lastBuiltAt = meta.builtAt
        if (lastBuiltAt !== null) onNewBuild(meta)  // skip first load
        else lastBuiltAt = meta.builtAt             // initialise without firing
      }
    } catch { /* network error — skip */ }
  }

  check()  // initialise lastBuiltAt immediately
  const id = setInterval(check, intervalMs)
  return () => clearInterval(id)
}
```

### Wire to React Query (`app/src/App.tsx` or a `SnapshotWatcher.tsx` component)
```tsx
import { useQueryClient } from '@tanstack/react-query'
import { startSnapshotWatcher } from '@/lib/snapshot-watcher'
import { toast } from 'sonner'

function SnapshotWatcher() {
  const queryClient = useQueryClient()
  useEffect(() => {
    if (!import.meta.env.DEV && import.meta.env.VITE_ENABLE_SNAPSHOT_WATCH !== 'true')
      return
    const stop = startSnapshotWatcher((meta) => {
      queryClient.invalidateQueries()  // re-fetch everything
      toast.success(`Memory updated — ${meta.entityCount} entities, ${meta.conflictCount} conflicts`)
    })
    window.addEventListener('beforeunload', stop)
    return () => { stop(); window.removeEventListener('beforeunload', stop) }
  }, [queryClient])
  return null
}
```
Mount `<SnapshotWatcher />` inside `<QueryClientProvider>` in `App.tsx`.

### `lastRebuiltAt` display
Add to `AppSidebar` footer (below the Settings link):
```tsx
const [lastRebuiltAt, setLastRebuiltAt] = useState<string | null>(null)
// Update on each successful queryClient.invalidateQueries() call
```
Show as: `"Updated 2 min ago"` using `date-fns/formatDistanceToNow`.

### Manual "Rebuild" button
In `AppSidebar` footer:
```tsx
<button onClick={() => { queryClient.invalidateQueries(); toast('Re-fetching data...') }}>
  <RefreshCw className="h-4 w-4" />
  {!collapsed && <span>Refresh</span>}
</button>
```

## Steps

1. Implement `snapshot-watcher.ts`.

2. Create `SnapshotWatcher.tsx` component — mounts watcher, calls `invalidateQueries` on
   new build, fires toast.

3. Mount `<SnapshotWatcher />` in `App.tsx` inside `QueryClientProvider`.

4. Add `lastRebuiltAt` state and Refresh button to `AppSidebar` footer.

5. Test: run `python scripts/build_app_snapshot.py` while `npm run dev` is running →
   within 5 seconds all data re-fetches and toast appears.

6. Verify: human edits (from TASK-18 `localStorage`) survive the re-fetch (they are a
   client-side overlay, not stored in the JSON files — unaffected by invalidation).

## Notes
- `queryClient.invalidateQueries()` with no arguments invalidates all cached queries.
  This is intentional — when the Python bridge re-runs, all data may have changed.
- Human edits survive because they live in `localStorage`, not in React Query cache.
- `snapshot.json` is written by `build_app_snapshot.py` as the final step — if the
  script fails partway through, the timestamp does not change and the app does not
  re-fetch stale partial data.
