from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):

    app_name: str = "YouTube Content Generator AI"
    app_version: str = "1.0.0"

    debug: bool = True

    host: str = "0.0.0.0"
    port: int = 8000

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:8b"

    storage_path: str = "app/storage"

    creator_name: str = "Damas"
    channel_name: str = "TechWithDamas"

    tts_engine: str = "piper"
    piper_model_path: str = (
        "app/storage/models/piper/en_US-ryan-medium.onnx"
    )
    tts_max_retries: int = 2
    tts_retry_delay_seconds: float = 0.5
    tts_length_scale: float = 1.2
    tts_noise_scale: float = 0.667
    tts_volume: float = 1.0
    tts_sentence_pause_ms: float = 400.0
    tts_clause_pause_ms: float = 250.0
    tts_comma_split_threshold: int = 2

    image_engine: str = "pexels"
    image_style: str = "flat_illustration"
    image_width: int = 1920
    image_height: int = 1080
    image_max_retries: int = 2
    image_retry_delay_seconds: float = 0.5
    image_optimizer_enabled: bool = False
    image_optimizer_timeout_seconds: float = 45.0

    pexels_api_key: str = ""
    pexels_base_url: str = "https://api.pexels.com/v1"
    pexels_images_per_scene: int = 3
    pexels_orientation: str = "landscape"
    pexels_timeout_seconds: float = 30.0

    openrouter_enabled: bool = False
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_image_model: str = "sourceful/riverflow-v2-fast"
    openrouter_aspect_ratio: str = "16:9"
    openrouter_resolution: str = "2K"
    openrouter_timeout_seconds: float = 120.0
    openrouter_http_referer: str = "http://localhost:8000"
    image_fallback_to_slide: bool = True

    video_fps: int = 24
    video_codec: str = "libx264"
    video_audio_codec: str = "aac"
    video_bitrate: str = "2500k"
    video_max_retries: int = 2
    video_retry_delay_seconds: float = 0.5
    video_parallel_workers: int = 2
    video_fade_in_seconds: float = 0.35
    video_fade_out_seconds: float = 0.35
    video_zoom_enabled: bool = True
    video_zoom_scale: float = 1.08
    video_motion_enabled: bool = True
    video_slideshow_crossfade_seconds: float = 0.45
    video_scene_transition_seconds: float = 0.55
    video_title_overlay_enabled: bool = True
    video_title_overlay_seconds: float = 2.8
    video_title_font_size: int = 48
    video_beat_sync_enabled: bool = True
    video_beat_max_count: int = 32
    video_beat_min_interval_seconds: float = 0.4
    video_emoji_reactions_enabled: bool = True
    video_emoji_max_per_scene: int = 8
    video_emoji_reaction_seconds: float = 1.25
    video_emoji_font_size: int = 84
    video_emoji_palette: str = "🔥,👏,❤️,✨,💯,🙌,😍,⚡"

    subtitle_enabled: bool = True
    subtitle_language: str = "en"
    subtitle_max_chars_per_line: int = 42
    subtitle_burn_in: bool = True

    background_music_enabled: bool = True
    background_music_style: str = "calm"
    background_music_volume: float = 0.12
    background_music_auto_generate: bool = True

    class Config:
        env_file = ".env"


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()
