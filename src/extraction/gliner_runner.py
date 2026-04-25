from __future__ import annotations
import logging

logger = logging.getLogger("gliner_pilot")


class GlinerRunner:
    """
    Thin wrapper around GLiNER.  The model is loaded once and reused for all
    extractions.  Accepts the same interface as the GLiNER Python library:
        predict_entities(text, labels, threshold) → list of entity dicts
    """

    def __init__(self, model_name: str, device: str = "auto") -> None:
        self.model_name = model_name
        self._model = None
        self._device = device

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from gliner import GLiNER  # deferred import so tests can mock it
        logger.info("Loading GLiNER model: %s", self.model_name)
        self._model = GLiNER.from_pretrained(self.model_name)
        logger.info("Model loaded.")

    def extract(self, text: str, labels: list[str], threshold: float) -> list[dict]:
        """
        Run GLiNER on text and return entity spans.

        Returns:
            List of dicts: {"text": str, "start": int, "end": int,
                            "label": str, "score": float}
        """
        if not text or not text.strip() or not labels:
            return []
        self._ensure_loaded()
        try:
            return self._model.predict_entities(text, labels, threshold=threshold)
        except Exception as exc:
            logger.warning("GLiNER extraction failed: %s", exc)
            return []
