# FactoryMemory — Investor-Demo Frontend Shell

A dark, Linear/Vercel-style React shell for the company-memory product. All 9 panels from the workflow are built as routed pages with realistic ACME Corp data served from mock REST endpoints (`public/api/*.json`). Built inside the existing `src/` Vite project so the Lovable preview works out of the box.

## Design system (set in `index.css` + `tailwind.config.ts`)

- Background: near-black `#0B0B12` with panel surfaces `#13131C` / `#191925`
- Accent: violet `#7C5CFF` matching the screenshot, plus hover/active tints
- High-contrast white text, muted slate for secondary, hairline borders
- Inter UI / mono for IDs and JSON, dense 13–14px body
- Reuses existing shadcn primitives: sidebar, card, badge, dialog, tabs, table, tooltip, sonner

## Global shell

- Collapsible icon `SidebarProvider` with: Company Memory, Graph, Conflicts (badge count), Sources, Review Queue, API Context, Settings
- Header: workspace switcher, global search (⌘K placeholder), sync status, "Build Company Memory" button
- React Router routes for all 9 screens; sidebar highlights active route; `/` redirects to `/memory`

## Mock data layer

- JSON files in `public/api/`: sources, entities, files, facts, conflicts, graph, changes, context/acme-corp
- Typed `apiClient.ts` wrapping `fetch('/api/...')` so swapping in the real Python-pipeline backend is a one-file change
- React Query for caching and loading states

## The 9 screens

1. **Sources** (`/sources`) — grid of source cards (Email, CRM, HR, Policies, Slack, IT Tickets, Business Records) with counts, "+N new" badges, Connect Source tile, last-synced footer, Build CTA
2. **Build Memory** (`/build`) — animated checklist (Normalize → Extract entities → Facts → Relationships → Conflicts → Memory files → Knowledge graph → AI context) with progress bar and hero illustration
3. **Virtual File System** (`/memory`) — left file tree (`/company/people`, `/customers`, `/products`, `/policies`, `/processes`, `/projects`, `/tasks`); right markdown viewer for the selected entity (ACME Corp default) with summary, key-facts table, open-risks list, status badges
4. **Fact Provenance** (drawer on `/memory`) — clicking any fact opens a right drawer with claim, source policy/section, excerpt, observed timestamp, confidence %, files-used count, "View source document" link
5. **Conflicts** (`/conflicts`) — conflict cards (HIGH/MED), side-by-side source comparison (CRM vs Email), "Why this matters", recommended action, Accept-A / Accept-B / Create merged fact / Assign owner buttons
6. **Graph View** (`/graph`) — entity relationship canvas (react-flow) with People/Customer/Product/Policy/Ticket/Project nodes, labeled edges (owns account, uses, governed by, depends on, affected by), filter legend, "Show conflicts" switch
7. **API Context** (`/api-context`) — entity selector, Get Context button, tabbed JSON / Markdown output with copy button — the structured agent payload
8. **Source Update & Propagation** (`/updates`) — pick a ticket/source, change status, see Impact Preview (facts / files / graph / risk that will change), Apply Update with simulated propagation + toast
9. **After Update / Change Log** (`/memory` Recent Changes panel + `/changelog`) — diff view (strikethrough old → new), recent changes feed grouped by fact / file / graph

## Polish

- Skeleton loaders, empty states, toast on Apply Update
- Sidebar collapses to icon strip under `md`
- 404 page restyled to match dark theme

## Out of scope (v1)

- Real auth, real backend, persistence of edits, working command palette, custom graph layout algorithm

## Deliverable

Investor-demo-ready shell with all 9 panels reachable and populated with the ACME Corp scenario from the screenshot — swap mock JSON for the Python pipeline output by editing `apiClient.ts`.