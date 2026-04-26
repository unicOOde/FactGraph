# TASK-20 — Generalization Proof (Novel Source via Python Bridge)

## Status
Pending (blocked on TASK-10)

## What changed
TASK-20 previously specified a TypeScript `SourceAdapter` interface and
`adapterRegistry.register()` pattern from TASK-11. Those do not exist in this
architecture. The extension point is now `build_app_snapshot.py` — the Python bridge.
Generalization is proved by adding a new source to the bridge without touching any
frontend code.

## Goal
Demonstrate that FactoryMemory generalizes beyond the Inazuma dataset by adding a novel
source type via `build_app_snapshot.py` — without changing any frontend code. A new JSON
contact list is ingested, entity files are produced, and contacts appear in the app's file
tree, fact view, and search — using only the Python bridge extension point.

## Context
The final criteria requires "generalize beyond the provided dataset and data format."
In this architecture the extension point is the Python bridge: write a loader function,
wire it into `build_app_snapshot.py --include-contacts`, and the frontend automatically
shows the new entities because it reads the output JSON files.

The novel source type is a **plain JSON contact list** — deliberately simple to keep focus
on the extension mechanism, not data engineering.

## Acceptance criteria
- `python scripts/build_app_snapshot.py --include-contacts` runs without errors
- `app/public/api/entity-CON-*.json` files are written for each contact
- Contacts appear in the file tree under `/external/contacts/` in `files.json`
- Contacts' facts appear in `provenance.json` with `source: "SRC-EXT-001/CON-*"`
- `searchMemory('Priya')` in the UI returns the contact entity as a hit
- If a contact name matches an existing Inazuma employee (fuzzy match), a conflict is
  emitted in `conflicts.json` rather than creating a duplicate entity
- Running without `--include-contacts` produces no contact files (default behaviour
  unchanged)
- No frontend code changes are required to show the new source

## Contact fixture
`scripts/contacts_fixture.json` — 15 synthetic records, 3–4 with names matching real
Inazuma employees for the merge/conflict test:

```json
[
  {
    "id": "CON-001",
    "full_name": "Priya Sharma",
    "title": "Senior Engineer",
    "department": "Engineering",
    "email": "priya.sharma@inazuma.co",
    "notes": "Key contact for API integration."
  },
  {
    "id": "CON-002",
    "full_name": "External Partner Alice",
    "title": "Solutions Architect",
    "department": "Partnerships",
    "email": "alice@partner.com",
    "notes": "Primary contact for vendor integration."
  }
]
```
3–4 records should have `full_name` values matching Inazuma employees in `nodes.jsonl`
(e.g. "Sophia Brown", "Raj Patel") to test the conflict path.

## Changes to `build_app_snapshot.py`

Add a `load_contacts(path)` function:
```python
def load_contacts(path: Path) -> None:
    """Ingest contacts_fixture.json into app/public/api/ as SRC-EXT-001."""
    data = json.loads(path.read_text(encoding='utf-8'))
    for contact in data:
        node_id = f"CON-{contact['id']}"
        entity  = {
            "id":          node_id,
            "path":        f"/external/contacts/{slugify(contact['full_name'])}.md",
            "name":        contact["full_name"],
            "type":        "Contact",
            "lastUpdated": "just now",
            "summary":     contact.get("notes", ""),
            "keyFacts": [
                {"id": f"{node_id}-title",  "label": "title",      "value": contact.get("title", ""),      "confidence": "high"},
                {"id": f"{node_id}-dept",   "label": "department", "value": contact.get("department", ""), "confidence": "high"},
                {"id": f"{node_id}-email",  "label": "email",      "value": contact.get("email", ""),      "confidence": "high"},
            ],
            "openRisks": [],
            "recentChanges": []
        }
        # Check for name collision with existing Inazuma employees
        if contact["full_name"] in employee_name_index:
            emit_contact_conflict(contact, employee_name_index[contact["full_name"]])
        else:
            write_entity_file(node_id, entity)
            add_to_file_tree("/external/contacts/", node_id, contact["full_name"])
            add_to_provenance(node_id, contact)
```

Wire it in `main()` under an `--include-contacts` argparse flag:
```python
if args.include_contacts:
    contacts_path = ROOT / "scripts" / "contacts_fixture.json"
    load_contacts(contacts_path)
```

## Steps

1. Write `scripts/contacts_fixture.json` (15 records, 3–4 matching employee names).

2. Add `load_contacts()` function to `build_app_snapshot.py`.

3. Add `--include-contacts` flag to the argparse in `main()`.

4. Run `python scripts/build_app_snapshot.py --include-contacts` — verify output files
   written.

5. Start `npm run dev` — navigate file tree to `/external/contacts/` — verify contacts
   visible.

6. Click a contact entity — verify key facts show title/department/email from fixture.

7. Verify conflict emitted for matching employee names (appears in `conflicts.json`).

8. Run without `--include-contacts` — verify no contact files written, no conflict for
   matching names.

## Notes
- No frontend changes required — this is the proof. The Python bridge is the only
  extension point needed to add a new source type.
- `slugify(full_name)` → lowercase, spaces to dashes, strip punctuation.
- The contact conflict (matching employee name) shows that entity resolution is already
  in the bridge — it handles new sources the same way it handles competing Inazuma sources.
- Keep the fixture small (15 records). The goal is the mechanism proof, not data coverage.
