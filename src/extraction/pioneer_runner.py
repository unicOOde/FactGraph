from __future__ import annotations

import logging
import os

import requests
from dotenv import load_dotenv

load_dotenv()  # loads PIONEER_API_KEY and PIONEER_ENDPOINT from .env if present

logger = logging.getLogger("gliner_pilot")


class PioneerRunner:
    """
    Calls the Pioneer.ai inference endpoint.

    Implements the same extract(text, labels, threshold) interface as GlinerRunner
    so run_pilot.py needs no changes when switching backends.

    Pioneer.ai API:
        POST <endpoint>
        Header: X-API-Key: <key>
        Body:   {"model_id": "...", "text": "...", "schema": {"entities": [...]}}
        Response: {"entities": [{"text", "start", "end", "label", "score"}, ...]}
    """

    def __init__(self, endpoint: str, api_key: str, model_id: str) -> None:
        self._endpoint = endpoint
        self._api_key  = api_key
        self._model_id = model_id
        self.model_name = f"pioneer:{model_id}"   # written into provenance records

    def extract(self, text: str, labels: list[str], threshold: float) -> list[dict]:
        """
        Run Pioneer.ai inference on text and return entity spans.

        Pioneer response format:
            {"result": {"entities": {"label": ["span", ...], ...}}, ...}

        Returns the same shape as GlinerRunner:
            [{"text": str, "start": int, "end": int, "label": str, "score": float}]

        Pioneer applies its own confidence filtering, so score is set to 1.0 for
        all returned spans. Positions are located by text search within the source.
        On failure logs a warning and returns [].
        """
        if not text or not text.strip() or not labels:
            return []
        try:
            r = requests.post(
                self._endpoint,
                headers={
                    "X-API-Key": self._api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "model_id": self._model_id,
                    "text":     text,
                    "schema":   {"entities": labels},
                },
                timeout=60,
            )
            r.raise_for_status()
            entities_by_label: dict[str, list[str]] = (
                r.json().get("result", {}).get("entities", {})
            )
            return self._to_spans(text, entities_by_label)
        except Exception as exc:
            logger.warning("Pioneer extraction failed: %s", exc)
            return []

    @staticmethod
    def _to_spans(text: str, entities_by_label: dict[str, list[str]]) -> list[dict]:
        """
        Convert Pioneer's {label: [span_text, ...]} dict to GLiNER-style span dicts.
        Locates each span by text search; finds all non-overlapping occurrences.
        """
        spans = []
        for label, span_texts in entities_by_label.items():
            for span_text in span_texts:
                search_from = 0
                while True:
                    start = text.find(span_text, search_from)
                    if start == -1:
                        break
                    spans.append({
                        "text":  span_text,
                        "start": start,
                        "end":   start + len(span_text),
                        "label": label,
                        "score": 1.0,
                    })
                    search_from = start + len(span_text)
        return spans


def create_runner(runtime_config: dict) -> PioneerRunner | object:
    """
    Return a PioneerRunner or GlinerRunner based on runtime_config['backend'].
    Defaults to local GLiNER when 'backend' is absent or set to 'local'.
    """
    backend = os.environ.get("EXTRACTION_BACKEND") or runtime_config.get("backend", "local")

    if backend == "pioneer":
        cfg      = runtime_config.get("pioneer", {})
        endpoint = os.environ.get(cfg.get("endpoint_env", "PIONEER_ENDPOINT"), "")
        api_key  = os.environ.get(cfg.get("api_key_env",  "PIONEER_API_KEY"),  "")
        model_id = cfg.get("model_id", "")
        logger.info("Using Pioneer.ai backend — model: %s  endpoint: %s", model_id, endpoint or "(not set)")
        return PioneerRunner(endpoint=endpoint, api_key=api_key, model_id=model_id)

    from src.extraction.gliner_runner import GlinerRunner
    logger.info("Using local GLiNER backend")
    return GlinerRunner(
        model_name=runtime_config.get("model_name", "knowledgator/gliner-multitask-large-v0.5"),
        device=runtime_config.get("device", "auto"),
    )
