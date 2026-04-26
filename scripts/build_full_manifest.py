"""
Build the full GLiNER extraction manifest from all 12 GLiNER-eligible sources.

Replaces the 49-record pilot manifest with a statistically meaningful sample
covering every source and every GLiNER-eligible field.

Usage:
    python scripts/build_full_manifest.py

Writes:
    Pipeline/02_extraction_contracts/gliner_pilot_manifest.jsonl
    (also backs up the current manifest to gliner_pilot_manifest.49rec.bak.jsonl)
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Generator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

MANIFEST_OUT = ROOT / "Pipeline/02_extraction_contracts/gliner_pilot_manifest.jsonl"
MANIFEST_BAK = ROOT / "Pipeline/02_extraction_contracts/gliner_pilot_manifest.49rec.bak.jsonl"

random.seed(42)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _row(source_id: str, file_path: str, record_id: str, field: str, text: str) -> dict:
    return {
        "source_id": source_id,
        "file_path": str(file_path),
        "record_id": str(record_id),
        "field": field,
        "text": text,
    }


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _strip_html(html: str) -> str:
    """Minimal HTML tag stripping — avoids a BS4 dependency."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#\d+;", "", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def _load_json(path: Path) -> list:
    data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    if isinstance(data, list):
        return data
    # unwrap common envelope keys
    for key in ("data", "records", "items"):
        if key in data and isinstance(data[key], list):
            return data[key]
    raise ValueError(f"Cannot extract list from {path}")


def _sample(items: list, n: int) -> list:
    if n >= len(items):
        return list(items)
    return random.sample(items, n)


# ---------------------------------------------------------------------------
# Per-source generators
# ---------------------------------------------------------------------------

def src003(limit: int = 400) -> Generator[dict, None, None]:
    """SRC-003 Collaboration_tools/conversations.json — field: text"""
    data = _load_json(ROOT / "Dataset/Collaboration_tools/conversations.json")
    for rec in _sample(data, limit):
        text = (rec.get("text") or "").strip()
        if not text:
            continue
        yield _row("SRC-003",
                   "Dataset/Collaboration_tools/conversations.json",
                   rec["conversation_id"], "text", text)


def src005(limit: int = 500) -> Generator[dict, None, None]:
    """SRC-005 products.json — field: about_product"""
    data = _load_json(ROOT / "Dataset/Customer_Relation_Management/products.json")
    for rec in _sample(data, limit):
        text = (rec.get("about_product") or "").strip()
        if not text:
            continue
        yield _row("SRC-005",
                   "Dataset/Customer_Relation_Management/products.json",
                   rec["product_id"], "about_product", text)


def src007(limit: int = 300) -> Generator[dict, None, None]:
    """SRC-007 customer_support_chats.json — field: text"""
    path = "Dataset/Customer_Relation_Management/Customer Support/customer_support_chats.json"
    data = _load_json(ROOT / path)
    for rec in _sample(data, limit):
        text = (rec.get("text") or "").strip()
        if not text:
            continue
        yield _row("SRC-007", path, str(rec["chat_id"]), "text", text)


def src008(limit: int = 300) -> Generator[dict, None, None]:
    """SRC-008 product_sentiment.json — field: review_content
    DQR-002: deduplicate by product_id (run GLiNER once per product).
    """
    path = "Dataset/Customer_Relation_Management/Product Sentiment/product_sentiment.json"
    data = _load_json(ROOT / path)

    # deduplicate — keep first review per product_id
    seen: set[str] = set()
    unique: list[dict] = []
    for rec in data:
        pid = rec.get("product_id", "")
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(rec)

    for rec in _sample(unique, limit):
        text = (rec.get("review_content") or "").strip()
        if not text:
            continue
        # use product_id + customer_id as record_id (no dedicated row id)
        record_id = f"{rec.get('product_id','?')}_{rec.get('customer_id','?')}"
        yield _row("SRC-008", path, record_id, "review_content", text)


def src009(limit: int = 300) -> Generator[dict, None, None]:
    """SRC-009 emails.json — fields: subject, body
    DQR-004: skip signature field entirely.
    """
    path = "Dataset/Enterprise_Mail_System/emails.json"
    data = _load_json(ROOT / path)

    for rec in _sample(data, limit):
        email_id = rec["email_id"]

        subj = (rec.get("subject") or "").strip()
        if subj:
            yield _row("SRC-009", path, email_id, "subject", subj)

        body = (rec.get("body") or "").strip()
        if body:
            yield _row("SRC-009", path, email_id, "body", body)


def src010(limit: int = 500) -> Generator[dict, None, None]:
    """SRC-010 posts.json — fields: Title, Post
    No unique ID — use sha256(emp_id + Title) as surrogate.
    """
    data = _load_json(ROOT / "Dataset/Enterprise_Social_Platform/posts.json")
    for rec in _sample(data, limit):
        record_id = _sha256((rec.get("emp_id", "") or "") + (rec.get("Title", "") or ""))

        title = (rec.get("Title") or "").strip()
        if title:
            yield _row("SRC-010",
                       "Dataset/Enterprise_Social_Platform/posts.json",
                       record_id, "Title", title)

        post = (rec.get("Post") or "").strip()
        if post:
            yield _row("SRC-010",
                       "Dataset/Enterprise_Social_Platform/posts.json",
                       record_id, "Post", post)


