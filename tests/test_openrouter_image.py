import io
from pathlib import Path

import pytest
from PIL import Image

from app.images.adapters.fallback_engine import FallbackImageEngine
from app.images.factory import get_image_engine
from app.images.openrouter_engine import OpenRouterImageEngine
from app.images.prompt_builder import build_openrouter_prompt
from app.images.slide_engine import EducationalSlideEngine
from app.models.image import VisualBrief, VisualStyle


class FakeOpenRouterEngine(OpenRouterImageEngine):

    def __init__(self):
        pass

    def generate(
            self,
            brief,
            output_path: Path,
            *,
            channel_name: str,
            creator_name: str,
            tutorial_title: str,
            scene_number: int,
            scene_count: int,
            scene_title: str,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        image = Image.new("RGB", (1920, 1080), color=(20, 40, 80))
        image.save(output_path, format="PNG")
        return output_path


class FailingOpenRouterEngine(OpenRouterImageEngine):

    def __init__(self):
        pass

    def generate(self, *args, **kwargs):
        raise RuntimeError("openrouter unavailable")


def test_build_openrouter_prompt():
    brief = VisualBrief(
        layout="code",
        headline="Declaring Variables",
        subheadline="Java Variables Basics",
        bullets=["Use data type first", "Names are case-sensitive"],
        code_blocks=[{"label": "Example", "code": "int age;"}],
        badges=["beginner"],
        callout=None,
        emphasis="Keep syntax clear",
        style=VisualStyle.CODE_FOCUS.value,
        optimized_prompt="Split-screen code tutorial visual",
    )

    prompt = build_openrouter_prompt(
        brief,
        scene_title="Declaring Variables",
        tutorial_title="Java Variables Basics",
        channel_name="TechWithDamas",
        style=VisualStyle.CODE_FOCUS.value,
    )

    assert "TechWithDamas" in prompt
    assert "Declaring Variables" in prompt
    assert "Split-screen code tutorial visual" in prompt
    assert "YouTube content illustration" in prompt
    assert "on-screen points" in prompt
    assert "creator aesthetic" in prompt


def test_fallback_engine_uses_slide_when_openrouter_disabled(
        tmp_path: Path,
        monkeypatch,
):
    monkeypatch.setattr(
        "app.images.adapters.fallback_engine.settings.openrouter_enabled",
        False,
    )
    monkeypatch.setattr(
        "app.images.adapters.fallback_engine.settings.openrouter_api_key",
        "test-key",
    )

    engine = FallbackImageEngine(
        primary=FailingOpenRouterEngine(),
        fallback=EducationalSlideEngine(width=1920, height=1080),
        use_openrouter=False,
    )

    brief = VisualBrief(
        layout="concept",
        headline="Variables",
        subheadline=None,
        bullets=["Point one"],
        style=VisualStyle.FLAT_ILLUSTRATION.value,
        optimized_prompt="Concept slide",
    )
    output = tmp_path / "scene-001.png"

    engine.generate(
        brief,
        output,
        channel_name="TechWithDamas",
        creator_name="Damas",
        tutorial_title="Java Variables",
        scene_number=1,
        scene_count=3,
        scene_title="Variables",
    )

    assert output.exists()
    assert engine.last_engine_used == "slide"


def test_fallback_engine_falls_back_on_openrouter_failure(
        tmp_path: Path,
        monkeypatch,
):
    monkeypatch.setattr(
        "app.images.adapters.fallback_engine.settings.openrouter_enabled",
        True,
    )
    monkeypatch.setattr(
        "app.images.adapters.fallback_engine.settings.openrouter_api_key",
        "test-key",
    )

    engine = FallbackImageEngine(
        primary=FailingOpenRouterEngine(),
        fallback=EducationalSlideEngine(width=1920, height=1080),
        use_openrouter=True,
        fallback_to_slide=True,
    )

    brief = VisualBrief(
        layout="concept",
        headline="Variables",
        subheadline=None,
        bullets=["Point one"],
        style=VisualStyle.FLAT_ILLUSTRATION.value,
        optimized_prompt="Concept slide",
    )
    output = tmp_path / "scene-001.png"

    engine.generate(
        brief,
        output,
        channel_name="TechWithDamas",
        creator_name="Damas",
        tutorial_title="Java Variables",
        scene_number=1,
        scene_count=3,
        scene_title="Variables",
    )

    assert output.exists()
    assert engine.last_engine_used == "slide"


def test_fallback_engine_uses_openrouter_when_available(
        tmp_path: Path,
        monkeypatch,
):
    monkeypatch.setattr(
        "app.images.adapters.fallback_engine.settings.openrouter_enabled",
        True,
    )
    monkeypatch.setattr(
        "app.images.adapters.fallback_engine.settings.openrouter_api_key",
        "test-key",
    )

    engine = FallbackImageEngine(
        primary=FakeOpenRouterEngine(),
        fallback=EducationalSlideEngine(width=1920, height=1080),
        use_openrouter=True,
    )

    brief = VisualBrief(
        layout="concept",
        headline="Variables",
        subheadline=None,
        bullets=["Point one"],
        style=VisualStyle.FLAT_ILLUSTRATION.value,
        optimized_prompt="Concept slide",
    )
    output = tmp_path / "scene-001.png"

    engine.generate(
        brief,
        output,
        channel_name="TechWithDamas",
        creator_name="Damas",
        tutorial_title="Java Variables",
        scene_number=1,
        scene_count=3,
        scene_title="Variables",
    )

    assert output.exists()
    assert engine.last_engine_used == "openrouter"


def test_factory_returns_slide_engine(monkeypatch):
    get_image_engine.cache_clear()
    monkeypatch.setattr(
        "app.images.factory.settings.image_engine",
        "slide",
    )

    engine = get_image_engine()

    assert isinstance(engine, EducationalSlideEngine)
    get_image_engine.cache_clear()


def test_factory_returns_fallback_adapter_for_auto(monkeypatch):
    get_image_engine.cache_clear()
    monkeypatch.setattr(
        "app.images.factory.settings.image_engine",
        "auto",
    )
    monkeypatch.setattr(
        "app.images.factory.settings.pexels_api_key",
        "",
    )
    monkeypatch.setattr(
        "app.images.factory.settings.openrouter_enabled",
        True,
    )
    monkeypatch.setattr(
        "app.images.factory.settings.openrouter_api_key",
        "test-key",
    )

    engine = get_image_engine()

    assert isinstance(engine, FallbackImageEngine)
    get_image_engine.cache_clear()


def test_factory_auto_without_openrouter_uses_slide(monkeypatch):
    get_image_engine.cache_clear()
    monkeypatch.setattr(
        "app.images.factory.settings.image_engine",
        "auto",
    )
    monkeypatch.setattr(
        "app.images.factory.settings.pexels_api_key",
        "",
    )
    monkeypatch.setattr(
        "app.images.factory.settings.openrouter_enabled",
        False,
    )
    monkeypatch.setattr(
        "app.images.factory.settings.openrouter_api_key",
        "",
    )

    engine = get_image_engine()

    assert isinstance(engine, EducationalSlideEngine)
    get_image_engine.cache_clear()
