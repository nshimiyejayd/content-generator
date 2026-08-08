from functools import lru_cache

from loguru import logger

from app.config.settings import settings
from app.images.adapters.fallback_engine import FallbackImageEngine
from app.images.base import ImageEngine
from app.images.openrouter_engine import OpenRouterImageEngine
from app.images.pexels_engine import PexelsImageEngine
from app.images.slide_engine import EducationalSlideEngine


@lru_cache
def get_image_engine() -> ImageEngine:
    engine = settings.image_engine.strip().lower()
    openrouter_ready = bool(
        settings.openrouter_enabled and settings.openrouter_api_key
    )
    pexels_ready = bool(settings.pexels_api_key)

    if engine == "pexels":
        if not pexels_ready:
            logger.warning(
                "IMAGE_ENGINE=pexels but PEXELS_API_KEY is missing; "
                "falling back to slide engine"
            )
            return EducationalSlideEngine(
                width=settings.image_width,
                height=settings.image_height,
            )
        return PexelsImageEngine()

    if engine in {"slide", "educational_slide"}:
        if openrouter_ready:
            logger.warning(
                "IMAGE_ENGINE=slide while OPENROUTER_ENABLED=true — "
                "using local slides only. Set IMAGE_ENGINE=auto to use OpenRouter."
            )
        return EducationalSlideEngine(
            width=settings.image_width,
            height=settings.image_height,
        )

    if engine == "openrouter":
        if not openrouter_ready:
            logger.warning(
                "IMAGE_ENGINE=openrouter but OpenRouter is not configured; "
                "falling back to slide engine"
            )
            return EducationalSlideEngine(
                width=settings.image_width,
                height=settings.image_height,
            )
        if settings.image_fallback_to_slide:
            return FallbackImageEngine()
        return OpenRouterImageEngine()

    if engine in {"auto", "fallback"}:
        if pexels_ready:
            return PexelsImageEngine()
        if openrouter_ready:
            return FallbackImageEngine()
        logger.info(
            "IMAGE_ENGINE=auto but no remote image provider is configured; "
            "using slide engine"
        )
        return EducationalSlideEngine(
            width=settings.image_width,
            height=settings.image_height,
        )

    raise ValueError(
        f"Unsupported image engine: {settings.image_engine}. "
        "Supported engines: pexels, slide, openrouter, auto"
    )


def reset_image_engine_cache() -> None:
    get_image_engine.cache_clear()