def src011(limit: int = 500) -> Generator[dict, None, None]:
    """SRC-011 employees.json — field: description
    DQR-001: skip DOJ field.
    """
    data = _load_json(ROOT / "Dataset/Human_Resource_Management/Employees/employees.json")
    for rec in _sample(data, limit):
        text = (rec.get("description") or "").strip()
        if not text:
            continue
        yield _row("SRC-011",
                   "Dataset/Human_Resource_Management/Employees/employees.json",
                   rec["emp_id"], "description", text)


def src012(limit: int = 400) -> Generator[dict, None, None]:
    """SRC-012 resume_information.csv — field: content"""
    path = ROOT / "Dataset/Human_Resource_Management/Resume/resume_information.csv"
    rows = []
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            rows.append(dict(row))

    for rec in _sample(rows, limit):
        text = (rec.get("content") or "").strip()
        if not text:
            continue
        yield _row("SRC-012",
                   "Dataset/Human_Resource_Management/Resume/resume_information.csv",
                   rec["resume_id"], "content", text)


def src013(limit: int = 300) -> Generator[dict, None, None]:
    """SRC-013 overflow.json — fields: Title, Body
    Filter to PostTypeId == 1 (questions only).
    Strip HTML from Body.
    """
    data = _load_json(ROOT / "Dataset/Inazuma_overflow/overflow.json")
    questions = [r for r in data if r.get("PostTypeId") == 1]

    for rec in _sample(questions, limit):
        so_id = str(rec.get("Id", ""))

        title = (rec.get("Title") or "").strip()
        if title and title.lower() != "none":
            yield _row("SRC-013",
                       "Dataset/Inazuma_overflow/overflow.json",
                       so_id, "Title", title)

        body_raw = rec.get("Body") or ""
        body = _strip_html(body_raw).strip()
        if body and len(body) > 20:
            yield _row("SRC-013",
                       "Dataset/Inazuma_overflow/overflow.json",
                       so_id, "Body", body)


def src014() -> Generator[dict, None, None]:
    """SRC-014 it_tickets.json — fields: Issue, Resolution (all 163 records)"""
    data = _load_json(ROOT / "Dataset/IT_Service_Management/it_tickets.json")
    for rec in data:
        ticket_id = str(rec["id"])

        issue = (rec.get("Issue") or "").strip()
        if issue:
            yield _row("SRC-014",
                       "Dataset/IT_Service_Management/it_tickets.json",
                       ticket_id, "Issue", issue)

        resolution = (rec.get("Resolution") or "").strip()
        if resolution:
            yield _row("SRC-014",
                       "Dataset/IT_Service_Management/it_tickets.json",
                       ticket_id, "Resolution", resolution)


def src015(limit: int = 400) -> Generator[dict, None, None]:
    """SRC-015 GitHub.json — field: issues.description
    Each record has a single issues dict (one issue per repo).
    """
    data = _load_json(ROOT / "Dataset/Workspace/GitHub/GitHub.json")
    # filter to records that have issues with a description
    has_issue = [r for r in data if isinstance(r.get("issues"), dict)
                 and (r["issues"].get("description") or "").strip()]

    for rec in _sample(has_issue, limit):
        text = rec["issues"]["description"].strip()
        yield _row("SRC-015",
                   "Dataset/Workspace/GitHub/GitHub.json",
                   rec["hash"], "issues.description", text)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # Back up the existing manifest
    if MANIFEST_OUT.exists() and not MANIFEST_BAK.exists():
        MANIFEST_BAK.write_bytes(MANIFEST_OUT.read_bytes())
        print(f"Backed up existing manifest -> {MANIFEST_BAK.name}")

    rows: list[dict] = []

    generators = [
        ("SRC-003", src003(400)),
        ("SRC-005", src005(500)),
        ("SRC-007", src007(300)),
        ("SRC-008", src008(300)),
        ("SRC-009", src009(300)),
        ("SRC-010", src010(500)),
        ("SRC-011", src011(500)),
        ("SRC-012", src012(400)),
        ("SRC-013", src013(300)),
        ("SRC-014", src014()),
        ("SRC-015", src015(400)),
    ]

    for sid, gen in generators:
        before = len(rows)
        rows.extend(gen)
        added = len(rows) - before
        print(f"  {sid}: {added} rows")

    # Shuffle to avoid all-same-source batches when run_pilot.py processes sequentially
    random.shuffle(rows)

    MANIFEST_OUT.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )

    print(f"\nWrote {len(rows)} manifest rows -> {MANIFEST_OUT}")


if __name__ == "__main__":
    main()
