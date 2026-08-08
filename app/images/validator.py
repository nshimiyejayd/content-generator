from pathlib import Path

from loguru import logger
from PIL import Image


class ImageValidator:
    """Validates generated image assets before accepting them."""

    def __init__(
            self,
            expected_width: int,
            expected_height: int,
            min_bytes: int = 8_000,
    ):
        self.expected_width = expected_width
        self.expected_height = expected_height
        self.min_bytes = min_bytes

    def validate(
            self,
            path: Path
    ) -> None:

        if not path.exists():
            raise FileNotFoundError(f"Image was not written: {path}")

        size = path.stat().st_size
        if size < self.min_bytes:
            raise ValueError(
                f"Image file too small ({size} bytes): {path}"
            )

        with Image.open(path) as image:
            image.verify()

        with Image.open(path) as image:
            width, height = image.size
            if image.format != "PNG":
                raise ValueError(
                    f"Expected PNG image, got {image.format}: {path}"
                )
            if width != self.expected_width or height != self.expected_height:
                raise ValueError(
                    f"Unexpected dimensions {width}x{height}, "
                    f"expected {self.expected_width}x{self.expected_height}"
                )

        logger.debug(f"Validated image asset: {path}")
