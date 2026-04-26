# TASK-07 — Submit Pioneer Fine-Tune Job and Validate Inference

## Status
Pending (blocked on TASK-06)

## Goal
Upload the training package from `Pipeline/04_pioneer_training_package/` to Pioneer.ai,
launch a fine-tune job, and validate the resulting model via the inference endpoint.

## Context
Pioneer.ai accepts a structured training package (`train.jsonl`, `eval.jsonl`,
`hard_negatives.jsonl`, plus a prompt spec) to fine-tune a GLiNER-based model.
The current inference model ID is `fastino/gliner2-multi-v1` (configured in
`gliner_runtime_config.yaml`). After fine-tuning, a new model ID will be issued.

The smoke test for the inference endpoint is `scripts/smoke_test_pioneer.py`.

## Prerequisites
- TASK-06 complete: `Pipeline/04_pioneer_training_package/` has full-scale data
- Pioneer.ai account with fine-tuning access
- `PIONEER_API_KEY` set in `.env`

## Acceptance criteria
- Fine-tune job submitted and job ID recorded
- Job completes without error (monitor via Pioneer dashboard)
- New model ID set in `Pipeline/02_extraction_contracts/gliner_runtime_config.yaml` under `pioneer.model_id`
- `python scripts/smoke_test_pioneer.py` returns entities using the new model ID
- Optionally: run `src/extraction/run_pilot.py` with a small sample manifest using the new model
  and compare extraction quality to the base model

## Steps

1. Review the package before upload:
   ```bash
   .venv/Scripts/python scripts/validate_pioneer_package.py
   ```

2. Upload to Pioneer.ai (via their dashboard or API):
   - Upload `Pipeline/04_pioneer_training_package/train.jsonl`
   - Upload `Pipeline/04_pioneer_training_package/eval.jsonl`
   - Upload `Pipeline/04_pioneer_training_package/hard_negatives.jsonl`
   - Reference `Pipeline/04_pioneer_training_package/pioneer_prompt.md` as the task spec

3. Record the new model ID returned by Pioneer after training completes.

4. Update the model ID in config:
   ```yaml
   # Pipeline/02_extraction_contracts/gliner_runtime_config.yaml
   pioneer:
     model_id: "<new-model-id>"
   ```

5. Smoke test the new model:
   ```bash
   .venv/Scripts/python scripts/smoke_test_pioneer.py
   ```

6. Optional — run a quality comparison:
   - Build a 50-record sample manifest covering all 5 label packs
   - Run with base model, record accepted count and label distribution
   - Run with fine-tuned model, compare

## Notes
- If the fine-tuned model shows lower recall, check whether `hard_negatives.jsonl` is too
  aggressive (may suppress valid entity types). Reduce hard-negative count and resubmit.
- The `regression_tests.jsonl` suite should be used to gate the fine-tuned model: all 37
  high-confidence extractions should still be produced by the new model.
