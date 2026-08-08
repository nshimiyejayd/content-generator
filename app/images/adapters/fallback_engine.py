from pathlib import Path

from loguru import logger

from app.config.settings import settings
from app.images.base import ImageEngine
from app.images.openrouter_engine import OpenRouterImageEngine
from app.images.slide_engine import EducationalSlideEngine
from app.models.image import VisualBrief


class FallbackImageEngine(ImageEngine):
    """Adapter: OpenRouter when enabled, local slides as fallback."""

    name = "fallback"

    def __init__(
            self,
            primary: ImageEngine | None = None,
            fallback: ImageEngine | None = None,
            use_openrouter: bool | None = None,
            fallback_to_slide: bool | None = None,
    ):
        self.use_openrouter = (
            use_openrouter
            if use_openrouter is not None
            else settings.openrouter_enabled
        )
        self.fallback_to_slide = (
            fallback_to_slide
            if fallback_to_slide is not None
            else settings.image_fallback_to_slide
        )

        self.primary = primary or OpenRouterImageEngine()
        self.fallback = fallback or EducationalSlideEngine(
            width=settings.image_width,
            height=settings.image_height,
        )

        self.last_engine_used: str | None = None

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

        if self.use_openrouter and settings.openrouter_api_key:
            try:
                path = self.primary.generate(
                    brief=brief,
                    output_path=output_path,
                    channel_name=channel_name,
                    creator_name=creator_name,
                    tutorial_title=tutorial_title,
                    scene_number=scene_number,
                    scene_count=scene_count,
                    scene_title=scene_title,
                )
                self.last_engine_used = getattr(
                    self.primary,
                    "name",
                    "openrouter",
                )
                return path
            except Exception as exc:
                logger.warning(
                    f"OpenRouter image generation failed for scene "
                    f"{scene_number}: {exc}"
                )
                if not self.fallback_to_slide:
                    raise

                if output_path.exists():
                    output_path.unlink(missing_ok=True)

                logger.info(
                    f"Falling back to slide engine for scene {scene_number}"
                )
        elif self.use_openrouter and not settings.openrouter_api_key:
            logger.warning(
                "OpenRouter is enabled but OPENROUTER_API_KEY is missing; "
                "using slide engine"
            )

        path = self.fallback.generate(
            brief=brief,
            output_path=output_path,
            channel_name=channel_name,
            creator_name=creator_name,
            tutorial_title=tutorial_title,
            scene_number=scene_number,
            scene_count=scene_count,
            scene_title=scene_title,
        )
        self.last_engine_used = getattr(
            self.fallback,
            "name",
            "slide",
        )
        return path
