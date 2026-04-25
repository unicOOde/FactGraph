"""
Stage 05 — Entity Resolution & Graph Export
============================================
Reads Stage 03 accepted mentions and all anchor-table source files.
Resolves mentions to canonical entity nodes, extracts deterministic FK edges,
and writes a graph-ready node + edge export.

Usage:
    python src/resolution/build_graph.py
"""

from __future__ import annotations

import difflib
import json
import sys
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.utils.io import read_jsonl, write_jsonl, write_json
from src.utils.logging import setup_logging

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DATASET_DIR = ROOT / "Dataset"
STAGE03_DIR = ROOT / "Pipeline" / "03_gliner_pilot_extraction"
OUT_DIR     = ROOT / "Pipeline" / "05_entity_resolution"

MENTIONS_FILE = STAGE03_DIR / "mentions.jsonl"

# Fuzzy-match thresholds (from ontology.yaml resolution strategies)
PERSON_THRESHOLD = 0.85
PRODUCT_THRESHOLD = 0.80
ORG_THRESHOLD = 0.80


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _uid() -> str:
    return str(uuid.uuid4())


def _node(node_id: str, node_type: str, properties: dict) -> dict:
    return {"node_id": node_id, "node_type": node_type, "properties": properties}


def _edge(edge_type: str, from_id: str, to_id: str, properties: dict | None = None) -> dict:
    return {
        "edge_id":    _uid(),
        "edge_type":  edge_type,
        "from_node_id": from_id,
        "to_node_id": to_id,
        "properties": properties or {},
    }


def _load_json(path: Path) -> list:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw if isinstance(raw, list) else list(raw.values())


def _fuzzy_match(query: str, candidates: list[str], threshold: float) -> Optional[str]:
    """Return the best-matching candidate string if similarity ≥ threshold, else None."""
    q = query.strip().lower()
    scored = [
        (difflib.SequenceMatcher(None, q, c.lower()).ratio(), c)
        for c in candidates
    ]
    scored.sort(reverse=True)
    if scored and scored[0][0] >= threshold:
        return scored[0][1]
    return None


# ---------------------------------------------------------------------------
# Anchor table loaders
# ---------------------------------------------------------------------------

def load_employees(path: Path) -> tuple[dict[str, dict], dict[str, str]]:
    """Return (emp_id → record, name_lower → emp_id)."""
    records = _load_json(path)
    by_id: dict[str, dict] = {}
    name_index: dict[str, str] = {}
    for r in records:
        eid = r.get("emp_id", "")
        if not eid:
            continue
        by_id[eid] = r
        name = r.get("Name", "")
        if name:
            name_index[name.lower()] = eid
    return by_id, name_index


def load_customers(path: Path) -> tuple[dict[str, dict], dict[str, str]]:
    records = _load_json(path)
    by_id: dict[str, dict] = {}
    name_index: dict[str, str] = {}
    for r in records:
        cid = r.get("customer_id", "")
        if not cid or cid == "ADDED":  # DQR-005
            continue
        by_id[cid] = r
        name = r.get("customer_name", "")
        if name:
            name_index[name.lower()] = cid
    return by_id, name_index


def load_products(path: Path) -> tuple[dict[str, dict], dict[str, str]]:
    records = _load_json(path)
    by_id: dict[str, dict] = {}
    name_index: dict[str, str] = {}
    for r in records:
        pid = r.get("product_id", "")
        if not pid:
            continue
        by_id[pid] = r
        name = r.get("product_name", "")
        if name:
            name_index[name.lower()] = pid
    return by_id, name_index


def load_orgs(clients_path: Path, vendors_path: Path) -> tuple[dict[str, dict], dict[str, str]]:
    """Merge clients + vendors into a single org index keyed by business_name."""
    name_index: dict[str, str] = {}   # name_lower → node_id
    by_id:      dict[str, dict] = {}

    for r in _load_json(clients_path):
        raw_id = r.get("client_id", "")
        node_id = f"client:{raw_id}"
        by_id[node_id] = {**r, "_node_type": "Client", "_node_id": node_id}
        name = r.get("business_name", "")
        if name:
            name_index[name.lower()] = node_id

    for r in _load_json(vendors_path):
        # DQR-007: client_id in vendors.json renamed to vendor_id at ingest
        raw_id = r.get("client_id", "")
        node_id = f"vendor:{raw_id}"
        by_id[node_id] = {**r, "_node_type": "Vendor", "_node_id": node_id}
        name = r.get("business_name", "")
        if name:
            name_index[name.lower()] = node_id

    return by_id, name_index


