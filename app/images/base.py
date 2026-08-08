from abc import ABC, abstractmethod
from pathlib import Path

from app.models.image import VisualBrief


class ImageEngine(ABC):
    """Abstract image generator.

    Swap EducationalSlideEngine for ComfyUI/FLUX later
    without changing ImageService business logic.
    """

    @abstractmethod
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
        """Render an image for one scene and return its path."""

        raise NotImplementedError
