"""
Smoke test for the Pioneer.ai inference backend.

Reads PIONEER_ENDPOINT, PIONEER_API_KEY, and optionally EXTRACTION_BACKEND
from .env, sends one request, and prints the result.

Usage:
    python scripts/smoke_test_pioneer.py

Exit code 0 = success, 1 = failure.
"""

import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv()

# --- Check required env vars ------------------------------------------------

endpoint = os.environ.get("PIONEER_ENDPOINT", "")
api_key  = os.environ.get("PIONEER_API_KEY",  "")

if not endpoint:
    print("FAIL: PIONEER_ENDPOINT is not set. Add it to your .env file.")
    sys.exit(1)
if not api_key:
    print("FAIL: PIONEER_API_KEY is not set. Add it to your .env file.")
    sys.exit(1)

# --- Load model_id from runtime config --------------------------------------

import yaml
config_path = ROOT / "Pipeline" / "02_extraction_contracts" / "gliner_runtime_config.yaml"
runtime = yaml.safe_load(config_path.read_text(encoding="utf-8"))
model_id = runtime.get("pioneer", {}).get("model_id", "")

print(f"Endpoint : {endpoint}")
print(f"Model ID : {model_id or '(not set in gliner_runtime_config.yaml)'}")
print()

# --- Run extraction ---------------------------------------------------------

from src.extraction.pioneer_runner import PioneerRunner

runner = PioneerRunner(endpoint=endpoint, api_key=api_key, model_id=model_id)

text   = "The customer reported that the VPN connection fails after password reset. The issue was escalated to IT support by Priya Sharma."
labels = ["person", "technical issue", "affected service", "resolution action"]

print(f"Text   : {text}")
print(f"Labels : {labels}")
print()

entities = runner.extract(text, labels, threshold=0.0)

if entities is None:
    print("FAIL: extract() returned None — check PioneerRunner error logs above.")
    sys.exit(1)

print(f"Entities returned: {len(entities)}")
for e in entities:
    print(f"  [{e.get('label')}] '{e.get('text')}' "
          f"(score={e.get('score', e.get('confidence', '?')):.3f} "
          f"start={e.get('start', e.get('char_start', '?'))} "
          f"end={e.get('end', e.get('char_end', '?'))})")

if not entities:
    print("WARNING: no entities returned — model may be unreachable or text may not match labels.")
    sys.exit(1)

print()
print("OK: Pioneer backend is reachable and returning results.")
