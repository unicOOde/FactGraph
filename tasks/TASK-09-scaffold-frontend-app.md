# TASK-09 — Adopt Existing Frontend and Fix Blockers

## Status
**Complete** (2026-04-26)
- `frontend/company-compass-main/` copied to `app/`
- `BuildPage.tsx` created at `app/src/pages/build/BuildPage.tsx`
- `endpoints.ts` entity route fixed to use dynamic `entity-${id}.json`
- `GraphPage.tsx` `POS` map replaced with `buildPosMap()` circle auto-layout
- `npm run build` exits 0, 0 TypeScript errors, 1745 modules

## What changed
TASK-09 previously specified scaffolding a new Vite + React app from scratch.
**That is cancelled.** A complete, investor-demo-ready frontend already exists at
`frontend/company-compass-main/`. This task adopts it, fixes three known blockers,
and verifies the dev server runs cleanly.

## Existing frontend inventory
Located at `frontend/company-compass-main/`:
- Vite 5 + React 18 + TypeScript + Tailwind CSS v3 + shadcn/ui
- React Router v6, React Query v5, ReactFlow (already installed), recharts, sonner
- 10 routed screens: `/memory`, `/sources`, `/build`, `/conflicts`, `/graph`,
  `/api-context`, `/updates`, `/changelog`, `/review`, `/settings`
- Clean data layer: `src/lib/api/client.ts` (fetch transport) →
  `src/lib/api/endpoints.ts` (typed routes) → `src/lib/queries/index.ts` (React Query hooks)
- All data served from `public/api/*.json` mock fixtures — one-file swap to change backend
- Full shadcn component library (40+ components), AppSidebar with collapsible nav

## Three blockers to fix

### Blocker 1 — Missing BuildPage
`App.tsx` imports `BuildPage` from `@/pages/build/BuildPage.tsx` but the directory does
not exist. App will not compile. Create a minimal BuildPage that consumes `build-steps.json`.

### Blocker 2 — Hardcoded graph POS map
`GraphPage.tsx` uses a `POS` lookup keyed on 6 hardcoded node IDs (`anna`, `acme`, etc.).
Any real data will produce nodes with different IDs and all positions will be `undefined`,
breaking the SVG render. This will be fixed properly in TASK-14 (ReactFlow + dagre).
For now: add a `POS` fallback so unknown node IDs are positioned at a grid offset
rather than rendering null — keeps the page from crashing with real data.

### Blocker 3 — Entity endpoint ignores ID
`endpoints.ts` line 23:
```typescript
entity: (_id: string) => get<EntityResponse>("/entity-acme.json"),
```
The `_id` is discarded. Change to:
```typescript
entity: (id: string) => get<EntityResponse>(`/entity-${id}.json`),
```
This enables `build_app_snapshot.py` (TASK-10) to write one JSON file per entity and
`MemoryPage` to load whichever entity is selected in the file tree.

## Move
```
frontend/company-compass-main/  →  app/
```
Keep the original under `frontend/` for reference until TASK-17 (demo polish) is complete.
Update CLAUDE.md to document `app/` as the frontend root.

## Acceptance criteria
- `cd app && npm install && npm run dev` starts without errors at `localhost:5173`
- `npm run build` produces a clean bundle with no TypeScript errors
- All 10 routes are reachable without crashes
- `/build` loads (no import error)
- `/graph` loads without null-position crashes
- Entity endpoint uses dynamic ID (confirmed by opening browser DevTools Network tab)

## Steps

1. Copy `frontend/company-compass-main/` to `app/`.

2. Run `npm install` inside `app/`.

3. Create `app/src/pages/build/BuildPage.tsx`:
   ```tsx
   import { useBuildSteps } from "@/lib/queries";
   import { PageHeader } from "@/components/layout/PageHeader";
   import { Card } from "@/components/ui/card";
   import { CheckCircle2, Circle } from "lucide-react";

   export default function BuildPage() {
     const { data } = useBuildSteps();
     return (
       <div className="flex h-full flex-col">
         <PageHeader title="Build Memory" description="Pipeline stage progress" />
         <div className="p-6 space-y-3 max-w-xl">
           {data?.steps.map((s) => (
             <Card key={s.id} className="flex items-center gap-3 p-4">
               {s.done
                 ? <CheckCircle2 className="h-5 w-5 text-success shrink-0" />
                 : <Circle className="h-5 w-5 text-muted-foreground shrink-0" />}
               <div>
                 <div className="text-sm font-medium">{s.label}</div>
                 <div className="text-xs text-muted-foreground">{s.detail}</div>
               </div>
             </Card>
           ))}
         </div>
       </div>
     );
   }
   ```
   Add `export { default } from "./BuildPage";` in `app/src/pages/build/index.ts`.

4. Add `BuildPage` import to `App.tsx` and its `/build` route (it may already be there —
   the import was present but the file was missing).

5. Fix `endpoints.ts` entity route to use the dynamic ID.

6. Add a POS fallback in `GraphPage.tsx` so nodes without a hardcoded position are placed
   on a grid (`x = (index % 4) * 220`, `y = Math.floor(index / 4) * 160`).

7. Run `npm run dev` — verify all routes load.

8. Run `npm run build` — must exit 0.

## Verification
```bash
cd app
npm run dev    # localhost:5173, all 10 routes load without error
npm run build  # exit 0, no TS errors
```
