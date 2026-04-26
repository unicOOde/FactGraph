"""
Pioneer.ai Training Pipeline for Inazuma NER model.

Workflow:
  1. Upload dataset via S3 presigned URL (3-step: get URL → PUT to S3 → trigger processing)
  2. Wait for dataset status=ready
  3. Start a training job referencing that dataset
  4. Poll until complete
  5. Download model weights
  6. Update gliner_runtime_config.yaml with new model_id

Usage:
    python scripts/pioneer_training_pipeline.py [--step upload|train|status|download|all]

Defaults to --step all (runs the full pipeline).
Dataset format: pioneer_dataset.jsonl (NER schema: {"text": "...", "entities": [["span", "label"], ...]})
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

ROOT          = Path(__file__).resolve().parent.parent
DATASET_JSONL = ROOT / "Pipeline/04_pioneer_training_package/pioneer_dataset.jsonl"
CONFIG_YAML   = ROOT / "Pipeline/02_extraction_contracts/gliner_runtime_config.yaml"
DOWNLOAD_DIR  = ROOT / "Pipeline/04_pioneer_training_package/model_weights"
STATE_FILE    = ROOT / "Pipeline/04_pioneer_training_package/training_state.json"

API_KEY  = os.environ.get("PIONEER_API_KEY", "")
BASE     = os.environ.get("PIONEER_BASE_URL", "https://api.pioneer.ai")
if not API_KEY:
    print("ERROR: PIONEER_API_KEY not set. Copy .env.example to .env and fill in your key.")
    sys.exit(1)
HEADERS  = {"X-API-Key": API_KEY}
JSON_HDR = {**HEADERS, "Content-Type": "application/json"}

DATASET_NAME = "inazuma-ner-v1"
MODEL_NAME   = "inazuma-ner-v1"
BASE_MODEL   = "fastino/gliner2-base-v1"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def _save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _check(r: requests.Response, label: str) -> dict:
    if not r.ok:
        print(f"ERROR {label}: {r.status_code} — {r.text[:400]}")
        sys.exit(1)
    return r.json()


# ---------------------------------------------------------------------------
# Step 1 — Upload dataset via S3 presigned URL
# ---------------------------------------------------------------------------

def upload_dataset() -> str:
    """
    Upload pioneer_dataset.jsonl to Pioneer using the 3-step S3 presigned upload.
    Returns dataset name.
    """
    state = _load_state()
    if state.get("dataset_name"):
        print(f"Dataset already uploaded: {state['dataset_name']} — skipping.")
        return state["dataset_name"]

    if not DATASET_JSONL.exists():
        print(f"ERROR: {DATASET_JSONL} not found.")
        print("Rebuild it: re-run build_pioneer_package.py then regenerate pioneer_dataset.jsonl")
        sys.exit(1)

    size_kb = DATASET_JSONL.stat().st_size / 1024
    print(f"Dataset: {DATASET_JSONL.name} ({size_kb:.0f} KB)")

    # Step 1a: Get presigned S3 upload URL
    print(f"Step 1/3 — requesting presigned upload URL for '{DATASET_NAME}'...")
    r = requests.post(
        f"{BASE}/felix/datasets/upload/url",
        headers=JSON_HDR,
        json={
            "dataset_name": DATASET_NAME,
            "dataset_type": "ner",
            "format":       "jsonl",
        },
        timeout=30,
    )
    result = _check(r, "get presigned URL")
    print(f"  Response: {json.dumps(result, indent=2)}")

    presigned_url = result.get("presigned_url")
    dataset_id    = result.get("dataset_id")
    if not presigned_url or not dataset_id:
        print("ERROR: presigned_url or dataset_id missing from response")
        sys.exit(1)

    # Step 1b: PUT file content directly to S3
    print(f"Step 2/3 — uploading to S3...")
    data = DATASET_JSONL.read_bytes()
    r2 = requests.put(
        presigned_url,
        headers={"Content-Type": "application/octet-stream"},
        data=data,
        timeout=300,
    )
    if not r2.ok:
        print(f"ERROR S3 upload: {r2.status_code} — {r2.text[:400]}")
        sys.exit(1)
    print(f"  S3 upload OK ({len(data) / 1024:.0f} KB)")

    # Step 1c: Trigger processing
    print(f"Step 3/3 — triggering dataset processing...")
    r3 = requests.post(
        f"{BASE}/felix/datasets/upload/process",
        headers=JSON_HDR,
        json={"dataset_id": dataset_id},
        timeout=30,
    )
    result3 = _check(r3, "trigger processing")
    print(f"  Response: {json.dumps(result3, indent=2)}")

    state["dataset_name"] = DATASET_NAME
    state["dataset_id"]   = dataset_id
    _save_state(state)

    # Wait until dataset is ready
    _wait_for_dataset(DATASET_NAME)
    return DATASET_NAME


def _wait_for_dataset(dataset_name: str) -> None:
    """Poll GET /felix/datasets/{name} until versions[0].status == 'ready'."""
    print(f"Waiting for dataset '{dataset_name}' to reach status=ready...")
    while True:
        r = requests.get(
            f"{BASE}/felix/datasets/{dataset_name}",
            headers=HEADERS,
            timeout=15,
        )
        result = _check(r, "dataset status")
        versions = result.get("versions", [])
        status = versions[0].get("status", "unknown") if versions else "unknown"
        print(f"  Dataset status: {status}")
        if status == "ready":
            print("Dataset ready.")
            return
        if status in ("failed", "error"):
            print("ERROR: dataset processing failed")
            print(json.dumps(result, indent=2))
            sys.exit(1)
        print("  Waiting 15 seconds...")
        time.sleep(15)


# ---------------------------------------------------------------------------
# Step 2 — Start training job
# ---------------------------------------------------------------------------

def start_training(dataset_name: str) -> str:
    """Start a training job. Returns job ID."""
    state = _load_state()
    if state.get("job_id"):
        print(f"Training job already started: {state['job_id']} — skipping.")
        return state["job_id"]

    print(f"Starting training job '{MODEL_NAME}' on dataset '{dataset_name}'...")
    r = requests.post(
        f"{BASE}/felix/training-jobs",
        headers=JSON_HDR,
        json={
            "model_name":    MODEL_NAME,
            "base_model":    BASE_MODEL,
            "datasets":      [{"name": dataset_name}],
            "training_type": "lora",
            "nr_epochs":     5,
            "learning_rate": 5e-5,
        },
        timeout=30,
    )
    result = _check(r, "start training")
    print(f"  Response: {json.dumps(result, indent=2)}")

    job_id = result.get("id") or result.get("job_id") or result.get("training_job", {}).get("id")
    if not job_id:
        print("ERROR: could not extract job_id from response")
        sys.exit(1)

    state["job_id"] = job_id
    _save_state(state)
    print(f"Training job started: {job_id}")
    return job_id


# ---------------------------------------------------------------------------
# Step 3 — Poll job status
# ---------------------------------------------------------------------------

def poll_status(job_id: str, wait: bool = True) -> dict:
    """Poll training job status. If wait=True, blocks until complete."""
    while True:
        r = requests.get(
            f"{BASE}/felix/training-jobs/{job_id}",
            headers=HEADERS,
            timeout=15,
        )
        result = _check(r, "job status")
        status = result.get("status") or result.get("training_job", {}).get("status", "unknown")
        print(f"  Job {job_id}: status={status}")

        if status in ("completed", "succeeded", "success", "done"):
            print("Training complete.")
            return result
        if status in ("failed", "error", "cancelled"):
            print(f"ERROR: training job {status}")
            print(json.dumps(result, indent=2))
            sys.exit(1)
        if not wait:
            return result

        print("  Waiting 60 seconds...")
        time.sleep(60)


# ---------------------------------------------------------------------------
# Step 4 — Download model weights
# ---------------------------------------------------------------------------

def download_model(job_id: str) -> Path:
    """Download trained model weights."""
    state = _load_state()
    if state.get("model_downloaded"):
        path = Path(state["model_downloaded"])
        if path.exists():
            print(f"Model already downloaded: {path} — skipping.")
            return path

    print(f"Downloading model for job {job_id}...")
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Step 1 — get the presigned S3 URL from the Pioneer API
    r = requests.get(
        f"{BASE}/felix/training-jobs/{job_id}/download",
        headers=HEADERS,
        timeout=60,
    )
    if not r.ok:
        print(f"ERROR model download: {r.status_code} — {r.text[:400]}")
        sys.exit(1)

    meta = r.json()
    download_url = meta.get("download_url")
    filename = meta.get("file_name", f"{MODEL_NAME}.tar.gz")
    if not download_url:
        print(f"ERROR: no download_url in response: {meta}")
        sys.exit(1)

    # Step 2 — download the actual binary from S3
    print(f"  Fetching from S3: {filename}")
    out_path = DOWNLOAD_DIR / filename
    s3 = requests.get(download_url, stream=True, timeout=300)
    s3.raise_for_status()
    with open(out_path, "wb") as f:
        for chunk in s3.iter_content(chunk_size=65536):
            f.write(chunk)

    size_mb = out_path.stat().st_size / 1024 / 1024
    print(f"  Downloaded: {out_path} ({size_mb:.1f} MB)")

    state["model_downloaded"] = str(out_path)
    _save_state(state)
    return out_path


# ---------------------------------------------------------------------------
# Step 5 — Update config with new model_id
# ---------------------------------------------------------------------------

def update_config(job_id: str) -> None:
    """Update pioneer.model_id in gliner_runtime_config.yaml with the training job UUID."""
    import yaml
    config = yaml.safe_load(CONFIG_YAML.read_text(encoding="utf-8"))
    old_id = config.get("pioneer", {}).get("model_id", "")
    config["pioneer"]["model_id"] = job_id
    CONFIG_YAML.write_text(
        yaml.dump(config, default_flow_style=False, allow_unicode=True),
        encoding="utf-8",
    )
    print(f"Updated gliner_runtime_config.yaml: model_id {old_id!r} -> {job_id!r}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--step",
        choices=["upload", "train", "status", "download", "all"],
        default="all",
    )
    args = parser.parse_args()

    if args.step in ("upload", "all"):
        dataset_name = upload_dataset()
    else:
        dataset_name = _load_state().get("dataset_name", DATASET_NAME)

    if args.step in ("train", "all"):
        job_id = start_training(dataset_name)
    else:
        job_id = _load_state().get("job_id")

    if args.step == "status":
        if not job_id:
            print("No job_id in state. Run --step train first.")
            sys.exit(1)
        result = poll_status(job_id, wait=False)
        print(json.dumps(result, indent=2))
        return

    if args.step in ("all",):
        if not job_id:
            print("No job_id found.")
            sys.exit(1)
        poll_status(job_id, wait=True)
        model_path = download_model(job_id)
        update_config(job_id)
        print(f"\nDone. Model at: {model_path}")

    if args.step == "download":
        if not job_id:
            print("No job_id in state.")
            sys.exit(1)
        model_path = download_model(job_id)
        update_config(job_id)
        print(f"\nDone. Model at: {model_path}")


if __name__ == "__main__":
    main()
