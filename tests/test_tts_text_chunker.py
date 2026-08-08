from app.tts.text_chunker import pause_ms_for_chunk, split_for_tts

TARGET = (
    "Over the next twenty minutes, I'll walk you through real classroom "
    "problems, concrete AI workflows for planning and assessment, and "
    "responsible ways to adopt these tools without losing your "
    "professional judgment."
)


def test_split_for_tts_splits_comma_heavy_sentences():
    chunks = split_for_tts(TARGET, comma_split_threshold=2)

    assert chunks == [
        "Over the next twenty minutes,",
        "I'll walk you through real classroom problems,",
        "concrete AI workflows for planning and assessment,",
        "and responsible ways to adopt these tools without losing "
        "your professional judgment.",
    ]


def test_split_for_tts_keeps_short_sentences_whole():
    text = "AI is not here to replace teachers. Used well, it helps."
    chunks = split_for_tts(text, comma_split_threshold=2)

    assert chunks == [
        "AI is not here to replace teachers.",
        "Used well, it helps.",
    ]


def test_split_for_tts_returns_empty_for_blank_text():
    assert split_for_tts("   ") == []


def test_pause_ms_for_chunk_uses_sentence_pause_after_period():
    pause = pause_ms_for_chunk(
        "Hello world.",
        sentence_pause_ms=400,
        clause_pause_ms=250,
    )
    assert pause == 400


def test_pause_ms_for_chunk_uses_clause_pause_after_comma():
    pause = pause_ms_for_chunk(
        "Hello world,",
        sentence_pause_ms=400,
        clause_pause_ms=250,
    )
    assert pause == 250
