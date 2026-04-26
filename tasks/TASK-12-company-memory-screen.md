# TASK-12 — Company Memory Screen: Polish and Real-Data Validation

## Status
Pending (blocked on TASK-11)

## What changed
TASK-12 previously specified building `FileTree.tsx`, `MemoryFileView.tsx`, and
`FactChip.tsx` from scratch. **All three are already built** in the existing frontend.
This task validates the existing components work with real Inazuma data and adds the
remaining gaps.

## Existing components (in `app/src/pages/memory/MemoryPage.tsx`)
- `TreeRow` — recursive file tree with expand/collapse ✓
- `EntityView` — summary, key facts table, open risks, recent changes ✓
- `FactRow` — fact display with `ConfidenceBadge`, click → opens provenance sheet ✓
- Provenance `Sheet` drawer with claim/source/section/excerpt/confidence ✓

## Gap analysis — what still needs work

### Gap 1: File tree does not have four content category folders
`files.json` from TASK-10 will write the correct tree structure with:
`/company/people/`, `/company/customers/`, `/company/products/`,
`/company/policies/`, `/company/tasks/`, `/company/org-chart.md`, `/company/account-map.md`.
The `TreeRow` component renders whatever structure `files.json` provides — no code change
needed. **Verify** the tree renders all four categories correctly with real data.

### Gap 2: File tree items have no conflict badge
Add a small red dot to tree file nodes that have `openRisks.length > 0`.
`build_app_snapshot.py` writes `openRisks` in each `entity-{id}.json`. The tree node
needs to carry this signal. Options:
- Add an `hasConflict?: boolean` flag to `TreeNode` type and populate it in `files.json`
- Or: load `conflicts.json` and cross-reference in the tree render

### Gap 3: No search/filter on file tree
TASK-11 adds a minimal `searchEntities` — wire a filter `<input>` above the file tree
in `MemoryPage.tsx` so users can type a name and narrow the tree.

### Gap 4: ConfidenceBadge accepts `"HIGH"|"MEDIUM"|"LOW"` strings
`ConflictsPage` passes severity as `"HIGH"` etc. but `ConfidenceBadge` expects
`"high"|"medium"|"low"`. Ensure the badge handles both cases (case-insensitive compare).

## Acceptance criteria
- App boots with `/memory/emp_9001` (Sophia Brown) — her entity file loads, name visible
- File tree shows all four content categories as top-level folders
- File tree items with open conflicts have a visible red indicator
- Clicking any employee in `/company/people/` loads their entity file
- Key facts show real labels and values from `mentions.jsonl` (not synthetic ACME data)
- Open risks section reflects real conflicts from `conflicts.json`
- Clicking a fact opens the provenance sheet with real `provenance.json` data
- `ConfidenceBadge` renders correctly for both `"high"` and `"HIGH"` inputs

## Steps

1. Verify `MemoryPage.tsx` boots to `emp_9001` after TASK-11 route wiring.

2. Confirm file tree renders all four content-category folders from `files.json`.

3. Add `hasConflict?: boolean` to `TreeNode` type in `types.ts` and render a
   small `•` dot in `TreeRow` when true.

4. Update `build_app_snapshot.py` (or `files.json` generation) to set `hasConflict`
   on any tree node whose entity has `openRisks.length > 0`.

5. Wire filter input in `MemoryPage.tsx` above the tree (calls `searchEntities` from TASK-11).

6. Fix `ConfidenceBadge` to accept uppercase severity strings.

7. Walk through all fact chips in Sophia Brown's file — confirm they click open and
   show real provenance data.

## Design notes
- Keep `TreeRow` component unchanged except for the conflict dot — it already works.
- The provenance Sheet is already wired in `MemoryPage` — just validate it works with
  real `mention_id` keys from `provenance.json`.
- No new components needed unless gap analysis above uncovers one.
