"""Split narration into TTS-friendly chunks with natural pause boundaries."""

import re

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_COMMA_SPLIT = re.compile(r",\s+")


def split_for_tts(
        text: str,
        comma_split_threshold: int = 2,
) -> list[str]:
    """Split narration so Piper does not rush long comma-heavy sentences.

    1. Split on sentence boundaries (. ! ?).
    2. Within a sentence, split on commas when there are too many
       list-style clauses (common cause of rushed TTS pacing).
    """
    cleaned = (text or "").strip()
    if not cleaned:
        return []

    sentences = [
        sentence.strip()
        for sentence in _SENTENCE_SPLIT.split(cleaned)
        if sentence.strip()
    ]

    chunks: list[str] = []
    for sentence in sentences:
        if sentence.count(",") >= comma_split_threshold:
            parts = _COMMA_SPLIT.split(sentence)
            for index, part in enumerate(parts[:-1]):
                piece = part.strip()
                if piece:
                    chunks.append(f"{piece},")
            tail = parts[-1].strip()
            if tail:
                chunks.append(tail)
        else:
            chunks.append(sentence)

    return chunks


def pause_ms_for_chunk(
        chunk: str,
        *,
        sentence_pause_ms: float,
        clause_pause_ms: float,
) -> float:
    """Return pause duration to insert after a synthesized chunk."""
    trimmed = chunk.rstrip()
    if trimmed.endswith((".", "!", "?")):
        return sentence_pause_ms
    return clause_pause_ms
