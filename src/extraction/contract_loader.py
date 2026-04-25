from pathlib import Path
from typing import Optional
import yaml


class Contract:
    """
    Loads and indexes all Stage 02 extraction contract files.
    Consumed by run_pilot.py to drive the GLiNER extraction loop.
    """

    def __init__(self, contract_dir: Path) -> None:
        self._dir = contract_dir
        self._routing = self._load_yaml("source_routing.yaml")
        self._label_packs = self._load_yaml("gliner_label_packs.yaml")
        self._runtime = self._load_yaml("gliner_runtime_config.yaml")
        self._validation = self._load_yaml("validation_rules.yaml")

        # Index routes by (source_id, field) for O(1) lookup
        self._route_index: dict[tuple, dict] = {}
        for route in self._routing.get("routes", []):
            if isinstance(route, dict) and "source_id" in route and "field" in route:
                key = (route["source_id"], route["field"])
                self._route_index[key] = route

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_yaml(self, filename: str) -> dict:
        path = self._dir / filename
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_route(self, source_id: str, field: str) -> Optional[dict]:
        """Return the route dict for (source_id, field), or None if not routed."""
        return self._route_index.get((source_id, field))

    def get_label_pack_labels(self, pack_name: str) -> list[str]:
        """
        Return the list of GLiNER label strings for a pack.
        Key names like ISSUE_COMPLAINT are converted to "issue complaint".
        """
        packs = self._label_packs.get("packs", {})
        pack = packs.get(pack_name, {})
        labels = pack.get("labels", {})
        return [k.lower().replace("_", " ") for k in labels.keys()]

    def get_threshold(self, pack_name: str) -> float:
        """Return confidence threshold for a pack, falling back to default."""
        thresholds = self._runtime.get("thresholds", {})
        if pack_name in thresholds:
            return float(thresholds[pack_name])
        return float(self._runtime.get("default_threshold", 0.50))

    def get_review_margin(self) -> float:
        return float(self._runtime.get("review_margin", 0.10))

    def get_chunking_strategy(self, strategy_code: Optional[str]) -> Optional[dict]:
        """Return strategy config dict for a given code, or None for no chunking."""
        if not strategy_code:
            return None
        return self._runtime.get("chunking", {}).get(strategy_code)

    def is_excluded_field(self, source_id: str, field: str) -> bool:
        """Return True if source_routing marks this field as excluded."""
        route = self.get_route(source_id, field)
        if route is None:
            return False
        return route.get("extraction_method") == "excluded"

    @property
    def runtime(self) -> dict:
        return self._runtime

    @property
    def validation_rules(self) -> list:
        return self._validation.get("rules", [])

    @property
    def dedup_key_fields(self) -> list[str]:
        return self._runtime.get("dedup_key_fields", [
            "source_id", "record_id", "field", "label", "normalized_text",
            "char_start", "char_end",
        ])


def load_contract(contract_dir: Path) -> Contract:
    return Contract(contract_dir)