# ---------------------------------------------------------------------------
# Node builders from anchor tables
# ---------------------------------------------------------------------------

def employee_nodes(by_id: dict[str, dict]) -> list[dict]:
    nodes = []
    for eid, r in by_id.items():
        nodes.append(_node(eid, "Employee", {
            "name":               r.get("Name"),
            "email":              r.get("email"),
            "level":              r.get("Level"),
            "category":           r.get("category"),
            "experience":         r.get("Experience"),
            "skills":             r.get("skills"),
            "age":                r.get("Age"),
            "gender":             r.get("Gender"),
            "performance_rating": r.get("Performance Rating"),
            "reports_to":         r.get("reports_to"),
        }))
    return nodes


def customer_nodes(by_id: dict[str, dict]) -> list[dict]:
    return [
        _node(cid, "Customer", {"name": r.get("customer_name")})
        for cid, r in by_id.items()
    ]


def product_nodes(by_id: dict[str, dict]) -> list[dict]:
    return [
        _node(pid, "Product", {
            "name":             r.get("product_name"),
            "category":         r.get("category"),
            "discounted_price": r.get("discounted_price"),
            "actual_price":     r.get("actual_price"),
            "rating":           r.get("rating"),
        })
        for pid, r in by_id.items()
    ]


def org_nodes(by_id: dict[str, dict]) -> list[dict]:
    nodes = []
    for node_id, r in by_id.items():
        ntype = r.get("_node_type", "Organization")
        nodes.append(_node(node_id, ntype, {
            "business_name": r.get("business_name"),
            "industry":      r.get("industry"),
            "business_type": r.get("business_type"),
            "registered_address": r.get("registered_address"),
        }))
    return nodes


# ---------------------------------------------------------------------------
# Deterministic FK edges
# ---------------------------------------------------------------------------

def reports_to_edges(employees_by_id: dict[str, dict]) -> list[dict]:
    edges = []
    for eid, r in employees_by_id.items():
        mgr = r.get("reports_to")
        if mgr and mgr in employees_by_id:
            edges.append(_edge("REPORTS_TO", eid, mgr,
                               {"source": "SRC-011", "extraction": "deterministic"}))
    return edges


def sales_edges(path: Path, employees_by_id: dict, customers_by_id: dict, products_by_id: dict) -> list[dict]:
    edges = []
    for r in _load_json(path):
        cid = r.get("customer_id", "")
        pid = r.get("product_id", "")
        eid = r.get("emp_id")
        sid = r.get("sales_record_id", "")
        props = {"sales_record_id": sid, "date": r.get("Date_of_Purchase"),
                 "source": "SRC-006", "extraction": "deterministic"}
        if cid in customers_by_id and pid in products_by_id:
            edges.append(_edge("PURCHASED_PRODUCT", cid, pid, props))
        if eid and eid in employees_by_id and cid in customers_by_id:
            edges.append(_edge("MANAGED_SALE", eid, cid, props))
    return edges


def ticket_edges(path: Path, employees_by_id: dict) -> list[dict]:
    edges = []
    for r in _load_json(path):
        raiser = r.get("raised_by_emp_id", "")
        assignee = r.get("emp_id", "")
        tid = str(r.get("id", ""))
        props = {"ticket_id": tid, "source": "SRC-014", "extraction": "deterministic"}
        if raiser in employees_by_id:
            edges.append(_edge("RAISED_TICKET", raiser, f"ticket:{tid}", props))
        if assignee in employees_by_id:
            edges.append(_edge("ASSIGNED_TICKET", f"ticket:{tid}", assignee, props))
    return edges


def email_edges(path: Path, employees_by_id: dict) -> list[dict]:
    edges = []
    for r in _load_json(path):
        sender = r.get("sender_emp_id", "")
        recipient = r.get("recipient_emp_id", "")
        eid = r.get("email_id", "")
        # DQR-004: skip if signature field present (handled at extraction, not here)
        if sender in employees_by_id and recipient in employees_by_id:
            edges.append(_edge("SENT_EMAIL", sender, recipient, {
                "email_id": eid,
                "thread_id": r.get("thread_id"),
                "date": r.get("date"),
                "subject": r.get("subject"),
                "source": "SRC-009",
                "extraction": "deterministic",
            }))
    return edges


# ---------------------------------------------------------------------------
# Mention resolution
# ---------------------------------------------------------------------------

