from functools import lru_cache

from app.config.settings import settings
from app.tts.base import TTSEngine
from app.tts.piper_engine import PiperTTSEngine


@lru_cache
def get_tts_engine() -> TTSEngine:
    engine = settings.tts_engine.strip().lower()

    if engine == "piper":
        return PiperTTSEngine(
            model_path=settings.piper_model_path,
            length_scale=settings.tts_length_scale,
            noise_scale=settings.tts_noise_scale,
            volume=settings.tts_volume,
        )

    raise ValueError(
        f"Unsupported TTS engine: {settings.tts_engine}. "
        "Supported engines: piper"
    )


def reset_tts_engine_cache() -> None:
    get_tts_engine.cache_clear()
