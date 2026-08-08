from pathlib import Path

import pytest

from app.models.tutorial import Scene, Tutorial
from app.services.storage_service import StorageService
from app.services.subtitle_builder import (
    format_srt_timestamp,
    render_srt,
    split_narration_into_cues,
    wrap_subtitle_text,
)
from app.services.subtitle_service import SubtitleService


def test_format_srt_timestamp():
    assert format_srt_timestamp(0) == "00:00:00,000"
    assert format_srt_timestamp(12.086) == "00:00:12,086"
    assert format_srt_timestamp(75.5) == "00:01:15,500"


def test_wrap_subtitle_text_keeps_two_lines():
    text = (
        "This is a longer narration line that should wrap into "
        "readable subtitle lines for YouTube viewers"
    )
    wrapped = wrap_subtitle_text(text, max_chars_per_line=30)
    assert wrapped.count("\n") <= 1


def test_split_narration_into_cues_covers_full_duration():
    cues = split_narration_into_cues(
        "Hello everyone. Welcome back to the channel. Let's dive in.",
        start_offset=10.0,
        duration_seconds=12.0,
        max_chars_per_line=42,
    )

    assert len(cues) >= 2
    assert cues[0].start == 10.0
    assert cues[-1].end == 22.0
    assert all(cue.text for cue in cues)


def test_render_srt_contains_index_and_arrow():
    cues = split_narration_into_cues(
        "First sentence. Second sentence.",
        start_offset=0.0,
        duration_seconds=6.0,
    )
    srt = render_srt(cues)
    assert "1\n" in srt
    assert "-->" in srt
    assert "First sentence" in srt


@pytest.fixture
def tutorial() -> Tutorial:
    return Tutorial(
        id="subtitle-test",
        title="Desk Setup Tour",
        topic="Desk Setup",
        level="general",
        duration_minutes=2,
        scenes=[
            Scene(
                title="Introduction",
                duration=5,
                narration="Hey everyone, welcome back. Today we tour my desk.",
                visual_prompt="Desk intro",
            ),
            Scene(
                title="Gear",
                duration=5,
                narration="This monitor is my daily driver. The keyboard feels great.",
                visual_prompt="Monitor and keyboard",
            ),
        ],
        created_at="2026-07-16T00:00:00+00:00",
    )


@pytest.fixture
def storage(tmp_path: Path, monkeypatch) -> StorageService:
    monkeypatch.setattr(
        "app.services.storage_service.settings.storage_path",
        str(tmp_path),
    )
    return StorageService()


def test_subtitle_service_writes_srt_and_vtt(
        tutorial: Tutorial,
        storage: StorageService,
        monkeypatch,
):
    monkeypatch.setattr(
        "app.services.subtitle_service.settings.subtitle_burn_in",
        False,
    )
    service = SubtitleService(storage=storage, burn_in=False)

    result = service.generate_for_tutorial(
        tutorial,
        force=True,
        burn_in=False,
        scene_durations={1: 4.5, 2: 5.5},
    )

    assert result.generated == 2
    assert result.failed == 0
    assert result.cue_count >= 2
    assert result.final_srt_path is not None
    assert result.final_vtt_path is not None
    assert Path(result.final_srt_path).exists()
    assert Path(result.final_vtt_path).exists()
    assert (storage.get_subtitles_dir(tutorial.id) / "scene-001.srt").exists()
    assert "WEBVTT" in Path(result.final_vtt_path).read_text(encoding="utf-8")
