# TASK-05b — SRC-017 PDF Extraction with Docling

## Status
Ready

## Goal
Extract section text from the 24 Inazuma policy PDFs using Docling, add them to the
extraction pipeline as SRC-017, run GLiNER/Pioneer on the `section_text` field, and
merge the resulting mentions into `mentions.jsonl` so the `policy_extraction` eval domain
in the Pioneer training package is populated.

## Context
`policy_extraction` is the only eval domain with 0 examples in the current training
package because SRC-017 was excluded from the manifest when the full-scale run was
performed (no PDF library was installed at that time). Docling is the chosen PDF library —
it produces structured document output with section/heading detection, which matches
the `section_text` field contract in `source_routing.yaml`.

The 24 PDFs are in `Dataset/Policy_Documents/`. Their filenames are URL-encoded
(e.g. `Inazuma%20code%20of%20ethics.pdf`).

## Contract (from `source_routing.yaml` and `gliner_label_packs.yaml`)
- **Source ID**: `SRC-017`
- **Field**: `section_text` (one manifest row per policy section)
- **Label pack**: `policy_doc` (version 1.0.0, confidence threshold 0.65)
- **Labels**: `REGULATION`, `POLICY_OBLIGATION`, `ROLE_OR_POSITION`, `ORGANIZATION`,
  `DATA_CATEGORY`, `PLACEHOLDER`
- **Chunking**: `SW512-50` (sliding window 512 tokens, 50-token overlap)
- **Surrogate key**: `slugify(url_decode(filename))` — e.g.
  `inazuma-co-information-security-policy` for `Inazuma.co%20Information%20Security%20Policy.pdf`
- **Pre-processing**:
  - Split on section headings matching `^[0-9]+\.\s+[A-Z]`
  - Strip placeholder text matching `\[Provide a detailed description[^\]]*\]`
    (DQR-009 — Employee Handbook has unfilled template sections)

## Installation
```bash
.venv/Scripts/pip install docling
```

Docling downloads model weights on first use (~500 MB). Run a one-line smoke test first:
```bash
.venv/Scripts/python -c "from docling.document_converter import DocumentConverter; print('docling OK')"
```

## Step 1 — Build the policy manifest

Add `src017()` to `scripts/build_full_manifest.py`:

```python
import urllib.parse
import re as _re

def _slugify(text: str) -> str:
    text = urllib.parse.unquote(text)          # decode URL encoding
    text = text.lower()
    text = _re.sub(r"[^\w\s-]", "", text)      # remove punctuation
    text = _re.sub(r"[\s_]+", "-", text)       # spaces → hyphens
    text = text.strip("-")
    return text

def _strip_placeholders(text: str) -> str:
    return _re.sub(r"\[Provide a detailed description[^\]]*\]", "", text).strip()

def src017() -> Generator[dict, None, None]:
    """SRC-017 Policy_Documents/*.pdf — field: section_text
    Uses Docling for structured PDF extraction. One row per section.
    """
    from docling.document_converter import DocumentConverter

    pdf_dir = ROOT / "Dataset/Policy_Documents"
    converter = DocumentConverter()

    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        policy_id = _slugify(pdf_path.stem)
        result = converter.convert(str(pdf_path))
        doc = result.document

        current_heading: str | None = None
        current_paragraphs: list[str] = []

        def _flush() -> Generator[dict, None, None]:
            if current_paragraphs:
                section_text = (
                    (current_heading + "\n" if current_heading else "") +
                    " ".join(current_paragraphs)
                )
                section_text = _strip_placeholders(section_text)
                if len(section_text) > 50:  # skip near-empty sections
                    section_id = f"{policy_id}__{_slugify(current_heading or 'intro')}"
                    yield _row("SRC-017", str(pdf_path.relative_to(ROOT)),
                               section_id, "section_text", section_text)

        for item, _ in doc.iterate_items():
            from docling_core.types.doc import TextItem, SectionHeaderItem
            if isinstance(item, SectionHeaderItem):
                yield from _flush()
                current_heading = item.text
                current_paragraphs = []
            elif isinstance(item, TextItem):
                current_paragraphs.append(item.text)

        yield from _flush()
```

Then add `("SRC-017", src017())` to the `generators` list in `main()`.

**Write a separate policy-only manifest** (do not overwrite the full manifest):
```python
# In a standalone script or add a --policy-only flag:
POLICY_MANIFEST = ROOT / "Pipeline/02_extraction_contracts/gliner_policy_manifest.jsonl"
rows = list(src017())
POLICY_MANIFEST.write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
    encoding="utf-8",
)
print(f"Policy manifest: {len(rows)} rows from {len(set(r['record_id'].split('__')[0] for r in rows))} PDFs")
```

