from typing import Optional


def chunk_text(text: str, strategy: Optional[dict]) -> list[dict]:
    """
    Split text into overlapping chunks for GLiNER processing.

    Args:
        text:     The full field text to chunk.
        strategy: Dict with keys max_chars, overlap_chars, split_on.
                  None → return single chunk with offset 0.

    Returns:
        List of {"text": str, "offset": int} where offset is the character
        position of the chunk's start within the original text.
    """
    if not text or not text.strip():
        return []

    if strategy is None:
        return [{"text": text, "offset": 0}]

    max_chars: int = strategy.get("max_chars", 2500)
    overlap: int = strategy.get("overlap_chars", 0)
    split_on: list[str] = strategy.get("split_on") or []

    # Step 1: structural split at delimiter boundaries
    if split_on:
        segments = _split_on_delimiters(text, split_on)
    else:
        segments = [{"text": text, "offset": 0}]

    # Step 2: sliding window within each segment
    chunks: list[dict] = []
    for seg in segments:
        chunks.extend(_sliding_window(seg["text"], seg["offset"], max_chars, overlap))

    return chunks or [{"text": text, "offset": 0}]


def _split_on_delimiters(text: str, delimiters: list[str]) -> list[dict]:
    """
    Find every position where any delimiter appears and use those as segment
    boundaries.  The delimiter is included at the start of the following
    segment so that context is preserved.
    """
    # Collect all split positions
    positions = set()
    for delim in delimiters:
        start = 0
        while True:
            pos = text.find(delim, start)
            if pos == -1:
                break
            if pos > 0:          # don't split at position 0
                positions.add(pos)
            start = pos + 1

    if not positions:
        return [{"text": text, "offset": 0}]

    sorted_positions = sorted(positions)
    segments = []
    prev = 0
    for pos in sorted_positions:
        seg = text[prev:pos]
        if seg.strip():
            segments.append({"text": seg, "offset": prev})
        prev = pos

    # Tail segment
    tail = text[prev:]
    if tail.strip():
        segments.append({"text": tail, "offset": prev})

    return segments or [{"text": text, "offset": 0}]


def _sliding_window(text: str, base_offset: int, max_chars: int, overlap: int) -> list[dict]:
    """Slide a window of max_chars over text, advancing by (max_chars - overlap) each step."""
    if not text.strip():
        return []

    if len(text) <= max_chars:
        return [{"text": text, "offset": base_offset}]

    step = max(max_chars - overlap, 1)
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunk = text[start:end]
        if chunk.strip():
            chunks.append({"text": chunk, "offset": base_offset + start})
        if end == len(text):
            break
        start += step

    return chunks
