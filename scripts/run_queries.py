"""
Run each query in queries.cypher against the live Neo4j db and print results.
"""

from __future__ import annotations

import io
import os
import re
import sys
from pathlib import Path

# Force UTF-8 stdout so symbols like ₹ render on Windows consoles (cp1252).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
QUERIES_FILE = ROOT / "queries.cypher"
ENV_FILE = ROOT / ".env"


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def split_queries(text: str) -> list[tuple[str, str]]:
    """Return list of (heading, query). Heading is taken from the nearest // Qn. ... line above each query."""
    blocks = []
    last_qline = ""
    current_body = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("//"):
            content = stripped.lstrip("/").strip()
            # Pick a 'Qn. <title>' heading line
            if re.match(r"^Q\d+\.", content):
                last_qline = content
            continue
        if stripped.startswith(":"):
            continue
        if not stripped:
            if current_body:
                current_body.append("")
            continue
        current_body.append(line)
        if line.rstrip().endswith(";"):
            body = "\n".join(current_body).strip().rstrip(";").strip()
            blocks.append((last_qline or "(no heading)", body))
            current_body = []
    return blocks


def fmt_value(v) -> str:
    if isinstance(v, list):
        if len(v) > 6:
            return f"[{', '.join(str(x) for x in v[:6])}, ... +{len(v)-6} more]"
        return "[" + ", ".join(str(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}={vv}" for k, vv in v.items()) + "}"
    return str(v)


def main() -> int:
    load_dotenv(ENV_FILE)
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")

    if not password:
        print("ERROR: NEO4J_PASSWORD env var is required.", file=sys.stderr)
        return 2

    queries = split_queries(QUERIES_FILE.read_text(encoding="utf-8"))
    print(f"Found {len(queries)} queries in {QUERIES_FILE.name}\n")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session(database=database) as session:
            for i, (heading, q) in enumerate(queries, 1):
                print("=" * 78)
                print(heading if heading.startswith("Q") else f"Q{i}. {heading}")
                print("-" * 78)
                rows = list(session.run(q))
                print(f"  ROWS RETURNED: {len(rows)}")
                if rows:
                    keys = rows[0].keys()
                    for r in rows[:15]:
                        parts = [f"{k}={fmt_value(r[k])}" for k in keys]
                        print("    " + " | ".join(parts))
                    if len(rows) > 15:
                        print(f"    ... +{len(rows)-15} more rows")
                print()
    finally:
        driver.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
