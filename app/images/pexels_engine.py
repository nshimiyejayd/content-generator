from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

from loguru import logger
from PIL import Image

from app.config.settings import settings
from app.images.base import ImageEngine
from app.images.pexels_client import PexelsClient, PexelsPhoto
from app.images.pexels_query import build_pexels_queries
from app.models.image import VisualBrief
from app.models.tutorial import Scene


class PexelsImageEngine(ImageEngine):
    """Fetches stock photos from Pexels for YouTube scenes."""

    name = "pexels"

    def __init__(
            self,
            client: PexelsClient | None = None,
            images_per_scene: int | None = None,
            width: int | None = None,
            height: int | None = None,
            orientation: str | None = None,
    ):
        self.client = client or PexelsClient(
            api_key=settings.pexels_api_key,
            base_url=settings.pexels_base_url,
            timeout_seconds=settings.pexels_timeout_seconds,
        )
        self.images_per_scene = (
            images_per_scene
            if images_per_scene is not None
            else settings.pexels_images_per_scene
        )
        self.width = width or settings.image_width
        self.height = height or settings.image_height
        self.orientation = orientation or settings.pexels_orientation
        self.last_engine_used = self.name
        self.last_image_paths: list[Path] = []
        self.last_search_queries: list[str] = []
        self.last_attributions: list[dict] = []

    def generate(
            self,
            brief: VisualBrief,
            output_path: Path,
            *,
            channel_name: str,
            creator_name: str,
            tutorial_title: str,
            scene_number: int,
            scene_count: int,
            scene_title: str,
    ) -> Path:
        """Interface adapter: fetches one primary image into output_path."""

        scene = Scene(
            title=scene_title,
            duration=0,
            narration="",
            visual_prompt=brief.optimized_prompt or brief.headline,
        )
        paths = self.fetch_for_scene(
            scene=scene,
            topic=tutorial_title,
            scene_dir=output_path.parent / f"scene-{scene_number:03d}",
            primary_path=output_path,
        )
        return paths[0]

    def fetch_for_scene(
            self,
            *,
            scene: Scene,
            topic: str,
            scene_dir: Path,
            primary_path: Path | None = None,
    ) -> list[Path]:
        """Download multiple Pexels images for one scene."""

        scene_dir.mkdir(parents=True, exist_ok=True)
        queries = build_pexels_queries(
            scene=scene,
            topic=topic,
            count=self.images_per_scene,
        )
        self.last_search_queries = queries

        selected: list[tuple[str, PexelsPhoto]] = []
        seen_ids: set[int] = set()

        for query in queries:
            needed = self.images_per_scene - len(selected)
            if needed <= 0:
                break

            photos = self.client.search_photos(
                query,
                per_page=max(needed, 3),
                orientation=self.orientation,
            )
            for photo in photos:
                if photo.id in seen_ids:
                    continue
                selected.append((query, photo))
                seen_ids.add(photo.id)
                if len(selected) >= self.images_per_scene:
                    break

        if not selected:
            raise RuntimeError(
                f"No Pexels photos found for scene '{scene.title}' "
                f"queries={queries}"
            )

        saved_paths: list[Path] = []
        attributions: list[dict] = []

        for index, (query, photo) in enumerate(selected, start=1):
            image_path = scene_dir / f"{index:02d}.png"
            raw = self.client.download_bytes(photo.download_url)
            self._save_resized_png(raw, image_path)
            saved_paths.append(image_path)
            attributions.append(
                {
                    "index": index,
                    "pexels_id": photo.id,
                    "photographer": photo.photographer,
                    "photographer_url": photo.photographer_url,
                    "photo_url": photo.url,
                    "query": query,
                    "path": str(image_path),
                }
            )
            logger.info(
                f"Saved Pexels photo {photo.id} by {photo.photographer} "
                f"→ {image_path}"
            )

        if primary_path is not None:
            primary_path.parent.mkdir(parents=True, exist_ok=True)
            Image.open(saved_paths[0]).convert("RGB").save(
                primary_path,
                format="PNG",
            )

        meta_path = scene_dir / "pexels.json"
        meta_path.write_text(
            json.dumps(
                {
                    "scene_title": scene.title,
                    "queries": queries,
                    "photos": attributions,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        self.last_image_paths = saved_paths
        self.last_attributions = attributions
        self.last_engine_used = self.name
        return saved_paths

    def _save_resized_png(self, raw: bytes, output_path: Path) -> None:
        with Image.open(BytesIO(raw)) as image:
            rgb = image.convert("RGB")
            fitted = self._cover_resize(rgb, self.width, self.height)
            fitted.save(output_path, format="PNG", optimize=True)

    def _cover_resize(
            self,
            image: Image.Image,
            width: int,
            height: int,
    ) -> Image.Image:
        source_ratio = image.width / image.height
        target_ratio = width / height

        if source_ratio > target_ratio:
            # too wide — fit height, crop sides
            new_height = height
            new_width = int(height * source_ratio)
        else:
            new_width = width
            new_height = int(width / source_ratio)

        resized = image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS,
        )
        left = (new_width - width) // 2
        top = (new_height - height) // 2
        return resized.crop((left, top, left + width, top + height))