Expected: ~200–400 section rows across 24 PDFs.

## Step 2 — Run extraction on policy sections only

`run_pilot.py` reads the manifest path from `gliner_runtime_config.yaml`. Override it
temporarily using the `MANIFEST_PATH` env var (add this support if not present) or pass
a config override.

Cleanest approach — run with a dedicated output dir:
```bash
MANIFEST_PATH=Pipeline/02_extraction_contracts/gliner_policy_manifest.jsonl \
OUTPUT_DIR=Pipeline/03_gliner_pilot_extraction/policy_run \
.venv/Scripts/python src/extraction/run_pilot.py
```

If `run_pilot.py` does not yet support `MANIFEST_PATH` / `OUTPUT_DIR` env overrides,
add them (see Step 2a below).

### Step 2a — Add env overrides to `run_pilot.py`

Near the top of `run_pilot.py`, after loading `runtime`:
```python
import os
manifest_override = os.environ.get("MANIFEST_PATH")
if manifest_override:
    runtime["manifest_path"] = manifest_override

output_override = os.environ.get("OUTPUT_DIR")
if output_override:
    from pathlib import Path as _P
    runtime["output_dir"] = str(_P(output_override))
    _P(output_override).mkdir(parents=True, exist_ok=True)
```

## Step 3 — Merge policy mentions into main `mentions.jsonl`

```bash
.venv/Scripts/python - <<'EOF'
from pathlib import Path
main_path = Path("Pipeline/03_gliner_pilot_extraction/mentions.jsonl")
policy_path = Path("Pipeline/03_gliner_pilot_extraction/policy_run/mentions.jsonl")

if not policy_path.exists():
    print("ERROR: policy run output not found")
else:
    policy_lines = policy_path.read_text(encoding="utf-8").strip()
    count = len(policy_lines.splitlines())
    with open(main_path, "a", encoding="utf-8") as f:
        f.write("\n" + policy_lines + "\n")
    print(f"Appended {count} policy mentions to mentions.jsonl")
EOF
```

Also update `extraction_run_report.json` to reflect the new total:
```bash
.venv/Scripts/python - <<'EOF'
import json
from pathlib import Path
report = json.loads(Path("Pipeline/03_gliner_pilot_extraction/extraction_run_report.json").read_text())
policy_report = json.loads(Path("Pipeline/03_gliner_pilot_extraction/policy_run/extraction_run_report.json").read_text())
report["mentions_accepted"] += policy_report["mentions_accepted"]
report["label_pack_stats"]["policy_doc"] = policy_report["label_pack_stats"].get("policy_doc", 0)
Path("Pipeline/03_gliner_pilot_extraction/extraction_run_report.json").write_text(
    json.dumps(report, indent=2))
print("Report updated:", report["mentions_accepted"], "total accepted")
EOF
```

## Step 4 — Rebuild the training package

```bash
.venv/Scripts/python src/training/build_pioneer_package.py
.venv/Scripts/python scripts/validate_pioneer_package.py
```

## Acceptance criteria
- Docling extracts text from all 24 PDFs without error
- Policy manifest contains at least 150 section rows
- Policy run produces > 0 accepted mentions with `label_pack: policy_doc`
- After merge, `extraction_run_report.json` shows `label_pack_stats.policy_doc > 0`
- `package_report.json` shows `eval_domain_counts.policy_extraction > 0`
- Placeholder text (`[Provide a detailed description...]`) does not appear in any
  extracted mention's `span_text` (validate: `grep "Provide a detailed" Pipeline/03_gliner_pilot_extraction/mentions.jsonl` returns nothing from SRC-017)
- `validate_pioneer_package.py` exits 0

## Notes
- Docling downloads layout models (~500 MB) on first use. Run the smoke test before
  kicking off the full extraction so you know the weights are cached.
- The Employee Handbook (`Inazuma.co%20Employee%20Handbook.pdf`) is likely to have the
  most placeholder sections — expect `_strip_placeholders` to discard several rows from it.
- If Docling's `SectionHeaderItem` / `TextItem` class names differ in your installed
  version, inspect with:
  ```python
  from docling.document_converter import DocumentConverter
  result = DocumentConverter().convert("Dataset/Policy_Documents/Inazuma.co%20Leave%20Policy.pdf")
  for item, _ in result.document.iterate_items():
      print(type(item).__name__, repr(getattr(item, 'text', '')[:60]))
  ```
- Do not re-run the full 5,326-record manifest. Run only the policy manifest and append.
  The full run took ~90 minutes; the policy-only run should complete in under 10 minutes.
