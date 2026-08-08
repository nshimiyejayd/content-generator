import wave
from pathlib import Path

import pytest

from app.models.background_music import BackgroundMusicStyle
from app.models.tutorial import Scene, Tutorial
from app.services.background_music_service import BackgroundMusicService
from app.services.storage_service import StorageService


@pytest.fixture
def tutorial() -> Tutorial:
    return Tutorial(
        id="bgm-test-tutorial",
        title="Background Music Test",
        topic="Testing",
        level="beginner",
        duration_minutes=1,
        scenes=[
            Scene(
                title="Scene One",
                duration=30,
                narration="Welcome to the test.",
                visual_prompt="Test visual",
            ),
            Scene(
                title="Scene Two",
                duration=30,
                narration="Here is more content.",
                visual_prompt="Another visual",
            ),
        ],
        created_at="2026-07-17T00:00:00+00:00",
    )


@pytest.fixture
def storage(tmp_path: Path, monkeypatch) -> StorageService:
    monkeypatch.setattr(
        "app.services.storage_service.settings.storage_path",
        str(tmp_path),
    )
    return StorageService()


def _write_wav(path: Path, duration_seconds: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sample_rate = 22050
    frame_count = int(sample_rate * duration_seconds)
    silence = b"\x00\x00" * frame_count

    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(silence)


@pytest.mark.asyncio
async def test_generate_background_music_from_scene_audio(
        tutorial: Tutorial,
        storage: StorageService,
):
    _write_wav(storage.get_scene_audio_path(tutorial.id, 1), 12.5)
    _write_wav(storage.get_scene_audio_path(tutorial.id, 2), 17.5)

    service = BackgroundMusicService(storage=storage)
    result = await service.generate_for_tutorial(
        tutorial,
        force=True,
        style=BackgroundMusicStyle.CORPORATE,
        volume=0.1,
    )

    assert result.status == "success"
    assert result.duration_seconds == 30.0
    assert Path(result.audio_path).exists()
    assert (storage.get_audio_dir(tutorial.id) / "background-manifest.json").exists()


@pytest.mark.asyncio
async def test_generate_reuses_existing_track_unless_forced(
        tutorial: Tutorial,
        storage: StorageService,
):
    _write_wav(storage.get_scene_audio_path(tutorial.id, 1), 10.0)
    _write_wav(storage.get_scene_audio_path(tutorial.id, 2), 10.0)

    service = BackgroundMusicService(storage=storage)
    first = await service.generate_for_tutorial(
        tutorial,
        force=True,
        style=BackgroundMusicStyle.CALM,
    )
    first_mtime = Path(first.audio_path).stat().st_mtime

    second = await service.generate_for_tutorial(
        tutorial,
        force=False,
        style=BackgroundMusicStyle.UPBEAT,
    )
    second_mtime = Path(second.audio_path).stat().st_mtime

    assert second.status == "success"
    assert second_mtime == first_mtime
    assert second.style == BackgroundMusicStyle.UPBEAT

    third = await service.generate_for_tutorial(
        tutorial,
        force=True,
        style=BackgroundMusicStyle.UPBEAT,
    )
    third_mtime = Path(third.audio_path).stat().st_mtime

    assert third_mtime >= first_mtime
