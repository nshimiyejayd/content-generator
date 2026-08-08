import io
from pathlib import Path

from loguru import logger
from PIL import Image

from app.config.settings import settings
from app.images.base import ImageEngine
from app.images.openrouter_client import OpenRouterImageClient
from app.images.prompt_builder import build_openrouter_prompt
from app.models.image import VisualBrief


class OpenRouterImageEngine(ImageEngine):
    """Generates images via OpenRouter's Image API."""

    name = "openrouter"

    def __init__(
            self,
            client: OpenRouterImageClient | None = None,
            model: str | None = None,
            target_width: int | None = None,
            target_height: int | None = None,
    ):
        self.client = client or OpenRouterImageClient()
        self.model = model or settings.openrouter_image_model
        self.target_width = target_width or settings.image_width
        self.target_height = target_height or settings.image_height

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

        prompt = build_openrouter_prompt(
            brief,
            scene_title=scene_title,
            tutorial_title=tutorial_title,
            channel_name=channel_name,
            style=brief.style,
        )

        logger.info(
            f"OpenRouter image request for scene {scene_number} "
            f"using model {self.model}"
        )

        image_bytes = self.client.generate_image(
            model=self.model,
            prompt=prompt,
            aspect_ratio=settings.openrouter_aspect_ratio,
            resolution=settings.openrouter_resolution,
            output_format="png",
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with Image.open(io.BytesIO(image_bytes)) as image:
            rgb = image.convert("RGB")
            if rgb.size != (self.target_width, self.target_height):
                rgb = rgb.resize(
                    (self.target_width, self.target_height),
                    Image.Resampling.LANCZOS,
                )
            rgb.save(output_path, format="PNG", optimize=True)

        return output_path
