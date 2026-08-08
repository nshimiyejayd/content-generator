from pathlib import Path

import pytest

from app.models.audio import AudioGenerationStatus
from app.models.tutorial import Scene, Tutorial
from app.services.narration_service import NarrationService
from app.services.storage_service import StorageService
from app.tts.base import TTSEngine


class FakeTTSEngine(TTSEngine):

    def __init__(
            self,
            fail_scenes: set[int] | None = None,
            fail_times: int = 0,
    ):
        self.fail_scenes = fail_scenes or set()
        self.fail_times = fail_times
        self.attempts: dict[int, int] = {}
        self.calls: list[str] = []

    def synthesize(
            self,
            text: str,
            output_path: Path
    ) -> float:

        self.calls.append(text)
        scene_number = int(output_path.stem.split("-")[1])
        self.attempts[scene_number] = self.attempts.get(scene_number, 0) + 1

        if (
                scene_number in self.fail_scenes
                and self.attempts[scene_number] <= self.fail_times
        ):
            raise RuntimeError("synthetic failure")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"RIFF....WAVEfmt ")
        return 1.25


@pytest.fixture
def tutorial() -> Tutorial:
    return Tutorial(
        id="test-tutorial",
        title="Test Tutorial",
        topic="Testing",
        level="beginner",
        duration_minutes=2,
        scenes=[
            Scene(
                title="Introduction",
                duration=20,
                narration="Welcome to the tutorial.",
                visual_prompt="Intro visual",
            ),
            Scene(
                title="Main Concept",
                duration=30,
                narration="Here is the main idea.",
                visual_prompt="Concept visual",
            ),
            Scene(
                title="Conclusion",
                duration=15,
                narration="Thanks for watching.",
                visual_prompt="Outro visual",
            ),
        ],
        created_at="2026-07-15T00:00:00+00:00",
    )


@pytest.fixture
def storage(tmp_path: Path, monkeypatch) -> StorageService:
    monkeypatch.setattr(
        "app.services.storage_service.settings.storage_path",
        str(tmp_path),
    )
    return StorageService()


@pytest.mark.asyncio
async def test_generate_audio_for_all_scenes(
        tutorial: Tutorial,
        storage: StorageService,
):
    service = NarrationService(
        storage=storage,
        tts_engine=FakeTTSEngine(),
        max_retries=2,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(tutorial)

    assert result.generated == 3
    assert result.failed == 0
    assert all(
        item.status == AudioGenerationStatus.SUCCESS
        for item in result.scenes
    )

    audio_dir = storage.get_audio_dir(tutorial.id)
    assert (audio_dir / "scene-001.wav").exists()
    assert (audio_dir / "scene-002.wav").exists()
    assert (audio_dir / "scene-003.wav").exists()
    assert (audio_dir / "manifest.json").exists()


@pytest.mark.asyncio
async def test_continues_when_one_scene_fails(
        tutorial: Tutorial,
        storage: StorageService,
):
    engine = FakeTTSEngine(fail_scenes={2}, fail_times=99)
    service = NarrationService(
        storage=storage,
        tts_engine=engine,
        max_retries=2,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(tutorial)

    assert result.generated == 2
    assert result.failed == 1
    assert result.scenes[1].status == AudioGenerationStatus.FAILED
    assert result.scenes[1].error == "synthetic failure"
    assert (storage.get_audio_dir(tutorial.id) / "scene-001.wav").exists()
    assert (storage.get_audio_dir(tutorial.id) / "scene-003.wav").exists()


@pytest.mark.asyncio
async def test_retries_then_succeeds(
        tutorial: Tutorial,
        storage: StorageService,
):
    engine = FakeTTSEngine(fail_scenes={1}, fail_times=1)
    service = NarrationService(
        storage=storage,
        tts_engine=engine,
        max_retries=3,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(tutorial)

    assert result.generated == 3
    assert result.failed == 0
    assert engine.attempts[1] == 2


@pytest.mark.asyncio
async def test_empty_narration_is_marked_failed(
        tutorial: Tutorial,
        storage: StorageService,
):
    tutorial.scenes[1].narration = "   "
    service = NarrationService(
        storage=storage,
        tts_engine=FakeTTSEngine(),
        max_retries=1,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(tutorial)

    assert result.generated == 2
    assert result.failed == 1
    assert result.scenes[1].error == "Scene narration is empty"
