# TASK-14 — Graph Screen: Replace Hardcoded SVG with ReactFlow + Dagre

## Status
Pending (blocked on TASK-10)

## What changed
TASK-14 previously specified building a new `GraphScreen.tsx`. The `GraphPage.tsx` already
exists but uses a **hardcoded SVG with a `POS` map keyed on 6 node IDs** (`anna`, `acme`,
etc.) that breaks with any other data. This task replaces that SVG renderer with ReactFlow
and a dagre layout, consuming the real `graph.json` from TASK-10.

ReactFlow (`reactflow@11`) is already in `package.json` — no new dependency needed.
Add only `@dagrejs/dagre` for layout.

## Acceptance criteria
- `/graph` renders without crashing for the 60-node real Inazuma subgraph
- Nodes display: entity name, type badge (colour-coded by `node_type`)
- Edges display: relationship type label
- Layout is deterministic (dagre LR) — same JSON → same positions
- Node type filter checkboxes (already in the existing sidebar card) still work
- Clicking a node navigates to `/memory/{node.id}` (uses `useNavigate`)
- The existing "Show conflicts" switch is wired: conflicted nodes (those appearing in
  `conflicts.json`) get a red border
- Graph renders within 2 seconds for 60 nodes

## Files to modify/create

```
app/src/pages/graph/GraphPage.tsx       ← replace SVG with ReactFlow
app/src/components/graph/
  EntityNode.tsx                        ← new: custom ReactFlow node
  layout.ts                             ← new: dagre layout helper
```

## EntityNode design
```
┌─────────────────────────────┐
│  [type badge]   [• conflict]│
│  Entity Name                │
└─────────────────────────────┘
```
Node colour by `node_type`:
- `Employee` → blue
- `Customer` → purple
- `Product` → green
- `Client` / `Vendor` → grey
- `UnresolvedPerson/Product/Organization` → amber (dashed border)

Conflict dot: small red circle top-right if the node ID appears in any `conflicts.json` item.

## Layout helper (`layout.ts`)
```typescript
import dagre from '@dagrejs/dagre'

export function applyDagreLayout(nodes: Node[], edges: Edge[]) {
  const g = new dagre.graphlib.Graph()
  g.setDefaultEdgeLabel(() => ({}))
  g.setGraph({ rankdir: 'LR', nodesep: 50, ranksep: 120 })
  nodes.forEach(n => g.setNode(n.id, { width: 180, height: 56 }))
  edges.forEach(e => g.setEdge(e.source, e.target))
  dagre.layout(g)
  return nodes.map(n => {
    const pos = g.node(n.id)
    return { ...n, position: { x: pos.x - 90, y: pos.y - 28 } }
  })
}
```

## GraphPage replacement plan
1. Remove the entire `POS` map and `<svg>` block.
2. Import `ReactFlow`, `Background`, `Controls` from `reactflow`.
3. Map `data.nodes` → ReactFlow `Node[]` with `type: 'entityNode'` and `data: {label, nodeType, hasConflict}`.
4. Map `data.edges` → ReactFlow `Edge[]` with `label` field.
5. Apply `applyDagreLayout()` on the mapped nodes/edges.
6. Render `<ReactFlow nodes={laidOut} edges={edges} nodeTypes={{ entityNode: EntityNode }}>`.
7. Keep the existing filter sidebar card — connect it to ReactFlow's `nodes` array via
   `hidden` flag on filtered-out nodes.
8. Add `onNodeClick` → `navigate(\`/memory/${node.id}\`)`.

## Steps

1. `cd app && npm install @dagrejs/dagre @types/dagre`.

2. Create `app/src/components/graph/layout.ts` with `applyDagreLayout`.

3. Create `app/src/components/graph/EntityNode.tsx` as a custom ReactFlow node component.

4. Replace the SVG block in `GraphPage.tsx` with ReactFlow renderer.

5. Derive conflicted node IDs from `useConflicts()` data.

6. Wire node click → navigate to memory page.

7. Verify in browser: 60-node Inazuma graph renders, filters work, clicking a node opens
   the correct entity.

## Performance note
Dagre layout on 60 nodes is synchronous and fast (< 50ms). `useMemo` the layout result
keyed on `[data?.nodes, data?.edges]` so it does not recompute on re-renders.