def resolve_mentions(
    mentions: list[dict],
    name_index: dict[str, str],    # employee
    cust_name_index: dict[str, str],
    prod_name_index: dict[str, str],
    org_name_index: dict[str, str],
    emp_names: list[str],
    prod_names: list[str],
    org_names: list[str],
) -> tuple[list[dict], list[dict], list[dict]]:
    """
    Returns (resolved, unresolved, unresolved_nodes).
    Fills canonical_entity_id on resolved mentions.
    Creates stub nodes for unresolved mentions.
    """
    resolved: list[dict] = []
    unresolved: list[dict] = []
    extra_nodes: list[dict] = []

    for m in mentions:
        label = m["label"]
        text  = m["text"].strip()
        m = dict(m)  # copy to avoid mutating original

        if label == "person":
            # exact match first
            match = name_index.get(text.lower())
            if match is None:
                best = _fuzzy_match(text, emp_names, PERSON_THRESHOLD)
                if best:
                    match = name_index[best.lower()]
            if match:
                m["canonical_entity_id"] = match
                resolved.append(m)
            else:
                stub_id = f"unresolved_person:{text.lower().replace(' ', '_')}"
                m["canonical_entity_id"] = stub_id
                m["resolution_status"] = "unresolved"
                unresolved.append(m)
                extra_nodes.append(_node(stub_id, "UnresolvedPerson", {
                    "mention_text": text,
                    "normalized_text": m["normalized_text"],
                    "source_id": m["source_id"],
                    "needs_review": True,
                }))

        elif label == "product":
            match = prod_name_index.get(text.lower())
            if match is None:
                best = _fuzzy_match(text, prod_names, PRODUCT_THRESHOLD)
                if best:
                    match = prod_name_index[best.lower()]
            if match:
                m["canonical_entity_id"] = match
                resolved.append(m)
            else:
                stub_id = f"unresolved_product:{text.lower().replace(' ', '_')}"
                m["canonical_entity_id"] = stub_id
                m["resolution_status"] = "unresolved"
                unresolved.append(m)
                extra_nodes.append(_node(stub_id, "UnresolvedProduct", {
                    "mention_text": text,
                    "source_id": m["source_id"],
                    "needs_review": True,
                }))

        elif label == "organization":
            match_id = org_name_index.get(text.lower())
            if match_id is None:
                best = _fuzzy_match(text, org_names, ORG_THRESHOLD)
                if best:
                    match_id = org_name_index[best.lower()]
            if match_id:
                m["canonical_entity_id"] = match_id
                resolved.append(m)
            else:
                stub_id = f"unresolved_org:{text.lower().replace(' ', '_')}"
                m["canonical_entity_id"] = stub_id
                m["resolution_status"] = "unresolved"
                unresolved.append(m)
                extra_nodes.append(_node(stub_id, "UnresolvedOrganization", {
                    "mention_text": text,
                    "source_id": m["source_id"],
                    "needs_review": True,
                }))

        else:
            # Attribute labels (date, skill, product feature, etc.) — not linked to anchor nodes
            m["canonical_entity_id"] = None
            m["resolution_status"] = "attribute"
            resolved.append(m)

    return resolved, unresolved, extra_nodes


# ---------------------------------------------------------------------------
# Mention-derived edges
# ---------------------------------------------------------------------------

