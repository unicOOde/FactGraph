"""
Merge policy extraction output into the main Stage 03 mentions.jsonl.

Run after:
    python src/extraction/run_pilot.py
    (with MANIFEST_PATH and OUTPUT_DIR set to the policy run)

Usage:
    python scripts/merge_policy_mentions.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

MAIN_DIR    = ROOT / "Pipeline" / "03_gliner_pilot_extraction"
POLICY_DIR  = MAIN_DIR / "policy_run"


def _count_lines(path: Path) -> int:
    return sum(1 for line in path.open(encoding="utf-8") if line.strip())


def main() -> None:
    policy_mentions = POLICY_DIR / "mentions.jsonl"
    main_mentions   = MAIN_DIR / "mentions.jsonl"
    main_report     = MAIN_DIR / "extraction_run_report.json"
    policy_report   = POLICY_DIR / "extraction_run_report.json"

    if not policy_mentions.exists():
        print(f"ERROR: policy run output not found at {policy_mentions}")
        sys.exit(1)

    policy_count = _count_lines(policy_mentions)
    print(f"Policy mentions to merge: {policy_count}")

    if policy_count == 0:
        print("Nothing to merge — policy extraction produced 0 accepted mentions.")
        sys.exit(0)

    # Append policy mentions to main mentions.jsonl
    with open(main_mentions, "a", encoding="utf-8") as out:
        with open(policy_mentions, encoding="utf-8") as src:
            for line in src:
                if line.strip():
                    out.write(line)

    print(f"Appended {policy_count} policy mentions to {main_mentions}")

    # Update main extraction report
    report      = json.loads(main_report.read_text(encoding="utf-8"))
    pol_rep     = json.loads(policy_report.read_text(encoding="utf-8"))

    report["mentions_accepted"] += pol_rep.get("mentions_accepted", 0)
    report["mentions_for_review"] += pol_rep.get("mentions_for_review", 0)
    report["mentions_rejected"] += pol_rep.get("mentions_rejected", 0)

    pack_stats = report.setdefault("label_pack_stats", {})
    for pack, count in pol_rep.get("label_pack_stats", {}).items():
        pack_stats[pack] = pack_stats.get(pack, 0) + count

    top_labels = dict(report.get("top_labels", []))
    for label, count in pol_rep.get("top_labels", []):
        top_labels[label] = top_labels.get(label, 0) + count
    report["top_labels"] = sorted(top_labels.items(), key=lambda x: -x[1])[:20]

    main_report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Updated report: mentions_accepted={report['mentions_accepted']}, "
          f"policy_doc={pack_stats.get('policy_doc', 0)}")


if __name__ == "__main__":
    main()
