from enum import Enum

from pydantic import BaseModel, Field


class VideoGenerationStatus(str, Enum):

    SUCCESS = "success"
    FAILED = "failed"


class MotionStyle(str, Enum):

    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    PAN_LEFT = "pan_left"
    PAN_RIGHT = "pan_right"
    PAN_UP = "pan_up"
    PAN_DOWN = "pan_down"


class VideoEffectsConfig(BaseModel):

    fade_in_seconds: float = 0.35

    fade_out_seconds: float = 0.35

    zoom_enabled: bool = True

    zoom_scale: float = Field(
        default=1.08,
        description="End scale for Ken Burns style zoom/pan"
    )

    motion_enabled: bool = True

    motion_cycle: list[MotionStyle] = Field(
        default_factory=lambda: [
            MotionStyle.ZOOM_IN,
            MotionStyle.PAN_RIGHT,
            MotionStyle.ZOOM_OUT,
            MotionStyle.PAN_LEFT,
            MotionStyle.PAN_UP,
            MotionStyle.PAN_DOWN,
        ],
        description="Motion styles cycled per image/scene for variety",
    )

    slideshow_crossfade_seconds: float = Field(
        default=0.45,
        description="Crossfade duration between images inside a scene",
    )

    scene_transition_seconds: float = Field(
        default=0.55,
        description="Crossfade duration between scene clips in the final merge",
    )

    title_overlay_enabled: bool = True

    title_overlay_seconds: float = Field(
        default=2.8,
        description="How long the scene title lower-third stays on screen",
    )

    title_font_size: int = 48

    beat_sync_enabled: bool = True

    beat_max_count: int = Field(
        default=32,
        description="Max onset peaks retained from audio analysis",
    )

    beat_min_interval_seconds: float = 0.4

    emoji_reactions_enabled: bool = True

    emoji_max_per_scene: int = 8

    emoji_reaction_seconds: float = 1.25

    emoji_font_size: int = 84

    emoji_palette: list[str] = Field(
        default_factory=lambda: [
            "🔥", "👏", "❤️", "✨", "💯", "🙌", "😍", "⚡"
        ]
    )


class VideoGenerateRequest(BaseModel):

    force: bool = Field(
        default=False,
        description="Regenerate scene and final videos even if they exist"
    )

    failed_only: bool = Field(
        default=False,
        description="Render only scenes without scene video or with prior failure"
    )

    subtitles: bool = Field(
        default=True,
        description="Generate SRT/VTT captions after the final video is ready"
    )

    burn_in_subtitles: bool | None = Field(
        default=None,
        description="Burn captions into the final MP4 (defaults to SUBTITLE_BURN_IN)"
    )

    background_music: bool | None = Field(
        default=None,
        description="Mix background music into the final video",
    )

    background_music_style: str | None = Field(
        default=None,
        description="Ambient style: calm, upbeat, corporate, cinematic",
    )

    background_music_volume: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Background music volume when mixed into the final video",
    )


class SceneVideoResult(BaseModel):

    scene_number: int

    scene_title: str

    scene_video_path: str | None = None

    duration_seconds: float | None = None

    status: VideoGenerationStatus

    error: str | None = None


class TutorialVideoResult(BaseModel):

    tutorial_id: str

    scenes: list[SceneVideoResult]

    final_video_path: str | None = None

    subtitle_path: str | None = None

    subtitle_vtt_path: str | None = None

    background_music_path: str | None = None

    background_music_applied: bool = False

    generated: int

    failed: int
