"""
Stage 03 — GLiNER Pilot Extraction
===================================
Reads gliner_pilot_manifest.jsonl, runs GLiNER on each routed text field,
and writes accepted / review / rejected mentions plus an extraction report.

Usage:
    python src/extraction/run_pilot.py
"""

from __future__ import annotations

import sys
import logging
from collections import Counter, defaultdict
from pathlib import Path

# Allow running from the project root as `python src/extraction/run_pilot.py`
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.extraction.contract_loader import load_contract
from src.extraction.pioneer_runner import create_runner
from src.extraction.chunking import chunk_text
from src.extraction.mention_schema import new_mention
from src.extraction.validation import validate_mention
from src.utils.io import read_jsonl, write_jsonl, write_json
from src.utils.logging import setup_logging


CONTRACT_DIR = ROOT / "Pipeline" / "02_extraction_contracts"
MANIFEST_FILE = CONTRACT_DIR / "gliner_pilot_manifest.jsonl"
PIPELINE_STAGE = "03_gliner_pilot_extraction"

_GLINER_METHODS = {"gliner_ner", "gliner_relation"}


def _dedup_key(mention_dict: dict, key_fields: list[str]) -> tuple:
    return tuple(mention_dict.get(k) for k in key_fields)


def main() -> None:
    import os
    contract = load_contract(CONTRACT_DIR)
    runtime = contract.runtime
    output_cfg = runtime.get("output", {})

    output_dir = ROOT / output_cfg.get("base_dir", "Pipeline/03_gliner_pilot_extraction")
    if os.environ.get("OUTPUT_DIR"):
        output_dir = ROOT / os.environ["OUTPUT_DIR"]
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest_file = Path(os.environ["MANIFEST_PATH"]) if os.environ.get("MANIFEST_PATH") else MANIFEST_FILE

    log_file = output_dir / output_cfg.get("logs_dir", "logs") / output_cfg.get("log_file", "gliner_pilot.log")
    logger = setup_logging(log_file)

    runner = create_runner(runtime)

    review_margin = contract.get_review_margin()
    dedup_keys = contract.dedup_key_fields

    accepted: list[dict] = []
    review: list[dict] = []
    rejected: list[dict] = []

    seen_accepted: set[tuple] = set()
    seen_review: set[tuple] = set()

    records_processed = 0
    chunks_processed = 0
    label_pack_counter: Counter = Counter()
    label_counter: Counter = Counter()
    known_issues: list[str] = []

    logger.info("Reading manifest: %s", manifest_file)

    for item in read_jsonl(manifest_file):
        source_id = item["source_id"]
        field = item["field"]
        text = item.get("text", "")
        record_id = item["record_id"]
        file_path = item["file_path"]

        route = contract.get_route(source_id, field)
        if route is None:
            logger.warning("No route for %s:%s — skipping", source_id, field)
            continue

        method = route.get("extraction_method", "")
        if method not in _GLINER_METHODS:
            continue  # deterministic / excluded / parser_only — not for GLiNER

        if not text or not text.strip():
            logger.debug("Empty text for %s:%s record %s — skipping", source_id, field, record_id)
            continue

        pack_name: str = route.get("label_pack", "")
        labels = contract.get_label_pack_labels(pack_name)
        if not labels:
            logger.warning("Empty label pack '%s' for %s:%s — skipping", pack_name, source_id, field)
            continue

        threshold = contract.get_threshold(pack_name)
        strategy_code = route.get("chunking_strategy")
        strategy = contract.get_chunking_strategy(strategy_code)

        chunks = chunk_text(text, strategy)
        records_processed += 1

        for chunk in chunks:
            chunk_text_str = chunk["text"]
            chunk_offset = chunk["offset"]
            chunks_processed += 1

            entities = runner.extract(chunk_text_str, labels, threshold=0.0)  # fetch all, filter in validation

            for entity in entities:
                confidence = float(entity.get("score", 0.0))
                span_text = entity.get("text", "")
                label = entity.get("label", "")
                char_start = chunk_offset + entity.get("start", 0)
                char_end = chunk_offset + entity.get("end", 0)

                mention = new_mention(
                    pipeline_stage=PIPELINE_STAGE,
                    source_id=source_id,
                    file_path=file_path,
                    record_id=str(record_id),
                    field=field,
                    label=label,
                    text=span_text,
                    normalized_text=span_text.strip().rstrip(".,;:!?").strip().lower(),
                    char_start=char_start,
                    char_end=char_end,
                    confidence=confidence,
                    extraction_method=method,
                    model_name=runner.model_name,
                    label_pack=pack_name,
                    canonical_entity_id=None,
                    requires_review=False,
                )

                status = validate_mention(mention, threshold, review_margin)

                m_dict = mention.model_dump()
                key = _dedup_key(m_dict, dedup_keys)

                if status == "accepted":
                    if key not in seen_accepted:
                        seen_accepted.add(key)
                        accepted.append(m_dict)
                        label_counter[label] += 1
                        label_pack_counter[pack_name] += 1
                elif status == "review":
                    if key not in seen_review:
                        seen_review.add(key)
                        m_dict["requires_review"] = True
                        review.append(m_dict)
                        label_pack_counter[pack_name] += 1
                else:
                    rejected.append(m_dict)

    # Write outputs
    write_jsonl(output_dir / output_cfg.get("mentions", "mentions.jsonl"), accepted)
    write_jsonl(output_dir / output_cfg.get("review_queue", "review_queue.jsonl"), review)
    write_jsonl(output_dir / output_cfg.get("rejected_mentions", "rejected_mentions.jsonl"), rejected)

    report = {
        "records_processed": records_processed,
        "chunks_processed": chunks_processed,
        "mentions_accepted": len(accepted),
        "mentions_for_review": len(review),
        "mentions_rejected": len(rejected),
        "label_pack_stats": dict(label_pack_counter),
        "top_labels": label_counter.most_common(20),
        "known_issues": known_issues,
    }
    write_json(output_dir / output_cfg.get("report", "extraction_run_report.json"), report)

    logger.info(
        "Done. accepted=%d  review=%d  rejected=%d  chunks=%d",
        len(accepted), len(review), len(rejected), chunks_processed,
    )
    logger.info("Outputs written to %s", output_dir)


if __name__ == "__main__":
    main()
