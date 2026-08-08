from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from app.images.pexels_client import PexelsPhoto
from app.images.pexels_engine import PexelsImageEngine
from app.images.pexels_query import build_pexels_queries
from app.images.factory import get_image_engine, reset_image_engine_cache
from app.models.tutorial import Scene


class FakePexelsClient:
    def __init__(self):
        self.searches: list[str] = []

    def search_photos(self, query, *, per_page=3, orientation="landscape", page=1):
        self.searches.append(query)
        photos = []
        for index in range(per_page):
            photos.append(
                PexelsPhoto(
                    id=1000 + len(self.searches) * 10 + index,
                    photographer="Test Photographer",
                    photographer_url="https://pexels.com/@test",
                    url="https://pexels.com/photo/test",
                    download_url=f"https://example.com/{query}-{index}.jpg",
                    width=2000,
                    height=1125,
                    alt=query,
                )
            )
        return photos

    def download_bytes(self, url: str) -> bytes:
        color = (40, 80, 120)
        buffer = BytesIO()
        Image.new("RGB", (1280, 720), color=color).save(buffer, format="JPEG")
        return buffer.getvalue()


def test_build_pexels_queries_are_short_and_unique():
    scene = Scene(
        title="Morning Productivity Routine",
        duration=30,
        narration="Start your day strong.",
        visual_prompt="Desk with laptop, coffee cup, and notebook near a sunny window",
    )

    queries = build_pexels_queries(
        scene=scene,
        topic="Creator Habits",
        count=3,
    )

    assert len(queries) == 3
    assert all(isinstance(query, str) and query for query in queries)
    assert queries[0] == "Morning Productivity Routine"


def test_pexels_engine_fetches_multiple_images(tmp_path: Path):
    client = FakePexelsClient()
    engine = PexelsImageEngine(
        client=client,
        images_per_scene=3,
        width=320,
        height=180,
    )
    scene = Scene(
        title="Coding Setup",
        duration=20,
        narration="Here is my desk.",
        visual_prompt="Clean desk with dual monitors",
    )
    scene_dir = tmp_path / "scene-001"
    primary = tmp_path / "scene-001.png"

    paths = engine.fetch_for_scene(
        scene=scene,
        topic="Desk Tour",
        scene_dir=scene_dir,
        primary_path=primary,
    )

    assert len(paths) == 3
    assert all(path.exists() for path in paths)
    assert primary.exists()
    assert (scene_dir / "pexels.json").exists()

    with Image.open(paths[0]) as image:
        assert image.size == (320, 180)


def test_factory_uses_pexels_when_configured(monkeypatch):
    reset_image_engine_cache()
    monkeypatch.setattr(
        "app.images.factory.settings.image_engine",
        "pexels",
    )
    monkeypatch.setattr(
        "app.images.factory.settings.pexels_api_key",
        "test-key",
    )

    engine = get_image_engine()
    assert engine.name == "pexels"
    reset_image_engine_cache()
