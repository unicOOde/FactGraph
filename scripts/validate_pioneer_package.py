"""Quick validation of the Stage 04 Pioneer training package."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "Pipeline" / "04_pioneer_training_package"

# Eval domain distribution
domains: dict[str, int] = {}
for line in (PKG / "eval.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(line)
    d = r.get("eval_domain", "?")
    domains[d] = domains.get(d, 0) + 1
print("Eval domains:", json.dumps(domains, indent=2))

# Hard negatives — must all have empty mentions
hn = [json.loads(l) for l in (PKG / "hard_negatives.jsonl").read_text(encoding="utf-8").splitlines() if l]
bad = [h for h in hn if h["output"]["mentions"]]
print(f"Hard negatives: {len(hn)} total, {len(bad)} with non-empty mentions (should be 0)")

# Regression tests — must all have at least one mention
rt = [json.loads(l) for l in (PKG / "regression_tests.jsonl").read_text(encoding="utf-8").splitlines() if l]
empty = [r for r in rt if not r["output"]["mentions"]]
print(f"Regression tests: {len(rt)} total, {len(empty)} with empty mentions (should be 0)")

# Train — all examples must have source_id and text
tr = [json.loads(l) for l in (PKG / "train.jsonl").read_text(encoding="utf-8").splitlines() if l]
invalid = [t for t in tr if not t["input"].get("source_id") or not t["input"].get("text")]
print(f"Train examples: {len(tr)} total, {len(invalid)} missing source_id/text (should be 0)")

# All required files present
EXPECTED = [
    "train.jsonl", "eval.jsonl", "hard_negatives.jsonl", "regression_tests.jsonl",
    "pioneer_prompt.md", "package_report.json", "README.md",
    "ontology.yaml", "source_routing.yaml", "gliner_label_packs.yaml",
    "relationship_contract.yaml", "mention_schema.json", "validation_rules.yaml",
]
missing = [f for f in EXPECTED if not (PKG / f).exists()]
print(f"Required files: {len(EXPECTED)} expected, {len(missing)} missing", missing if missing else "")
print("ALL OK" if not bad and not empty and not invalid and not missing else "ISSUES FOUND")
