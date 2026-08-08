from pathlib import Path

import pytest
from PIL import Image

from app.images.slide_engine import EducationalSlideEngine
from app.images.validator import ImageValidator
from app.models.image import (
    ImageGenerationStatus,
    VisualBrief,
    VisualStyle,
)
from app.models.tutorial import Scene, Tutorial
from app.services.image_service import ImageService
from app.services.storage_service import StorageService


@pytest.fixture
def tutorial() -> Tutorial:
    return Tutorial(
        id="image-test-tutorial",
        title="Java Variables Basics",
        topic="Java Variables",
        level="beginner",
        duration_minutes=2,
        scenes=[
            Scene(
                title="Introduction",
                duration=15,
                narration="Welcome to TechWithDamas.",
                visual_prompt="Channel intro with title card",
            ),
            Scene(
                title="What Are Variables?",
                duration=20,
                narration="Variables store values in Java.",
                visual_prompt="Box labeled age with value 25 and code sample",
            ),
            Scene(
                title="Conclusion",
                duration=15,
                narration="Thanks for watching.",
                visual_prompt="Subscribe reminder for TechWithDamas",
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


class FakeOptimizer:

    async def optimize(self, tutorial, scene, scene_number, style):
        title = scene.title.lower()
        if title == "introduction":
            layout = "intro"
        elif title == "conclusion":
            layout = "conclusion"
        else:
            layout = "code"

        return VisualBrief(
            layout=layout,
            headline=scene.title,
            subheadline=tutorial.title,
            bullets=["Point one", "Point two", "Point three"],
            code_blocks=[{"label": "Example", "code": "int age = 25;"}],
            badges=["beginner", "java"],
            callout="Like and subscribe",
            emphasis="Remember the basics",
            style=style,
            optimized_prompt=f"Optimized visual for {scene.title}",
        )


def test_slide_engine_renders_valid_png(tmp_path: Path):
    engine = EducationalSlideEngine(width=1920, height=1080)
    output = tmp_path / "scene-001.png"
    brief = VisualBrief(
        layout="concept",
        headline="What Are Variables?",
        subheadline="Java Variables Basics",
        bullets=["Containers for data", "Named storage", "Hold changing values"],
        code_blocks=[],
        badges=["beginner"],
        callout=None,
        emphasis="Keep names meaningful",
        style=VisualStyle.FLAT_ILLUSTRATION.value,
        optimized_prompt="Concept slide about variables",
    )

    engine.generate(
        brief,
        output,
        channel_name="TechWithDamas",
        creator_name="Damas",
        tutorial_title="Java Variables Basics",
        scene_number=1,
        scene_count=3,
        scene_title="What Are Variables?",
    )

    validator = ImageValidator(1920, 1080, min_bytes=1000)
    validator.validate(output)

    with Image.open(output) as image:
        assert image.size == (1920, 1080)


@pytest.mark.asyncio
async def test_image_service_generates_all_scenes(
        tutorial: Tutorial,
        storage: StorageService,
):
    service = ImageService(
        storage=storage,
        image_engine=EducationalSlideEngine(width=1920, height=1080),
        prompt_optimizer=FakeOptimizer(),
        validator=ImageValidator(1920, 1080, min_bytes=1000),
        max_retries=1,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(
        tutorial,
        force=True,
        style=VisualStyle.FLAT_ILLUSTRATION,
    )

    assert result.generated == 3
    assert result.failed == 0
    assert all(
        item.status == ImageGenerationStatus.SUCCESS
        for item in result.scenes
    )

    images_dir = storage.get_images_dir(tutorial.id)
    assert (images_dir / "scene-001.png").exists()
    assert (images_dir / "scene-002.png").exists()
    assert (images_dir / "scene-003.png").exists()
    assert (images_dir / "manifest.json").exists()

    saved = storage.get_tutorial(tutorial.id)
    assert saved is not None
    assert saved.scenes[0].image_path is not None
    assert saved.scenes[0].optimized_prompt is not None
    assert saved.scenes[0].image_status.value == "completed"


@pytest.mark.asyncio
async def test_image_service_continues_after_failure(
        tutorial: Tutorial,
        storage: StorageService,
):
    class FailingThenFallback(FakeOptimizer):
        async def optimize(self, tutorial, scene, scene_number, style):
            if scene_number == 2:
                raise RuntimeError("forced failure")
            return await FakeOptimizer().optimize(
                tutorial, scene, scene_number, style
            )

    service = ImageService(
        storage=storage,
        image_engine=EducationalSlideEngine(width=1920, height=1080),
        prompt_optimizer=FailingThenFallback(),
        validator=ImageValidator(1920, 1080, min_bytes=1000),
        max_retries=2,
        retry_delay_seconds=0,
    )

    result = await service.generate_for_tutorial(tutorial, force=True)

    assert result.generated == 2
    assert result.failed == 1
    assert result.scenes[1].status == ImageGenerationStatus.FAILED
    assert (storage.get_images_dir(tutorial.id) / "scene-001.png").exists()
    assert (storage.get_images_dir(tutorial.id) / "scene-003.png").exists()
