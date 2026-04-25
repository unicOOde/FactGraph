from pydantic import BaseModel
from typing import Optional, Union
from uuid import uuid4


class Mention(BaseModel):
    mention_id: str
    pipeline_stage: str
    source_id: str
    file_path: str
    record_id: Union[str, int]
    field: str
    label: str
    text: str
    normalized_text: str
    char_start: int
    char_end: int
    confidence: float
    extraction_method: str
    model_name: str
    label_pack: str
    canonical_entity_id: Optional[str] = None
    requires_review: bool = False


def new_mention(**kwargs) -> Mention:
    return Mention(mention_id=str(uuid4()), **kwargs)
