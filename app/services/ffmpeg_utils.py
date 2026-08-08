from functools import lru_cache
from pathlib import Path

import shutil


@lru_cache
def get_ffmpeg_executable() -> str:
    """Resolve ffmpeg used by MoviePy/imageio, with PATH fallback."""

    try:
        import imageio_ffmpeg

        path = imageio_ffmpeg.get_ffmpeg_exe()
        if path and Path(path).exists():
            return path
    except Exception:
        pass

    which = shutil.which("ffmpeg")
    if which:
        return which

    raise FileNotFoundError(
        "ffmpeg executable not found. Install ffmpeg or keep "
        "imageio-ffmpeg installed in the virtualenv."
    )
