from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


def format_srt_timestamp(seconds: float) -> str:
    milliseconds = int(round(max(seconds, 0.0) * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_vtt_timestamp(seconds: float) -> str:
    return format_srt_timestamp(seconds).replace(",", ".")


def wrap_subtitle_text(text: str, max_chars_per_line: int = 42) -> str:
    words = text.split()
    if not words:
        return ""

    lines: list[str] = []
    current = words[0]

    for index, word in enumerate(words[1:], start=1):
        candidate = f"{current} {word}"
        if len(candidate) <= max_chars_per_line:
            current = candidate
            continue

        lines.append(current)
        current = word
        if len(lines) >= 2:
            remainder = " ".join([current, *words[index + 1:]])
            lines[-1] = f"{lines[-1]} {remainder}".strip()
            return "\n".join(lines[:2])

    lines.append(current)
    return "\n".join(lines[:2])


def split_narration_into_cues(
        narration: str,
        *,
        start_offset: float,
        duration_seconds: float,
        max_chars_per_line: int = 42,
        min_cue_seconds: float = 1.2,
) -> list[Cue]:
    """Split narration into timed subtitle cues within a scene window."""

    text = " ".join((narration or "").split()).strip()
    if not text or duration_seconds <= 0:
        return []

    chunks = _chunk_narration(text, max_chars_per_line)
    if not chunks:
        return []

    weights = [max(len(chunk), 1) for chunk in chunks]
    total_weight = sum(weights)
    cues: list[Cue] = []
    cursor = start_offset
    end_limit = start_offset + duration_seconds

    for index, chunk in enumerate(chunks):
        if index == len(chunks) - 1:
            end = end_limit
        else:
            share = duration_seconds * (weights[index] / total_weight)
            end = min(end_limit, cursor + max(share, min_cue_seconds))

        if end <= cursor:
            end = min(end_limit, cursor + min_cue_seconds)

        wrapped = wrap_subtitle_text(chunk, max_chars_per_line)
        cues.append(Cue(start=round(cursor, 3), end=round(end, 3), text=wrapped))
        cursor = end

        if cursor >= end_limit:
            break

    if cues:
        cues[-1] = Cue(
            start=cues[-1].start,
            end=round(end_limit, 3),
            text=cues[-1].text,
        )

    return cues


def render_srt(cues: list[Cue]) -> str:
    blocks: list[str] = []
    for index, cue in enumerate(cues, start=1):
        blocks.append(
            f"{index}\n"
            f"{format_srt_timestamp(cue.start)} --> {format_srt_timestamp(cue.end)}\n"
            f"{cue.text}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def render_vtt(cues: list[Cue]) -> str:
    blocks = ["WEBVTT", ""]
    for index, cue in enumerate(cues, start=1):
        blocks.append(str(index))
        blocks.append(
            f"{format_vtt_timestamp(cue.start)} --> {format_vtt_timestamp(cue.end)}"
        )
        blocks.append(cue.text)
        blocks.append("")
    return "\n".join(blocks)


def shift_cues(cues: list[Cue], offset_seconds: float) -> list[Cue]:
    return [
        Cue(
            start=round(cue.start + offset_seconds, 3),
            end=round(cue.end + offset_seconds, 3),
            text=cue.text,
        )
        for cue in cues
    ]


def _chunk_narration(text: str, max_chars_per_line: int) -> list[str]:
    sentences = [
        part.strip()
        for part in re.split(r"(?<=[.!?])\s+", text)
        if part.strip()
    ]
    if not sentences:
        sentences = [text]

    max_chunk = max_chars_per_line * 2
    chunks: list[str] = []

    for sentence in sentences:
        if len(sentence) <= max_chunk:
            chunks.append(sentence)
            continue

        words = sentence.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) <= max_chunk:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = word
        if current:
            chunks.append(current)

    return chunks
