"""
Load build_graph.cypher into a local Neo4j instance.

Reads bolt URI, user, and password from environment variables so no secrets
are written to disk:
    NEO4J_URI       (default: bolt://localhost:7687)
    NEO4J_USER      (default: neo4j)
    NEO4J_PASSWORD  (required)
    NEO4J_DATABASE  (default: neo4j)

The cypher file is parsed by stripping line-comments and `:param` lines, then
splitting on the statement terminator ';'. Each statement is executed in its
own auto-commit transaction.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
CYPHER_FILE = ROOT / "build_graph.cypher"
ENV_FILE = ROOT / ".env"


def load_dotenv(path: Path) -> None:
    """Minimal .env reader — sets os.environ for any keys not already set."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_statements(text: str) -> list[str]:
    # Remove line comments (// ...) and :param lines.
    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("//"):
            continue
        if stripped.startswith(":"):  # :param, :use, etc.
            continue
        # strip trailing line comment that follows code on same line
        # (only if it's not inside a string — none of our statements have
        # // inside string literals, so a simple split is safe)
        if "//" in line:
            line = line.split("//", 1)[0]
        cleaned_lines.append(line)
    text = "\n".join(cleaned_lines)

    # Split on semicolons that terminate top-level statements.
    raw = [s.strip() for s in text.split(";")]
    return [s for s in raw if s]


def main() -> int:
    load_dotenv(ENV_FILE)
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")

    if not password:
        print("ERROR: NEO4J_PASSWORD env var is required.", file=sys.stderr)
        return 2

    if not CYPHER_FILE.exists():
        print(f"ERROR: {CYPHER_FILE} not found.", file=sys.stderr)
        return 2

    statements = load_statements(CYPHER_FILE.read_text(encoding="utf-8"))
    print(f"Loaded {len(statements)} statements from {CYPHER_FILE.name}")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        driver.verify_connectivity()
        print(f"Connected to {uri} as {user} (db={database})")

        with driver.session(database=database) as session:
            for i, stmt in enumerate(statements, 1):
                preview = re.sub(r"\s+", " ", stmt)[:80]
                try:
                    session.run(stmt).consume()
                except Exception as e:
                    print(f"  [{i:3d}] FAILED: {preview}")
                    print(f"        {e}")
                    return 1
                print(f"  [{i:3d}] OK   : {preview}")

        with driver.session(database=database) as session:
            node_count = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            rel_count = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]

            label_counts = {}
            for rec in session.run(
                "MATCH (n) UNWIND labels(n) AS lbl RETURN lbl, count(*) AS c ORDER BY c DESC"
            ):
                label_counts[rec["lbl"]] = rec["c"]

            rel_type_counts = {}
            for rec in session.run(
                "MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS c ORDER BY c DESC"
            ):
                rel_type_counts[rec["t"]] = rec["c"]

        print()
        print("=" * 60)
        print(f"TOTAL NODES        : {node_count}")
        print(f"TOTAL RELATIONSHIPS: {rel_count}")
        print("=" * 60)
        print("Nodes by label:")
        for lbl, c in label_counts.items():
            print(f"  {lbl:24s} {c:6d}")
        print("Relationships by type:")
        for t, c in rel_type_counts.items():
            print(f"  {t:24s} {c:6d}")

    finally:
        driver.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
