from __future__ import annotations

import re

from app.models.tutorial import Scene


_STOP_WORDS = {
    "a", "an", "the", "and", "or", "of", "to", "for", "in", "on", "with",
    "at", "by", "from", "as", "is", "are", "be", "this", "that", "these",
    "those", "into", "over", "under", "about", "show", "showing", "image",
    "visual", "scene", "screen", "background", "camera", "shot", "style",
    "modern", "clean", "professional", "youtube", "channel", "video",
}


def build_pexels_queries(
        *,
        scene: Scene,
        topic: str,
        count: int,
) -> list[str]:
    """Build short stock-photo search queries for a scene."""

    count = max(1, count)
    candidates: list[str] = []

    title = _clean_phrase(scene.title)
    topic_clean = _clean_phrase(topic)
    visual = _clean_phrase(scene.visual_prompt)

    if title:
        candidates.append(title)

    if topic_clean and title and topic_clean.lower() not in title.lower():
        candidates.append(f"{topic_clean} {title}")

    if visual:
        candidates.append(_shorten(visual, 8))
        for chunk in _split_visual_chunks(visual):
            candidates.append(chunk)

    if topic_clean:
        candidates.append(topic_clean)

    # Deduplicate while preserving order
    unique: list[str] = []
    seen: set[str] = set()
    for query in candidates:
        key = query.lower()
        if len(query) < 3 or key in seen:
            continue
        seen.add(key)
        unique.append(query)

    if not unique:
        unique = [topic_clean or title or "technology"]

    # Prefer enough distinct queries; recycle if needed
    queries: list[str] = []
    index = 0
    while len(queries) < count:
        queries.append(unique[index % len(unique)])
        index += 1

    return queries


def _clean_phrase(text: str) -> str:
    text = (text or "").strip()
    text = re.sub(r"[^\w\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _shorten(text: str, max_words: int) -> str:
    words = [
        word for word in text.split()
        if word.lower() not in _STOP_WORDS
    ] or text.split()
    return " ".join(words[:max_words])


def _split_visual_chunks(text: str) -> list[str]:
    parts = re.split(r"[.;,/]| and | with ", text, flags=re.IGNORECASE)
    chunks: list[str] = []
    for part in parts:
        cleaned = _shorten(_clean_phrase(part), 6)
        if cleaned:
            chunks.append(cleaned)
    return chunks[:4]