def mention_edges(resolved_mentions: list[dict]) -> list[dict]:
    """
    For each resolved mention pointing to a canonical node, create a
    MENTIONED_IN edge from the canonical node to the source record.
    """
    edges = []
    for m in resolved_mentions:
        cid = m.get("canonical_entity_id")
        if not cid or m.get("resolution_status") in ("unresolved", "attribute"):
            continue
        record_node_id = f"record:{m['source_id']}:{m['record_id']}"
        edges.append(_edge("MENTIONED_IN", cid, record_node_id, {
            "mention_id":   m["mention_id"],
            "label":        m["label"],
            "field":        m["field"],
            "confidence":   m["confidence"],
            "char_start":   m["char_start"],
            "char_end":     m["char_end"],
            "label_pack":   m["label_pack"],
            "source":       "stage03_gliner",
            "extraction":   m["extraction_method"],
        }))
    return edges


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    logger = setup_logging(OUT_DIR / "logs" / "build_graph.log")

    logger.info("Loading anchor tables...")

    emp_by_id, emp_name_index = load_employees(
        DATASET_DIR / "Human_Resource_Management" / "Employees" / "employees.json")
    cust_by_id, cust_name_index = load_customers(
        DATASET_DIR / "Customer_Relation_Management" / "customers.json")
    prod_by_id, prod_name_index = load_products(
        DATASET_DIR / "Customer_Relation_Management" / "products.json")
    org_by_id, org_name_index = load_orgs(
        DATASET_DIR / "Business_and_Management" / "clients.json",
        DATASET_DIR / "Business_and_Management" / "vendors.json")

    emp_names  = list(emp_name_index.keys())
    prod_names = list(prod_name_index.keys())
    org_names  = list(org_name_index.keys())

    logger.info("Anchor tables: %d employees, %d customers, %d products, %d orgs",
                len(emp_by_id), len(cust_by_id), len(prod_by_id), len(org_by_id))

    # ------------------------------------------------------------------
    # Build canonical nodes
    # ------------------------------------------------------------------
    logger.info("Building canonical nodes...")
    nodes: list[dict] = []
    nodes.extend(employee_nodes(emp_by_id))
    nodes.extend(customer_nodes(cust_by_id))
    nodes.extend(product_nodes(prod_by_id))
    nodes.extend(org_nodes(org_by_id))

    # ------------------------------------------------------------------
    # Deterministic FK edges
    # ------------------------------------------------------------------
    logger.info("Extracting deterministic edges...")
    edges: list[dict] = []
    edges.extend(reports_to_edges(emp_by_id))
    edges.extend(sales_edges(
        DATASET_DIR / "Customer_Relation_Management" / "sales.json",
        emp_by_id, cust_by_id, prod_by_id))
    edges.extend(ticket_edges(
        DATASET_DIR / "IT_Service_Management" / "it_tickets.json",
        emp_by_id))
    edges.extend(email_edges(
        DATASET_DIR / "Enterprise_Mail_System" / "emails.json",
        emp_by_id))

    logger.info("Deterministic edges: %d", len(edges))

    # ------------------------------------------------------------------
    # Mention resolution
    # ------------------------------------------------------------------
    logger.info("Resolving mentions...")
    raw_mentions = list(read_jsonl(MENTIONS_FILE))
    resolvable   = [m for m in raw_mentions if m["label"] in ("person", "product", "organization")]
    attribute    = [m for m in raw_mentions if m["label"] not in ("person", "product", "organization")]

    resolved_linked, unresolved_mentions, extra_nodes = resolve_mentions(
        resolvable, emp_name_index, cust_name_index, prod_name_index, org_name_index,
        emp_names, prod_names, org_names,
    )

    # attribute mentions pass through as-is
    for m in attribute:
        m = dict(m)
        m["canonical_entity_id"] = None
        m["resolution_status"] = "attribute"
        resolved_linked.append(m)

    nodes.extend(extra_nodes)

    # Mention-derived edges
    edges.extend(mention_edges(resolved_linked))

    # ------------------------------------------------------------------
    # Write outputs
    # ------------------------------------------------------------------
    write_jsonl(OUT_DIR / "nodes.jsonl",              nodes)
    write_jsonl(OUT_DIR / "edges.jsonl",              edges)
    write_jsonl(OUT_DIR / "resolved_mentions.jsonl",  resolved_linked)
    write_jsonl(OUT_DIR / "unresolved_mentions.jsonl", unresolved_mentions)

    # ------------------------------------------------------------------
    # Report
    # ------------------------------------------------------------------
    from collections import Counter
    node_type_counts = Counter(n["node_type"] for n in nodes)
    edge_type_counts = Counter(e["edge_type"] for e in edges)
    res_label_counts  = Counter(m["label"] for m in resolved_linked if m.get("canonical_entity_id"))
    unres_label_counts = Counter(m["label"] for m in unresolved_mentions)

    report = {
        "nodes_total":    len(nodes),
        "edges_total":    len(edges),
        "mentions_total": len(raw_mentions),
        "mentions_resolved_to_canonical": sum(
            1 for m in resolved_linked
            if m.get("canonical_entity_id") and m.get("resolution_status") != "attribute"
        ),
        "mentions_attribute": len(attribute),
        "mentions_unresolved": len(unresolved_mentions),
        "node_type_counts":  dict(node_type_counts.most_common()),
        "edge_type_counts":  dict(edge_type_counts.most_common()),
        "resolved_by_label":   dict(res_label_counts.most_common()),
        "unresolved_by_label": dict(unres_label_counts.most_common()),
    }
    write_json(OUT_DIR / "resolution_report.json", report)

    logger.info(
        "Done. nodes=%d  edges=%d  resolved=%d  unresolved=%d  attribute=%d",
        len(nodes), len(edges),
        report["mentions_resolved_to_canonical"],
        len(unresolved_mentions), len(attribute),
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
