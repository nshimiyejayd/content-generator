import math
import wave
from pathlib import Path

import pytest
from PIL import Image

from app.models.tutorial import Scene, Tutorial
from app.models.video import VideoEffectsConfig, VideoGenerationStatus
from app.services.scene_renderer import SceneRenderer
from app.services.storage_service import StorageService
from app.services.video_merger import VideoMerger
from app.services.video_service import VideoService


@pytest.fixture
def tutorial() -> Tutorial:
    return Tutorial(
        id="video-test-tutorial",
        title="Java Streams Basics",
        topic="Java Streams",
        level="beginner",
        duration_minutes=2,
        scenes=[
            Scene(
                title="Introduction",
                duration=5,
                narration="Welcome to the tutorial.",
                visual_prompt="Intro visual",
            ),
            Scene(
                title="Main Concept",
                duration=5,
                narration="Here is the core concept.",
                visual_prompt="Main visual",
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


def _write_png(path: Path, color: tuple[int, int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (320, 180), color=color).save(path, format="PNG")


def _write_wav(path: Path, duration_seconds: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sample_rate = 22050
    frame_count = int(sample_rate * duration_seconds)

    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for index in range(frame_count):
            sample = int(
                12000 * math.sin(2 * math.pi * 440 * index / sample_rate)
            )
            frames.extend(sample.to_bytes(2, byteorder="little", signed=True))
        wav_file.writeframes(bytes(frames))


def _prepare_assets(storage: StorageService, tutorial: Tutorial) -> None:
    colors = [(30, 50, 90), (80, 30, 60)]
    for index, scene in enumerate(tutorial.scenes, start=1):
        _write_png(
            storage.get_scene_image_path(tutorial.id, index),
            colors[index - 1],
        )
        # Also write a multi-image folder for slideshow coverage
        scene_dir = storage.get_scene_images_dir(tutorial.id, index)
        _write_png(scene_dir / "01.png", colors[index - 1])
        _write_png(scene_dir / "02.png", (20, 90, 40))
        _write_wav(
            storage.get_scene_audio_path(tutorial.id, index),
            duration_seconds=0.6 + (index * 0.1),
        )


@pytest.mark.asyncio
async def test_video_service_generates_scene_and_final_videos(
        tutorial: Tutorial,
        storage: StorageService,
):
    _prepare_assets(storage, tutorial)

    service = VideoService(
        storage=storage,
        scene_renderer=SceneRenderer(
            fps=12,
            codec="libx264",
            audio_codec="aac",
            bitrate="500k",
            effects=VideoEffectsConfig(
                fade_in_seconds=0.1,
                fade_out_seconds=0.1,
                zoom_enabled=True,
                zoom_scale=1.02,
            ),
        ),
        video_merger=VideoMerger(
            codec="libx264",
            audio_codec="aac",
            bitrate="500k",
            fps=12,
        ),
        max_retries=1,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(
        tutorial,
        force=True,
    )

    assert result.generated == 2
    assert result.failed == 0
    assert all(
        item.status == VideoGenerationStatus.SUCCESS
        for item in result.scenes
    )
    assert Path(result.scenes[0].scene_video_path).exists()
    assert Path(result.scenes[1].scene_video_path).exists()
    assert result.final_video_path is not None
    assert Path(result.final_video_path).exists()
    assert (
        storage.get_final_video_dir(tutorial.id) / "manifest.json"
    ).exists()


@pytest.mark.asyncio
async def test_video_service_continues_when_a_scene_asset_is_missing(
        tutorial: Tutorial,
        storage: StorageService,
):
    _prepare_assets(storage, tutorial)
    storage.get_scene_audio_path(tutorial.id, 2).unlink()

    service = VideoService(
        storage=storage,
        scene_renderer=SceneRenderer(
            fps=12,
            codec="libx264",
            audio_codec="aac",
            bitrate="500k",
            effects=VideoEffectsConfig(),
        ),
        video_merger=VideoMerger(
            codec="libx264",
            audio_codec="aac",
            bitrate="500k",
            fps=12,
        ),
        max_retries=1,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(
        tutorial,
        force=True,
    )

    assert result.generated == 1
    assert result.failed == 1
    assert result.scenes[1].status == VideoGenerationStatus.FAILED
    assert "Missing audio asset" in result.scenes[1].error
    assert result.final_video_path is not None
    assert Path(result.final_video_path).exists()


@pytest.mark.asyncio
async def test_force_regenerates_even_when_failed_only_is_set(
        tutorial: Tutorial,
        storage: StorageService,
):
    _prepare_assets(storage, tutorial)

    renderer = SceneRenderer(
        fps=12,
        codec="libx264",
        audio_codec="aac",
        bitrate="500k",
        effects=VideoEffectsConfig(zoom_enabled=False),
        width=320,
        height=180,
    )
    merger = VideoMerger(
        codec="libx264",
        audio_codec="aac",
        bitrate="500k",
        fps=12,
    )
    service = VideoService(
        storage=storage,
        scene_renderer=renderer,
        video_merger=merger,
        max_retries=1,
        retry_delay_seconds=0,
    )

    await service.generate_for_tutorial(tutorial, force=True)
    first_mtime = storage.get_scene_video_path(
        tutorial.id,
        1,
    ).stat().st_mtime

    result = await service.generate_for_tutorial(
        tutorial,
        force=True,
        failed_only=True,
    )
    second_mtime = storage.get_scene_video_path(
        tutorial.id,
        1,
    ).stat().st_mtime

    assert result.generated == 2
    assert second_mtime >= first_mtime


@pytest.mark.asyncio
async def test_scenes_render_in_parallel(
        tutorial: Tutorial,
        storage: StorageService,
        monkeypatch,
):
    _prepare_assets(storage, tutorial)

    import threading
    import time

    active = 0
    max_active = 0
    lock = threading.Lock()

    class SlowFakeRenderer:
        def render_scene(self, **kwargs) -> float:
            nonlocal active, max_active

            with lock:
                active += 1
                max_active = max(max_active, active)
            time.sleep(0.25)
            with lock:
                active -= 1

            output_path = Path(kwargs["output_path"])
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(b"\x00")
            return 0.5

    class FakeMerger:
        def merge(self, scene_paths, output_path):
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(b"\x00")
            return output_path

    monkeypatch.setattr(
        "app.services.video_service.settings.subtitle_enabled",
        False,
    )

    service = VideoService(
        storage=storage,
        scene_renderer=SlowFakeRenderer(),
        video_merger=FakeMerger(),
        max_retries=1,
        retry_delay_seconds=0,
        parallel_workers=2,
    )

    result = await service.generate_for_tutorial(tutorial, force=True)

    assert result.generated == 2
    assert max_active >= 2
