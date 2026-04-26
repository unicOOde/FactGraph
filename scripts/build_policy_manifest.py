"""
Build the GLiNER extraction manifest for SRC-017 Policy_Documents/*.pdf.

Extracts section text from all 24 Inazuma policy PDFs using Docling (OCR disabled —
PDFs are native text). Produces one manifest row per policy section.

Usage:
    python scripts/build_policy_manifest.py

Writes:
    Pipeline/02_extraction_contracts/gliner_policy_manifest.jsonl
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Generator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

POLICY_DIR   = ROOT / "Dataset" / "Policy_Documents"
MANIFEST_OUT = ROOT / "Pipeline" / "02_extraction_contracts" / "gliner_policy_manifest.jsonl"

_PLACEHOLDER_RE = re.compile(r"\[Provide a detailed description[^\]]*\]", re.IGNORECASE)


def _slugify(text: str) -> str:
    text = urllib.parse.unquote(text)
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text.strip("-")


def _strip_placeholders(text: str) -> str:
    return _PLACEHOLDER_RE.sub("", text).strip()


def _row(policy_id: str, file_path: str, section_id: str, text: str) -> dict:
    return {
        "source_id":  "SRC-017",
        "file_path":  file_path,
        "record_id":  section_id,
        "field":      "section_text",
        "text":       text,
    }


def extract_sections(pdf_path: Path) -> Generator[dict, None, None]:
    """Yield one manifest row per section found in the PDF."""
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat
    from docling_core.types.doc import SectionHeaderItem, TextItem, ListItem

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = False

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    result = converter.convert(str(pdf_path))

    policy_id  = _slugify(pdf_path.stem)
    file_path  = str(pdf_path.relative_to(ROOT))

    current_heading: str | None = None
    current_body: list[str] = []

    def flush() -> Generator[dict, None, None]:
        if not current_body:
            return
        raw = (
            (current_heading + "\n" if current_heading else "")
            + " ".join(current_body)
        )
        text = _strip_placeholders(raw)
        if len(text) < 60:          # skip near-empty / placeholder-only sections
            return
        heading_slug = _slugify(current_heading or "intro")[:60]
        section_id   = f"{policy_id}__{heading_slug}"
        yield _row(policy_id, file_path, section_id, text)

    for item, _ in result.document.iterate_items():
        if isinstance(item, SectionHeaderItem):
            yield from flush()
            current_heading = getattr(item, "text", "") or ""
            current_body = []
        elif isinstance(item, (TextItem, ListItem)):
            t = (getattr(item, "text", "") or "").strip()
            if t:
                current_body.append(t)
        # TableItem — skip; tables in policy docs are definition tables
        # that don't yield useful NER text

    yield from flush()


def main() -> None:
    # Import here so the converter's model download only happens inside main()
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat

    # Warm up the converter once (downloads layout models to HF cache)
    print("Initialising Docling (downloads models on first run)...")
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = False
    _warmup = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    pdfs = sorted(POLICY_DIR.glob("*.pdf"))
    print(f"Found {len(pdfs)} policy PDFs in {POLICY_DIR}")

    rows: list[dict] = []
    for pdf in pdfs:
        name = urllib.parse.unquote(pdf.stem)
        before = len(rows)
        try:
            rows.extend(extract_sections(pdf))
        except Exception as exc:
            print(f"  ERROR {name}: {exc}")
            continue
        added = len(rows) - before
        print(f"  {name}: {added} sections")

    MANIFEST_OUT.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    print(f"\nWrote {len(rows)} rows to {MANIFEST_OUT}")


if __name__ == "__main__":
    main()
